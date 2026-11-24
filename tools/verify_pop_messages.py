#!/usr/bin/env python3
"""Verify the signed Spiral APK carries the rewritten in-game pop/death message
defaults, and that the shipped preloaded message preset is in sync.

Checks (static only — the APK is never executed):

  * both native copies (libReverseSigma.so + hidden demo.dat) contain the two
    new built-in default messages and no longer contain the old templates;
  * config/spiral-pop-messages.json has non-empty pop/death lists whose entries
    use the client's documented !player! placeholder and $ color marker;
  * config/*.txt paste files and the importable config.json preset match them.
"""
import argparse
import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patch_pop_messages import REPLACEMENTS  # noqa: E402

NATIVE_ENTRIES = ('lib/arm64-v8a/libReverseSigma.so',
                  'assets/assets/icu/demo.dat')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('apk')
    ap.add_argument('--config-dir', default='config')
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    errors = []
    entries = {}

    with zipfile.ZipFile(args.apk, 'r') as z:
        names = set(z.namelist())
        for n in NATIVE_ENTRIES:
            if n not in names:
                errors.append(f'missing APK entry {n}')
                continue
            blob = z.read(n)
            found = {}
            for r in REPLACEMENTS:
                found[r['key']] = {
                    'new_present': r['new'] in blob,
                    'old_absent': r['old'] not in blob,
                }
                if r['new'] not in blob:
                    errors.append(f'{n}: missing new default {r["new"]!r}')
                if r['old'] in blob:
                    errors.append(f'{n}: old default still present {r["old"]!r}')
            entries[n] = {
                'size': len(blob),
                'defaults': {k: v for k, v in found.items()},
            }

    preset_path = os.path.join(args.config_dir, 'spiral-pop-messages.json')
    try:
        preset = json.load(open(preset_path, encoding='utf-8'))
        pops = preset.get('popMessages', [])
        deaths = preset.get('popDeathMessages', [])
        if not (isinstance(pops, list) and len(pops) >= 5):
            errors.append(f'{preset_path}: popMessages missing/too short')
        if not (isinstance(deaths, list) and len(deaths) >= 3):
            errors.append(f'{preset_path}: popDeathMessages missing/too short')
        for m in [*pops, *deaths]:
            if not isinstance(m, str) or '!player!' not in m or not m.startswith('$'):
                errors.append(f'{preset_path}: malformed message {m!r}')
        # txt + importable preset must mirror the canonical json.
        pop_txt = open(os.path.join(args.config_dir, 'spiral-pop-messages.txt'), encoding='utf-8').read().strip().splitlines()
        death_txt = open(os.path.join(args.config_dir, 'spiral-death-messages.txt'), encoding='utf-8').read().strip().splitlines()
        imp = json.load(open(os.path.join(args.config_dir, 'Spiral-pop-messages.config.json'), encoding='utf-8'))
        if pop_txt != pops:
            errors.append('spiral-pop-messages.txt out of sync')
        if death_txt != deaths:
            errors.append('spiral-death-messages.txt out of sync')
        if imp.get('popMessages') != pops or imp.get('popDeathMessages') != deaths:
            errors.append('Spiral-pop-messages.config.json out of sync')
    except (OSError, ValueError) as e:
        errors.append(f'preset files: {e}')
        pops, deaths = [], []

    report = {
        'status': 'OK' if not errors else 'FAIL',
        'errors': errors,
        'native_entries': entries,
        'preloaded_pop_messages': len(pops),
        'preloaded_death_messages': len(deaths),
        'note': 'Static verification only; the in-game message list is config-driven and loaded from config.json at runtime.',
    }
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
        f.write('\n')
    print(json.dumps({k: report[k] for k in ('status', 'errors', 'preloaded_pop_messages', 'preloaded_death_messages')}, indent=2))
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())
