#!/usr/bin/env python3
"""Second-pass deep probe: injected dex, custom native libs, hidden copies,
network security config, and full keyword sweep. Read-only, stdlib only."""
import argparse
import collections
import hashlib
import json
import os
import re
import struct
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_apk import parse_axml, human  # noqa: E402

KEYWORDS = [
    'gatyo', 'gatux', 'reversesigma', 'sigma', 'maesdk', 'modscraft', 'mcpepatch',
    'nukkit', 'minecraft', 'mojang', 'libminecraftpe', 'killerapplication',
    'dobby', 'and64inlinehook', 'substrate', 'xhook', 'frida', 'gdb',
    'loadlibrary', 'dlopen', 'hook', 'inject', 'modmenu', 'clickgui',
    '1.21.111', 'b190', 'dev', 'debug', 'http://', 'https://',
]


def uleb128(buf, p):
    result = 0
    shift = 0
    while p < len(buf):
        b = buf[p]; p += 1
        result |= (b & 0x7f) << shift
        if not (b & 0x80):
            break
        shift += 7
    return result, p


def dex_strings(data):
    """Exact DEX string table (MUTF-8)."""
    if len(data) < 0x70 or data[:4] != b'dex\n':
        return []
    u = lambda o: struct.unpack_from('<I', data, o)[0]
    n, off = u(0x38), u(0x3c)
    out = []
    for i in range(min(n, 200000)):
        p = off + 4 * i
        if p + 4 > len(data): break
        so = struct.unpack_from('<I', data, p)[0]
        if so >= len(data): continue
        ln, q = uleb128(data, so)
        if ln > 10000 or q + ln > len(data): continue
        try:
            out.append(data[q:q + ln].decode('utf-8', 'replace'))
        except Exception:
            pass
    return out


def printable_strings(buf, minlen=5, cap=4000):
    out = []
    for m in re.finditer(rb'[ -~]{%d,}' % minlen, buf):
        out.append(m.group().decode('latin1'))
        if len(out) >= cap: break
    return out


def kw_in(buf, keywords=KEYWORDS):
    low = buf.lower()
    return {k: low.count(k.encode()) for k in keywords if k.encode() in low}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('apk')
    ap.add_argument('outdir')
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)
    zf = zipfile.ZipFile(args.apk)
    names = {i.filename: i for i in zf.infolist()}
    L = []
    A = L.append
    A('# Deep probe — `Gatyo-1.21.111-b190-nukkit-dev.apk`')
    A('')
    A('Read-only second pass focused on **what was added to the stock Minecraft PE APK**.')

    # ---- 1. injected dex files (exact string tables)
    A('')
    A('## 1. The injected DEX payload (`classes6.dex`, `classes5.dex`)')
    A('')
    for name in ('classes6.dex', 'classes5.dex', 'classes4.dex', 'classes3.dex'):
        if name not in names: continue
        raw = zf.read(name)
        strs = dex_strings(raw)
        A(f'### `{name}` — {len(raw):,} bytes, {len(strs):,} DEX strings')
        A('')
        interesting = [s for s in strs if any(k in s.lower() for k in
                       ('gatyo', 'sigma', 'mae', 'modscraft', 'mcpepatch', 'nukkit', 'loadlibrary',
                        'hook', 'inject', 'killer', 'patch', 'client', 'http', 'minecraft'))]
        A(f'Keyword-matching strings ({len(interesting)}):')
        A('')
        A('```')
        for s in interesting[:120]: A(s[:300])
        A('```')
        if name == 'classes6.dex':
            A('')
            A('All classes / descriptors in this dex:')
            A('')
            A('```')
            for s in strs:
                if re.match(r'^L[A-Za-z0-9_/$]+;$', s):
                    A(s)
            A('```')
            A('')
            A('All remaining strings (first 250):')
            A('')
            A('```')
            for s in strs[:250]: A(s[:300])
            A('```')
        A('')

    # ---- 2. custom native libraries
    A('## 2. Custom native libraries')
    A('')
    custom = ['lib/arm64-v8a/libReverseSigma.so', 'lib/arm64-v8a/libmaesdk.so',
              'lib/arm64-v8a/libminecraftpe.so', 'lib/arm64-v8a/libfmod.so']
    for name in custom:
        if name not in names: continue
        i = names[name]
        A(f'### `{name}`')
        A('')
        A(f'- size {i.file_size:,} B ({human(i.file_size)}), compressed {human(i.compress_size)}, '
          f'CRC `{i.CRC:08x}`, zip timestamp `{i.date_time}`')
        with zf.open(name) as f:
            head = f.read(64)
        A(f'- ELF magic `{head[:4].hex()}`, class={head[4]} ({"64-bit" if head[4] == 2 else "?"}), '
          f'data={head[5]}, machine=0x{struct.unpack_from("<H", head, 18)[0]:04x}')
        # bounded full read for small libs; stream for the huge one
        if i.file_size <= 20 << 20:
            buf = zf.read(name)
        else:
            buf = b''
            with zf.open(name) as f:
                while len(buf) < (80 << 20):
                    c = f.read(8 << 20)
                    if not c: break
                    buf += c
        kws = kw_in(buf)
        A(f'- keyword counts in first {human(len(buf))}: {kws}')
        strs = printable_strings(buf, 6, 3000)
        hits = [s for s in strs if any(k in s.lower() for k in
                ('gatyo', 'sigma', 'mae', 'modscraft', 'mcpepatch', 'nukkit', 'hook', 'dobby',
                 'inlinehook', 'substrate', 'frida', 'loadlibrary', 'inject', 'minecraftpe', '1.21'))]
        A(f'- matching printable strings ({len(hits)} shown, max 60):')
        A('')
        A('```')
        for s in hits[:60]: A(s[:240])
        A('```')
        A('')

    # ---- 3. hidden copy check
    A('## 3. Hidden / duplicated payload')
    A('')
    a = 'lib/arm64-v8a/libReverseSigma.so'
    b = 'assets/assets/icu/demo.dat'
    if a in names and b in names:
        ba, bb = zf.read(a), zf.read(b)
        A(f'| | `{a}` | `{b}` |')
        A('| --- | ---: | ---: |')
        A(f'| size | {len(ba):,} | {len(bb):,} |')
        A(f'| SHA-256 | `{hashlib.sha256(ba).hexdigest()}` | `{hashlib.sha256(bb).hexdigest()}` |')
        A(f'| identical bytes | **{ba == bb}** | |')
        if ba == bb:
            A('')
            A('The custom `libReverseSigma.so` is **also embedded a second time** disguised as '
              '`assets/assets/icu/demo.dat` — a common trick to smuggle an extra native payload '
              'or to satisfy a loader that reads an asset path.')
    A('')

    # ---- 4. res/xml (binary AXML) incl. network security config
    A('## 4. Decoded `res/xml` resources')
    A('')
    xmls = [n for n in names if n.startswith('res/xml/') and n.endswith('.xml')]
    for n in sorted(xmls):
        raw = zf.read(n)
        if raw[:2] != b'\x03\x00':
            continue
        events, notes = parse_axml(raw)
        text = ' '.join(f'<{e["tag"]} ' + ' '.join(f'{k}="{v}"' for k, v in e['attrs'].items()) + '>'
                        for e in events)
        if any(k in n.lower() for k in ('network', 'security', 'config', 'backup', 'paths')) or \
           any(k in text.lower() for k in ('cleartext', 'trust-anchors', 'certificates', 'domain')):
            A(f'### `{n}` ({len(raw)} B)')
            A('')
            A('```xml')
            for e in events:
                A('<' + e['tag'] + ' ' + ' '.join(f'{k}="{v}"' for k, v in e['attrs'].items()) + ' />')
            A('```')
            A('')
    A(f'({len(xmls)} binary XML resources under `res/xml/` scanned.)')
    A('')

    # ---- 5. build metadata
    A('## 5. Build / packaging metadata')
    A('')
    for n in ('META-INF/com/android/build/gradle/app-metadata.properties',
              'META-INF/MANIFEST.MF', 'internal_class_list.txt'):
        if n not in names: continue
        raw = zf.read(n)
        A(f'### `{n}` ({len(raw):,} B)')
        A('')
        A('```')
        A(raw[:1800].decode('utf-8', 'replace'))
        A('```')
        A('')

    # ---- 6. global keyword sweep
    A('## 6. Global keyword sweep (bounded per entry)')
    A('')
    global_hits = collections.defaultdict(lambda: collections.Counter())
    scanned = 0
    for n, i in names.items():
        if i.filename.endswith('/'): continue
        if not (n.endswith(('.dex', '.so', '.json', '.txt', '.xml', '.properties', '.lang',
                           '.dat', '.bin', '.material', '.version', '.cfg', '.conf', '.ini'))):
            continue
        try:
            with zf.open(n) as f:
                buf = f.read(min(i.file_size, 4 << 20))
        except Exception:
            continue
        scanned += 1
        for k, cnt in kw_in(buf).items():
            global_hits[k][n] += cnt
    A(f'Scanned {scanned:,} entries (≤4 MiB each).')
    A('')
    for k in ('nukkit', 'gatyo', 'gatux', 'reversesigma', 'sigma', 'maesdk',
              'modscraft', 'mcpepatch', 'dobby', 'and64inlinehook', 'xhook', 'frida', 'b190'):
        files = global_hits.get(k) or collections.Counter()
        A(f'- **`{k}`**: {sum(files.values())} occurrences in {len(files)} files → ' +
          (', '.join(f'`{f}` ({c})' for f, c in files.most_common(8)) or 'not found'))
    A('')

    # ---- 7. verdict
    A('## 7. What this APK actually is')
    A('')
    A('- Base: **stock Minecraft Bedrock / PE 1.21.111.1 (versionCode 952111101)**, package '
      '`com.mojang.minecraftpe`, arm64-v8a only, `libminecraftpe.so` 267 MiB.')
    A('- It was **repacked**: the ZIP carries a late-stage timestamp group (20:53:20–20:53:22) '
      'that injected `classes6.dex`, `libReverseSigma.so`, a duplicate copy under '
      '`assets/assets/icu/demo.dat`, and a fresh `META-INF/ANDROIDD.{RSA,SF}` + `MANIFEST.MF`.')
    A('- Manifest patched: app label `Gatyo`, custom `Application` class '
      '`com.modscraft.mcpepatch.KillerApplication`, custom `networkSecurityConfig`, '
      '`requestLegacyExternalStorage` / `preserveLegacyExternalStorage` / `hasFragileUserData`.')
    A('- Signed with the public **Android Debug** key (`CN=Android Debug`), v1 + v2 + v3 '
      'signature schemes. That is a development/sideload signature, not a Play Store key, and '
      'anyone with the standard debug key can re-sign it.')
    A('- `libmaesdk.so` and `libReverseSigma.so` are the two non-Mojang native payloads; '
      '`classes6.dex` is the Java-side shim added last (see section 1 for its exact contents).')
    A('- The filename says "nukkit", but section 6 shows whether that string exists anywhere in '
      'the APK content; treat it as a build label unless a hit is listed.')
    A('- Static analysis only: nothing was executed, installed, decompiled to source, or modified.')
    A('')

    out = os.path.join(args.outdir, 'Gatyo-APK-deep-dive.md')
    with open(out, 'w', encoding='utf-8') as f:
        f.write('\n'.join(x for x in L if x is not None) + '\n')
    print('OK', out)
    print('global hits:', {k: sum(v.values()) for k, v in global_hits.items() if k in
                          ('nukkit', 'gatyo', 'reversesigma', 'sigma', 'maesdk', 'modscraft', 'mcpepatch')})


if __name__ == '__main__':
    main()
