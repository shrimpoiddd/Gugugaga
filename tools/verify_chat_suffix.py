#!/usr/bin/env python3
"""Static verifier for the Spiral APK chat-suffix config preset.

The user chose an APK preset for the *existing* native Chat module. No web-port
module and no new native module are introduced. The current build also enables
these compiled defaults out of box on a clean install; the preset remains the
override/fallback for installs with an existing config.json. Static
reverse-engineering of the AArch64 client shows this exact composition order:

    chatGreenText      -> "> " at the very start
    chatClientSuffix   -> " | " + chatClientName
    chatSuffixTag      -> " | " + freshly generated random tag
    chatFancy          -> disabled, so no Unicode small-caps substitution
    custom phrases     -> disabled and lists empty, so no extra words

The random tag generator builds its alphabet from A-Z, a-z and 0-9 (all three
chatSuffix* class toggles ON), uses the configured chatSuffixLength, and is
called once per non-command chat message. This verifier checks the preset,
mirrors the two `.txt`/`.json` files, and renders sample layouts. It does NOT
run the APK; device/runtime behavior still needs an import and in-game test.
"""
import argparse
import hashlib
import json
import os
import re
import secrets
import sys


ALNUM = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
JUNK_LENGTH = 12
CONFIG_NAME = 'Spiral-chat-suffix.config.json'
TXT_NAME = 'Spiral-chat-suffix.txt'

# Flat top-level keys, matching the native save/load format used by the other
# Spiral presets. `_about` is documentation and is ignored by the client.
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
    'chatSuffixLength': JUNK_LENGTH,
    'chatFakeNameValue': '',
    'chatCustomBefore': False,
    'chatCustomAfter': False,
    'chatCustomRandom': False,
    'chatBeforePhrases': [],
    'chatAfterPhrases': [],
}
EXPECTED_KEYS = set(EXPECTED) | {'_about', 'chatClientName'}

NATIVE_EVIDENCE = {
    'format': 'flat top-level config.json keys',
    'green_text': {
        'key': 'chatGreenText',
        'value_ptr': '0x697f24',
        'literal': '> ',
        'literal_vaddr': '0x55001',
        'prepend_code': '0x2f8d54-0x2f8d9c',
        'help': 'Adds "> " at the start of the message.',
    },
    'client_suffix': {
        'key': 'chatClientSuffix',
        'value_ptr': '0x551dd8',
        'separator': ' | ',
        'separator_vaddr': '0x6c704',
        'custom_text_key': 'chatClientName',
        'custom_text_bss': '0x697f50',
        'append_code': '0x2f89cc-0x2f8ac4',
        'help': 'Adds " | Gatyo" (or your own name) at the end of the message.',
    },
    'random_tag': {
        'key': 'chatSuffixTag',
        'value_ptr': '0x551de4',
        'length_key': 'chatSuffixLength',
        'length_ptr': '0x551df8',
        'class_keys': ['chatSuffixUpper', 'chatSuffixLower', 'chatSuffixNums'],
        'generator': '0x383ee8',
        'alphabet_vaddrs': ['0x825b8', '0x5944d', '0x3ea2a'],
        'append_code': '0x2f8ac4-0x2f8b28',
        'help': 'Adds random characters after the message.',
    },
    'config_io': {
        'save': '0x29a8bc-0x29a954',
        'load': '0x2aab58-0x2aabec',
        'string_type': 'nlohmann JSON string type 3',
    },
    'excluded_features': {
        'chatFancy': 'Unicode small-caps substitution at 0x2f8b2c',
        'chatPrefixTag': 'would add an extra " | <tag> | " before the message',
        'chatCustomBefore/After/Random': 'would add spaces and phrase-list words',
        'chatFakeName': 'would replace the author name',
    },
    'out_of_box_defaults': {
        'stub': 'appended initializer inside the existing client (no new native module)',
        'bss_gates': ['chatModule 0x697f20', 'chatGreenText 0x697f24',
                      'popCounter 0x697fa8', 'popSendPop 0x697fb4',
                      'popSendDeath 0x697fb8'],
        'compiled_values': ['chatClientName=Spiral', 'chatSuffixLength=12',
                            'popRandomMessage=false', 'antiBot=false'],
        'pointer_table': 'PC-relative offsets (ET_DYN/ASLR safe; no absolute vaddr qwords)',
        'combined_preset': 'config/Spiral-all.config.json',
        'clean_install_import_required': False,
        'existing_config_import_fallback': True,
    },
}


def sha256_text(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def fresh_junk(length=JUNK_LENGTH):
    return ''.join(secrets.choice(ALNUM) for _ in range(length))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config-dir', default='config')
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    errors = []
    config_path = os.path.join(args.config_dir, CONFIG_NAME)
    txt_path = os.path.join(args.config_dir, TXT_NAME)
    config_raw = txt_raw = ''
    config = txt = None

    try:
        config_raw = open(config_path, encoding='utf-8').read()
        config = json.loads(config_raw)
        txt_raw = open(txt_path, encoding='utf-8').read()
        txt = json.loads(txt_raw)
    except (OSError, ValueError, TypeError) as e:
        errors.append(f'preset files: {e}')

    if config is not None and txt is not None and txt != config:
        errors.append(f'{TXT_NAME} does not parse to the same object as {CONFIG_NAME}')
    for name, raw in ((CONFIG_NAME, config_raw), (TXT_NAME, txt_raw)):
        if '&gt;' in raw:
            errors.append(f'{name}: literal &gt; is forbidden; the prefix is a decoded >')
        if '§' in raw or '$' in raw:
            errors.append(f'{name}: color-code marker found')

    if config is not None:
        keys = set(config)
        if keys != EXPECTED_KEYS:
            missing = sorted(EXPECTED_KEYS - keys)
            extra = sorted(keys - EXPECTED_KEYS)
            errors.append(f'flat config key set mismatch: missing={missing} extra={extra}')
        for key, expected in EXPECTED.items():
            got = config.get(key)
            if isinstance(expected, bool):
                if got is not expected:
                    errors.append(f'{key}: expected {expected!r}, got {got!r}')
            elif isinstance(expected, int):
                if not isinstance(got, int) or isinstance(got, bool) or got != expected:
                    errors.append(f'{key}: expected {expected!r}, got {got!r}')
            elif got != expected:
                errors.append(f'{key}: expected {expected!r}, got {got!r}')

        suffix = config.get('chatClientName')
        if not isinstance(suffix, str) or not suffix.strip():
            errors.append('chatClientName must be a non-empty user-customizable string')
            suffix = ''
        else:
            if suffix != suffix.strip():
                errors.append('chatClientName must not have leading/trailing spaces')
            for forbidden in ('|', '>', '<', '&gt;', '$', '§', '\n', '\r'):
                if forbidden in suffix:
                    errors.append(f'chatClientName must not contain {forbidden!r} (it would break the two-pipe layout)')

        about = config.get('_about')
        if not isinstance(about, str) or 'chatClientName' not in about or 'Import' not in about:
            errors.append('_about must explain how to change chatClientName and import the preset')

    # Static layout samples: fresh random alphanumeric junk for each message.
    layout_re = re.compile(
        r'^> (?P<message>.+?) \| ' + re.escape(suffix if config else '') +
        r' \| (?P<junk>[A-Za-z0-9]{' + str(JUNK_LENGTH) + r'})$'
    )
    samples = []
    junk_samples = []
    for message in ('hello', 'Spiral pop test', 'GG'):
        junk = fresh_junk()
        junk_samples.append(junk)
        line = f'> {message} | {suffix if config else ""} | {junk}'
        m = layout_re.fullmatch(line)
        if not m or m.group('message') != message or m.group('junk') != junk:
            errors.append(f'layout check failed: {line!r}')
        samples.append(line)
    if len(set(junk_samples)) < 2:
        errors.append('random junk samples were not fresh/distinct')

    report = {
        'status': 'OK' if not errors else 'FAIL',
        'errors': errors,
        'target': 'apk_preset',
        'module': 'existing native Chat module only (no new compiled native module, no web-port module)',
        'layout': '> message | <custom suffix> | <12 fresh random alphanumeric chars>',
        'decoded_gt_prefix': True,
        'separators': [' | ', ' | '],
        'custom_suffix_key': 'chatClientName',
        'custom_suffix': suffix if config else None,
        'customizable': True,
        'junk_length': JUNK_LENGTH,
        'junk_alphabet': ALNUM,
        'fresh_junk_per_message': 'native chatSuffixTag generator is called once per non-command chat message',
        'commands_untouched': True,
        'duplicate_guard_note': ('The native client skips the client-name suffix if the message '
                                 'already ends with exactly that suffix; avoid such suffixes.'),
        'static_samples': samples,
        'native_evidence': NATIVE_EVIDENCE,
        'config_sha256': sha256_text(config_raw) if config_raw else None,
        'txt_sha256': sha256_text(txt_raw) if txt_raw else None,
        'combined_preset': 'config/Spiral-all.config.json',
        'clean_install_import_required': False,
        'existing_config_import_fallback': True,
        'verification': 'static only',
        'runtime_proof': False,
        'note': ('Checks the import preset and static reverse-engineering evidence only. '
                 'The new APK enables compiled defaults out of box on a clean install; '
                 'the native stub uses ET_DYN/ASLR-safe PC-relative offsets. An existing '
                 'config.json can override them, so import/paste the combined preset '
                 'once in that case. Send a non-command chat message on a device to '
                 'confirm the visible layout, custom suffix and fresh 12-char junk. '
                 'No runtime/device proof is claimed.'),
    }
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
        f.write('\n')
    print(json.dumps({k: report[k] for k in
        ('status', 'errors', 'layout', 'custom_suffix', 'junk_length',
         'fresh_junk_per_message', 'static_samples', 'runtime_proof')}, indent=2))
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())
