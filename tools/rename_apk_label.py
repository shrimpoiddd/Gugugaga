#!/usr/bin/env python3
"""Surgically rebrand Gatyo -> Spiral in an APK.

Two surgical, non-apktool patches:

  * exact display-label strings inside binary Android XML / resources.arsc
    (launcher + app label);
  * the visible in-game branding strings inside the injected AArch64 client
    library ``libReverseSigma.so`` and its byte-identical hidden asset copy
    ``assets/assets/icu/demo.dat`` (see patch_elf_strings.py).

Everything else — DEX files, other native libs, resources, resource IDs,
package name, version, config keys, Java/C++ identifiers and third-party
``GatoClient`` description text — is left alone. The output is an *unsigned*
APK; the CI workflow zipaligns and re-signs it.

Every other ZIP entry is copied with its original CRC, uncompressed size,
compression method and metadata.
"""
import argparse
import hashlib
import json
import os
import re
import struct
import sys
import zipfile
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_apk import _len8, _len16, parse_axml  # noqa: E402

DEFAULT_REPLACEMENTS = {'gatyo': 'Spiral', 'gato': 'Spiral'}
SIG_RE = re.compile(r'^META-INF/(MANIFEST\.MF|[^/]+\.(?:SF|RSA|DSA|EC))$', re.I)
NATIVE_ENTRIES = ('lib/arm64-v8a/libReverseSigma.so',
                  'assets/assets/icu/demo.dat')


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def enc_len8(n):
    """Encode a ResStringPool UTF-8 length (1 or 2 bytes)."""
    if n > 0x7fff:
        raise ValueError(f'UTF-8 length {n} too large')
    if n > 0x7f:
        return bytes([0x80 | (n >> 8), n & 0xff])
    return bytes([n])


def enc_len16(n):
    """Encode a ResStringPool UTF-16 length (2 or 4 bytes)."""
    if n > 0x7fffffff:
        raise ValueError(f'UTF-16 length {n} too large')
    if n > 0x7fff:
        return struct.pack('<HH', 0x8000 | (n >> 16), n & 0xffff)
    return struct.pack('<H', n)


def decode_one(buf, p, utf8):
    """Return (string, end_offset_exclusive) for one pool string at p."""
    if utf8:
        _, p2 = _len8(buf, p)
        blen, p3 = _len8(buf, p2)
        end = p3 + blen + 1  # + NUL
        if end > len(buf):
            raise ValueError('truncated UTF-8 string')
        return buf[p3:p3 + blen].decode('utf-8', 'replace'), end
    n, p2 = _len16(buf, p)
    end = p2 + 2 * n + 2  # + UTF-16 NUL
    if end > len(buf):
        raise ValueError('truncated UTF-16 string')
    return buf[p2:p2 + 2 * n].decode('utf-16le', 'replace'), end


def encode_one(s, utf8):
    if utf8:
        b = s.encode('utf-8')
        clen = len(s.encode('utf-16le')) // 2
        return enc_len8(clen) + enc_len8(len(b)) + b + b'\x00'
    b = s.encode('utf-16le')
    return enc_len16(len(b) // 2) + b + b'\x00\x00'


def pool_info(buf, off):
    t, hs, sz = struct.unpack_from('<HHI', buf, off)
    if t != 0x0001 or hs < 28:
        return None
    sc, stc, flags, strstart, stylesstart = struct.unpack_from('<IIIII', buf, off + 8)
    offs = list(struct.unpack_from(f'<{sc}I', buf, off + hs)) if sc else []
    style_offs = list(struct.unpack_from(f'<{stc}I', buf, off + hs + 4 * sc)) if stc else []
    return dict(t=t, hs=hs, size=sz, sc=sc, stc=stc, flags=flags,
                strstart=strstart, stylesstart=stylesstart, offs=offs,
                style_offs=style_offs, off=off)


def pool_strings(buf, pi):
    """Decode all strings in a pool (used for assertions)."""
    start = pi['off'] + pi['strstart']
    end = pi['off'] + (pi['stylesstart'] or pi['size']) if pi['stc'] else pi['off'] + pi['size']
    utf8 = bool(pi['flags'] & 0x100)
    out = []
    for o in pi['offs']:
        s, _ = decode_one(buf[start:end], o, utf8)
        out.append(s)
    return out


def patch_first_string_pool(blob, replacements):
    """Rebuild the first string-pool chunk with exact string replacements.

    Returns (new_blob, hits). `hits` is a list of {index,before,after}.
    Raises rather than silently corrupting unsupported pools.
    """
    if len(blob) < 12:
        return blob, []
    root_type, root_hs, root_size = struct.unpack_from('<HHI', blob, 0)
    if root_type == 0x0003 and root_hs == 8:       # RES_XML_TYPE (AXML)
        pool_off = 8
    elif root_type == 0x0002 and root_hs == 12:    # RES_TABLE_TYPE (resources.arsc)
        pool_off = 12
    else:
        return blob, []
    pi = pool_info(blob, pool_off)
    if pi is None:
        return blob, []
    if pi['stc'] != 0:
        # Style spans use character indices; changing string length would need
        # span adjustment. Refuse instead of emitting a subtly broken pool.
        if any(s.casefold() in replacements for s in pool_strings(blob, pi)):
            raise ValueError('refusing to patch a string pool with style spans')
        return blob, []
    if pi['flags'] & 1:  # SORTED_FLAG
        if any(s.casefold() in replacements for s in pool_strings(blob, pi)):
            raise ValueError('refusing to patch a sorted string pool')
        return blob, []

    utf8 = bool(pi['flags'] & 0x100)
    arr_end = pool_off + pi['hs'] + 4 * (pi['sc'] + pi['stc'])
    data_start = pool_off + pi['strstart']
    chunk_end = pool_off + pi['size']
    if data_start < arr_end or chunk_end > len(blob):
        raise ValueError('invalid string-pool geometry')
    gap = blob[arr_end:data_start]
    str_blob = blob[data_start:chunk_end]
    if pi['stc']:
        raise ValueError('unexpected style count')
    style_blob = b''

    new_data = bytearray()
    new_offs = []
    hits = []
    old_strings = []
    for i, o in enumerate(pi['offs']):
        if o > len(str_blob):
            raise ValueError(f'string offset {o} out of range')
        s, dec_end = decode_one(str_blob, o, utf8)
        old_strings.append(s)
        raw = bytes(str_blob[o:dec_end])
        if i + 1 < len(pi['offs']):
            nxt = pi['offs'][i + 1]
            if dec_end > nxt:
                raise ValueError(f'string {i} overlaps next offset')
            # Keep any zero padding between strings (normally none).
            raw += bytes(str_blob[dec_end:nxt])
        key = s.casefold()
        if key in replacements:
            new_s = replacements[key]
            new_raw = encode_one(new_s, utf8)
            hits.append({'index': i, 'before': s, 'after': new_s})
        else:
            new_raw = raw
        new_offs.append(len(new_data))
        new_data += new_raw
    # Whole string-data area must be 4-byte aligned.
    new_data += b'\x00' * ((-len(new_data)) % 4)

    new_stylesstart = 0
    new_pool_size = pi['strstart'] + len(new_data)
    if new_pool_size % 4:
        raise ValueError('new pool size not aligned')
    header = (struct.pack('<HHI', 0x0001, pi['hs'], new_pool_size) +
              struct.pack('<IIIII', pi['sc'], pi['stc'], pi['flags'],
                          pi['strstart'], new_stylesstart))
    offs_bytes = struct.pack(f'<{pi["sc"]}I', *new_offs) if pi['sc'] else b''
    style_bytes = struct.pack(f'<{pi["stc"]}I', *pi['style_offs']) if pi['stc'] else b''
    new_pool = header + offs_bytes + style_bytes + gap + bytes(new_data) + style_blob
    if len(new_pool) != new_pool_size:
        raise ValueError(f'built pool {len(new_pool)} != header {new_pool_size}')

    delta = new_pool_size - pi['size']
    new_root_size = root_size + delta
    out = bytearray(blob[:pool_off] + new_pool + blob[chunk_end:])
    struct.pack_into('<I', out, 4, new_root_size)
    new_blob = bytes(out)

    # Structural sanity: parser must still see the same number of events.
    if root_type == 0x0003:
        ev0, notes0 = parse_axml(blob)
        ev1, notes1 = parse_axml(new_blob)
        if notes1 or len(ev1) != len(ev0):
            raise ValueError(f'patched AXML fails to parse: {notes1}, {len(ev1)} vs {len(ev0)}')
        # All decoded strings except the replaced ones must be identical.
        pi1 = pool_info(new_blob, pool_off)
        after = pool_strings(new_blob, pi1)
        replaced = {h['index'] for h in hits}
        for i, (a, b) in enumerate(zip(old_strings, after)):
            if i not in replaced and a != b:
                raise ValueError(f'string {i} changed unexpectedly: {a!r} -> {b!r}')
    return new_blob, hits


def find_labels(events):
    labels = {'application': [], 'activity': []}
    for e in events:
        if e.get('tag') in labels and 'android:label' in e.get('attrs', {}):
            labels[e['tag']].append(e['attrs']['android:label'])
    return labels


def is_signature(name):
    return bool(SIG_RE.match(name))


def copy_zipinfo(info):
    new = zipfile.ZipInfo(info.filename, info.date_time)
    new.compress_type = info.compress_type
    new.comment = info.comment
    new.extra = b''                       # zipalign will re-add alignment extras
    new.create_system = info.create_system
    new.create_version = info.create_version
    new.extract_version = info.extract_version
    new.flag_bits = info.flag_bits & ~0x08   # we write sizes up-front, no data descriptor
    new.volume = info.volume
    new.internal_attr = info.internal_attr
    # Python's zipfile._open_to_write() replaces a zero external_attr with
    # 0o600<<16. Pre-set it so our own metadata check sees no difference.
    new.external_attr = info.external_attr or (0o600 << 16)
    if hasattr(info, '_compresslevel'):
        new._compresslevel = info._compresslevel
    return new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('apk_in')
    ap.add_argument('apk_out')
    ap.add_argument('--report', required=True)
    ap.add_argument('--expected-sha256')
    ap.add_argument('--to', default='Spiral')
    ap.add_argument('--native-report',
                    help='write the full native ELF patch report as JSON')
    ap.add_argument('--no-native', action='store_true',
                    help='skip in-game native string patching (label only)')
    ap.add_argument('--config-dir', default='config',
                    help='canonical pop/chat config directory for out-of-box defaults')
    ap.add_argument('--enable-out-of-box', action='store_true',
                    help='make Chat suffix + 22-line pop rotation active on a fresh install')
    args = ap.parse_args()

    replacements = {k: args.to for k in DEFAULT_REPLACEMENTS}
    src_sha = sha256_file(args.apk_in)
    if args.expected_sha256 and src_sha != args.expected_sha256.lower():
        raise SystemExit(f'expected SHA-256 {args.expected_sha256}, got {src_sha}')

    zin = zipfile.ZipFile(args.apk_in, 'r')
    infos = zin.infolist()
    by_name = {}
    for i in infos:
        if i.filename in by_name:
            raise SystemExit(f'duplicate ZIP entry {i.filename!r}; refusing to guess')
        by_name[i.filename] = i

    # 1. Patch binary XML labels + the global resources.arsc pool.
    patched = {}
    xml_scanned = 0
    arsc_hits = []
    for i in infos:
        n = i.filename
        if n == 'AndroidManifest.xml' or (n.endswith('.xml') and n.startswith('res/')):
            xml_scanned += 1
            raw = zin.read(n)
            if raw[:4] == b'\x03\x00\x08\x00' or raw[:4] == b'\x02\x00\x0c\x00':
                new, hits = patch_first_string_pool(raw, replacements)
                if hits:
                    patched[n] = (new, hits)
        elif n == 'resources.arsc':
            raw = zin.read(n)
            new, hits = patch_first_string_pool(raw, replacements)
            arsc_hits = hits
            if hits:
                patched[n] = (new, hits)

    if 'AndroidManifest.xml' not in patched:
        raise SystemExit('no exact Gatyo/Gato label found in AndroidManifest.xml')
    orig_manifest = zin.read('AndroidManifest.xml')
    new_manifest = patched['AndroidManifest.xml'][0]
    ev0, n0 = parse_axml(orig_manifest)
    ev1, n1 = parse_axml(new_manifest)
    if n0 or n1:
        raise SystemExit(f'manifest parse notes: {n0} / {n1}')
    labels_before, labels_after = find_labels(ev0), find_labels(ev1)
    if not any(v == args.to for v in labels_after['application']):
        raise SystemExit(f'application label not patched: {labels_after}')

    # 1b. Patch visible in-game branding in the injected AArch64 library and
    #     its byte-identical hidden asset copy. Both MUST be patched together.
    native_reports = {}
    native_summary = []
    pop_reports = {}
    target_reports = {}
    rotation_reports = {}
    runtime_reports = {}
    if not args.no_native:
        from patch_elf_strings import patch_elf, verify as verify_elf
        from patch_pop_messages import rewrite as rewrite_pop, verify as verify_pop
        from patch_targeting_defaults import (
            rewrite as rewrite_targeting, verify as verify_targeting,
            rewrite_rotation, verify_rotation,
        )
        if args.enable_out_of_box:
            from spiral_native_defaults import build_stub
            from patch_runtime_defaults import (
                rewrite as rewrite_runtime, verify as verify_runtime,
            )
            stub_builder = lambda vaddr: build_stub(vaddr, args.config_dir)
        else:
            stub_builder = None
        missing = [n for n in NATIVE_ENTRIES if n not in by_name]
        if missing:
            raise SystemExit(f'missing native entries: {missing}')
        raws = {n: zin.read(n) for n in NATIVE_ENTRIES}
        if raws[NATIVE_ENTRIES[0]] != raws[NATIVE_ENTRIES[1]]:
            raise SystemExit('native library and hidden asset copy differ; refusing')
        for n in NATIVE_ENTRIES:
            new_blob, rep = patch_elf(raws[n], label=n,
                                      stub_builder=stub_builder)
            errs = verify_elf(new_blob, rep)
            if errs:
                raise SystemExit(f'native patch verification failed for {n}: {errs}')
            # Rewrite the two built-in pop/death fallback templates to plain
            # Spiral text (length-preserving, in place). The longer 22-line
            # D4C-style rotation is shipped in config/ presets instead.
            pre_pop = new_blob
            new_blob, prep = rewrite_pop(pre_pop)
            perrs = verify_pop(new_blob, pre_pop, prep)
            if perrs:
                raise SystemExit(f'pop message patch verification failed for {n}: {perrs}')
            # Targeting fix: flip the antiBot compiled default 1 -> 0 so real
            # multiplayer players are not ignored by the auras on proxy servers.
            pre_target = new_blob
            new_blob, trep = rewrite_targeting(pre_target)
            terrs = verify_targeting(new_blob, pre_target, trep)
            if terrs:
                raise SystemExit(f'targeting patch verification failed for {n}: {terrs}')
            # Rotation fix: flip popRandomMessage OFF so the list is used in
            # order. The client's help says "When off, they're used in order."
            pre_rotation = new_blob
            new_blob, rrep = rewrite_rotation(pre_rotation)
            rerrs = verify_rotation(new_blob, pre_rotation, rrep)
            if rerrs:
                raise SystemExit(f'rotation patch verification failed for {n}: {rerrs}')
            final_sha = rrep['output_sha256']
            runtime_rep = None
            if args.enable_out_of_box:
                # Out-of-box defaults: turn the existing native BSS gates ON,
                # label the Chat suffix settings, set chatClientName/Spiral and
                # chatSuffixLength:12, build the 22+6 message vectors, and add
                # the "jetpack" Movement module by renaming the existing
                # alwaysSprinting descriptor and routing its input path. These
                # are small stubs inside the existing native client, not a new
                # standalone .so or private config.json.
                pre_runtime = new_blob
                stub_vaddr = rep['stub']['stub_vaddr']
                jetpack_vaddr = rep['stub']['jetpack_input_vaddr']
                new_blob, runtime_rep = rewrite_runtime(pre_runtime, stub_vaddr,
                                                        jetpack_vaddr)
                runtime_errs = verify_runtime(new_blob, pre_runtime, runtime_rep)
                if runtime_errs:
                    raise SystemExit(f'out-of-box default verification failed for {n}: {runtime_errs}')
                runtime_rep['verify_errors'] = runtime_errs
                final_sha = runtime_rep['output_sha256']
                rep['runtime_defaults'] = runtime_rep
            # Keep the ELF report consistent with the FINAL bytes: the in-place
            # rewrites change content (and therefore the SHA) but not size.
            # verify_apk_native_strings.py checks this SHA against the APK entry.
            rep['patched_sha256'] = final_sha
            rep['pop_defaults_rewritten'] = [a['after'] for a in prep['replacements']]
            rep['antiBot_default_after'] = trep['after']
            rep['popRandomMessage_default_after'] = rrep['after']
            patched[n] = (new_blob, [])
            native_reports[n] = rep
            pop_reports[n] = prep
            target_reports[n] = trep
            rotation_reports[n] = rrep
            if runtime_rep:
                runtime_reports[n] = runtime_rep
            native_summary.append({
                'name': n,
                'original_size': rep['original_size'],
                'patched_size': rep['patched_size'],
                'original_sha256': rep['original_sha256'],
                'patched_sha256': rep['patched_sha256'],
                'strings_redirected': rep['strings_redirected'],
                'code_references_redirected': rep['code_references_redirected'],
                'pointers_redirected': rep['pointers_redirected'],
                'appended_pages': rep['appended_pages'],
                'new_segment_vaddr': rep['base_vaddr'],
                'pop_defaults_rewritten': [a['after'] for a in prep['replacements']],
                'antiBot_default_after': trep['after'],
                'popRandomMessage_default_after': rrep['after'],
                'out_of_box_defaults': bool(runtime_rep),
                'jetpack_module': bool(runtime_rep and runtime_rep.get('jetpack_module')),
                'stub_vaddr': rep.get('stub', {}).get('stub_vaddr'),
            })
        # Sanity: both copies must produce identical patched bytes.
        if patched[NATIVE_ENTRIES[0]][0] != patched[NATIVE_ENTRIES[1]][0]:
            raise SystemExit('patched native copies differ unexpectedly')
    if args.native_report:
        with open(args.native_report, 'w', encoding='utf-8') as f:
            json.dump(native_reports, f, indent=2)
            f.write('\n')

    # 2. Rebuild ZIP: copy everything else byte-for-byte (by CRC/size/metadata).
    removed_sigs = [n for n in by_name if is_signature(n)]
    tmp_out = args.apk_out + '.tmp'
    with zipfile.ZipFile(tmp_out, 'w', allowZip64=False) as zout:
        zout.comment = zin.comment
        for i in infos:
            n = i.filename
            if is_signature(n):
                continue
            data = patched[n][0] if n in patched else zin.read(n)
            zout.writestr(copy_zipinfo(i), data)
    os.replace(tmp_out, args.apk_out)

    zout = zipfile.ZipFile(args.apk_out, 'r')
    out_by_name = {i.filename: i for i in zout.infolist()}
    if len(out_by_name) != len(zout.infolist()):
        raise SystemExit('duplicate entries in output ZIP')

    changed_entries = []
    unchanged = 0
    for n, oi in by_name.items():
        if is_signature(n):
            continue
        ni = out_by_name.get(n)
        if ni is None:
            raise SystemExit(f'entry vanished from output: {n}')
        if n in patched:
            raw, hits = patched[n]
            changed_entries.append({
                'name': n,
                'old_size': oi.file_size,
                'new_size': ni.file_size,
                'old_crc': f'{oi.CRC:08x}',
                'new_crc': f'{ni.CRC:08x}',
                'old_method': oi.compress_type,
                'new_method': ni.compress_type,
                'replacements': hits,
            })
            if ni.CRC == oi.CRC and ni.file_size == oi.file_size:
                raise SystemExit(f'patched entry {n} did not change')
        else:
            for field in ('CRC', 'file_size', 'compress_type', 'date_time',
                          'external_attr', 'internal_attr', 'create_system',
                          'create_version', 'extract_version', 'comment', 'volume'):
                expected = getattr(oi, field)
                if field == 'external_attr' and not expected:
                    expected = 0o600 << 16  # zipfile normalisation
                if getattr(ni, field) != expected:
                    raise SystemExit(f'{n} metadata changed: {field} '
                                     f'({getattr(ni, field)!r} vs {expected!r})')
            unchanged += 1
    extra = [n for n in out_by_name if n not in by_name]
    if extra:
        raise SystemExit(f'unexpected new entries: {extra[:10]}')

    report = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'source_apk': os.path.basename(args.apk_in),
        'source_sha256': src_sha,
        'source_size_bytes': os.path.getsize(args.apk_in),
        'unsigned_apk': os.path.basename(args.apk_out),
        'unsigned_sha256': sha256_file(args.apk_out),
        'unsigned_size_bytes': os.path.getsize(args.apk_out),
        'replacement_map': replacements,
        'scanned_xml_entries': xml_scanned,
        'resources_arsc_replacements': arsc_hits,
        'manifest_labels_before': labels_before,
        'manifest_labels_after': labels_after,
        'manifest_package': next((e['attrs'].get('package') for e in ev1 if e['tag'] == 'manifest'), None),
        'manifest_versionName': next((e['attrs'].get('android:versionName') for e in ev1 if e['tag'] == 'manifest'), None),
        'manifest_versionCode': next((e['attrs'].get('android:versionCode') for e in ev1 if e['tag'] == 'manifest'), None),
        'native_patch': native_summary,
        'pop_message_patch': {
            'status': 'OK' if pop_reports else 'skipped (label-only)',
            'entries': [n for n in NATIVE_ENTRIES if n in pop_reports],
            'preloaded_pop_messages': 22,
            'preloaded_death_messages': 6,
            'rewritten_defaults': (next(iter(pop_reports.values()))['replacements']
                                   if pop_reports else []),
            'color_codes': 'removed (plain text)',
            'rotation': 'sequential (popRandomMessage:false)',
            'note': ('The two fixed-size built-in pop/death fallback templates were '
                     'rewritten to plain Spiral text in place. The 22 supplied '
                     'D4C-style lines and six death messages are now also built out '
                     'of box by the appended native initializer; config/ presets '
                     '(including Spiral-all.config.json) remain import/override '
                     'fallbacks. No color codes.'),
        },
        'targeting_fix': {
            'status': 'OK' if target_reports else 'skipped (label-only)',
            'setting': 'antiBot',
            'before': 1,
            'after': 0,
            'entries': [n for n in NATIVE_ENTRIES if n in target_reports],
            'byte_changes': {n: t['file_offset'] for n, t in target_reports.items()},
            'note': ('antiBot was ON by default and ignores players in the list, '
                     'ESP and aura; on Nukkit/Geyser servers that hides real '
                     'multiplayer players while the local FakePlayer still works. '
                     'Flipped OFF in both native copies + config/ override.'),
        },
        'rotation_fix': {
            'status': 'OK' if rotation_reports else 'skipped (label-only)',
            'setting': 'popRandomMessage',
            'before': 1,
            'after': 0,
            'entries': [n for n in NATIVE_ENTRIES if n in rotation_reports],
            'byte_changes': {n: t['file_offset'] for n, t in rotation_reports.items()},
            'note': ('popRandomMessage was ON by default; its help says "When off, '
                     'they\'re used in order." Flipped OFF in both native copies and '
                     'set false in the importable preset so the 22 supplied lines '
                     'rotate sequentially instead of randomly.'),
        },
        'out_of_box_defaults': {
            'status': 'OK' if runtime_reports else 'not enabled',
            'entries': [n for n in NATIVE_ENTRIES if n in runtime_reports],
            'fresh_install_import_required': bool(not runtime_reports),
            'existing_config_import_fallback': 'config/Spiral-all.config.json',
            'chat_module': True,
            'chat_green_text': True,
            'chat_client_name': 'Spiral',
            'chat_suffix_length': 12,
            'pop_counter': True,
            'pop_send_pop': True,
            'pop_send_death': True,
            'pop_random_message': False,
            'anti_bot': False,
            'jetpack_module': 'jetpack' if runtime_reports else None,
            'jetpack_behavior': 'always full-forward joystick, no sprint',
            'note': ('Small initializer and input stubs inside the existing '
                     'native client turn on the BSS gates, build the 22+6 '
                     'heap-backed message vectors using ET_DYN-safe '
                     'PC-relative string offsets, and expose the "jetpack" '
                     'Movement module. No standalone native .so, web-port '
                     'Chat module, color code, or private config.json is baked '
                     'into the APK. An existing config.json can still override '
                     'compiled defaults, so the combined import-all preset '
                     'remains the one-file fallback.'),
        },
        'changed_entries': changed_entries,
        'removed_signature_files': removed_sigs,
        'entry_counts': {
            'original_total': len(infos),
            'output_total': len(zout.infolist()),
            'unchanged_non_signature': unchanged,
            'changed': len(changed_entries),
            'removed_signatures': len(removed_sigs),
        },
        'note': ('Only the AXML display-label strings, selected visible in-game '
                 'branding strings, two fixed-size pop/death fallback templates, '
                 'the antiBot/popRandomMessage compiled defaults, and (when '
                 'enabled) the out-of-box Chat/PopCounter default initializer in '
                 'libReverseSigma.so / demo.dat were changed; DEX, all other '
                 'native libs, assets, resource IDs, package/version and internal '
                 'identifiers are untouched. Output is unsigned.'),
    }
    with open(args.report, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
        f.write('\n')
    print(json.dumps({
        'status': 'OK',
        'source_sha256': src_sha,
        'unsigned_sha256': report['unsigned_sha256'],
        'labels_before': labels_before,
        'labels_after': labels_after,
        'changed_entries': [c['name'] for c in changed_entries],
        'unchanged_entries': unchanged,
        'removed_signatures': removed_sigs,
        'native_patch': native_summary,
    }, indent=2))


if __name__ == '__main__':
    main()
