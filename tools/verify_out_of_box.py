#!/usr/bin/env python3
"""Static verifier for the one-file import preset + out-of-box native defaults.

Checks:
  * `Spiral-all.config.json` / `.txt` are identical flat-import JSON with the
    exact Chat suffix, PopCounter, targeting, jetpack and 22+6 message keys;
  * every pop/death line matches the canonical normalized presets exactly;
  * the raw native patch report contains the appended initializer stub in both
    native copies, with the same recomputed stub SHA and message digest;
  * the runtime-default patch report declares the required length-preserving
    changes and a final SHA equal to the patched ELF SHA.

This is static verification only. It does NOT execute the APK or prove the
ClickGUI, import flow, pop-message sending or chat-suffix layout on a device.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spiral_native_defaults import build_stub  # noqa: E402

CONFIG_JSON = 'Spiral-all.config.json'
CONFIG_TXT = 'Spiral-all.txt'
CANONICAL = 'spiral-pop-messages.json'
CHAT = 'Spiral-chat-suffix.config.json'

EXPECTED = {
    'chatModule': True,
    'chatGreenText': True,
    'chatClientSuffix': True,
    'chatFancy': False,
    'chatFakeName': False,
    'chatPrefixTag': False,
    'chatPrefixUpper': False,
    'chatPrefixLower': False,
    'chatPrefixNums': False,
    'chatSuffixTag': True,
    'chatSuffixUpper': True,
    'chatSuffixLower': True,
    'chatSuffixNums': True,
    'chatPrefixLength': 1,
    'chatSuffixLength': 12,
    'chatFakeNameValue': '',
    'chatClientName': 'Spiral',
    'chatCustomBefore': False,
    'chatCustomAfter': False,
    'chatCustomRandom': False,
    'chatBeforePhrases': [],
    'chatAfterPhrases': [],
    'popCounter': True,
    'popCountSelf': False,
    'popCountFriends': False,
    'popSendPop': True,
    'popSendDeath': True,
    'popRandomMessage': False,
    'antiBot': False,
    'jetpack': False,
}
EXPECTED_KEYS = set(EXPECTED) | {'_about', 'popMessages', 'popDeathMessages'}


def sha256_text(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config-dir', default='config')
    ap.add_argument('--native-report', required=True,
                    help='raw native patch report from rename_apk_label.py')
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    errors = []
    root = Path(args.config_dir)
    raw_json = raw_txt = ''
    cfg = txt = None
    try:
        raw_json = (root / CONFIG_JSON).read_text(encoding='utf-8')
        cfg = json.loads(raw_json)
        raw_txt = (root / CONFIG_TXT).read_text(encoding='utf-8')
        txt = json.loads(raw_txt)
        canon = json.loads((root / CANONICAL).read_text(encoding='utf-8'))
        chat = json.loads((root / CHAT).read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError) as e:
        errors.append(f'preset files: {e}')
        canon = chat = {}

    if cfg is not None and txt is not None and txt != cfg:
        errors.append(f'{CONFIG_TXT} does not parse to the same object as {CONFIG_JSON}')
    for name, raw in ((CONFIG_JSON, raw_json), (CONFIG_TXT, raw_txt)):
        if '&gt;' in raw:
            errors.append(f'{name}: literal &gt; is forbidden')
        if '§' in raw or '$' in raw:
            errors.append(f'{name}: color-code marker found')

    if cfg is not None:
        keys = set(cfg)
        if keys != EXPECTED_KEYS:
            errors.append(f'flat import key set mismatch: missing='
                          f'{sorted(EXPECTED_KEYS - keys)} extra={sorted(keys - EXPECTED_KEYS)}')
        for key, expected in EXPECTED.items():
            got = cfg.get(key)
            if isinstance(expected, bool):
                if got is not expected:
                    errors.append(f'{key}: expected {expected!r}, got {got!r}')
            elif isinstance(expected, int):
                if not isinstance(got, int) or isinstance(got, bool) or got != expected:
                    errors.append(f'{key}: expected {expected!r}, got {got!r}')
            elif got != expected:
                errors.append(f'{key}: expected {expected!r}, got {got!r}')
        about = cfg.get('_about')
        if not isinstance(about, str) or 'Import' not in about or 'out of box' not in about.lower():
            errors.append('_about must explain the one-file import and fresh-install out-of-box defaults')
        if cfg.get('popMessages') != canon.get('popMessages'):
            errors.append('popMessages does not exactly match the canonical 22-line preset')
        if cfg.get('popDeathMessages') != canon.get('popDeathMessages'):
            errors.append('popDeathMessages does not exactly match the canonical 6-line preset')
        if len(cfg.get('popMessages') or []) != 22:
            errors.append('popMessages must contain exactly 22 lines')
        if len(cfg.get('popDeathMessages') or []) != 6:
            errors.append('popDeathMessages must contain exactly 6 lines')
        for key, value in chat.items():
            if key == '_about':
                continue
            if key not in EXPECTED:
                errors.append(f'unexpected chat key in combined preset: {key}')
            elif cfg.get(key) != value:
                errors.append(f'combined preset chat key {key} differs from standalone chat preset')

    native = {}
    try:
        native = json.loads(Path(args.native_report).read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        errors.append(f'native patch report: {e}')

    stub_checks = []
    if native:
        if len(native) != 2:
            errors.append(f'expected 2 native entries in patch report, got {len(native)}')
        all_shas = set()
        for name, rep in native.items():
            stub = rep.get('stub')
            runtime = rep.get('runtime_defaults')
            if not stub:
                errors.append(f'{name}: out-of-box stub report missing')
                continue
            if rep.get('status') != 'OK':
                errors.append(f'{name}: native patch status is {rep.get("status")!r}')
            if rep.get('stub_pages') != 1:
                errors.append(f'{name}: exactly one stub page required')
            if rep.get('string_pages') != len(rep.get('strings', [])):
                errors.append(f'{name}: string page count does not match relocated strings')
            if 'ET_DYN' not in stub.get('pointer_table', ''):
                errors.append(f'{name}: stub must use ET_DYN-safe PC-relative offsets')
            jv = stub.get('jetpack_input_vaddr')
            jo = stub.get('jetpack_input_offset')
            if (jv is None or jo is None or jv != stub.get('stub_vaddr', -1) + jo
                    or not (stub.get('stub_vaddr', 0) <= jv
                            < stub.get('stub_vaddr', 0) + stub.get('stub_size', 0))):
                errors.append(f'{name}: jetpack input stub entry is missing or outside the RX page')
            if len(stub.get('jetpack_module_replacements', [])) != 5:
                errors.append(f'{name}: jetpack descriptor rewrite list is incomplete')
            if stub.get('jetpack_axis_x_value') != 0 or stub.get('jetpack_axis_y_value') != 0x3F800000:
                errors.append(f'{name}: jetpack axis values are not full-forward (0.0, 1.0)')
            rels = stub.get('table_relative_offsets')
            if (not isinstance(rels, list) or len(rels) != 28 or
                    any(not isinstance(r, int) or not 0 <= r < stub.get('page_size', 4096)
                        for r in rels)):
                errors.append(f'{name}: stub string table is not PC-relative')
            if rep.get('new_segment', {}).get('p_flags') != 5:
                errors.append(f'{name}: appended PT_LOAD must be R+X, not W+X')
            if not runtime:
                errors.append(f'{name}: runtime default patch report missing')
            elif rep.get('patched_sha256') != runtime.get('output_sha256'):
                errors.append(f'{name}: runtime default output SHA != final native SHA')
            if runtime and runtime.get('verify_errors'):
                errors.append(f'{name}: runtime default self-verification errors')
            if runtime and runtime.get('stub_vaddr') != stub.get('stub_vaddr'):
                errors.append(f'{name}: BL target does not match stub vaddr')
            if runtime and runtime.get('jetpack_vaddr') != stub.get('jetpack_input_vaddr'):
                errors.append(f'{name}: jetpack BL target does not match jetpack stub entry')
            if runtime and runtime.get('jetpack_module', {}).get('behavior') != 'always full-forward joystick, no sprint':
                errors.append(f'{name}: runtime jetpack behavior is wrong')
            labels = {c.get('label') for c in (runtime or {}).get('changes', [])}
            needed = {'ui:Client name suffix->Chat suffix', 'ui:Client name->Suffix text',
                      'ui:Green text->> prefix', 'ui:Tag after->12 junk',
                      'chatClientName:Spiral', 'chatSuffixLength:12',
                      'popMessages:BL->stub', 'jetpack:input-BL->stub',
                      'jetpack:no-sprint'}
            if not needed <= labels:
                errors.append(f'{name}: required runtime default changes missing: '
                              f'{sorted(needed - labels)}')
            try:
                rebuilt, rebuilt_report = build_stub(stub['stub_vaddr'], args.config_dir)
                if rebuilt_report['stub_sha256'] != stub.get('stub_sha256'):
                    errors.append(f'{name}: recomputed stub SHA-256 mismatch')
                if rebuilt_report['canonical_messages_sha256'] != stub.get('canonical_messages_sha256'):
                    errors.append(f'{name}: canonical message digest mismatch')
                if rebuilt_report['pointer_table'] != stub.get('pointer_table'):
                    errors.append(f'{name}: recomputed stub pointer-table mode mismatch')
                if len(rebuilt) != stub.get('stub_size'):
                    errors.append(f'{name}: recomputed stub size mismatch')
            except Exception as e:
                errors.append(f'{name}: could not rebuild stub: {e}')
            all_shas.add(rep.get('patched_sha256'))
            stub_checks.append({
                'name': name,
                'stub_vaddr': stub.get('stub_vaddr'),
                'stub_sha256': stub.get('stub_sha256'),
                'canonical_messages_sha256': stub.get('canonical_messages_sha256'),
                'pop_messages': stub.get('pop_messages'),
                'death_messages': stub.get('death_messages'),
                'pointer_table': stub.get('pointer_table'),
                'jetpack_input_vaddr': stub.get('jetpack_input_vaddr'),
                'jetpack_behavior': 'always full-forward joystick, no sprint',
                'runtime_changes': len((runtime or {}).get('changes', [])),
            })
        if len(all_shas) != 1:
            errors.append('native entries do not have identical final SHA-256')

    samples = []
    if cfg is not None:
        suffix = cfg['chatClientName']
        for message in ('hello', 'Spiral pop test', 'GG'):
            samples.append(f'> {message} | {suffix} | A1b2C3d4E5f6')

    report = {
        'status': 'OK' if not errors else 'FAIL',
        'errors': errors,
        'one_file_preset': f'config/{CONFIG_JSON}',
        'paste_file': f'config/{CONFIG_TXT}',
        'fresh_install_import_required': False,
        'existing_config_import_fallback': True,
        'exact_layout': '> message | <custom suffix> | <12 fresh random alphanumeric chars>',
        'chat_client_name': cfg.get('chatClientName') if cfg else None,
        'junk_length': 12,
        'pop_messages': len(cfg.get('popMessages') or []) if cfg else None,
        'death_messages': len(cfg.get('popDeathMessages') or []) if cfg else None,
        'rotation': 'sequential (popRandomMessage:false)',
        'anti_bot': False,
        'jetpack_module': 'jetpack',
        'jetpack_behavior': 'always full-forward joystick, no sprint',
        'jetpack_default_enabled': False,
        'native_stub_checks': stub_checks,
        'static_samples': samples,
        'config_sha256': sha256_text(raw_json) if raw_json else None,
        'txt_sha256': sha256_text(raw_txt) if raw_txt else None,
        'verification': 'static only',
        'runtime_proof': False,
        'note': ('Checks the combined import preset and static native patch '
                 'reports only, including ET_DYN/ASLR-safe PC-relative string '
                 'tables and the jetpack Movement module. The new APK enables '
                 'the existing Chat and PopCounter gates out of box on a fresh '
                 'install and exposes "jetpack" (OFF by default) in Movement; '
                 'an existing private config.json can override compiled '
                 'defaults, so import/paste the one-file preset once in that '
                 'case. No device/runtime proof.'),
    }
    Path(args.out).write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: report[k] for k in
        ('status', 'errors', 'fresh_install_import_required',
         'existing_config_import_fallback', 'exact_layout', 'pop_messages',
         'death_messages', 'jetpack_module', 'jetpack_behavior',
         'runtime_proof')}, indent=2))
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())
