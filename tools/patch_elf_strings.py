#!/usr/bin/env python3
"""Rename the client's visible in-game branding strings inside an AArch64 ELF.

The strings live in .rodata and are referenced in two ways:

  * ``ADRP xN, page`` followed by ``ADD xD, xN, #low12`` (code references)
  * absolute 8-byte pointers in ``.data.rel.ro`` (tables, ImGui labels, ...)

``Gatyo`` -> ``Spiral`` is one byte longer, so it cannot simply be overwritten
in place: every one of those strings is tightly packed against the next one.
Instead each selected string is copied into its own new, page-aligned, read-only
PT_LOAD segment at the end of the file. Every code reference is redirected by
rewriting just the ``ADD`` immediate to ``ADD xD, xN, #k, LSL #12`` (k is the
page delta from the original ADRP page). The ADRP itself is left untouched, so
*all other strings in that page keep working* even when one ADRP feeds several
ADDs. Absolute pointers are rewritten to the new address. The old strings are
scrubbed with same-length text so no stale branding remains in the binary.

Deliberately NOT changed: DEX/Java class names, C++ symbols, config keys and
filenames (``/gatyo``, ``Gatyo.json``), filesystem paths, ImGui window IDs
(``###GatyoMain``), internal Java/native identifiers, and third-party
``GatoClient`` comparison descriptions.

Requires pyelftools and capstone (installed by the workflow). The replacement
ADD instruction is encoded directly, so no assembler package is needed here.
When ``stub_builder`` is supplied, one extra page is appended for a small
read-only/executable out-of-box default initializer. The Android loader sees a
single new RX PT_LOAD; no writable+executable mapping is requested.
"""
import argparse
import hashlib
import io
import json
import os
import re
import struct
import sys
from collections import defaultdict

from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from capstone.arm64 import ARM64_OP_IMM, ARM64_OP_MEM, ARM64_OP_REG

NEW_NAME = 'Spiral'
PAGE = 0x1000
SEG_ALIGN = 0x4000            # keep the ELF friendly to 16 KiB-page devices
PT_LOAD = 1
PT_NOTE = 4
PF_R = 4
PF_X = 1

# Internal paths / identifiers / filenames / tags that must not be rebranded.
EXACT_SKIP = {'/gatyo', 'Gatyo.json', '###GatyoMain'}
# These bare tokens ARE the product name (used by the HUD watermark, module
# labels and the welcome banner), so they must be renamed even though they look
# like identifiers.
BRAND_EXACT = {'Gatyo', 'gatyo', 'GATYO', 'Gato', 'gato'}
SKIP_PAT = re.compile(
    r'(^##|^###|'                                   # pure ImGui IDs
    r'/gatyo|/files/gatyo|gatyo/skybox|gatyo/offhand|%sgatyo_crash\.txt|'
    r'\.gatyo_probe|com/mojang/minecraftpe/platforms/GatyoVideo|'
    r'NSt6__ndk1|ZN9GatyoIris|'
    r'Gato\s*Client|GatoClient|'                    # third-party comparison text
    r'folder|carpeta)', re.I)
IDENT_RE = re.compile(r'^[A-Za-z0-9_$.]+$')       # pure config keys / tags / symbols


def sha256_bytes(buf):
    return hashlib.sha256(buf).hexdigest()


def align_up(x, a):
    return (x + a - 1) & ~(a - 1)


def transform(s):
    s = re.sub(r'\bGatyoClient\b', NEW_NAME, s)
    s = re.sub(r'\bGATYO\b', 'SPIRAL', s)
    s = re.sub(r'\bGatyo\b', NEW_NAME, s)
    s = re.sub(r'\bgatyo\b', NEW_NAME, s)
    s = re.sub(r'\bGato\b', NEW_NAME, s)
    s = re.sub(r'\bgato\b', NEW_NAME, s)
    # Brand token embedded after a Minecraft colour code, e.g. "§dGatyo§fBot".
    s = re.sub(r'(?<=[§][A-Za-z0-9])Gatyo(?=[^A-Za-z0-9_]|$)', NEW_NAME, s)
    s = re.sub(r'(?<=[§][A-Za-z0-9])gatyo(?=[^A-Za-z0-9_]|$)', NEW_NAME, s)
    return s


def same_len_scrub(raw):
    """Same-byte-length scrub of a stale old string (best-effort fallback)."""
    s = raw.decode('utf-8', 'surrogateescape')
    s = s.replace('GATYO', 'SPIRA').replace('Gatyo', 'Spira')
    s = s.replace('gatyo', 'spira').replace('Gato', 'Spir').replace('gato', 'spir')
    out = s.encode('utf-8', 'surrogateescape')
    if len(out) != len(raw):
        raise ValueError(f'same-length scrub changed size: {len(raw)} -> {len(out)}')
    return out


def elf_layout(buf):
    e = ELFFile(io.BytesIO(buf))
    secs = {s.name: s for s in e.iter_sections()}
    ro, tx, dr = secs['.rodata'], secs['.text'], secs['.data.rel.ro']
    phoff, phentsize, phnum = e.header['e_phoff'], e.header['e_phentsize'], e.header['e_phnum']
    phdrs = []
    for i in range(phnum):
        off = phoff + i * phentsize
        p_type, p_flags = struct.unpack_from('<II', buf, off)
        (p_offset, p_vaddr, p_paddr, p_filesz, p_memsz,
         p_align) = struct.unpack_from('<QQQQQQ', buf, off + 8)
        phdrs.append(dict(index=i, off=off, p_type=p_type, p_flags=p_flags,
                          p_offset=p_offset, p_vaddr=p_vaddr, p_paddr=p_paddr,
                          p_filesz=p_filesz, p_memsz=p_memsz, p_align=p_align))
    loads = [p for p in phdrs if p['p_type'] == PT_LOAD]
    return {
        'ro_off': ro['sh_offset'], 'ro_addr': ro['sh_addr'], 'ro_size': ro['sh_size'],
        'text_off': tx['sh_offset'], 'text_addr': tx['sh_addr'], 'text_size': tx['sh_size'],
        'dr_off': dr['sh_offset'], 'dr_size': dr['sh_size'],
        'phoff': phoff, 'phentsize': phentsize, 'phnum': phnum,
        'phdrs': phdrs, 'loads': loads,
        'e_shoff': e.header['e_shoff'], 'e_shnum': e.header['e_shnum'],
    }


def cstrings(buf, layout):
    off, addr, size = layout['ro_off'], layout['ro_addr'], layout['ro_size']
    out = []
    for m in re.finditer(rb'[^\x00]{2,}\x00', buf[off:off + size]):
        raw = m.group()[:-1]
        start = off + m.start()
        vaddr = addr + m.start()
        try:
            s = raw.decode('utf-8')
            valid = True
        except UnicodeDecodeError:
            # Never rewrite a string we cannot round-trip byte-for-byte.
            s = '<non-utf8>'
            valid = False
        out.append(dict(vaddr=vaddr, off=start, raw=raw, s=s, valid=valid))
    return out


def select_strings(buf, layout):
    items, skipped = [], []
    for st in cstrings(buf, layout):
        if not st['valid']:
            skipped.append('<non-utf8 string skipped>')
            continue
        if not re.search(r'(?i)gatyo|gato', st['s']):
            continue
        if (st['s'] in EXACT_SKIP or SKIP_PAT.search(st['s']) or
                (IDENT_RE.match(st['s']) and st['s'] not in BRAND_EXACT)):
            skipped.append(st['s'])
            continue
        new = transform(st['s'])
        if new == st['s']:
            skipped.append(st['s'])
            continue
        new_raw = new.encode('utf-8') + b'\x00'
        items.append(dict(**st, new=new, new_raw=new_raw, new_len=len(new_raw)))
    items.sort(key=lambda x: x['vaddr'])
    return items, skipped


def encode_add_shifted(orig_bytes, k):
    """Encode ``ADD xD, xN, #k, LSL #12`` preserving sf/Rn/Rd of the old ADD.

    AArch64 ADD (immediate): sf | 0x11000000 | sh<<22 | imm12<<10 | Rn<<5 | Rd
    ``0x11400000`` is the 32-bit form with sh=1; OR-ing sf gives the 64-bit
    form. Cross-checked against Keystone's ``add x1, x1, #0x67c, lsl #12`` =
    ``21f05991`` (0x9159f021).
    """
    if not 0 <= k <= 0xfff:
        raise ValueError(f'ADD shift immediate out of range: {k:#x}')
    orig = struct.unpack_from('<I', orig_bytes)[0]
    sf = orig & 0x80000000
    rn = (orig >> 5) & 0x1f
    rd = orig & 0x1f
    return struct.pack('<I', sf | 0x11400000 | (k << 10) | (rn << 5) | rd)


def find_code_refs(buf, layout, targets):
    """Strict ADRP+ADD/LDR scan inside basic blocks."""
    md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
    md.detail = True
    code = buf[layout['text_off']:layout['text_off'] + layout['text_size']]
    state = {}
    refs = []
    for ins in md.disasm(code, layout['text_addr']):
        m = ins.mnemonic
        if m == 'adrp':
            reg = ins.reg_name(ins.operands[0].reg)
            state[reg] = dict(addr=ins.address, page=ins.operands[1].imm, bytes=ins.bytes)
            continue
        pairs = []
        if m in ('add', 'sub') and len(ins.operands) >= 3 and \
                ins.operands[2].type == ARM64_OP_IMM and \
                ins.operands[1].type == ARM64_OP_REG:
            pairs.append((ins.reg_name(ins.operands[1].reg),
                          ins.operands[2].imm * (1 if m == 'add' else -1),
                          'add' if m == 'add' else 'sub'))
        for op in ins.operands:
            if op.type == ARM64_OP_MEM and op.mem.base != 0:
                pairs.append((ins.reg_name(op.mem.base), op.mem.disp, 'mem'))
        for base, off, kind in pairs:
            if base not in state:
                continue
            adrp = state[base]
            val = adrp['page'] + off
            if val in targets:
                refs.append(dict(old_vaddr=val, adrp_addr=adrp['addr'],
                                 adrp_page=adrp['page'], adrp_bytes=bytes(adrp['bytes']),
                                 use_addr=ins.address, use_mnemonic=m,
                                 use_op_str=ins.op_str, use_bytes=bytes(ins.bytes),
                                 use_kind=kind, off=off,
                                 dest_reg=(ins.reg_name(ins.operands[0].reg)
                                           if ins.operands and ins.operands[0].type == ARM64_OP_REG
                                           else None),
                                 base_reg=base))
        # Invalidate on control flow and on writes to a tracked register.
        if m.startswith('b') or m in ('ret', 'blr', 'br', 'cbz', 'cbnz', 'tbz', 'tbnz'):
            state.clear()
        elif ins.operands and ins.operands[0].type == ARM64_OP_REG:
            r0 = ins.reg_name(ins.operands[0].reg)
            keeps_base = (m in ('add', 'sub') and len(ins.operands) > 1 and
                          ins.operands[1].type == ARM64_OP_REG and
                          ins.reg_name(ins.operands[1].reg) == r0)
            if r0 in state and not keeps_base and not (
                    m in ('ldr', 'ldrb', 'ldrh', 'ldrsb', 'ldrsh', 'ldrsw',
                          'str', 'strb', 'strh') and len(ins.operands) > 1 and
                    ins.operands[1].type == ARM64_OP_MEM):
                del state[r0]
    return refs


def patch_elf(buf, label='demo.dat', stub_builder=None):
    layout = elf_layout(buf)
    items, skipped = select_strings(buf, layout)
    if not items:
        raise ValueError('no visible branding strings found')
    targets = {it['vaddr'] for it in items}

    # One new page per string, with the string starting at offset 0. An
    # optional final page holds the out-of-box default initializer stub.
    loads = layout['loads']
    max_va_end = max(p['p_vaddr'] + p['p_memsz'] for p in loads)
    base_vaddr = align_up(max_va_end, SEG_ALIGN) + SEG_ALIGN
    base_file_off = align_up(len(buf), SEG_ALIGN)
    if (base_vaddr - base_file_off) % SEG_ALIGN:
        raise ValueError('new segment vaddr/offset not page-congruent')
    strings_pages = len(items)
    stub_pages = 1 if stub_builder else 0
    stub_vaddr = base_vaddr + strings_pages * PAGE
    stub_file_off = base_file_off + strings_pages * PAGE
    stub_bytes = b''
    stub_report = None
    if stub_builder:
        stub_bytes, stub_report = stub_builder(stub_vaddr)
        if len(stub_bytes) > PAGE:
            raise ValueError(f'stub is {len(stub_bytes)} bytes, exceeds one page')
    total = (strings_pages + stub_pages) * PAGE
    append_end = base_file_off + total

    # Repurpose the PT_NOTE program header (pure metadata: the Android NDK
    # identification note) as a read-only/executable PT_LOAD. e_phnum stays
    # the same; RX is used only when the optional code stub is present.
    note = next((p for p in layout['phdrs'] if p['p_type'] == PT_NOTE), None)
    if note is None:
        raise ValueError('no PT_NOTE program header available to repurpose')
    if base_vaddr <= max_va_end:
        raise ValueError('new PT_LOAD would overlap existing segments')

    for i, it in enumerate(items):
        it['new_vaddr'] = base_vaddr + i * PAGE
        it['new_off'] = base_file_off + i * PAGE

    # Collect code references. Only plain ADD with a register base is safe to
    # rewrite; anything else is reported and left pointing at the scrubbed text.
    refs = find_code_refs(buf, layout, targets)
    unsupported = [r for r in refs if not (r['use_mnemonic'] == 'add' and
                                           r['use_kind'] == 'add' and
                                           r['dest_reg'] and r['base_reg'])]
    if unsupported:
        raise ValueError(f'unsupported reference forms: {unsupported[:5]}')
    seen_addrs = {}
    for r in refs:
        a = r['use_addr']
        if a in seen_addrs and seen_addrs[a]['old_vaddr'] != r['old_vaddr']:
            raise ValueError(f'ADD instruction {a:#x} used for two different strings')
        seen_addrs[a] = r
    # Every ADRP must be the page that actually contains the string.
    for r in refs:
        if r['adrp_page'] != (r['old_vaddr'] & ~0xfff):
            raise ValueError(f'non-standard ADRP page for {r["old_vaddr"]:#x}')

    out = bytearray(buf + b'\x00' * (append_end - len(buf)))

    # 1. Write the new strings, each at the start of its own new page.
    for it in items:
        out[it['new_off']:it['new_off'] + it['new_len']] = it['new_raw']

    # 2. Redirect each ADD: ADD xD, xN, #low -> ADD xD, xN, #k, LSL #12.
    patched_adds = {}
    for r in refs:
        it = next(x for x in items if x['vaddr'] == r['old_vaddr'])
        delta = it['new_vaddr'] - r['adrp_page']
        if delta < 0 or delta % PAGE or (delta >> 12) > 0xfff:
            raise ValueError(f'page delta out of ADD range: {delta:#x}')
        k = delta >> 12
        enc = encode_add_shifted(r['use_bytes'], k)
        out[r['use_addr']:r['use_addr'] + 4] = enc
        patched_adds[r['use_addr']] = dict(
            old_bytes=r['use_bytes'].hex(), new_bytes=enc.hex(),
            asm=f'add {r["dest_reg"]}, {r["base_reg"]}, #{k}, lsl #12',
            old_vaddr=r['old_vaddr'], new_vaddr=it['new_vaddr'])

    # 3. Redirect aligned absolute 8-byte pointers (all live in .data.rel.ro).
    ptr_patches = []
    for it in items:
        old = struct.pack('<Q', it['vaddr'])
        new = struct.pack('<Q', it['new_vaddr'])
        pos = 0
        while True:
            i = out.find(old, pos, len(buf))
            if i < 0:
                break
            if i % 8 == 0:
                out[i:i + 8] = new
                ptr_patches.append(dict(file_offset=i, old_vaddr=it['vaddr'],
                                        new_vaddr=it['new_vaddr']))
            pos = i + 8

    # 4. Same-length scrub of the old strings (also the fallback for any
    #    reference our conservative scan did not see).
    for it in items:
        out[it['off']:it['off'] + len(it['raw'])] = same_len_scrub(it['raw'])

    # 4b. Write the optional out-of-box default initializer stub in its page.
    if stub_builder:
        out[stub_file_off:stub_file_off + len(stub_bytes)] = stub_bytes

    # 5. Install the new PT_LOAD program header.
    flags = PF_R | PF_X if stub_builder else PF_R
    ph = note['off']
    struct.pack_into('<II', out, ph, PT_LOAD, flags)
    struct.pack_into('<QQQQQQ', out, ph + 8,
                     base_file_off, base_vaddr, base_vaddr,
                     total, total, SEG_ALIGN)

    out = bytes(out)
    report = dict(
        status='OK', file=label,
        original_size=len(buf), patched_size=len(out),
        original_sha256=sha256_bytes(buf), patched_sha256=sha256_bytes(out),
        new_name=NEW_NAME,
        strings_redirected=len(items),
        skipped_occurrences=len(skipped),
        code_references_redirected=len(refs),
        unique_add_patches=len(patched_adds),
        pointers_redirected=len(ptr_patches),
        appended_pages=strings_pages + stub_pages, appended_bytes=total,
        string_pages=strings_pages, stub_pages=stub_pages,
        base_vaddr=base_vaddr, base_file_offset=base_file_off,
        append_end_file_offset=append_end,
        repurposed_phdr_index=note['index'],
        new_segment=dict(p_offset=base_file_off, p_vaddr=base_vaddr,
                         p_filesz=total, p_memsz=total, p_flags=flags, p_align=SEG_ALIGN),
        stub=(dict(stub_report,
                   stub_vaddr=stub_vaddr,
                   stub_file_offset=stub_file_off,
                   stub_size=len(stub_bytes)) if stub_builder else None),
        max_existing_vaddr_end=max_va_end,
        strings=[dict(old_vaddr=it['vaddr'], new_vaddr=it['new_vaddr'],
                      old=it['s'], new=it['new'],
                      old_len=len(it['raw']), new_len=it['new_len']) for it in items],
        add_patches=patched_adds,
        pointer_patches=ptr_patches,
    )
    return out, report


def verify(out, report):
    errors = []
    lay = elf_layout(out)
    ph = [p for p in lay['phdrs'] if p['p_vaddr'] == report['base_vaddr']]
    if len(ph) != 1:
        return [f'new PT_LOAD not found ({len(ph)})']
    p = ph[0]
    if (p['p_offset'], p['p_filesz'], p['p_memsz'], p['p_flags'], p['p_align']) != (
            report['base_file_offset'], report['appended_bytes'],
            report['appended_bytes'], report['new_segment']['p_flags'], SEG_ALIGN):
        errors.append('new PT_LOAD fields mismatch')
    if p['p_filesz'] > p['p_memsz'] or p['p_offset'] + p['p_filesz'] > len(out):
        errors.append('new PT_LOAD extends past end of file')
    if (p['p_vaddr'] - p['p_offset']) % p['p_align']:
        errors.append('new PT_LOAD vaddr/offset not congruent')
    if report.get('stub'):
        stub = report['stub']
        delta = p['p_vaddr'] - p['p_offset']
        fo = stub['stub_vaddr'] - delta
        if hashlib.sha256(out[fo:fo + stub['stub_size']]).hexdigest() != stub['stub_sha256']:
            errors.append('out-of-box stub SHA-256 mismatch')
        if not (p['p_flags'] & PF_X):
            errors.append('stub PT_LOAD is not executable')
    prev = -1
    for lp in lay['loads']:
        if lp['p_vaddr'] < prev:
            errors.append('PT_LOAD segments not sorted by vaddr')
        prev = lp['p_vaddr']

    delta = p['p_vaddr'] - p['p_offset']
    for it in report['strings']:
        fo = it['new_vaddr'] - delta
        if out[fo:fo + it['new_len']] != (it['new'].encode('utf-8') + b'\x00'):
            errors.append(f'new string missing at {it["new_vaddr"]:#x}')

    # Single O(n) scan for any stale aligned 8-byte pointer to an old string.
    old_ptrs = {struct.pack('<Q', it['old_vaddr']): it['old_vaddr']
                for it in report['strings']}
    for j in range(0, len(out) - 7, 8):
        val = out[j:j + 8]
        if val in old_ptrs:
            errors.append(f'stale pointer to {old_ptrs[val]:#x} at {j:#x}')
            break
    # Rewritten ADD bytes must still be present.
    for a, info in report['add_patches'].items():
        addr = int(a) if isinstance(a, int) else int(a, 16)
        if out[addr:addr + 4].hex() != info['new_bytes']:
            errors.append(f'ADD patch missing at {addr:#x}')
            break
    # Old strings are scrubbed in place (file offset == vaddr for .rodata here).
    for it in report['strings']:
        fo = it['old_vaddr']
        if out[fo:fo + it['old_len'] + 1] == (it['old'].encode('utf-8') + b'\x00'):
            errors.append(f'old string still intact at {fo:#x}')
            break
    return errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('elf_in')
    ap.add_argument('elf_out')
    ap.add_argument('--report', required=True)
    args = ap.parse_args()
    buf = open(args.elf_in, 'rb').read()
    out, report = patch_elf(buf, label=os.path.basename(args.elf_in))
    errors = verify(out, report)
    report['verify_errors'] = errors
    with open(args.report, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
        f.write('\n')
    if errors:
        print(json.dumps({'status': 'FAIL', 'errors': errors}, indent=2))
        return 1
    with open(args.elf_out, 'wb') as f:
        f.write(out)
    print(json.dumps({
        'status': 'OK', 'file': report['file'],
        'original_sha256': report['original_sha256'],
        'patched_sha256': report['patched_sha256'],
        'strings_redirected': report['strings_redirected'],
        'code_references_redirected': report['code_references_redirected'],
        'unique_add_patches': report['unique_add_patches'],
        'pointers_redirected': report['pointers_redirected'],
        'appended_pages': report['appended_pages'],
        'new_segment_vaddr': hex(report['base_vaddr']),
    }, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
