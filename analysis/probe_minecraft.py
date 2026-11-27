#!/usr/bin/env python3
"""One-off static probe for libminecraftpe.so / DEX input paths.

This script runs in GitHub Actions because the 315 MiB Gatyobase APK cannot be
copied into the Arena sandbox. It writes a compact Markdown report; it does not
modify any shipped artifact or release asset. Static analysis only.
"""
import io
import re
import subprocess
import traceback
import zipfile
from pathlib import Path

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from capstone.arm64 import ARM64_OP_IMM, ARM64_OP_REG
from elftools.elf.elffile import ELFFile

APK = Path('/tmp/gatyo/Gatyo-1.21.111-b190-nukkit-dev.apk')
LIB = Path('/tmp/libminecraftpe.so')
OUT = Path('analysis/minecraft-native-probe.md')

# Offsets from the bundled Apollon 1.21.111 offsets.h. These are virtual
# addresses inside libminecraftpe.so (the injected client adds them to the
# runtime load base). Disassembly around them helps identify joystick fields.
KNOWN = {
    'PlayerAuthInput': 0xA772168,
    'ClientInstanceOnTick': 0x6478734,
    'NormalTick': 0x6BEDA24,
    'SpeedHack': 0x9498748,
    'SetSprinting': 0x6BF05B8,
    'HandleDestroyOrAttack': 0x6462B60,
    'NativeKeyHandler': 0xCFA5130,
    'ClientInstancePlayUI': 0x648AED8,
    'LocalPlayerSwing': 0x6BF031C,
}

NEEDLES = re.compile(
    r'(joystick|moveinput|move.?input|playerauthinput|analog.*move|raw.*move|'
    r'touch|motion|input|sprint|forward|walk|strafe|velocity|packet)',
    re.IGNORECASE,
)


def va_to_off(elf, va):
    for seg in elf.iter_segments():
        if seg['p_type'] == 'PT_LOAD':
            start = seg['p_vaddr']
            end = start + seg['p_filesz']
            if start <= va < end:
                return seg['p_offset'] + (va - start)
    return None


def sec_for_va(elf, va):
    for sec in elf.iter_sections():
        start = sec['sh_addr']
        end = start + sec['sh_size']
        if start <= va < end:
            return sec.name
    return '?'


def ascii_strings(blob, min_len=6):
    """Pure-Python fallback for `strings -a -t x`."""
    out = []
    start = None
    for i, b in enumerate(blob):
        if 32 <= b < 127:
            if start is None:
                start = i
        else:
            if start is not None and i - start >= min_len:
                out.append(f'{start:x} ' + blob[start:i].decode('ascii', 'replace'))
            start = None
    if start is not None and len(blob) - start >= min_len:
        out.append(f'{start:x} ' + blob[start:].decode('ascii', 'replace'))
    return out


def string_hits(blob):
    try:
        p = subprocess.run(
            ['strings', '-a', '-t', 'x', '-'],
            input=blob, capture_output=True, check=True, timeout=120,
        )
        lines = p.stdout.decode('utf-8', 'replace').splitlines()
    except Exception:
        lines = ascii_strings(blob)
    return [l for l in lines if NEEDLES.search(l)]


def read_cstring(blob, elf, va, limit=160):
    off = va_to_off(elf, va)
    if off is None:
        return None
    end = blob.find(b'\x00', off, min(len(blob), off + limit))
    if end < 0:
        end = min(len(blob), off + limit)
    raw = blob[off:end]
    if not raw or sum(32 <= c < 127 for c in raw) < max(1, len(raw) // 2):
        return None
    return raw.decode('ascii', 'replace')


def dump_serialization_strings(blob, elf, start, end, out_path):
    """Decode ADRP+ADD string references in the PlayerAuthInput writer."""
    md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
    md.detail = True
    off = va_to_off(elf, start)
    if off is None:
        out_path.write_text('start not file-backed\n', encoding='utf-8')
        return
    chunk = blob[off:off + (end - start) + 0x100]
    pages = {}
    rows = []
    for ins in md.disasm(chunk, start):
        if ins.address > end + 0x100:
            break
        if ins.mnemonic == 'adrp' and len(ins.operands) >= 2 and ins.operands[1].type == ARM64_OP_IMM:
            pages[ins.operands[0].reg] = ins.operands[1].imm
            continue
        if ins.mnemonic == 'add' and len(ins.operands) >= 3 and \
                ins.operands[1].type == ARM64_OP_REG and ins.operands[2].type == ARM64_OP_IMM and \
                ins.operands[1].reg in pages:
            page = pages[ins.operands[1].reg]
            target = page + ins.operands[2].imm
            s = read_cstring(blob, elf, target)
            if s and 1 <= len(s) < 120:
                rows.append((ins.address, target, s))
        for op in ins.operands[:1]:
            if op.type == ARM64_OP_REG:
                pages.pop(op.reg, None)
    lines = [f'{addr:#x} -> {target:#x}: {s!r}' for addr, target, s in rows[:300]]
    # The three reused vector-component labels are often one-character strings
    # (e.g. "x"/"y"/"z"); decode them explicitly from the writer setup.
    for target in (0x26EEA55, 0x28C1BAB, 0x26F2947):
        s = read_cstring(blob, elf, target)
        lines.append(f'explicit -> {target:#x}: {s!r}')
    out_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def main():
    with zipfile.ZipFile(APK) as z:
        LIB.write_bytes(z.read('lib/arm64-v8a/libminecraftpe.so'))
    data = LIB.read_bytes()
    elf = ELFFile(io.BytesIO(data))

    lines = []
    lines.append('# Static libminecraftpe.so / DEX input probe')
    lines.append('')
    lines.append(f'- File size: `{LIB.stat().st_size}` bytes')
    lines.append(f'- ELF type: `{elf.header.e_type}`')
    lines.append(f'- Machine: `{elf.header.e_machine}`')
    lines.append('')

    lines.append('## Relevant dynamic symbols')
    lines.append('')
    syms = []
    for name in ('.dynsym', '.symtab'):
        sec = elf.get_section_by_name(name)
        if not sec:
            continue
        try:
            for sym in sec.iter_symbols():
                n = sym.name or ''
                if n and NEEDLES.search(n):
                    syms.append((name, n, sym.entry['st_value'], sym.entry['st_size']))
        except Exception as e:
            lines.append(f'- symbol scan `{name}` failed: `{e}`')
    for secname, n, value, size in syms[:200]:
        lines.append(f'- `{secname}` `{n}` @ `{value:#x}` size `{size:#x}`')
    lines.append(f'- matched symbols: `{len(syms)}`')

    lines.append('')
    lines.append('## Relevant ASCII strings (ELF, capped)')
    lines.append('')
    try:
        hits = string_hits(data)
        for line in hits[:250]:
            lines.append('    ' + line[:220])
        lines.append(f'- matched strings: `{len(hits)}`')
    except Exception as e:
        lines.append(f'- strings failed: `{e}`')

    lines.append('')
    lines.append('## Relevant ASCII strings (classes*.dex, capped)')
    lines.append('')
    with zipfile.ZipFile(APK) as z:
        dex_names = [n for n in z.namelist() if re.fullmatch(r'classes\d*\.dex', n)]
        for name in dex_names[:6]:
            try:
                hits = string_hits(z.read(name))
            except Exception as e:
                lines.append(f'### `{name}` failed: `{e}`')
                continue
            lines.append(f'### `{name}` ({len(hits)} hits)')
            for line in hits[:80]:
                lines.append('    ' + line[:220])
            lines.append('')

    lines.append('## Disassembly around known 1.21.111 offsets')
    lines.append('')
    md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
    for label, va in KNOWN.items():
        off = va_to_off(elf, va)
        lines.append(f'### `{label}` @ `{va:#x}` (file `{off}`, section `{sec_for_va(elf, va)}`)')
        lines.append('')
        if off is None:
            lines.append('- not file-backed')
            lines.append('')
            continue
        base = max(0, va - 0x400)
        base_off = va_to_off(elf, base) or 0
        chunk = data[base_off:base_off + 0x1800]
        for insn in md.disasm(chunk, base):
            if insn.address > va + 0x1000:
                break
            mark = '  <<<' if insn.address == va else ''
            lines.append(f'    {insn.address:#x}: {insn.mnemonic:8} {insn.op_str}{mark}')
        lines.append('')

    OUT.parent.mkdir(parents=True, exist_ok=True)
    # Decode field-name strings used by the PlayerAuthInput serialization code.
    dump_serialization_strings(data, elf, 0xA772168, 0xA772700,
                               OUT.parent / 'playerauthinput-strings.txt')

    OUT.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    # classes6.dex is tiny (31 KiB) and contains the Java MotionEventClick /
    # forwardTouch / updateExtraTouch bridge. Commit it for local decompilation.
    with zipfile.ZipFile(APK) as z:
        dex6 = z.read('classes6.dex')
        (OUT.parent / 'classes6.dex').write_bytes(dex6)
        try:
            p = subprocess.run(
                ['strings', '-a', '-t', 'x', '-'],
                input=dex6, capture_output=True, check=True, timeout=60,
            )
            (OUT.parent / 'classes6-strings.txt').write_bytes(p.stdout)
        except Exception:
            (OUT.parent / 'classes6-strings.txt').write_text(
                '\n'.join(ascii_strings(dex6)) + '\n', encoding='utf-8')
    print(f'wrote {OUT} ({OUT.stat().st_size} bytes)')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text('# Probe failed\n\n```\n' + traceback.format_exc() + '\n```\n',
                       encoding='utf-8')
        print(traceback.format_exc())
        raise
