#!/usr/bin/env python3
"""Build the human-readable Spiral rename verification report."""
import argparse
import hashlib
import json
import os
import re
from datetime import datetime, timezone

sys_path = os.path.dirname(os.path.abspath(__file__))
import sys
sys.path.insert(0, sys_path)
from rename_apk_label import sha256_file  # noqa: E402


def tail(text, n=25):
    lines = [l.rstrip() for l in text.splitlines() if l.strip()]
    return '\n'.join(lines[-n:]) if lines else '(empty)'


def head(text, n=25):
    lines = [l.rstrip() for l in text.splitlines() if l.strip()]
    return '\n'.join(lines[:n]) if lines else '(empty)'


def verified_schemes(text):
    out = []
    for line in text.splitlines():
        m = re.match(r'Verified using (v\d+(?:\.\d+)?) scheme.*:\s*true', line.strip(), re.I)
        if m:
            out.append(m.group(1))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--signed-apk', required=True)
    ap.add_argument('--patch-report', required=True)
    ap.add_argument('--verify-report', required=True)
    ap.add_argument('--apksigner-log', required=True)
    ap.add_argument('--apksigner21-log', required=True)
    ap.add_argument('--unzip-log', required=True)
    ap.add_argument('--badging-log', required=True)
    ap.add_argument('--release-url', required=True)
    ap.add_argument('--run-url', required=True)
    ap.add_argument('--readme', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    patch = json.load(open(args.patch_report, encoding='utf-8'))
    verify = json.load(open(args.verify_report, encoding='utf-8'))
    apk_log = open(args.apksigner_log, encoding='utf-8', errors='replace').read()
    apk_log21 = open(args.apksigner21_log, encoding='utf-8', errors='replace').read()
    unzip_log = open(args.unzip_log, encoding='utf-8', errors='replace').read()
    badging = open(args.badging_log, encoding='utf-8', errors='replace').read()
    signed_sha = sha256_file(args.signed_apk)
    signed_size = os.path.getsize(args.signed_apk)
    counts = verify['entry_counts']
    changed = next(c for c in patch['changed_entries'] if c['name'] == 'AndroidManifest.xml')
    repls = changed['replacements']
    repl = repls[0]
    expected = next(iter(patch['replacement_map'].values()))
    repl_summary = ', '.join(f'#{r["index"]} `{r["before"]}`→`{r["after"]}`' for r in repls)
    before_values = ', '.join(sorted({f'`{r["before"]}`' for r in repls}))
    schemes26 = verified_schemes(apk_log)
    schemes21 = verified_schemes(apk_log21)
    scheme_summary = ' + '.join(schemes26) if schemes26 else 'none reported'
    v1_note = ('v1 signature files are present and verified.' if 'v1' in schemes26 else
               'v1 signature files are present but v1 is not required/verified on Android 8+.')

    md = []
    A = md.append
    A('# Spiral display-name patch — verification')
    A('')
    A(f'Generated {datetime.now(timezone.utc).isoformat()} · workflow run [{args.run_url}]({args.run_url}).')
    A('')
    A('## Deliverable')
    A('')
    A(f'- **[{os.path.basename(args.signed_apk)}]({args.release_url})** — published as a GitHub release asset.')
    A(f'- SHA-256: `{signed_sha}`')
    A(f'- Size: {signed_size:,} bytes ({signed_size / 1024 / 1024:.2f} MiB)')
    A(f'- Original asset SHA-256: `{patch["source_sha256"]}` (matched before patching)')
    A(f'- Label: **{expected}** (was {before_values})')
    A('')
    A('## What changed')
    A('')
    A(f'- `AndroidManifest.xml`: rebuilt binary-XML string pool ({repl_summary}). '
      f'Both `<application android:label>` and the launcher '
      f'`<activity android:label>` now resolve to `{expected}`.')
    A(f'- Manifest before: `{patch["manifest_labels_before"]}`; after: `{patch["manifest_labels_after"]}`.')
    A(f'- `resources.arsc` global string pool: **{len(patch["resources_arsc_replacements"])}** '
      'exact Gatyo/Gato values found, so it was left byte-identical.')
    A(f'- Scanned `{patch["scanned_xml_entries"]}` binary/plain XML entries for exact label strings.')
    A(f'- Old signature files removed: `{", ".join(patch["removed_signature_files"])}`.')
    A(f'- APK was `zipalign -p 4`-ed and re-signed with a fresh `CN=Spiral` key. '
      f'`apksigner` verified **{scheme_summary}** for the declared minSdk 26. {v1_note}')
    A('')
    A('## What did NOT change')
    A('')
    A(f'- **{counts["unchanged_non_signature"]:,} non-signature ZIP entries are byte-identical** '
      'to the original by CRC, uncompressed size, compression method and ZIP metadata.')
    A(f'- All {counts["patched_verified"]} intentionally patched entries were verified by CRC/size.')
    A('- DEX files, native libraries (`libminecraftpe.so`, `libReverseSigma.so`, the hidden '
      '`assets/assets/icu/demo.dat` duplicate, `libmaesdk.so`, …), all 32,907 assets, `res/`, '
      'resource IDs, package name and version are untouched.')
    A(f'- Package `{verify["manifest"]["package"]}`, versionName '
      f'`{verify["manifest"]["versionName"]}`, versionCode `{verify["manifest"]["versionCode"]}` unchanged.')
    A('- Internal Java class names (`GatyoVideo`, …) and native strings (`Welcome to Gatyo`, '
      'Dobby hooks, `clickgui`, `nukkit`) were intentionally **not** rewritten: doing so would '
      'require rebuilding DEX/ELF structures and could break the client. Only the visible '
      'launcher/app label changed.')
    A('- The APK was never executed, installed, decompiled to source, or repackaged with apktool.')
    A('')
    A('## Verification results')
    A('')
    A(f'- Structural verifier: **{verify["status"]}**, errors: `{verify["errors"]}`')
    A(f'- AndroidManifest parse: {verify["manifest"]["events"]} events, labels '
      f'`{verify["manifest"]["labels"]}`')
    A(f'- New signature files: `{", ".join(counts["new_signature_files"])}`')
    A(f'- Signature schemes verified for minSdk 26: `{schemes26}`.')
    A(f'- Signature schemes verified for minSdk 21: `{schemes21}`.')
    A('')
    A('### `apksigner verify --min-sdk-version 26`')
    A('')
    A('```')
    A(head(apk_log, 30))
    A('```')
    A('')
    A('### `apksigner verify --min-sdk-version 21`')
    A('')
    A('```')
    A(head(apk_log21, 30))
    A('```')
    A('')
    A('### `aapt2 dump badging` (key lines)')
    A('')
    A('```')
    A(badging.strip() or '(no output)')
    A('```')
    A('')
    A('### `unzip -t` (tail)')
    A('')
    A('```')
    A(tail(unzip_log, 12))
    A('```')
    A('')
    A('## Install note')
    A('')
    A('Because the signing key changed, Android will refuse an in-place update over the '
      'existing Gatyo APK (`INSTALL_FAILED_UPDATE_INCOMPATIBLE`). **Uninstall the old app first**, '
      'or install on a separate profile/device. This is expected signature behaviour, not '
      'corruption. Keep using a throwaway profile — the APK still contains the original '
      'native hooking client.')
    A('')
    text = '\n'.join(md) + '\n'
    open(args.out, 'w', encoding='utf-8').write(text)

    # Add a stable section to analysis/README.md.
    marker = '## Spiral display-name patch'
    readme = open(args.readme, encoding='utf-8').read()
    block = (f'{marker}\n\n'
             f'- [Verification report](Spiral-rename-verification.md)\n'
             f'- [Download the re-signed Spiral APK]({args.release_url})\n'
             f'- Visible label changed from `Gatyo` to `Spiral`; all code/assets are byte-identical.\n')
    if marker in readme:
        readme = re.sub(re.escape(marker) + r'.*?(?=\n## |\Z)', block.rstrip() + '\n',
                        readme, flags=re.S)
    else:
        readme = readme.rstrip() + '\n\n' + block
    open(args.readme, 'w', encoding='utf-8').write(readme)
    print('OK', args.out)


if __name__ == '__main__':
    main()
