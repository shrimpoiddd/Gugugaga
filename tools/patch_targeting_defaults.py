#!/usr/bin/env python3
"""Flip two compiled boolean defaults OFF in the injected AArch64 client.

Structural reverse-engineering of `libReverseSigma.so` / `demo.dat` found two
setting-table entries whose compiled defaults are ON (`1` in `.data`):

  * `antiBot` — help: "Detects fake server players and ignores them in the list,
    the ESP and the aura." ON by default; on Nukkit/Geyser/proxy servers real
    players can be misclassified and filtered out of the player list/aura,
    while the client's own FakePlayer dummy still works. Turned OFF for the
    targeting fix.
  * `popRandomMessage` — help: "Picks a random message from the list. When off,
    they're used in order." ON by default; turned OFF so the 22 supplied
    D4C-style pop messages rotate sequentially instead of being picked at
    random.

Each default is located structurally (key string -> `.data.rel.ro` setting
entry -> `.data` value pointer), not by a hardcoded address. The patch changes
exactly one byte (`1 -> 0`) per setting in both native copies and is fully
length-preserving; the rest of the ELF is byte-identical.

Importable config overrides (`config/Spiral-targeting-fix.config.json`,
`antiBot:false` and `popRandomMessage:false` in the pop-message preset) cover
installs that already have a `config.json`. Users can also clear previously
saved bot markings in the client's Bots panel.

Requires pyelftools (installed by the workflow). Static-only: the APK is never
executed here; a device test in multiplayer is still needed.
"""
import argparse
import hashlib
import io
import json
import struct
import sys

from elftools.elf.elffile import ELFFile

SETTING_KEY = b'antiBot\x00'
ROTATION_KEY = b'popRandomMessage\x00'


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def _vaddr_to_off(e, v):
    for s in e.iter_segments():
        if s['p_type'] == 'PT_LOAD' and s['p_vaddr'] <= v < s['p_vaddr'] + s['p_filesz']:
            return s['p_offset'] + (v - s['p_vaddr'])
    return None


def find_setting_slot(buf, key_bytes, label):
    """Locate a boolean setting's `.data` value via its setting-table entry.

    Returns (file_offset, value_vaddr, struct_vaddr). Raises if not exactly one
    structurally valid entry is found.
    """
    e = ELFFile(io.BytesIO(buf))
    ro = e.get_section_by_name('.rodata')
    drr = e.get_section_by_name('.data.rel.ro')
    if ro is None or drr is None:
        raise ValueError('missing .rodata / .data.rel.ro')
    rob = ro.data()
    key_pos = rob.find(key_bytes)
    if key_pos < 0:
        raise ValueError(f'{key_bytes!r} key string not found in .rodata')
    key_vaddr = ro['sh_addr'] + key_pos

    def cstr(v):
        if v is None:
            return None
        off = _vaddr_to_off(e, v)
        if off is None or off >= len(buf):
            return None
        end = buf.find(b'\x00', off, min(off + 200, len(buf)))
        return buf[off:end].decode('utf-8', 'replace') if end > 0 else None

    d = drr.data()
    hits = []
    for i in range(0, len(d) - 56, 8):
        if struct.unpack_from('<Q', d, i)[0] != key_vaddr:
            continue
        q = [struct.unpack_from('<Q', d, i + 8 * j)[0] for j in range(7)]
        if q[2] not in range(1, 9):
            continue
        labels = [cstr(q[3]), cstr(q[4])]
        if not all(labels) or not any(label.lower() in (x or '').lower() for x in labels):
            continue  # the flat config-key array also points to this string
        val_vaddr = q[1]
        off = _vaddr_to_off(e, val_vaddr)
        if off is None:
            continue
        hits.append((off, val_vaddr, drr['sh_addr'] + i))
    if len(hits) != 1:
        name = key_bytes.rstrip(b'\x00').decode('ascii')
        raise ValueError(f'expected exactly one {name!r} setting struct, found {len(hits)}')
    return hits[0]


def find_antibot_slot(buf):
    """Backwards-compatible wrapper for the targeting verifier."""
    return find_setting_slot(buf, SETTING_KEY, 'Anti bot')


def find_pop_random_slot(buf):
    """Locate the `popRandomMessage` default bool's file offset."""
    return find_setting_slot(buf, ROTATION_KEY, 'Random messages')


def rewrite_setting(buf, key_bytes, label, reason):
    """Return (new_bytes, report) after flipping one compiled default 1 -> 0."""
    off, val_vaddr, struct_vaddr = find_setting_slot(buf, key_bytes, label)
    if not (0 <= off < len(buf)):
        raise ValueError(f'value offset {off:#x} out of range')
    if buf[off:off + 4] != b'\x01\x00\x00\x00':
        raise ValueError(f'default at {off:#x} is {buf[off:off + 4].hex()}, expected 1')
    out = bytearray(buf)
    out[off] = 0
    new_bytes = bytes(out)
    report = {
        'setting': key_bytes.rstrip(b'\x00').decode('ascii'),
        'reason': reason,
        'struct_vaddr': struct_vaddr,
        'value_vaddr': val_vaddr,
        'file_offset': off,
        'before': 1,
        'after': 0,
        'input_size': len(buf),
        'input_sha256': sha256(buf),
        'output_size': len(new_bytes),
        'output_sha256': sha256(new_bytes),
        'note': 'Single-byte, length-preserving in-place default change. Static only.',
    }
    return new_bytes, report


def rewrite(buf):
    """Flip `antiBot` OFF for real-player targeting."""
    return rewrite_setting(
        buf, SETTING_KEY, 'Anti bot',
        'ON by default; ignores real players in list/ESP/aura on proxy servers',
    )


def rewrite_rotation(buf):
    """Flip `popRandomMessage` OFF for sequential pop-message rotation."""
    return rewrite_setting(
        buf, ROTATION_KEY, 'Random messages',
        'ON by default; picks a random message instead of rotating the list in order',
    )


def verify_setting(new_buf, original, report):
    """Return a list of errors (empty == OK)."""
    errors = []
    off = report['file_offset']
    name = report['setting']
    if len(new_buf) != len(original):
        errors.append(f'size changed: {len(original)} -> {len(new_buf)}')
        return errors
    diffs = [i for i in range(len(original)) if new_buf[i] != original[i]]
    if diffs != [off]:
        errors.append(f'expected only byte {off:#x} to change, got {len(diffs)} diffs {diffs[:5]}')
    if original[off] != 1 or new_buf[off] != 0:
        errors.append(f'{name} default not flipped: {original[off]} -> {new_buf[off]}')
    if new_buf[off:off + 4] != b'\x00\x00\x00\x00':
        errors.append(f'{name} 4-byte value is not 0 after patch')
    return errors


def verify(new_buf, original, report):
    """Backwards-compatible wrapper for the antiBot patch verifier."""
    return verify_setting(new_buf, original, report)


def verify_rotation(new_buf, original, report):
    """Verifier for the popRandomMessage patch."""
    return verify_setting(new_buf, original, report)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('elf_in')
    ap.add_argument('elf_out')
    ap.add_argument('--report', required=True)
    ap.add_argument('--setting', choices=('antiBot', 'popRandomMessage'), default='antiBot')
    args = ap.parse_args()
    buf = open(args.elf_in, 'rb').read()
    if args.setting == 'antiBot':
        out, report = rewrite(buf)
        errors = verify(out, buf, report)
    else:
        out, report = rewrite_rotation(buf)
        errors = verify_rotation(out, buf, report)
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
        **{k: report[k] for k in
           ('setting', 'file_offset', 'before', 'after', 'input_sha256', 'output_sha256')},
    }, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
