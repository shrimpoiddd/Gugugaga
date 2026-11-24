#!/usr/bin/env python3
"""Generate the canonical Spiral pop-message presets from the user's raw lines.

`config/spiral-pop-messages.raw.json` keeps the supplied D4C-style wording
verbatim (including the legacy placeholder syntax). This tool does only the
mechanical conversions needed by the in-game client:

  * `&gt;` -> `>`
  * `@{name}` / `@name` -> `!player!`
  * `#{count}` / `{count}` -> `!pops!`
  * remove `{junk}` and the orphan pipe separators left behind by it

It keeps the jokes, names, tags, literal "totem"/"totems" words and internal
spacing intact. No color markers are introduced. The six death messages are
kept as they are. Run with `--check` in CI to ensure the generated files are
in sync with the raw source.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DEFAULT = ROOT / 'config' / 'spiral-pop-messages.raw.json'
OUT_DEFAULT = ROOT / 'config'

RAW_TOKENS = ('&gt;', '@{name}', '@name', '#{count}', '{count}', '{junk}')
FORBIDDEN_LITERALS = ('$', '\u00a7')
JUNK_INTERIOR = re.compile(r'\{junk\}\s*\|\s*')
JUNK_TRAILING = re.compile(r'\s*\|\s*\{junk\}\s*$')
ORPHAN_TRAILING_PIPE = re.compile(r'\s*\|\s*$')
STANDALONE_JUNK = re.compile(r'\s*\{junk\}\s*')


def normalize_message(text):
    """Return one plain-text in-game message, preserving its wording."""
    if not isinstance(text, str):
        raise ValueError(f'message is not a string: {text!r}')
    s = html.unescape(text)
    # The longer forms must come first: #{count} contains {count}.
    s = s.replace('@{name}', '!player!').replace('@name', '!player!')
    s = s.replace('#{count}', '!pops!').replace('{count}', '!pops!')
    # Remove junk plus one adjacent separator, but retain meaningful separators
    # such as "| Wonder Of You" and the original spacing before them.
    s = JUNK_INTERIOR.sub('', s)       # "... | {junk} | Spiral" -> "... | Spiral"
    s = JUNK_TRAILING.sub('', s)       # "... | Spiral | {junk}" -> "... | Spiral"
    s = STANDALONE_JUNK.sub('', s)
    s = ORPHAN_TRAILING_PIPE.sub('', s)
    s = s.rstrip()
    for token in RAW_TOKENS:
        if token in s:
            raise ValueError(f'raw token {token!r} still in normalized message: {s!r}')
    if '{' in s or '}' in s:
        raise ValueError(f'unexpected brace token in normalized message: {s!r}')
    if any(mark in s for mark in FORBIDDEN_LITERALS):
        raise ValueError(f'color marker in normalized message: {s!r}')
    if not s:
        raise ValueError('normalized message is empty')
    return s


def normalize_lists(raw):
    """Return {'clientName', 'popMessages', 'popDeathMessages'} from raw JSON."""
    if not isinstance(raw, dict):
        raise ValueError('raw pop-message JSON must be an object')
    if raw.get('clientName') != 'Spiral':
        raise ValueError("raw clientName must be 'Spiral'")
    pops = raw.get('popMessages')
    deaths = raw.get('popDeathMessages')
    if not isinstance(pops, list) or not isinstance(deaths, list):
        raise ValueError('raw popMessages / popDeathMessages must be lists')
    if len(pops) != 22:
        raise ValueError(f'expected 22 raw pop messages, found {len(pops)}')
    if len(deaths) != 6:
        raise ValueError(f'expected 6 raw death messages, found {len(deaths)}')
    pops = [normalize_message(m) for m in pops]
    deaths = [normalize_message(m) for m in deaths]
    for m in pops + deaths:
        if '!player!' not in m or '!pops!' not in m:
            raise ValueError(f'missing resolved name/count placeholder: {m!r}')
    return {
        'clientName': 'Spiral',
        'popMessages': pops,
        'popDeathMessages': deaths,
    }


def build_outputs(raw_path: Path, out_dir: Path):
    """Return {output_path: exact_file_text} for all generated presets."""
    raw = json.loads(raw_path.read_text(encoding='utf-8'))
    lists = normalize_lists(raw)

    canonical = {
        '_about': ('Normalized D4C-style Spiral pop-message rotation supplied by the user. '
                   'Generated from config/spiral-pop-messages.raw.json by '
                   'tools/normalize_pop_messages.py; edit the raw file and rerun.'),
        'clientName': 'Spiral',
        'rotation': 'sequential (popRandomMessage:false)',
        'popMessages': lists['popMessages'],
        'popDeathMessages': lists['popDeathMessages'],
    }
    importable = {
        '_about': ('Importable config preset for the in-game Spiral client: 22 supplied '
                   'D4C-style pop messages rotate in order (popRandomMessage:false), '
                   'plain text, with the targeting fix (antiBot:false).'),
        'popMessages': lists['popMessages'],
        'popDeathMessages': lists['popDeathMessages'],
        'popSendPop': True,
        'popSendDeath': True,
        'popRandomMessage': False,
        'antiBot': False,
    }

    def js(name, obj):
        return json.dumps(obj, ensure_ascii=False, indent=2) + '\n'

    return {
        out_dir / 'spiral-pop-messages.json': js('spiral-pop-messages.json', canonical),
        out_dir / 'spiral-pop-messages.txt': '\n'.join(lists['popMessages']) + '\n',
        out_dir / 'spiral-death-messages.txt': '\n'.join(lists['popDeathMessages']) + '\n',
        out_dir / 'Spiral-pop-messages.config.json': js('Spiral-pop-messages.config.json', importable),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--raw', type=Path, default=RAW_DEFAULT)
    ap.add_argument('--out-dir', type=Path, default=OUT_DEFAULT)
    ap.add_argument('--check', action='store_true',
                    help='fail if generated presets are missing or out of sync')
    args = ap.parse_args()
    out_dir = args.out_dir.resolve()
    expected = build_outputs(args.raw.resolve(), out_dir)
    if args.check:
        bad = []
        for path, text in expected.items():
            actual = path.read_text(encoding='utf-8') if path.exists() else None
            if actual != text:
                bad.append(str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path))
        if bad:
            print('FAIL out-of-sync generated files: ' + ', '.join(bad))
            return 1
        print('OK generated pop presets are in sync (22 pop + 6 death, sequential rotation)')
        return 0
    out_dir.mkdir(parents=True, exist_ok=True)
    for path, text in expected.items():
        path.write_text(text, encoding='utf-8')
    print(f'OK wrote {len(expected)} preset files to {out_dir} (22 pop + 6 death, sequential rotation)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
