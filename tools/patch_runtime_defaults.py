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
    vector-zeroing stores that would otherwise wipe the stub's work.

No BSS bytes are invented, no section headers are moved, no new native module
or web-port module is added, and no color codes are introduced. Static-only:
the APK is not executed here.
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
    INIT_NEW, INIT_OLD, UI_LABEL_REPLACEMENTS, encode_bl,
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


def rewrite(buf, stub_vaddr):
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

    new_bytes = bytes(out)
    report = {
        'input_size': len(buf),
        'input_sha256': sha256(buf),
        'output_size': len(new_bytes),
        'output_sha256': sha256(new_bytes),
        'stub_vaddr': stub_vaddr,
        'changes': changes,
        'verification': 'static only',
        'runtime_proof': False,
        'note': ('Length-preserving .rodata/.text/.data rewrites plus a BL to '
                 'the appended initializer stub. No BSS bytes were made '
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
    return errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('elf_in')
    ap.add_argument('elf_out')
    ap.add_argument('--stub-vaddr', required=True, type=lambda x: int(x, 0))
    ap.add_argument('--report', required=True)
    args = ap.parse_args()
    buf = Path(args.elf_in).read_bytes()
    out, report = rewrite(buf, args.stub_vaddr)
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
