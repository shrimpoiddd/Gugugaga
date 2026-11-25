#!/usr/bin/env python3
"""Rewrite the in-game client's built-in pop/death fallback templates to plain
Spiral text, inside both native copies of the APK.

Background (from reverse-engineering libReverseSigma.so / demo.dat):

  * The "Send pop messages" module's editable message LISTS (config keys
    ``popMessages`` / ``popDeathMessages``) live in the runtime ``config.json``
    and originally started empty. The current build also appends a small native
    initializer (see ``spiral_native_defaults.py``) that constructs both
    heap-backed vectors before config load, so a clean install has the full
    22+6 rotation out of box. The shipped ``config/`` presets remain as
    import/override fallbacks for installs with an existing config.json.
  * The client ALSO compiles in two fallback pop/death message templates — the
    exact same strings the old client's ``PopCounterModule`` used as defaults:
        "@!player! just popped !pops! !totem!"
        "@!player! just died after popping !pops! !totem!"
    Those fixed-size slots are rewritten here to plain Spiral text. The 22-line
    D4C-style rotation supplied by the user is config-driven and ships as the
    ``config/`` presets; those longer lines cannot fit these compiled slots.

The rewrite is strictly length-preserving and in place: each new string is
padded with NULs inside the original string's byte slot. The AArch64 ELF layout,
program/section headers, every ADRP+ADD reference, every pointer, and every
other byte stay untouched. No rebuild of the ELF is needed.

Placeholders mirror the in-game help text: !player!, !pops!, !totem!,
!clientname!. The rewritten messages are plain text: color codes were removed
because they did not render reliably in server chat.
"""
import argparse
import hashlib
import json
import sys


# (name, original literal, rewritten literal). New MUST be <= old length.
REPLACEMENTS = [
    {
        'key': 'popMessages built-in default',
        'old': b'@!player! just popped !pops! !totem!',                 # 36 bytes
        'new': b'[Spiral] !player!: !pops! !totem!',                     # 33 bytes (plain text, no color codes)
    },
    {
        'key': 'popDeathMessages built-in default',
        'old': b'@!player! just died after popping !pops! !totem!',      # 48 bytes
        'new': b'[Spiral] !player! died after !pops! !totem!',           # 43 bytes (plain text, no color codes)
    },
]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def rewrite(buf):
    """Return (new_bytes, report). Raises on any unexpected geometry."""
    out = bytearray(buf)
    applied = []
    for r in REPLACEMENTS:
        old, new = r['old'], r['new']
        if len(new) > len(old):
            raise ValueError(f'{r["key"]}: new string ({len(new)}) longer than old ({len(old)})')
        count = buf.count(old)
        if count != 1:
            raise ValueError(f'{r["key"]}: expected exactly one occurrence of {old!r}, found {count}')
        off = buf.find(old)
        # The byte right after the literal is its NUL terminator; leave it (and
        # every following string) exactly where it is.
        if buf[off + len(old):off + len(old) + 1] != b'\x00':
            raise ValueError(f'{r["key"]}: literal at {off:#x} is not NUL-terminated')
        slot = new + b'\x00' * (len(old) - len(new))
        out[off:off + len(old)] = slot
        applied.append({
            'key': r['key'],
            'offset': off,
            'old_len': len(old),
            'new_len': len(new),
            'before': old.decode('ascii'),
            'after': new.decode('ascii'),
        })
    new_bytes = bytes(out)
    report = {
        'input_size': len(buf),
        'input_sha256': sha256(buf),
        'output_size': len(new_bytes),
        'output_sha256': sha256(new_bytes),
        'replacements': applied,
        'preloaded_pop_messages': 22,   # config/spiral-pop-messages.json
        'preloaded_death_messages': 6,
        'rotation': 'sequential (popRandomMessage:false)',
        'color_codes': 'removed (plain text messages)',
        'note': ('Length-preserving in-place rewrite of the two built-in fallback '
                 'templates. The full 22-line D4C-style pop rotation and six death '
                 'messages are now also built out of box by the appended native '
                 'initializer; config/ presets remain import/override fallbacks.'),
    }
    return new_bytes, report


def verify(new_buf, original, report):
    """Return a list of errors (empty == OK)."""
    errors = []
    if len(new_buf) != len(original):
        errors.append(f'size changed: {len(original)} -> {len(new_buf)}')
        return errors
    # Only the two declared byte slots may differ.
    allowed = set()
    for a in report['replacements']:
        for i in range(a['offset'], a['offset'] + a['old_len']):
            allowed.add(i)
    diffs = [i for i in range(len(original)) if new_buf[i] != original[i]]
    bad = [i for i in diffs if i not in allowed]
    if bad:
        errors.append(f'{len(bad)} bytes changed outside the declared slots (first at {bad[0]:#x})')
    for a in report['replacements']:
        off = a['offset']
        if new_buf[off:off + a['new_len']] != a['after'].encode('ascii'):
            errors.append(f'{a["key"]}: rewritten string missing at {off:#x}')
        if new_buf[off + a['new_len']:off + a['old_len'] + 1].strip(b'\x00'):
            errors.append(f'{a["key"]}: slot padding is not NUL')
        if original.count(a['before'].encode('ascii')) != 1:
            errors.append(f'{a["key"]}: original literal count != 1')
    # Old literals must be fully gone from the output.
    for r in REPLACEMENTS:
        if r['old'] in new_buf:
            errors.append(f'old literal still present: {r["old"]!r}')
    # Both rewritten defaults must be present.
    for r in REPLACEMENTS:
        if r['new'] not in new_buf:
            errors.append(f'new literal missing: {r["new"]!r}')
    return errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('elf_in')
    ap.add_argument('elf_out')
    ap.add_argument('--report', required=True)
    args = ap.parse_args()
    buf = open(args.elf_in, 'rb').read()
    out, report = rewrite(buf)
    errors = verify(out, buf, report)
    report['verify_errors'] = errors
    with open(args.report, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
        f.write('\n')
    if errors:
        print(json.dumps({'status': 'FAIL', 'errors': errors}, indent=2))
        return 1
    with open(args.elf_out, 'wb') as f:
        f.write(out)
    print(json.dumps({
        'status': 'OK',
        'input_sha256': report['input_sha256'],
        'output_sha256': report['output_sha256'],
        'replacements': [{'key': a['key'], 'after': a['after']} for a in report['replacements']],
    }, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
