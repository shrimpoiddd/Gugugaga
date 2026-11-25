#!/usr/bin/env python3
"""Verify the signed Spiral APK's pop-message and compiled-default patches.

Checks (static only — the APK is never executed):

  * both native copies (libReverseSigma.so + hidden demo.dat) contain the two
    plain Spiral fallback templates and no longer contain the old templates;
  * both native copies have `antiBot` OFF (real-player targeting fix) and
    `popRandomMessage` OFF (sequential rotation) compiled defaults;
  * config/spiral-pop-messages.json, the .txt paste files, and the importable
    config.json preset all exactly match the normalized raw 22-line rotation
    and six death messages, with `popRandomMessage:false` and `antiBot:false`;
  * no legacy placeholder/junk tokens, color markers, or orphan pipes remain.

The APK's editable message LISTS are config-driven, but the current build also
preloads them out of box with an appended native initializer. This verifier
checks the shipped presets and compiled defaults, not a device-side visible
list; `tools/verify_out_of_box.py` checks the initializer reports.
"""
import argparse
import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from normalize_pop_messages import (  # noqa: E402
    FORBIDDEN_LITERALS, RAW_TOKENS, normalize_lists,
)
from patch_pop_messages import REPLACEMENTS  # noqa: E402
from patch_targeting_defaults import (  # noqa: E402
    find_antibot_slot, find_pop_random_slot,
)

NATIVE_ENTRIES = ('lib/arm64-v8a/libReverseSigma.so',
                  'assets/assets/icu/demo.dat')


def check_message(m, where, errors, require_pops=True):
    if not isinstance(m, str):
        errors.append(f'{where}: malformed message {m!r}')
        return
    if '!player!' not in m:
        errors.append(f'{where}: missing !player!: {m!r}')
    if require_pops and '!pops!' not in m:
        errors.append(f'{where}: missing !pops!: {m!r}')
    for token in RAW_TOKENS:
        if token in m:
            errors.append(f'{where}: raw token {token!r} still present: {m!r}')
    if '{' in m or '}' in m:
        errors.append(f'{where}: unexpected brace token: {m!r}')
    for mark in FORBIDDEN_LITERALS:
        if mark in m:
            errors.append(f'{where}: color marker must be removed: {m!r}')
    if m.rstrip().endswith('|'):
        errors.append(f'{where}: orphan trailing pipe: {m!r}')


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
            antibot = rotation = None
            antibot_off = rotation_off = None
            try:
                off, _, _ = find_antibot_slot(blob)
                antibot = blob[off]
                antibot_off = off
                if antibot != 0:
                    errors.append(f'{n}: antiBot default still ON ({antibot}) at {off:#x}')
            except Exception as e:  # noqa: BLE001 - surface as a verification error
                errors.append(f'{n}: could not verify antiBot default: {e}')
            try:
                off, _, _ = find_pop_random_slot(blob)
                rotation = blob[off]
                rotation_off = off
                if rotation != 0:
                    errors.append(f'{n}: popRandomMessage default still ON ({rotation}) at {off:#x}')
            except Exception as e:  # noqa: BLE001 - surface as a verification error
                errors.append(f'{n}: could not verify popRandomMessage default: {e}')
            entries[n] = {
                'size': len(blob),
                'defaults': found,
                'antiBot_default': antibot,
                'antiBot_file_offset': antibot_off,
                'popRandomMessage_default': rotation,
                'popRandomMessage_file_offset': rotation_off,
            }

    cfg = args.config_dir
    pops, deaths = [], []
    try:
        expected = normalize_lists(json.load(open(os.path.join(cfg, 'spiral-pop-messages.raw.json'), encoding='utf-8')))
        expected_pops = expected['popMessages']
        expected_deaths = expected['popDeathMessages']
        preset = json.load(open(os.path.join(cfg, 'spiral-pop-messages.json'), encoding='utf-8'))
        pops = preset.get('popMessages', [])
        deaths = preset.get('popDeathMessages', [])
        if pops != expected_pops:
            errors.append('spiral-pop-messages.json popMessages out of sync with normalized raw list')
        if deaths != expected_deaths:
            errors.append('spiral-pop-messages.json popDeathMessages out of sync with normalized raw list')
        if len(pops) != 22:
            errors.append(f'expected 22 pop messages, found {len(pops)}')
        if len(deaths) != 6:
            errors.append(f'expected 6 death messages, found {len(deaths)}')
        for i, m in enumerate(pops):
            check_message(m, f'spiral-pop-messages.json popMessages[{i}]', errors)
        for i, m in enumerate(deaths):
            check_message(m, f'spiral-pop-messages.json popDeathMessages[{i}]', errors)

        pop_txt = open(os.path.join(cfg, 'spiral-pop-messages.txt'), encoding='utf-8').read().strip().splitlines()
        death_txt = open(os.path.join(cfg, 'spiral-death-messages.txt'), encoding='utf-8').read().strip().splitlines()
        imp = json.load(open(os.path.join(cfg, 'Spiral-pop-messages.config.json'), encoding='utf-8'))
        if pop_txt != pops:
            errors.append('spiral-pop-messages.txt out of sync')
        if death_txt != deaths:
            errors.append('spiral-death-messages.txt out of sync')
        if imp.get('popMessages') != pops or imp.get('popDeathMessages') != deaths:
            errors.append('Spiral-pop-messages.config.json lists out of sync')
        if imp.get('popSendPop') is not True or imp.get('popSendDeath') is not True:
            errors.append('Spiral-pop-messages.config.json: pop/death send toggles must be true')
        if imp.get('popRandomMessage') is not False:
            errors.append('Spiral-pop-messages.config.json: popRandomMessage must be false for sequential rotation')
        if imp.get('antiBot') is not False:
            errors.append('Spiral-pop-messages.config.json: antiBot fix missing')
        tp = json.load(open(os.path.join(cfg, 'Spiral-targeting-fix.config.json'), encoding='utf-8'))
        if tp.get('antiBot') is not False:
            errors.append('Spiral-targeting-fix.config.json: antiBot must be false')
    except (OSError, ValueError, KeyError, TypeError) as e:
        errors.append(f'preset files: {e}')

    report = {
        'status': 'OK' if not errors else 'FAIL',
        'errors': errors,
        'native_entries': entries,
        'preloaded_pop_messages': len(pops),
        'preloaded_death_messages': len(deaths),
        'color_codes': 'removed (plain text messages)',
        'rotation_fix': 'popRandomMessage default OFF in both native copies + config override; 22 lines rotate in order',
        'targeting_fix': 'antiBot default OFF in both native copies + config override',
        'note': ('Static verification only. The current build preloads the 22-line '
                 'rotation out of box via an appended native initializer; an old '
                 'config.json can still override it, so the combined import preset '
                 'remains the fallback. A multiplayer device test is still required '
                 'to confirm real-player targeting and visible lists.'),
    }
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
        f.write('\n')
    print(json.dumps({k: report[k] for k in
        ('status', 'errors', 'preloaded_pop_messages', 'preloaded_death_messages',
         'color_codes', 'rotation_fix', 'targeting_fix')}, indent=2))
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())
