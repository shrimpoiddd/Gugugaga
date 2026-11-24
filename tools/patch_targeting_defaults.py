#!/usr/bin/env python3
"""Fix: real multiplayer players are not targetable, but the local FakePlayer is.

Reverse-engineering libReverseSigma.so found a setting whose help text reads:

    antiBot — "Detects fake server players and ignores them in the list,
               the ESP and the aura."

It is a boolean that defaults to **ON** (compiled value 1 in .data). On a
Nukkit/Geyser/proxy server, real players are routinely spawned with the same
entity metadata as the server's fake/bot players, so an aggressive antiBot
filter drops them from the player list and the auras (KillAura, GatoAuraX,
TargetHUD ...) — while the client's own FakePlayer test dummy (which it created
itself) still works fine. The client also persists bot markings, so a player
once flagged stays ignored.

This tool changes ONLY that one compiled default byte from 1 -> 0 in both native
copies, so a fresh install no longer filters real players out of the box. It is
found structurally (via the antiBot setting table entry), not by a hardcoded
address, and is fully length-preserving: the rest of the ELF is byte-identical.

An importable config override (`config/Spiral-targeting-fix.config.json`, and
`antiBot:false` in the pop-message preset) covers installs that already have a
config.json. Users can also clear previously saved bot markings in the client's
Bots panel.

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


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def _vaddr_to_off(e, v):
    for s in e.iter_segments():
        if s['p_type'] == 'PT_LOAD' and s['p_vaddr'] <= v < s['p_vaddr'] + s['p_filesz']:
            return s['p_offset'] + (v - s['p_vaddr'])
    return None


def find_antibot_slot(buf):
    """Locate the antiBot default bool's file offset via its setting-table entry.

    Returns (file_offset, value_vaddr, struct_vaddr). Raises if not found or if
    the geometry is unexpected.
    """
    e = ELFFile(io.BytesIO(buf))
    ro = e.get_section_by_name('.rodata')
    drr = e.get_section_by_name('.data.rel.ro')
    if ro is None or drr is None:
        raise ValueError('missing .rodata / .data.rel.ro')
    rob = ro.data()
    key_pos = rob.find(SETTING_KEY)
    if key_pos < 0:
        raise ValueError('antiBot key string not found in .rodata')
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
        # A real setting struct has two label pointers that decode to "Anti bot".
        labels = [cstr(q[3]), cstr(q[4])]
        if not all(labels) or not any('Anti bot' in (x or '') for x in labels):
            continue  # the flat config-key array also points to this string
        val_vaddr = q[1]
        off = _vaddr_to_off(e, val_vaddr)
        if off is None:
            continue
        hits.append((off, val_vaddr, drr['sh_addr'] + i))
    if len(hits) != 1:
        raise ValueError(f'expected exactly one antiBot setting struct, found {len(hits)}')
    return hits[0]


def rewrite(buf):
    """Return (new_bytes, report). Flips the single antiBot default byte 1 -> 0."""
    off, val_vaddr, struct_vaddr = find_antibot_slot(buf)
    if not (0 <= off < len(buf)):
        raise ValueError(f'antiBot value offset {off:#x} out of range')
    if buf[off:off + 4] != b'\x01\x00\x00\x00':
        raise ValueError(f'antiBot default at {off:#x} is {buf[off:off + 4].hex()}, expected 1')
    out = bytearray(buf)
    out[off] = 0
    new_bytes = bytes(out)
    report = {
        'setting': 'antiBot',
        'reason': 'ON by default; ignores real players in list/ESP/aura on proxy servers',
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


def verify(new_buf, original, report):
    """Return a list of errors (empty == OK)."""
    errors = []
    off = report['file_offset']
    if len(new_buf) != len(original):
        errors.append(f'size changed: {len(original)} -> {len(new_buf)}')
        return errors
    diffs = [i for i in range(len(original)) if new_buf[i] != original[i]]
    if diffs != [off]:
        errors.append(f'expected only byte {off:#x} to change, got {len(diffs)} diffs {diffs[:5]}')
    if original[off] != 1 or new_buf[off] != 0:
        errors.append(f'antiBot default not flipped: {original[off]} -> {new_buf[off]}')
    if new_buf[off:off + 4] != b'\x00\x00\x00\x00':
        errors.append('antiBot 4-byte value is not 0 after patch')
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
    print(json.dumps({'status': 'OK', **{k: report[k] for k in
        ('setting', 'file_offset', 'before', 'after', 'input_sha256', 'output_sha256')}}, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
