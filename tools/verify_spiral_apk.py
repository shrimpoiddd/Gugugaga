#!/usr/bin/env python3
"""Verify the re-signed Spiral APK against the original Gatyo release asset.

Checks that every non-signature ZIP entry is byte-identical (CRC + uncompressed
size + compression method + metadata), that only the intended label entries
changed, that old signatures are gone, that new signatures exist, and that the
binary AndroidManifest still parses with the Spiral label and unchanged
package/version.
"""
import argparse
import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_apk import parse_axml  # noqa: E402
from rename_apk_label import is_signature  # noqa: E402


def entry_map(zf):
    out = {}
    for i in zf.infolist():
        if i.filename in out:
            raise ValueError(f'duplicate ZIP entry {i.filename!r}')
        out[i.filename] = i
    return out


def manifest_facts(blob):
    events, notes = parse_axml(blob)
    if notes:
        raise ValueError(f'AndroidManifest parse notes: {notes}')
    manifest = next((e for e in events if e['tag'] == 'manifest'), None)
    if manifest is None:
        raise ValueError('no <manifest> element')
    labels = []
    for e in events:
        if e['tag'] in ('application', 'activity') and 'android:label' in e['attrs']:
            labels.append((e['tag'], e['attrs']['android:label']))
    return {
        'events': len(events),
        'package': manifest['attrs'].get('package'),
        'versionName': manifest['attrs'].get('android:versionName'),
        'versionCode': manifest['attrs'].get('android:versionCode'),
        'labels': labels,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('original_apk')
    ap.add_argument('signed_apk')
    ap.add_argument('patch_report')
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    with open(args.patch_report, encoding='utf-8') as f:
        patch = json.load(f)
    changed = {c['name']: c for c in patch['changed_entries']}
    removed_old = set(patch['removed_signature_files'])
    expected_label = next(iter(patch['replacement_map'].values()))

    zin = zipfile.ZipFile(args.original_apk, 'r')
    zsig = zipfile.ZipFile(args.signed_apk, 'r')
    om, sm = entry_map(zin), entry_map(zsig)

    unchanged = 0
    checked_changed = []
    missing = []
    mismatches = []
    for name, oi in om.items():
        if is_signature(name):
            continue  # v1 signature files are legitimately removed/replaced
        ni = sm.get(name)
        if ni is None:
            missing.append(name)
            continue
        if name in changed:
            c = changed[name]
            if ni.CRC != int(c['new_crc'], 16) or ni.file_size != c['new_size']:
                mismatches.append(f'{name}: patched CRC/size mismatch')
            if ni.compress_type != oi.compress_type:
                mismatches.append(f'{name}: compression method changed')
            checked_changed.append(name)
        else:
            for field in ('CRC', 'file_size', 'compress_type', 'date_time',
                          'external_attr', 'internal_attr', 'create_system',
                          'create_version', 'extract_version', 'comment', 'volume'):
                expected = getattr(oi, field)
                if field == 'external_attr' and not expected:
                    expected = 0o600 << 16  # zipfile normalisation
                if getattr(ni, field) != expected:
                    mismatches.append(f'{name}: {field} changed '
                                      f'({getattr(ni, field)!r} vs {expected!r})')
            unchanged += 1

    extra_non_sig = [n for n in sm if n not in om and not is_signature(n)]
    sig_files = sorted(n for n in sm if is_signature(n))
    # Old certificate files may be re-created under the same name only if their
    # bytes actually changed; the v1 MANIFEST.MF is always re-created.
    stale_sigs = []
    for n in removed_old:
        if n in sm and n in om and sm[n].CRC == om[n].CRC:
            stale_sigs.append(n)
    has_manifest = 'META-INF/MANIFEST.MF' in sm
    manifest_changed = (not has_manifest or 'META-INF/MANIFEST.MF' not in om or
                        sm['META-INF/MANIFEST.MF'].CRC != om['META-INF/MANIFEST.MF'].CRC)
    has_cert = any(re.search(r'\.(SF|RSA|DSA|EC)$', n, re.I) for n in sig_files)
    new_sigs = [n for n in sig_files if n not in removed_old or
                (n in om and sm[n].CRC != om[n].CRC)]

    mf = zsig.read('AndroidManifest.xml')
    facts = manifest_facts(mf)
    label_errors = []
    if not facts['labels']:
        label_errors.append('no labels found')
    for tag, val in facts['labels']:
        if val != expected_label:
            label_errors.append(f'{tag} label is {val!r}, expected {expected_label!r}')
    for key in ('package', 'versionName', 'versionCode'):
        expected = patch.get('manifest_' + key)
        if expected is not None and facts[key] != expected:
            label_errors.append(f'{key} changed: {facts[key]!r} vs {expected!r}')

    errors = []
    if missing: errors.append(f'missing non-signature entries: {missing[:10]}')
    if mismatches: errors.append(f'metadata/content mismatches: {mismatches[:10]}')
    if extra_non_sig: errors.append(f'unexpected new non-signature entries: {extra_non_sig[:10]}')
    if stale_sigs: errors.append(f'old signature bytes still present: {stale_sigs}')
    if not has_manifest: errors.append('no META-INF/MANIFEST.MF in signed APK')
    if not manifest_changed: errors.append('META-INF/MANIFEST.MF was not regenerated')
    if not has_cert: errors.append('no v1 certificate/signature pair in signed APK')
    if label_errors: errors.extend(label_errors)
    if set(checked_changed) != set(changed):
        errors.append(f'not all patched entries present: {checked_changed} vs {list(changed)}')

    report = {
        'status': 'OK' if not errors else 'FAIL',
        'original_apk': os.path.basename(args.original_apk),
        'signed_apk': os.path.basename(args.signed_apk),
        'signed_size_bytes': os.path.getsize(args.signed_apk),
        'expected_label': expected_label,
        'manifest': facts,
        'entry_counts': {
            'original_total': len(om),
            'signed_total': len(sm),
            'unchanged_non_signature': unchanged,
            'patched_verified': len(checked_changed),
            'old_signature_files_replaced': len(removed_old) - len(stale_sigs),
            'new_signature_files': new_sigs,
        },
        'errors': errors,
    }
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
        f.write('\n')
    print(json.dumps(report, indent=2))
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())
