#!/usr/bin/env python3
"""One-off static probe for libminecraftpe.so / DEX input paths.

This script runs in GitHub Actions because the 315 MiB Gatyobase APK cannot be
copied into the Arena sandbox. It writes a compact Markdown report; it does not
modify any shipped artifact or release asset. Static analysis only.
"""
import io
import os
import re
import subprocess
import zipfile
from pathlib import Path

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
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


def run(cmd, *, capture=True, check=True):
    return subprocess.run(cmd, shell=True, text=True, capture_output=capture,
                          check=check)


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


def main():
    if not APK.exists():
        raise SystemExit(f'missing {APK}')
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
            it = sec.iter_symbols()
        except Exception:
            continue
        for sym in it:
            n = sym.name or ''
            if n and NEEDLES.search(n):
                syms.append((name, n, sym.entry['st_value'], sym.entry['st_size']))
    for secname, n, value, size in syms[:200]:
        lines.append(f'- `{secname}` `{n}` @ `{value:#x}` size `{size:#x}`')
    lines.append(f'- matched symbols: `{len(syms)}`')

    lines.append('')
    lines.append('## Relevant ASCII strings (ELF, capped)')
    lines.append('')
    try:
        p = subprocess.run(
            ['strings', '-a', '-t', 'x', str(LIB)],
            text=True, capture_output=True, check=True,
        )
        hits = [l for l in p.stdout.splitlines() if NEEDLES.search(l)]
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
        raw = subprocess.run(
            ['strings', '-a', '-t', 'x'],
            input=z.read(name), capture_output=True, check=True,
        )
        hits = [l for l in raw.stdout.decode('utf-8', 'replace').splitlines()
                if NEEDLES.search(l)]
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
        # 120 instructions before and 220 after, from a 4 KiB-aligned window.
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
    OUT.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'wrote {OUT} ({OUT.stat().st_size} bytes)')


if __name__ == '__main__':
    main()
