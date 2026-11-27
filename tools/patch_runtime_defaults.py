#!/usr/bin/env python3
"""Apply the out-of-box Chat/PopCounter default patches to one native ELF.

This runs after patch_elf_strings.py (branding + RX stub), patch_pop_messages.py
and patch_targeting_defaults.py. It performs only declared, length-preserving
byte changes:

  * rewrites the exact ClickGUI labels so "Chat suffix", "Suffix text", "> prefix",
    "12 junk" and "Junk len" are visible;
  * rewrites the compiled chatClientName SSO initializer from "Gatyo" to "Spiral";
  * sets chatPrefixLength:1 / chatSuffixLength:12 compiled .data defaults;
  * replaces the popMessages vector constructor call with a BL to the appended
    out-of-box stub, NOPs the death-vector constructor, and NOPs the four
    vector-zeroing stores that would otherwise wipe the stub's work;
  * renames the existing Movement "alwaysSprinting" descriptor to "jetpack",
    removes its setSprinting(true) call, and routes the Android input handler
    to the appended jetpack axis-override stub (full forward, no sprint flag).

No BSS bytes are invented, no section headers are moved, no standalone native
.so or color-code renderer is added, and no private config.json is baked in.
Static-only: the APK is not executed here.
"""
import argparse
import hashlib
import io
import json
import struct
import sys
from pathlib import Path

from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from capstone.arm64 import ARM64_OP_IMM

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spiral_native_defaults import (  # noqa: E402
    INIT_NEW, INIT_OLD, UI_LABEL_REPLACEMENTS, encode_bl, encode_b,
    JETPACK_MODULE_REPLACEMENTS, JETPACK_INPUT_HANDLER_VADDR,
    JETPACK_INPUT_EXIT_VADDR, JETPACK_INPUT_PATCH_SIZE,
    JETPACK_NO_SPRINT_START, JETPACK_NO_SPRINT_END,
)

NOP = bytes.fromhex('1f2003d5')
CALL_POP_VADDR = 0x4A0E44
CALL_DEATH_VADDR = 0x4A0ED0
ZERO_POP_1 = 0x4A0E30
ZERO_POP_2 = 0x4A0E34
ZERO_DEATH_1 = 0x4A0EBC
ZERO_DEATH_2 = 0x4A0EC0
ORIGINAL_BLS = bytes.fromhex('8fc3ff97')      # bl 0x491c80 at 0x4a0e44
ORIGINAL_BLS2 = bytes.fromhex('6cc3ff97')     # bl 0x491c80 at 0x4a0ed0
DATA_PREFIX_LENGTH_VADDR = 0x551DF4
DATA_SUFFIX_LENGTH_VADDR = 0x551DF8

# Exact bytes from the unpatched 1.21.111 ELF at the Android SCROLL input
# branch and at the old alwaysSprinting -> setSprinting(true) call. Guarding
# these prevents silent damage if the base APK changes.
JETPACK_ORIGINAL_INPUT = bytes.fromhex(
    'e00315aa21018052e20313aa9a6b0c94'
    'e00315aa41018052e20313aa80520ebd956b0c94'
    '2000805280560ebd26000014'
)
JETPACK_ORIGINAL_SPRINT = bytes.fromhex(
    'e81c009008412191f31c009008fddf08'
    '48000037ee4d0014682644f9e08b40f92100805200013fd6'
)
JETPACK_NO_SPRINT_SIZE = JETPACK_NO_SPRINT_END - JETPACK_NO_SPRINT_START


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def vaddr_to_off(buf, vaddr):
    e = ELFFile(io.BytesIO(buf))
    for seg in e.iter_segments():
        if seg['p_type'] == 'PT_LOAD' and seg['p_vaddr'] <= vaddr < seg['p_vaddr'] + seg['p_filesz']:
            return seg['p_offset'] + (vaddr - seg['p_vaddr'])
    raise ValueError(f'vaddr {vaddr:#x} is not file-backed')


def replace_once(out, old, new, label):
    if len(old) != len(new):
        raise ValueError(f'{label}: length mismatch {len(old)} != {len(new)}')
    count = out.count(old)
    if count != 1:
        raise ValueError(f'{label}: expected exactly one occurrence, found {count}')
    off = out.find(old)
    out[off:off + len(old)] = new
    return {'label': label, 'file_offset': off, 'old_hex': old.hex(), 'new_hex': new.hex()}


def rewrite_nul_string(out, before, after, label):
    """Length-preserving .rodata string rewrite with NUL padding."""
    old = before.encode('utf-8') + b'\x00'
    new = after.encode('utf-8') + b'\x00'
    if len(new) > len(old):
        raise ValueError(f'{label}: {after!r} is longer than {before!r}')
    new += b'\x00' * (len(old) - len(new))
    return replace_once(out, old, new, label)


def rewrite(buf, stub_vaddr, jetpack_vaddr):
    out = bytearray(buf)
    changes = []

    # 1. Discoverable ClickGUI labels (shorter text padded with NULs).
    for before, after in UI_LABEL_REPLACEMENTS:
        old = before.encode('utf-8') + b'\x00'
        new = after.encode('utf-8') + b'\x00'
        if len(new) > len(old):
            raise ValueError(f'UI label {before!r} -> {after!r} is longer')
        new += b'\x00' * (len(old) - len(new))
        changes.append(replace_once(out, old, new, f'ui:{before}->{after}'))

    # 2. chatClientName default: "Gatyo" -> "Spiral".
    changes.append(replace_once(out, INIT_OLD, INIT_NEW, 'chatClientName:Spiral'))

    # 3. Compiled integer defaults.
    for vaddr, value, label in (
        (DATA_PREFIX_LENGTH_VADDR, 1, 'chatPrefixLength:1'),
        (DATA_SUFFIX_LENGTH_VADDR, 12, 'chatSuffixLength:12'),
    ):
        off = vaddr_to_off(buf, vaddr)
        if struct.unpack_from('<I', out, off)[0] != 8:
            raise ValueError(f'{label}: unexpected compiled default at {vaddr:#x}')
        struct.pack_into('<I', out, off, value)
        changes.append({'label': label, 'file_offset': off, 'vaddr': vaddr,
                        'old_value': 8, 'new_value': value})

    # 4. Route the pop-vector constructor to the stub; skip the death one.
    bl = encode_bl(CALL_POP_VADDR, stub_vaddr)
    if bytes(out[CALL_POP_VADDR:CALL_POP_VADDR + 4]) != ORIGINAL_BLS:
        raise ValueError('pop-vector constructor BL does not match expected bytes')
    out[CALL_POP_VADDR:CALL_POP_VADDR + 4] = bl
    changes.append({'label': 'popMessages:BL->stub', 'file_offset': CALL_POP_VADDR,
                    'vaddr': CALL_POP_VADDR,
                    'old_hex': ORIGINAL_BLS.hex(), 'new_hex': bl.hex(),
                    'target_vaddr': stub_vaddr})

    if bytes(out[CALL_DEATH_VADDR:CALL_DEATH_VADDR + 4]) != ORIGINAL_BLS2:
        raise ValueError('death-vector constructor BL does not match expected bytes')
    out[CALL_DEATH_VADDR:CALL_DEATH_VADDR + 4] = NOP
    changes.append({'label': 'popDeathMessages:skip-single-push',
                    'file_offset': CALL_DEATH_VADDR, 'vaddr': CALL_DEATH_VADDR,
                    'old_hex': ORIGINAL_BLS2.hex(), 'new_hex': NOP.hex()})

    # 5. Do not wipe the heap-backed vectors the stub just constructed.
    for vaddr, label in (
        (ZERO_POP_1, 'popMessages:zero-1'),
        (ZERO_POP_2, 'popMessages:zero-2'),
        (ZERO_DEATH_1, 'popDeathMessages:zero-1'),
        (ZERO_DEATH_2, 'popDeathMessages:zero-2'),
    ):
        off = vaddr_to_off(buf, vaddr)
        old = bytes(out[off:off + 4])
        if old == NOP:
            raise ValueError(f'{label}: already NOPed')
        out[off:off + 4] = NOP
        changes.append({'label': label, 'file_offset': off, 'vaddr': vaddr,
                        'old_hex': old.hex(), 'new_hex': NOP.hex()})

    # 6. Rename the existing Movement descriptor to "jetpack". Reusing the
    #    same string slots keeps all .data.rel.ro relocations unchanged.
    for before, after in JETPACK_MODULE_REPLACEMENTS:
        label = f'jetpack:string:{before}->{after}'
        changes.append(rewrite_nul_string(out, before, after, label))

    # 7. Remove the old alwaysSprinting -> setSprinting(true) call so the
    #    renamed module never sets a sprint flag.
    sprint_off = vaddr_to_off(buf, JETPACK_NO_SPRINT_START)
    old_sprint = bytes(out[sprint_off:sprint_off + JETPACK_NO_SPRINT_SIZE])
    if old_sprint != JETPACK_ORIGINAL_SPRINT:
        raise ValueError('jetpack: old setSprinting call bytes do not match base APK')
    sprint_new = NOP * (JETPACK_NO_SPRINT_SIZE // 4)
    out[sprint_off:sprint_off + JETPACK_NO_SPRINT_SIZE] = sprint_new
    changes.append({'label': 'jetpack:no-sprint', 'file_offset': sprint_off,
                    'vaddr': JETPACK_NO_SPRINT_START,
                    'old_hex': old_sprint.hex(), 'new_hex': sprint_new.hex()})

    # 8. Route the Android SCROLL input branch to the jetpack axis stub. The
    #    stub returns w0=1, then the B at +4 jumps to the original epilogue.
    input_off = vaddr_to_off(buf, JETPACK_INPUT_HANDLER_VADDR)
    old_input = bytes(out[input_off:input_off + JETPACK_INPUT_PATCH_SIZE])
    if old_input != JETPACK_ORIGINAL_INPUT:
        raise ValueError('jetpack: Android input handler bytes do not match base APK')
    bl_jetpack = encode_bl(JETPACK_INPUT_HANDLER_VADDR, jetpack_vaddr)
    b_exit = encode_b(JETPACK_INPUT_HANDLER_VADDR + 4, JETPACK_INPUT_EXIT_VADDR)
    input_new = bl_jetpack + b_exit + NOP * ((JETPACK_INPUT_PATCH_SIZE - 8) // 4)
    if len(input_new) != JETPACK_INPUT_PATCH_SIZE:
        raise ValueError('jetpack: input patch has wrong size')
    out[input_off:input_off + JETPACK_INPUT_PATCH_SIZE] = input_new
    changes.append({'label': 'jetpack:input-BL->stub', 'file_offset': input_off,
                    'vaddr': JETPACK_INPUT_HANDLER_VADDR,
                    'old_hex': old_input.hex(), 'new_hex': input_new.hex(),
                    'target_vaddr': jetpack_vaddr,
                    'exit_vaddr': JETPACK_INPUT_EXIT_VADDR})

    new_bytes = bytes(out)
    report = {
        'input_size': len(buf),
        'input_sha256': sha256(buf),
        'output_size': len(new_bytes),
        'output_sha256': sha256(new_bytes),
        'stub_vaddr': stub_vaddr,
        'jetpack_vaddr': jetpack_vaddr,
        'jetpack_module': {
            'name': 'jetpack',
            'category': 'Movement',
            'behavior': 'always full-forward joystick, no sprint',
            'axis_x': 0.0,
            'axis_y': 1.0,
            'bss_gate_vaddr': 0x697BB0,
        },
        'changes': changes,
        'verification': 'static only',
        'runtime_proof': False,
        'note': ('Length-preserving .rodata/.text/.data rewrites plus BLs to '
                 'the appended initializer and jetpack input stubs. The old '
                 'setSprinting(true) call is NOPed. No BSS bytes were made '
                 'file-backed and no section headers were moved.'),
    }
    return new_bytes, report


def verify(new_buf, original, report):
    errors = []
    if len(new_buf) != len(original):
        errors.append(f'size changed: {len(original)} -> {len(new_buf)}')
        return errors
    allowed = set()
    for c in report['changes']:
        off = c['file_offset']
        n = len(bytes.fromhex(c['new_hex'])) if 'new_hex' in c else 4
        allowed.update(range(off, off + n))
    diffs = [i for i in range(len(original)) if new_buf[i] != original[i]]
    bad = [i for i in diffs if i not in allowed]
    if bad:
        errors.append(f'{len(bad)} bytes changed outside declared slots (first at {bad[0]:#x})')
    # Recheck all declared final bytes.
    for c in report['changes']:
        if 'new_hex' in c:
            off = c['file_offset']
            want = bytes.fromhex(c['new_hex'])
            if new_buf[off:off + len(want)] != want:
                errors.append(f'{c["label"]}: final bytes missing at {off:#x}')
        if c['label'].startswith('chat') and 'new_value' in c:
            off = c['file_offset']
            if struct.unpack_from('<I', new_buf, off)[0] != c['new_value']:
                errors.append(f'{c["label"]}: compiled default not applied')
    # BL target must disassemble back to the stub.
    call = report['changes'][next(i for i, c in enumerate(report['changes'])
                                  if c['label'] == 'popMessages:BL->stub')]
    md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
    md.detail = True
    ins = next(md.disasm(new_buf[call['file_offset']:call['file_offset'] + 4],
                         call.get('vaddr', call['file_offset'])), None)
    if not ins or ins.mnemonic != 'bl' or ins.operands[0].type != ARM64_OP_IMM \
            or ins.operands[0].imm != report['stub_vaddr']:
        errors.append('popMessages BL does not target the out-of-box stub')
    # Jetpack: BL to axis stub, B to original epilogue, NOP padding, and no
    # surviving setSprinting(true) call.
    jcall = next((c for c in report['changes']
                  if c['label'] == 'jetpack:input-BL->stub'), None)
    if not jcall:
        errors.append('jetpack input patch report missing')
    else:
        off = jcall['file_offset']
        jbl = next(md.disasm(new_buf[off:off + 4], jcall.get('vaddr', off)), None)
        if (not jbl or jbl.mnemonic != 'bl' or jbl.operands[0].type != ARM64_OP_IMM
                or jbl.operands[0].imm != report['jetpack_vaddr']):
            errors.append('jetpack input BL does not target the jetpack stub')
        jb = next(md.disasm(new_buf[off + 4:off + 8], jcall.get('vaddr', off) + 4), None)
        if (not jb or jb.mnemonic != 'b' or jb.operands[0].type != ARM64_OP_IMM
                or jb.operands[0].imm != jcall['exit_vaddr']):
            errors.append('jetpack input B does not return to the original epilogue')
        tail = new_buf[off + 8:off + JETPACK_INPUT_PATCH_SIZE]
        if tail != NOP * ((JETPACK_INPUT_PATCH_SIZE - 8) // 4):
            errors.append('jetpack input patch tail is not NOP-padded')
    sprint = next((c for c in report['changes']
                   if c['label'] == 'jetpack:no-sprint'), None)
    if not sprint or bytes.fromhex(sprint['new_hex']) != NOP * (JETPACK_NO_SPRINT_SIZE // 4):
        errors.append('jetpack no-sprint patch is missing or incomplete')
    if report.get('jetpack_module', {}).get('behavior') != 'always full-forward joystick, no sprint':
        errors.append('jetpack module behavior report is wrong')
    return errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('elf_in')
    ap.add_argument('elf_out')
    ap.add_argument('--stub-vaddr', required=True, type=lambda x: int(x, 0))
    ap.add_argument('--jetpack-vaddr', required=True, type=lambda x: int(x, 0))
    ap.add_argument('--report', required=True)
    args = ap.parse_args()
    buf = Path(args.elf_in).read_bytes()
    out, report = rewrite(buf, args.stub_vaddr, args.jetpack_vaddr)
    errors = verify(out, buf, report)
    report['verify_errors'] = errors
    Path(args.report).write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if errors:
        print(json.dumps({'status': 'FAIL', 'errors': errors}, indent=2))
        return 1
    Path(args.elf_out).write_bytes(out)
    print(json.dumps({'status': 'OK', 'changes': len(report['changes']),
                      'output_sha256': report['output_sha256']}, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
