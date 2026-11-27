#!/usr/bin/env python3
"""Independently verify the in-game Spiral string patch inside a signed APK.

Reads both copies of the injected AArch64 library from the APK and checks:

  * they are byte-identical and match the patched SHA-256 from the patch report
  * the new read-only PT_LOAD exists with the expected geometry
  * every relocated string is present, NUL terminated, at its new vaddr
  * no aligned 64-bit pointer still points at an old string
  * no ADRP+ADD pair still computes an old string address; every redirected
    string is reached by code or by a table pointer
  * the old string bytes were scrubbed (no intact Gatyo branding left there)

Requires pyelftools and capstone (installed by the CI workflow).
"""
import argparse
import hashlib
import io
import json
import os
import re
import struct
import sys
import zipfile
from collections import Counter

from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from capstone.arm64 import ARM64_OP_IMM, ARM64_OP_MEM, ARM64_OP_REG

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patch_elf_strings import PF_X, PT_LOAD  # noqa: E402
from rename_apk_label import NATIVE_ENTRIES  # noqa: E402


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def elf_info(buf):
    e = ELFFile(io.BytesIO(buf))
    secs = {s.name: s for s in e.iter_sections()}
    tx = secs['.text']
    phoff, phentsize, phnum = e.header['e_phoff'], e.header['e_phentsize'], e.header['e_phnum']
    loads = []
    for i in range(phnum):
        off = phoff + i * phentsize
        t, flags = struct.unpack_from('<II', buf, off)
        po, va, pa, fs, ms, al = struct.unpack_from('<QQQQQQ', buf, off + 8)
        if t == PT_LOAD:
            loads.append(dict(index=i, p_offset=po, p_vaddr=va, p_filesz=fs,
                              p_memsz=ms, p_flags=flags, p_align=al))
    return dict(text_off=tx['sh_offset'], text_addr=tx['sh_addr'],
                text_size=tx['sh_size'], ro_off=secs['.rodata']['sh_offset'],
                ro_addr=secs['.rodata']['sh_addr'],
                ro_size=secs['.rodata']['sh_size'], loads=loads)


def code_addresses(buf, info):
    """Strict ADRP+ADD scan; returns Counter of computed addresses."""
    md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
    md.detail = True
    state = {}
    hits = Counter()
    for ins in md.disasm(buf[info['text_off']:info['text_off'] + info['text_size']],
                         info['text_addr']):
        m = ins.mnemonic
        if m == 'adrp':
            state[ins.reg_name(ins.operands[0].reg)] = ins.operands[1].imm
            continue
        if m == 'add' and len(ins.operands) >= 3 and \
                ins.operands[1].type == ARM64_OP_REG and \
                ins.operands[2].type == ARM64_OP_IMM:
            base = ins.reg_name(ins.operands[1].reg)
            if base in state:
                op = ins.operands[2]
                shift = getattr(op, 'shift', None)
                shval = shift.value if shift and getattr(shift, 'type', 0) else 0
                hits[state[base] + (op.imm << shval)] += 1
        # also record memory-base references (rare for these strings)
        for opx in ins.operands:
            if opx.type == ARM64_OP_MEM and opx.mem.base != 0:
                base = ins.reg_name(opx.mem.base)
                if base in state:
                    hits[state[base] + opx.mem.disp] += 1
        if m.startswith('b') or m in ('ret', 'blr', 'br', 'cbz', 'cbnz', 'tbz', 'tbnz'):
            state.clear()
        elif ins.operands and ins.operands[0].type == ARM64_OP_REG:
            r0 = ins.reg_name(ins.operands[0].reg)
            keeps = (m == 'add' and len(ins.operands) > 1 and
                     ins.operands[1].type == ARM64_OP_REG and
                     ins.reg_name(ins.operands[1].reg) == r0)
            if r0 in state and not keeps and not (
                    m in ('ldr', 'ldrb', 'ldrh', 'ldrsb', 'ldrsh', 'ldrsw',
                          'str', 'strb', 'strh') and len(ins.operands) > 1 and
                    ins.operands[1].type == ARM64_OP_MEM):
                del state[r0]
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('apk')
    ap.add_argument('native_report')
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    with open(args.native_report, encoding='utf-8') as f:
        reports = json.load(f)
    errors = []
    per_entry = []

    with zipfile.ZipFile(args.apk, 'r') as z:
        blobs = {}
        for n in NATIVE_ENTRIES:
            if n not in z.namelist():
                errors.append(f'missing APK entry {n}')
                continue
            blobs[n] = z.read(n)
        if len(blobs) == 2:
            if blobs[NATIVE_ENTRIES[0]] != blobs[NATIVE_ENTRIES[1]]:
                errors.append('native library and hidden asset copy differ in signed APK')

    for n, rep in reports.items():
        blob = blobs.get(n)
        if blob is None:
            continue
        got_sha = sha256_bytes(blob)
        if got_sha != rep['patched_sha256']:
            errors.append(f'{n}: SHA-256 {got_sha} != expected {rep["patched_sha256"]}')
        try:
            info = elf_info(blob)
        except Exception as exc:
            errors.append(f'{n}: ELF parse failed: {exc}')
            continue
        seg = [p for p in info['loads'] if p['p_vaddr'] == rep['base_vaddr']]
        if len(seg) != 1:
            errors.append(f'{n}: new PT_LOAD not found')
            continue
        p = seg[0]
        if (p['p_offset'], p['p_filesz'], p['p_memsz'], p['p_flags'], p['p_align']) != (
                rep['base_file_offset'], rep['appended_bytes'], rep['appended_bytes'],
                rep['new_segment']['p_flags'], rep['new_segment']['p_align']):
            errors.append(f'{n}: new PT_LOAD geometry mismatch')
        if p['p_offset'] + p['p_filesz'] > len(blob) or p['p_filesz'] > p['p_memsz']:
            errors.append(f'{n}: new PT_LOAD extends past EOF')
        if (p['p_vaddr'] - p['p_offset']) % p['p_align']:
            errors.append(f'{n}: new PT_LOAD vaddr/offset not congruent')
        delta = p['p_vaddr'] - p['p_offset']

        # Optional out-of-box default initializer stub. No W+X mapping: the
        # whole appended PT_LOAD is R+X and contains only code and read-only
        # PC-relative offset/string tables (no unrelocated absolute vaddrs).
        stub = rep.get('stub')
        if stub:
            if not (p['p_flags'] & PF_X):
                errors.append(f'{n}: stub PT_LOAD is not executable')
            if p['p_flags'] & 0x2:
                errors.append(f'{n}: stub PT_LOAD is writable (W+X is forbidden)')
            if rep.get('stub_pages') != 1 or rep.get('string_pages') != len(rep['strings']):
                errors.append(f'{n}: stub/string page counts mismatch')
            if not (p['p_vaddr'] <= stub['stub_vaddr'] < p['p_vaddr'] + p['p_filesz']):
                errors.append(f'{n}: stub vaddr outside new PT_LOAD')
            fo = stub['stub_vaddr'] - delta
            stub_page = blob[fo:fo + stub['stub_size']]
            if hashlib.sha256(stub_page).hexdigest() != stub['stub_sha256']:
                errors.append(f'{n}: out-of-box stub SHA-256 mismatch')
            # ET_DYN/ASLR safety: the appended PT_LOAD has no dynamic relocations.
            # Every table qword must be a small PC-relative offset, never an
            # absolute vaddr that would become invalid under a load bias.
            if 'ET_DYN' not in stub.get('pointer_table', ''):
                errors.append(f'{n}: stub pointer table is not ET_DYN-safe')
            t_start, t_end = stub.get('pop_table_offset'), stub.get('strings_offset')
            lengths = stub.get('message_lengths', [])
            rels = stub.get('table_relative_offsets', [])
            if (t_start is None or t_end is None or not lengths or len(rels) != len(lengths)
                    or (t_end - t_start) != 16 * len(lengths)):
                errors.append(f'{n}: stub relative-offset table metadata incomplete')
            else:
                for idx, j in enumerate(range(t_start, t_end, 16)):
                    off, ln = struct.unpack_from('<QQ', stub_page, j)
                    if (off != rels[idx] or ln != lengths[idx]
                            or off >= stub.get('page_size', 0x1000)
                            or p['p_vaddr'] <= off < p['p_vaddr'] + p['p_filesz']):
                        errors.append(f'{n}: stub table entry {idx} is not a safe '
                                      f'PC-relative offset/length')
                        break
            jv = stub.get('jetpack_input_vaddr')
            jo = stub.get('jetpack_input_offset')
            if (jv is None or jo is None or jv != stub['stub_vaddr'] + jo
                    or not (stub['stub_vaddr'] <= jv < stub['stub_vaddr'] + stub['stub_size'])):
                errors.append(f'{n}: jetpack input stub vaddr is missing or outside the RX page')
            if len(stub.get('jetpack_module_replacements', [])) != 5:
                errors.append(f'{n}: jetpack module descriptor rewrite list is incomplete')
            if stub.get('jetpack_axis_x_value') != 0 or stub.get('jetpack_axis_y_value') != 0x3F800000:
                errors.append(f'{n}: jetpack axis values are not full-forward (0.0, 1.0)')
            runtime = rep.get('runtime_defaults')
            if not runtime:
                errors.append(f'{n}: runtime default patch report missing')
            else:
                if runtime.get('verify_errors'):
                    errors.append(f'{n}: runtime default self-verification failed')
                if runtime.get('output_sha256') != got_sha:
                    errors.append(f'{n}: runtime default output SHA != final ELF SHA')
                labels = {c.get('label') for c in runtime.get('changes', [])}
                needed = {'popMessages:BL->stub', 'chatClientName:Spiral',
                          'chatSuffixLength:12', 'jetpack:input-BL->stub',
                          'jetpack:no-sprint'}
                if not needed <= labels:
                    errors.append(f'{n}: runtime default changes incomplete: '
                                  f'{sorted(needed - labels)}')
                if runtime.get('jetpack_vaddr') != stub.get('jetpack_input_vaddr'):
                    errors.append(f'{n}: runtime jetpack BL target != stub jetpack entry')
                if runtime.get('jetpack_module', {}).get('behavior') != 'always full-forward joystick, no sprint':
                    errors.append(f'{n}: runtime jetpack behavior is wrong')

        old = {it['old_vaddr']: it for it in rep['strings']}
        new = {it['new_vaddr']: it for it in rep['strings']}
        for it in rep['strings']:
            fo = it['new_vaddr'] - delta
            if blob[fo:fo + it['new_len']] != it['new'].encode('utf-8') + b'\x00':
                errors.append(f'{n}: new string missing at {it["new_vaddr"]:#x}')

        hits = code_addresses(blob, info)
        stale_code = [f'{v:#x}' for v in old if hits.get(v, 0)]
        if stale_code:
            errors.append(f'{n}: {len(stale_code)} code refs still target old strings: '
                          f'{stale_code[:6]}')
        ptr_old = {}
        for j in range(0, len(blob) - 7, 8):
            v = struct.unpack('<Q', blob[j:j + 8])[0]
            if v in old:
                ptr_old.setdefault(v, []).append(j)
        if ptr_old:
            errors.append(f'{n}: {sum(len(x) for x in ptr_old.values())} stale '
                          f'pointers to old strings: {[hex(v) for v in list(ptr_old)[:6]]}')
        ptr_new = Counter()
        for j in range(0, len(blob) - 7, 8):
            v = struct.unpack('<Q', blob[j:j + 8])[0]
            if v in new:
                ptr_new[v] += 1
        unreached = [f'{v:#x}' for v in new if not hits.get(v, 0) and not ptr_new.get(v, 0)]
        if unreached:
            errors.append(f'{n}: {len(unreached)} relocated strings have no '
                          f'code/pointer reference: {unreached[:6]}')
        for it in rep['strings']:
            fo = it['old_vaddr']  # .rodata file offset == vaddr in this ELF
            if blob[fo:fo + it['old_len'] + 1] == it['old'].encode('utf-8') + b'\x00':
                errors.append(f'{n}: old branding still intact at {fo:#x}')
                break

        # Informational: display strings still mentioning the old names.
        remaining = []
        for m in re.finditer(rb'[^\x00]{2,}\x00',
                             blob[info['ro_off']:info['ro_off'] + info['ro_size']]):
            s = m.group()[:-1].decode('utf-8', 'replace')
            if re.search(r'(?i)gatyo|gato', s):
                remaining.append(s)
        per_entry.append({
            'name': n, 'sha256': got_sha, 'size': len(blob),
            'new_segment': p, 'strings_redirected': len(rep['strings']),
            'code_refs_to_new_strings': sum(hits.get(v, 0) for v in new),
            'pointers_to_new_strings': sum(ptr_new.values()),
            'code_refs_to_old_strings': sum(hits.get(v, 0) for v in old),
            'pointers_to_old_strings': sum(len(x) for x in ptr_old.values()),
            'remaining_old_name_occurrences': len(remaining),
            'remaining_samples': remaining[:8],
            'out_of_box_stub': (dict(stub_vaddr=stub['stub_vaddr'],
                                     stub_sha256=stub['stub_sha256'],
                                     pointer_table=stub.get('pointer_table'),
                                     jetpack_input_vaddr=stub.get('jetpack_input_vaddr'),
                                     jetpack_behavior='always full-forward joystick, no sprint',
                                     pop_messages=stub['pop_messages'],
                                     death_messages=stub['death_messages'])
                                if stub else None),
        })

    report = {
        'status': 'OK' if not errors else 'FAIL',
        'apk': os.path.basename(args.apk),
        'entries': per_entry,
        'errors': errors,
    }
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
        f.write('\n')
    print(json.dumps(report, indent=2))
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())
