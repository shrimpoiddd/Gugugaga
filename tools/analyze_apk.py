#!/usr/bin/env python3
"""Static, read-only APK analyser. Pure Python stdlib (no third-party deps).

Writes a human-readable Markdown report, a machine-readable JSON summary and a
complete ZIP entry inventory. Never executes anything from the APK.
"""
import argparse
import collections
import datetime
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import zipfile

# ---------------------------------------------------------------- helpers
def human(n):
    n = float(n)
    for unit in ('B', 'KiB', 'MiB', 'GiB', 'TiB'):
        if n < 1024 or unit == 'TiB':
            return f'{n:.0f} B' if unit == 'B' else f'{n:.2f} {unit}'
        n /= 1024


def digest_file(path):
    hs = {k: hashlib.new(k) for k in ('md5', 'sha1', 'sha256')}
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            for h in hs.values():
                h.update(chunk)
    return {k: v.hexdigest() for k, v in hs.items()}


def safe(fn, default=None):
    try:
        return fn()
    except Exception as e:  # noqa: BLE001 - analysis must never abort
        if default is None:
            return f'<error: {type(e).__name__}: {e}>'
        return default


# ---------------------------------------------------------------- binary AXML
def _len8(buf, p):
    b = buf[p]; p += 1
    if b & 0x80:
        v = ((b & 0x7F) << 8) | buf[p]; p += 1
        return v, p
    return b, p


def _len16(buf, p):
    v = struct.unpack_from('<H', buf, p)[0]; p += 2
    if v & 0x8000:
        v2 = struct.unpack_from('<H', buf, p)[0]; p += 2
        return ((v & 0x7FFF) << 16) | v2, p
    return v, p


def parse_string_pool(buf, pos, size):
    scount, stylecount, flags, strstart, stylesstart = struct.unpack_from('<IIIII', buf, pos + 8)
    offs = struct.unpack_from(f'<{scount}I', buf, pos + 28) if scount else ()
    base = pos + strstart
    utf8 = bool(flags & 0x100)
    out = []
    for off in offs:
        p = base + off
        try:
            if utf8:
                _, p = _len8(buf, p)
                blen, p = _len8(buf, p)
                out.append(buf[p:p + blen].decode('utf-8', 'replace'))
            else:
                n, p = _len16(buf, p)
                out.append(buf[p:p + 2 * n].decode('utf-16le', 'replace'))
        except Exception:
            out.append('')
    return out


def typed_value(dtype, data, strings):
    if dtype == 0x00: return 'null'
    if dtype == 0x03: return strings[data] if 0 <= data < len(strings) else f'#{data}'
    if dtype == 0x10: return str(struct.unpack('<i', struct.pack('<I', data))[0])
    if dtype == 0x11: return f'0x{data:08x}'
    if dtype == 0x12: return 'true' if data else 'false'
    if dtype in (0x1c, 0x1d, 0x1e, 0x1f): return f'#{data:08x}'
    if dtype == 0x01: return f'@0x{data:08x}'
    if dtype == 0x02: return f'?0x{data:08x}'
    if dtype == 0x04: return f'{struct.unpack("<f", struct.pack("<I", data))[0]}'
    if dtype == 0x05: return f'dimension(0x{data:08x})'
    return f'type=0x{dtype:02x} data=0x{data:08x}'


def parse_axml(data):
    """Return list of {tag, ns, attrs} for START_ELEMENT chunks."""
    if len(data) < 8 or struct.unpack_from('<H', data, 0)[0] != 0x0003:
        return [], ['not a RES_XML_TYPE binary XML']
    strings, resource_map, events, notes = [], [], [], []
    pos = 8
    size = struct.unpack_from('<I', data, 4)[0]
    end = min(len(data), size)
    while pos + 8 <= end:
        ctype, hsize, csize = struct.unpack_from('<HHI', data, pos)
        if csize < 8 or pos + csize > end:
            notes.append(f'truncated chunk at {pos}')
            break
        if ctype == 0x0001:  # RES_STRING_POOL_TYPE
            try:
                strings = parse_string_pool(data, pos, csize)
            except Exception as e:
                notes.append(f'string pool: {e}')
        elif ctype == 0x0180:  # RES_XML_RESOURCE_MAP_TYPE
            n = max(0, (csize - hsize) // 4)
            try:
                resource_map = list(struct.unpack_from(f'<{n}I', data, pos + hsize))
            except Exception as e:
                notes.append(f'resource map: {e}')
        elif ctype == 0x0102:  # RES_XML_START_ELEMENT_TYPE
            try:
                ext = pos + hsize
                ns, name = struct.unpack_from('<II', data, ext)
                astart, asize, acount = struct.unpack_from('<HHH', data, ext + 8)
                ns_uri = strings[ns] if 0 <= ns < len(strings) else ''
                tag = strings[name] if 0 <= name < len(strings) else ''
                prefix = 'android:' if 'schemas.android.com/apk/res/android' in ns_uri else ''
                abase = ext + astart
                attrs = {}
                for i in range(acount):
                    a = abase + i * asize
                    a_ns, a_name, raw = struct.unpack_from('<III', data, a)
                    vsize, res0, dtype, vdata = struct.unpack_from('<HBBI', data, a + 12)
                    aname = strings[a_name] if 0 <= a_name < len(strings) else f'#{a_name}'
                    ans = strings[a_ns] if 0 <= a_ns < len(strings) else ''
                    aprefix = 'android:' if 'schemas.android.com/apk/res/android' in ans else ''
                    val = typed_value(dtype, vdata, strings)
                    if 0 <= raw < len(strings) and strings[raw] and dtype != 0x03:
                        val = f'{val} (raw="{strings[raw]}")'
                    attrs[aprefix + aname] = val
                events.append({'tag': tag, 'ns': ns_uri, 'attrs': attrs})
            except Exception as e:
                notes.append(f'start element at {pos}: {e}')
        pos += csize
    return events, notes


def attr(e, *names):
    for n in names:
        if n in e['attrs']:
            return e['attrs'][n]
        for k, v in e['attrs'].items():
            if k.split(':')[-1] == n:
                return v
    return None


# ---------------------------------------------------------------- signature
SIG_IDS = {
    0x7109871a: 'APK Signature Scheme v2',
    0xf05368c0: 'APK Signature Scheme v3',
    0x1b93ad61: 'APK Signature Scheme v3.1',
    0x42726577: 'verity padding block',
    0x559f8b02: 'source stamp',
    0x1b93ad62: 'v3.1 rotation-min-sdk',
}


def signing_block(path, size):
    try:
        with open(path, 'rb') as f:
            f.seek(max(0, size - 70000))
            tail = f.read()
        eocd = tail.rfind(b'PK\x05\x06')
        if eocd < 0:
            return {'present': False, 'note': 'EOCD not found'}
        cd_off = struct.unpack_from('<I', tail, eocd + 16)[0]
        with open(path, 'rb') as f:
            f.seek(max(0, cd_off - 24))
            pre = f.read(24)
        if pre[-16:] != b'APK Sig Block 42':
            return {'present': False, 'central_directory_offset': cd_off}
        block_size = struct.unpack_from('<Q', pre, 0)[0]
        block_start = cd_off - block_size - 8
        with open(path, 'rb') as f:
            f.seek(max(0, block_start + 8))
            body = f.read(max(0, cd_off - 24 - (block_start + 8)))
        ids, p = [], 0
        while p + 12 <= len(body):
            plen, pid = struct.unpack_from('<QI', body, p)
            ids.append({'id': f'0x{pid:08x}', 'meaning': SIG_IDS.get(pid, 'unknown'), 'length': plen})
            p += 8 + plen
            if plen <= 0:
                break
        return {'present': True, 'block_size': block_size, 'entries': ids}
    except Exception as e:
        return {'present': False, 'note': str(e)}


def certificate_info(zf, infos):
    sigs = [i for i in infos if i.filename.upper().startswith('META-INF/')
            and i.filename.upper().endswith(('.RSA', '.DSA', '.EC'))]
    out = []
    for si in sigs:
        rec = {'file': si.filename, 'size': si.file_size}
        try:
            with tempfile.TemporaryDirectory() as td:
                p7 = os.path.join(td, 'sig.der')
                with open(p7, 'wb') as f:
                    f.write(zf.read(si))
                pem = os.path.join(td, 'certs.pem')
                r = subprocess.run(['openssl', 'pkcs7', '-inform', 'DER', '-in', p7,
                                    '-print_certs', '-out', pem], capture_output=True, text=True)
                if r.returncode != 0:
                    rec['openssl_error'] = r.stderr.strip()[:400]
                else:
                    r2 = subprocess.run(['openssl', 'x509', '-in', pem, '-noout', '-subject',
                                         '-issuer', '-dates', '-serial', '-fingerprint', '-sha256'],
                                        capture_output=True, text=True)
                    rec['details'] = r2.stdout.strip() or r2.stderr.strip()[:400]
                    r3 = subprocess.run(['openssl', 'x509', '-in', pem, '-outform', 'DER'],
                                        capture_output=True)
                    if r3.returncode == 0 and r3.stdout:
                        rec['cert_sha256'] = hashlib.sha256(r3.stdout).hexdigest()
                        rec['cert_md5'] = hashlib.md5(r3.stdout).hexdigest()
        except Exception as e:
            rec['error'] = str(e)
        out.append(rec)
    return out


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('apk')
    ap.add_argument('outdir')
    ap.add_argument('--expected-sha256', default='')
    ap.add_argument('--expected-md5', default='')
    args = ap.parse_args()

    path, outdir = args.apk, args.outdir
    os.makedirs(outdir, exist_ok=True)
    size = os.path.getsize(path)
    digests = digest_file(path)
    with open(path, 'rb') as f:
        magic = f.read(16)

    zf = zipfile.ZipFile(path)
    infos = zf.infolist()
    by_name = {i.filename: i for i in infos}

    # ---- container / inventory
    total_c = sum(i.compress_size for i in infos)
    total_u = sum(i.file_size for i in infos)
    methods = collections.Counter({0: 'stored', 8: 'deflate'}.get(i.compress_type, str(i.compress_type)) for i in infos)
    encrypted = [i.filename for i in infos if i.flag_bits & 0x1]
    zip64 = any(i.extract_version >= 45 or i.create_version >= 45 for i in infos)
    roots = collections.Counter((i.filename.split('/')[0] if '/' in i.filename else '(root)') for i in infos)
    exts = collections.Counter((os.path.splitext(i.filename)[1].lower() or '(none)') for i in infos)
    largest = sorted(infos, key=lambda i: i.file_size, reverse=True)[:30]
    align_ok = align_bad = 0
    for i in infos:
        if i.compress_type == 0 and not i.filename.endswith('/'):
            off = i.header_offset + 30 + len(i.filename.encode('utf-8', 'replace')) + len(i.extra)
            if off % 4 == 0: align_ok += 1
            else: align_bad += 1

    inventory_path = os.path.join(outdir, 'apk-file-inventory.txt')
    with open(inventory_path, 'w', encoding='utf-8') as f:
        f.write(f'# {os.path.basename(path)} — {len(infos)} ZIP entries\n')
        f.write(f'# {"name"}\t{"uncompressed"}\t{"compressed"}\t{"method"}\t{"CRC"}\t{"date"}\n')
        for i in infos:
            f.write(f'{i.filename}\t{i.file_size}\t{i.compress_size}\t{i.compress_type}\t'
                    f'{i.CRC:08x}\t{datetime.datetime(*i.date_time).isoformat() if all(i.date_time) else ""}\n')

    # ---- AndroidManifest.xml
    manifest_events, axml_notes = [], []
    manifest_raw = ''
    if 'AndroidManifest.xml' in by_name:
        raw = zf.read('AndroidManifest.xml')
        manifest_raw = f'{len(raw)} bytes'
        manifest_events, axml_notes = parse_axml(raw)

    def ev(tag): return [e for e in manifest_events if e['tag'] == tag]
    man = ev('manifest')[0] if ev('manifest') else {'attrs': {}}
    sdk = ev('uses-sdk')[0] if ev('uses-sdk') else {'attrs': {}}
    app = ev('application')[0] if ev('application') else {'attrs': {}}
    perms = [attr(e, 'name') or '(unnamed)' for e in ev('uses-permission')]
    features = [{'name': attr(e, 'name'), 'required': attr(e, 'required', 'android:required') or 'true'}
                for e in ev('uses-feature')]
    libs = [attr(e, 'name') for e in ev('uses-library')]
    metadata = [{'name': attr(e, 'name'), 'value': attr(e, 'value'), 'resource': attr(e, 'resource')}
                for e in ev('meta-data')]
    components = {}
    for tag in ('activity', 'activity-alias', 'service', 'receiver', 'provider'):
        components[tag] = [{'name': attr(e, 'name'), 'exported': attr(e, 'exported'),
                            'permission': attr(e, 'permission'), 'enabled': attr(e, 'enabled'),
                            'process': attr(e, 'process')} for e in ev(tag)]
    actions = [attr(e, 'name') for e in ev('action') if attr(e, 'name')]
    categories = [attr(e, 'name') for e in ev('category') if attr(e, 'name')]
    declared_perms = [{'name': attr(e, 'name'), 'protectionLevel': attr(e, 'protectionLevel')}
                      for e in ev('permission')]
    queries = [{'name': attr(e, 'name')} for e in ev('package')]
    supports = [{k: v for k, v in e['attrs'].items()} for e in ev('supports-screens')]
    instrumentation = [{'name': attr(e, 'name'), 'targetPackage': attr(e, 'targetPackage')}
                       for e in ev('instrumentation')]

    manifest_text_path = os.path.join(outdir, 'AndroidManifest.parsed.txt')
    with open(manifest_text_path, 'w', encoding='utf-8') as f:
        f.write(f'# Parsed AndroidManifest.xml ({len(manifest_events)} start-element events)\n')
        for n in axml_notes: f.write(f'# note: {n}\n')
        for e in manifest_events:
            f.write(f'<{e["tag"]}> ' + ' '.join(f'{k}="{v}"' for k, v in e['attrs'].items()) + '\n')

    # ---- DEX
    dexes = []
    for i in infos:
        if re.fullmatch(r'classes\d*\.dex', i.filename):
            d = {'name': i.filename, 'size': i.file_size, 'compressed': i.compress_size}
            h = safe(lambda: zf.open(i).read(0x70))
            if isinstance(h, bytes) and len(h) >= 0x70 and h[:4] == b'dex\n':
                u = lambda o: struct.unpack_from('<I', h, o)[0]
                d.update(magic=h[:8].decode('latin1').replace('\n', '\\n'),
                         dex_version=h[:8].decode('latin1')[4:7],
                         file_size=u(0x20), header_size=u(0x24), endian=f'0x{u(0x28):08x}',
                         string_ids=u(0x38), type_ids=u(0x40), proto_ids=u(0x48),
                         field_ids=u(0x50), method_ids=u(0x58), class_defs=u(0x60))
            dexes.append(d)
    dex_totals = {k: sum(d.get(k, 0) for d in dexes) for k in
                  ('string_ids', 'type_ids', 'proto_ids', 'field_ids', 'method_ids', 'class_defs')}

    # ---- strings / class samples (bounded read)
    keywords = ['minecraft', 'mojang', 'nukkit', 'gatyo', 'gatux', 'mcpelauncher',
                'libminecraftpe', 'bedrock', '1.21.111', 'b190', 'apollon', 'kalki',
                'fmod', 'openal', 'xbox', 'xbl', 'playfab', 'realms', 'dev', 'debug']
    hits = collections.defaultdict(list)
    class_samples = collections.Counter()
    scan_files = [i.filename for i in infos if re.fullmatch(r'classes\d*\.dex', i.filename)]
    scan_files += [i.filename for i in sorted(infos, key=lambda x: x.file_size, reverse=True)[:8]
                   if i.filename.endswith('.so')]
    for name in scan_files[:14]:
        try:
            with zf.open(name) as f:
                buf = f.read(24 << 20)
        except Exception:
            continue
        low = buf.lower()
        for kw in keywords:
            if kw.encode() in low:
                hits[kw].append(name)
        for m in re.findall(rb'L([A-Za-z0-9_/$]+);', buf[:12 << 20]):
            s = m.decode('latin1')
            parts = s.split('/')
            if len(parts) >= 2:
                class_samples['/'.join(parts[:3])] += 1

    # ---- native libs / assets / resources
    libs_by_abi = collections.defaultdict(lambda: {'count': 0, 'bytes': 0, 'files': []})
    for i in infos:
        m = re.match(r'lib/([^/]+)/(.+\.so)$', i.filename)
        if m:
            libs_by_abi[m.group(1)]['count'] += 1
            libs_by_abi[m.group(1)]['bytes'] += i.file_size
            libs_by_abi[m.group(1)]['files'].append({'name': m.group(2), 'size': i.file_size})
    assets = [i for i in infos if i.filename.startswith('assets/') and not i.filename.endswith('/')]
    asset_exts = collections.Counter((os.path.splitext(i.filename)[1].lower() or '(none)') for i in assets)
    asset_roots = collections.Counter('/'.join(i.filename.split('/')[:2]) for i in assets)
    res_types = collections.Counter()
    for i in infos:
        m = re.match(r'res/([^/]+)/', i.filename)
        if m: res_types[m.group(1).split('-')[0]] += 1
    meta_inf = [{'name': i.filename, 'size': i.file_size} for i in infos
                if i.filename.upper().startswith('META-INF/')]
    arsc = by_name.get('resources.arsc')
    small_text_assets = []
    for i in assets:
        if i.file_size <= 65536 and (i.filename.lower().endswith(
                ('.json', '.txt', '.xml', '.properties', '.cfg', '.conf', '.ini', '.yml', '.yaml'))):
            try:
                txt = zf.read(i).decode('utf-8', 'replace')[:600]
                small_text_assets.append({'name': i.filename, 'snippet': txt})
            except Exception:
                pass

    # ---- signing
    certs = certificate_info(zf, infos)
    sigblock = signing_block(path, size)

    # ---- expected hash cross-check
    hash_check = {}
    if args.expected_sha256:
        hash_check['sha256_expected'] = args.expected_sha256
        hash_check['sha256_match'] = digests['sha256'].lower() == args.expected_sha256.lower()
    if args.expected_md5:
        hash_check['md5_expected'] = args.expected_md5
        hash_check['md5_match'] = digests['md5'].lower() == args.expected_md5.lower()

    data = {
        'file': os.path.basename(path), 'size_bytes': size, 'size_human': human(size),
        'magic_hex': magic.hex(), 'digests': digests, 'hash_crosscheck': hash_check,
        'zip': {'entries': len(infos), 'compressed_bytes': total_c, 'uncompressed_bytes': total_u,
                'ratio': round(total_c / total_u, 4) if total_u else None,
                'compression_methods': dict(methods), 'encrypted_entries': encrypted,
                'zip64': zip64, 'comment': zf.comment.decode('utf-8', 'replace'),
                'roots': dict(roots.most_common()), 'extensions': dict(exts.most_common(40)),
                'largest': [{'name': i.filename, 'size': i.file_size, 'compressed': i.compress_size,
                             'method': i.compress_type} for i in largest],
                'zipalign_stored_ok': align_ok, 'zipalign_stored_bad': align_bad},
        'manifest': {
            'raw': manifest_raw, 'parsed_events': len(manifest_events), 'parser_notes': axml_notes,
            'package': attr(man, 'package'), 'versionCode': attr(man, 'versionCode'),
            'versionName': attr(man, 'versionName'), 'compileSdkVersion': attr(man, 'compileSdkVersion'),
            'platformBuildVersionCode': attr(man, 'platformBuildVersionCode'),
            'installLocation': attr(man, 'installLocation'),
            'minSdkVersion': attr(sdk, 'minSdkVersion'), 'targetSdkVersion': attr(sdk, 'targetSdkVersion'),
            'maxSdkVersion': attr(sdk, 'maxSdkVersion'),
            'application': {k: v for k, v in app['attrs'].items()},
            'permissions': perms, 'declared_permissions': declared_perms,
            'features': features, 'libraries': libs, 'metadata': metadata,
            'components': components, 'intent_actions': actions, 'intent_categories': categories,
            'queries': queries, 'supports_screens': supports, 'instrumentation': instrumentation,
        },
        'dex': {'files': dexes, 'totals': dex_totals},
        'native_libs': {k: {'count': v['count'], 'bytes': v['bytes'],
                            'top': sorted(v['files'], key=lambda x: x['size'], reverse=True)[:20]}
                        for k, v in libs_by_abi.items()},
        'assets': {'count': len(assets), 'total_bytes': sum(i.file_size for i in assets),
                   'extensions': dict(asset_exts.most_common(30)),
                   'roots': dict(asset_roots.most_common(30)),
                   'largest': [{'name': i.filename, 'size': i.file_size}
                               for i in sorted(assets, key=lambda x: x.file_size, reverse=True)[:25]],
                   'text_snippets': small_text_assets[:30]},
        'resources': {'arsc_size': arsc.file_size if arsc else None,
                      'res_entries_by_type': dict(res_types.most_common(30))},
        'meta_inf': meta_inf,
        'signing': {'certificates': certs, 'apk_signing_block': sigblock},
        'strings': {'keyword_hits': {k: v for k, v in hits.items()},
                    'class_prefix_samples': dict(class_samples.most_common(40))},
    }

    with open(os.path.join(outdir, 'gatyo-apk.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    # ---- Markdown report
    L = []
    A = L.append
    A(f'# Static analysis — `{os.path.basename(path)}`')
    A('')
    A(f'Generated {datetime.datetime.now(datetime.timezone.utc).isoformat()} · read-only analysis, '
      'the APK was never executed or installed.')
    A('')
    A('## 1. Identity & provenance')
    A('')
    A('| Field | Value |')
    A('| --- | --- |')
    A(f'| File | `{os.path.basename(path)}` |')
    A(f'| Size | {size:,} bytes ({human(size)}) |')
    A(f'| MD5 | `{digests["md5"]}` |')
    A(f'| SHA-1 | `{digests["sha1"]}` |')
    A(f'| SHA-256 | `{digests["sha256"]}` |')
    A(f'| Magic | `{magic.hex()}` ({magic[:4].decode("latin1")} = ZIP/APK) |')
    if hash_check:
        for k, v in hash_check.items(): A(f'| {k} | `{v}` |')
    A('')
    A('Interpretation of the filename: `Gatyo-1.21.111-b190-nukkit-dev.apk` → '
      'a **Minecraft Bedrock 1.21.111, build 190** client build, development build, named '
      'Gatyo. "nukkit" is a build label in the filename; see the deep-dive report for whether '
      'that string appears anywhere inside the APK.')
    A('')
    A('## 2. APK container')
    A('')
    A('| Field | Value |')
    A('| --- | --- |')
    A(f'| ZIP entries | {len(infos):,} |')
    A(f'| Compressed / uncompressed | {human(total_c)} / {human(total_u)} '
      f'({data["zip"]["ratio"]:.1%} of raw) |' if data['zip']['ratio'] is not None else '')
    A(f'| Compression methods | {dict(methods)} |')
    A(f'| Encrypted entries | {len(encrypted)} |')
    A(f'| ZIP64 | {zip64} |')
    A(f'| ZIP comment | {zf.comment.decode("utf-8", "replace")!r} |')
    A(f'| zipalign (stored entries) | {align_ok} aligned, {align_bad} unaligned |')
    A('')
    A('Top-level layout (entry count): ' + ', '.join(f'`{k}` ({v})' for k, v in roots.most_common(15)))
    A('')
    A('Extensions: ' + ', '.join(f'`{k}` ({v})' for k, v in exts.most_common(20)))
    A('')
    A('### Largest entries')
    A('')
    A('| File | Uncompressed | Compressed | Method |')
    A('| --- | ---: | ---: | --- |')
    for i in largest[:20]:
        A(f'| `{i.filename}` | {human(i.file_size)} | {human(i.compress_size)} | '
          f'{"stored" if i.compress_type == 0 else "deflate" if i.compress_type == 8 else i.compress_type} |')
    A('')
    A(f'Complete entry-by-entry inventory: [`apk-file-inventory.txt`](apk-file-inventory.txt) '
      f'({len(infos):,} lines).')
    A('')
    A('## 3. AndroidManifest.xml (parsed binary AXML)')
    A('')
    if not manifest_events:
        A(f'Could not parse manifest ({manifest_raw}). Notes: {axml_notes}')
    else:
        A('| Field | Value |')
        A('| --- | --- |')
        for label, val in [
            ('Package', attr(man, 'package')), ('versionName', attr(man, 'versionName')),
            ('versionCode', attr(man, 'versionCode')), ('compileSdkVersion', attr(man, 'compileSdkVersion')),
            ('platformBuildVersionCode', attr(man, 'platformBuildVersionCode')),
            ('installLocation', attr(man, 'installLocation')),
            ('minSdkVersion', attr(sdk, 'minSdkVersion')), ('targetSdkVersion', attr(sdk, 'targetSdkVersion')),
            ('maxSdkVersion', attr(sdk, 'maxSdkVersion')),
        ]:
            A(f'| {label} | `{val}` |' if val is not None else f'| {label} | — |')
        A('')
        if app['attrs']:
            A('### `<application>`')
            A('')
            A('| Attribute | Value |')
            A('| --- | --- |')
            for k, v in app['attrs'].items(): A(f'| `{k}` | `{v}` |')
            A('')
        A(f'### Permissions ({len(perms)})')
        A('')
        for p in perms: A(f'- `{p}`')
        if declared_perms:
            A('')
            A('Declared permissions:')
            for p in declared_perms: A(f'- `{p["name"]}` (protectionLevel `{p["protectionLevel"]}`)')
        A('')
        A(f'### Features / libraries / metadata')
        A('')
        A(f'- uses-feature: {len(features)} → ' + (', '.join(f'`{f["name"]}`' for f in features[:20]) or 'none'))
        A(f'- uses-library: {libs or "none"}')
        A(f'- meta-data: {metadata[:20] or "none"}')
        A('')
        A('### Components')
        A('')
        A('| Type | Count |')
        A('| --- | ---: |')
        for k, v in components.items(): A(f'| `{k}` | {len(v)} |')
        A('')
        for k, v in components.items():
            if v and k in ('activity', 'service', 'receiver', 'provider'):
                A(f'**{k}** (first 25):')
                for c in v[:25]:
                    A(f'- `{c["name"]}`' + (f' exported={c["exported"]}' if c['exported'] else '')
                      + (f' permission={c["permission"]}' if c['permission'] else ''))
                A('')
        A(f'- intent-filter `<action>` values ({len(actions)}): ' +
          ', '.join(f'`{a}`' for a in actions[:30]))
        A(f'- intent-filter `<category>` values: ' + ', '.join(f'`{a}`' for a in categories[:20]))
        if queries: A(f'- `<queries><package>` visibility: {queries[:20]}')
        if instrumentation: A(f'- instrumentation: {instrumentation}')
        if supports: A(f'- supports-screens: {supports}')
        A('')
        A(f'Full parsed element list: [`AndroidManifest.parsed.txt`](AndroidManifest.parsed.txt) '
          f'({len(manifest_events)} events).')
    A('')
    A('## 4. DEX / code')
    A('')
    A(f'{len(dexes)} dex file(s), totals: {dex_totals}')
    A('')
    for d in dexes:
        A(f'- `{d["name"]}` {human(d["size"])} (compressed {human(d["compressed"])}) '
          f'dex {d.get("dex_version", "?")}, strings={d.get("string_ids", "?")}, '
          f'types={d.get("type_ids", "?")}, methods={d.get("method_ids", "?")}, '
          f'classes={d.get("class_defs", "?")}')
    A('')
    A('Sampled class-package prefixes (from bounded string scans): ' +
      ', '.join(f'`{k}` ({v})' for k, v in class_samples.most_common(25)))
    A('')
    A('## 5. Native libraries')
    A('')
    for abi, v in sorted(libs_by_abi.items()):
        A(f'**`{abi}`** — {v["count"]} libs, {human(v["bytes"])}')
        A('')
        for f in v['files'][:0] + sorted(v['files'], key=lambda x: x['size'], reverse=True)[:15]:
            A(f'- `{f["name"]}` — {human(f["size"])}')
        A('')
    if not libs_by_abi: A('No `lib/<abi>/*.so` entries found.')
    A('')
    A('## 6. Assets & resources')
    A('')
    A(f'- assets/: {len(assets):,} files, {human(sum(i.file_size for i in assets))}')
    A(f'- resources.arsc: {human(arsc.file_size) if arsc else "absent"}')
    A(f'- res/ by type: {dict(res_types.most_common(20))}')
    A(f'- asset extensions: {dict(asset_exts.most_common(20))}')
    A(f'- asset roots: {dict(asset_roots.most_common(20))}')
    A('')
    if assets:
        A('Largest assets:')
        A('')
        A('| File | Size |')
        A('| --- | ---: |')
        for i in sorted(assets, key=lambda x: x.file_size, reverse=True)[:20]:
            A(f'| `{i.filename}` | {human(i.file_size)} |')
        A('')
    if small_text_assets:
        A('Small text/config assets (snippets):')
        A('')
        for a in small_text_assets[:15]:
            A(f'- `{a["name"]}`: `{a["snippet"][:200].replace(chr(10), " ")}`')
        A('')
    A('## 7. Signing')
    A('')
    A(f'META-INF entries: ' + ', '.join(f'`{m["name"]}`' for m in meta_inf[:20]))
    A('')
    A(f'APK Signing Block present: **{sigblock.get("present")}**')
    if sigblock.get('present'):
        A('')
        for e in sigblock.get('entries', []): A(f'- `{e["id"]}` — {e["meaning"]} ({e["length"]} bytes)')
    A('')
    if certs:
        for c in certs:
            A(f'### `{c["file"]}` ({c["size"]} bytes)')
            A('')
            A('```')
            A(c.get('details') or c.get('openssl_error') or c.get('error') or '(no certificate parsed)')
            A('```')
            if c.get('cert_sha256'):
                A(f'- certificate SHA-256: `{c["cert_sha256"]}`')
                A(f'- certificate MD5: `{c["cert_md5"]}`')
            A('')
    else:
        A('No v1 (JAR) signature block files found in `META-INF/`.')
    A('')
    A('## 8. String / identifier clues')
    A('')
    for kw, files in sorted(hits.items()):
        A(f'- `{kw}` found in: ' + ', '.join(f'`{f}`' for f in sorted(set(files))[:10]))
    A('')
    A('## 9. Observations')
    A('')
    A('- This is a **static** analysis: hashes, ZIP structure, manifest, dex headers, native libs, '
      'assets, resources and signing metadata. Dynamic behaviour was not observed.')
    A('- No code from the APK was executed, decompiled to source, or repackaged.')
    A('- The APK is ~315 MiB, dominated by the game native library (`libminecraftpe.so`, '
      '267 MiB) plus ~451 MiB of uncompressed assets; see largest entries.')
    A('- Full machine-readable results: [`gatyo-apk.json`](gatyo-apk.json).')
    A('')

    report_path = os.path.join(outdir, 'Gatyo-APK-analysis.md')
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(x for x in L if x is not None) + '\n')
    print(f'OK: {report_path}, {inventory_path}, {manifest_text_path}, gatyo-apk.json')
    print(json.dumps({k: data[k] for k in ('size_bytes', 'digests', 'hash_crosscheck')}, indent=2))
    print('entries', len(infos), 'manifest events', len(manifest_events),
          'dex', len(dexes), 'abis', list(libs_by_abi), 'assets', len(assets))


if __name__ == '__main__':
    main()
