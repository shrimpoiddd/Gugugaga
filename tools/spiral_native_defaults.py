#!/usr/bin/env python3
"""Build and apply the small out-of-box native-default initializer stub.

The user's runtime complaint was that the released APK shipped the Chat suffix
and 22-line pop rotation only as separate import presets. This module adds a
small AArch64 initializer that runs from the existing client's global
constructor, before config load, and:

  * turns ON the existing native Chat / Green text / PopCounter / Send pop /
    Send death BSS gates;
  * sets chatSuffixLength:12 / chatPrefixLength:1 compiled defaults;
  * heap-allocates the 22 pop + 6 death message vectors with real
    libc++ std::string objects (long-string layout), so no static BSS bytes
    need to be invented;
  * uses PC-relative data offsets, NOT absolute virtual addresses, because the
    injected library is ET_DYN and receives an ASLR load bias at runtime;
  * exposes a "jetpack" Movement module by renaming the existing
    "alwaysSprinting" descriptor, removing its setSprinting(true) call, and
    routing the Android input handler through an axis-override stub that
    forces full forward (x=0.0, y=1.0) while ON, with no sprint flag;
  * leaves the existing native Chat/PopCounter modules and handlers in place.

It does NOT add a new standalone native .so or a color-code renderer. It is
static reverse-engineering plus code stubs inside the existing native client:
the APK is never executed here, so runtime/device behavior is still unproven.

Requires keystone-engine (assembler) and capstone (verification). The CI
workflow installs both.
"""
import hashlib
import json
import os
import struct
from pathlib import Path

from keystone import Ks, KS_ARCH_ARM64, KS_MODE_LITTLE_ENDIAN
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from capstone.arm64 import ARM64_OP_IMM

PAGE = 0x1000
NOP = bytes.fromhex('1f2003d5')
POP_VECTOR_VADDR = 0x697FC0
DEATH_VECTOR_VADDR = 0x697FD8
ZNWM_PLT = 0x51FD60          # operator new(size_t)
MEMCPY_PLT = 0x51FD00        # memcpy(dest, src, n)

# Jetpack ("always full forward, no sprint") native patch constants. The
# module reuses the existing "alwaysSprinting" ClickGUI descriptor and BSS
# gate at 0x697bb0; that gate is renamed to jetpack in-place. The old
# setSprinting(true) call is NOPed, and the Android input-event handler is
# routed to a small PC-relative stub that forces the scroll/axis fields to
# (x=0.0, y=1.0) while the module is ON. No sprint flag is set.
JETPACK_GATE_VADDR = 0x697BB0
JETPACK_INPUT_HANDLER_VADDR = 0x204F0C
JETPACK_INPUT_EXIT_VADDR = 0x204FD0
JETPACK_INPUT_PATCH_SIZE = 0x30
JETPACK_NO_SPRINT_START = 0x33C820
JETPACK_NO_SPRINT_END = 0x33C848
JETPACK_AXIS_X_FIELD = 0xE50
JETPACK_AXIS_Y_FIELD = 0xE54
JETPACK_GET_AXIS_PLT = 0x51FD80
JETPACK_AXIS_X_VALUE = 0x00000000   # 0.0f
JETPACK_AXIS_Y_VALUE = 0x3F800000   # 1.0f (full forward on axis 10)

# In-place, NUL-padded .rodata rewrites for the existing Movement-category
# module descriptor. Keeping the same string slots means no new relocations.
JETPACK_MODULE_REPLACEMENTS = (
    ('alwaysSprinting', 'jetpack'),
    ('Correr siempre', 'jetpack'),
    ('Always sprint', 'jetpack'),
    ('Mantiene el sprint activo sin tocar el botón de correr.',
     'Joystick siempre al frente, sin correr.'),
    ('Keeps you sprinting without holding the sprint button.',
     'Forces joystick fully forward; no sprint.'),
)

# Exact .rodata UI labels rewritten by patch_runtime_defaults.py so the Chat
# suffix is discoverable by name instead of only being called "Client name".
UI_LABEL_REPLACEMENTS = (
    ('Client name suffix', 'Chat suffix'),
    ('Nombre del cliente al final', 'Chat suffix'),
    ('Client name', 'Suffix text'),
    ('Nombre del cliente', 'Suffix text'),
    ('Green text', '> prefix'),
    ('Texto verde', '> prefix'),
    ('Tag after', '12 junk'),
    ('Etiqueta después', '12 junk'),
    ('Tag length', 'Junk len'),
    ('Largo de la etiqueta', 'Junk len'),
    ('Uppercase (after)', 'A-Z junk'),
    ('Mayúsculas (después)', 'A-Z junk'),
    ('Lowercase (after)', 'a-z junk'),
    ('Minúsculas (después)', 'a-z junk'),
    ('Numbers (after)', '0-9 junk'),
    ('Números (después)', '0-9 junk'),
)

# chatClientName SSO initializer: "Gatyo" -> "Spiral".
# Old bytes at 0x4a0ce4..0x4a0d13, new bytes write a 6-char short string.
INIT_OLD = bytes.fromhex(
    'a10f00f021403d9148018052e9288c5228000039e80d8052892eaf72'
    'e00314aae20313aa291000b828500078e0fb0194'
)
INIT_NEW = bytes.fromhex(
    'a10f00f021403d9188018052690a8e5228000039288c8d52294dae72'
    'e00314aae20313aa291000b8285000b8e0fb0194'
)


def _code_template(pop_off, death_off):
    return f'''
start:
  sub sp, sp, #0x20
  stp x29, x30, [sp, #0x10]
  stp x19, x20, [sp, #0x0]
  add x29, sp, #0x10
  adr x19, start

  // Existing native BSS module gates, ON out of box.
  adrp x0, 0x697000
  mov w1, #1
  strb w1, [x0, #0xf20]      // chatModule
  strb w1, [x0, #0xf24]      // chatGreenText
  strb w1, [x0, #0xfa8]      // popCounter
  strb w1, [x0, #0xfb4]      // popSendPop
  strb w1, [x0, #0xfb8]      // popSendDeath

  // Compiled integer defaults in file-backed .data.
  adrp x0, 0x551000
  mov w1, #1
  str w1, [x0, #0xdf4]       // chatPrefixLength
  mov w1, #12
  str w1, [x0, #0xdf8]       // chatSuffixLength

  // Build popMessages vector.
  adrp x0, 0x697000
  add x0, x0, #0xfc0
  add x1, x19, #{pop_off}
  mov w2, #22
  bl build_vector

  // Build popDeathMessages vector.
  adrp x0, 0x697000
  add x0, x0, #0xfd8
  add x1, x19, #{death_off}
  mov w2, #6
  bl build_vector

  ldp x19, x20, [sp, #0x0]
  ldp x29, x30, [sp, #0x10]
  add sp, sp, #0x20
  ret

// x0=vector*, x1=table*, w2=count. Table entries: PC-relative offset from
// the table entry to its string + byte length. No absolute vaddrs are stored:
// the ELF is ET_DYN, so an ASLR load bias would make raw pointers crash.
// Allocates count*24 bytes and constructs long libc++ std::string objects:
//   +0 ((length|7)+1)|1, +8 size, +16 heap char buffer. This mirrors the
//   native std::string copy helper at 0x27be60 (csinc + orr), so the existing
//   handlers can use it. All canonical messages are longer than 22 bytes.
build_vector:
  sub sp, sp, #0x80
  stp x29, x30, [sp, #0x70]
  stp x19, x20, [sp, #0x60]
  stp x21, x22, [sp, #0x50]
  stp x23, x24, [sp, #0x40]
  stp x25, x26, [sp, #0x30]
  stp x27, x28, [sp, #0x20]
  add x29, sp, #0x70
  mov x19, x0
  mov x20, x1
  mov w21, w2
  mov w0, #24
  mul w0, w21, w0
  bl #{ZNWM_PLT:#x}
  mov x22, x0               // array base
  mov x23, x22              // current std::string object
  mov x24, x20              // current table entry
  mov w25, #0               // i
loop:
  cmp w25, w21
  b.ge done
  ldr x26, [x24]            // PC-relative offset to string
  ldr x27, [x24, #8]        // byte length
  add x26, x26, x24         // runtime string pointer (table entry + offset)
  orr x28, x27, #7          // size | 7
  add x28, x28, #1           // native csinc: (size | 7) + 1
  mov x0, x28
  bl #{ZNWM_PLT:#x}         // char buffer
  mov x20, x0
  mov x0, x20
  mov x1, x26
  mov x2, x27
  bl #{MEMCPY_PLT:#x}
  add x0, x20, x27
  strb wzr, [x0]            // NUL terminator
  orr x28, x28, #1          // long-string capacity flag
  str x28, [x23]
  str x27, [x23, #8]
  str x20, [x23, #16]
  add x23, x23, #24
  add x24, x24, #16
  add w25, w25, #1
  b loop
done:
  str x22, [x19]
  mov w0, #24
  mul w0, w21, w0
  add x28, x22, x0
  str x28, [x19, #8]
  str x28, [x19, #16]
  ldp x27, x28, [sp, #0x20]
  ldp x25, x26, [sp, #0x30]
  ldp x23, x24, [sp, #0x40]
  ldp x21, x22, [sp, #0x50]
  ldp x19, x20, [sp, #0x60]
  ldp x29, x30, [sp, #0x70]
  add sp, sp, #0x80
  ret
'''


def _jetpack_template():
    """PC-relative replacement for the Android SCROLL input-event branch."""
    return f'''
jetpack_input:
  sub sp, sp, #0x20
  stp x29, x30, [sp, #0x10]
  stp x19, x20, [sp, #0x0]
  add x29, sp, #0x10
  adrp x8, 0x697000
  ldrb w8, [x8, #0xbb0]      // jetpack BSS gate (was alwaysSprinting)
  cmp w8, #1
  b.ne jetpack_original
  str wzr, [x20, #{JETPACK_AXIS_X_FIELD}]          // axis 9 = 0.0f
  mov w8, #{JETPACK_AXIS_Y_VALUE:#x}
  str w8, [x20, #{JETPACK_AXIS_Y_FIELD}]           // axis 10 = 1.0f, full forward
  mov w0, #1
  b jetpack_done
jetpack_original:
  mov x0, x21
  mov w1, #9
  mov x2, x19
  bl #{JETPACK_GET_AXIS_PLT:#x}
  str s0, [x20, #{JETPACK_AXIS_X_FIELD}]
  mov x0, x21
  mov w1, #0xa
  mov x2, x19
  bl #{JETPACK_GET_AXIS_PLT:#x}
  str s0, [x20, #{JETPACK_AXIS_Y_FIELD}]
  mov w0, #1
jetpack_done:
  ldp x19, x20, [sp, #0x0]
  ldp x29, x30, [sp, #0x10]
  add sp, sp, #0x20
  ret
'''


def _align_up(x, a):
    return (x + a - 1) & ~(a - 1)


def _load_messages(config_dir):
    cfg = json.loads((Path(config_dir) / 'spiral-pop-messages.json').read_text(encoding='utf-8'))
    pop = cfg['popMessages']
    death = cfg['popDeathMessages']
    if len(pop) != 22 or len(death) != 6:
        raise ValueError(f'expected 22 pop + 6 death messages, got {len(pop)}/{len(death)}')
    for s in pop + death:
        if not isinstance(s, str) or '\x00' in s or '&gt;' in s or '§' in s or '$' in s:
            raise ValueError(f'invalid canonical message: {s!r}')
    return pop, death


def build_stub(stub_vaddr, config_dir):
    """Return (stub_page_bytes, report) for one RX page at stub_vaddr."""
    pop, death = _load_messages(config_dir)
    ks = Ks(KS_ARCH_ARM64, KS_MODE_LITTLE_ENDIAN)
    md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
    md.detail = True

    # Three passes: (1) learn the size of the out-of-box initializer, (2)
    # assemble the jetpack input stub at its aligned offset, (3) recompute the
    # data-table offsets and assemble the initializer with final immediates.
    first, _ = ks.asm(_code_template(0x100, 0x260), addr=stub_vaddr)
    jetpack_offset = _align_up(len(first), 0x10)
    jetpack_code = bytes(ks.asm(_jetpack_template(), addr=stub_vaddr + jetpack_offset)[0])
    code_size = _align_up(jetpack_offset + len(jetpack_code), 0x100)
    data_off = code_size
    pop_off = data_off
    death_off = pop_off + 22 * 16
    strings_off = _align_up(death_off + 6 * 16, 0x10)
    for name, off in (('pop_table', pop_off), ('death_table', death_off), ('strings', strings_off)):
        if off > 0xfff:
            raise ValueError(f'{name} offset {off:#x} exceeds AArch64 ADD immediate range')
    code1, count = ks.asm(_code_template(pop_off, death_off), addr=stub_vaddr)
    code1 = bytes(code1)
    if len(code1) > jetpack_offset:
        raise ValueError(f'initializer outgrew jetpack slot: {len(code1)} > {jetpack_offset}')
    pad_bytes = jetpack_offset - len(code1)
    if pad_bytes % 4:
        raise ValueError(f'jetpack slot is not instruction-aligned: {pad_bytes}')
    code = code1 + NOP * (pad_bytes // 4) + jetpack_code
    if len(code) > code_size:
        raise ValueError(f'code grew during final pass: {len(code)} > {code_size}')

    page = bytearray(PAGE)
    page[:len(code)] = code

    # String blob and PC-relative offset/length tables. The ELF is ET_DYN:
    # absolute vaddr qwords would not be relocated in the appended PT_LOAD and
    # would become invalid after ASLR. Each entry stores (string_off -
    # table_entry_off), which stays correct at any load bias.
    blob = bytearray()
    offsets = []
    for s in pop + death:
        raw = s.encode('utf-8') + b'\x00'
        offsets.append(strings_off + len(blob))
        blob += raw
    if strings_off + len(blob) > PAGE:
        raise ValueError(f'stub data exceeds one page: {strings_off + len(blob):#x}')
    page[strings_off:strings_off + len(blob)] = blob
    relative_offsets = []
    for i, (s, off) in enumerate(zip(pop + death, offsets)):
        table_off = pop_off + i * 16 if i < 22 else death_off + (i - 22) * 16
        rel = off - table_off
        if not 0 <= rel < PAGE:
            raise ValueError(f'string table relative offset out of page: {rel:#x}')
        relative_offsets.append(rel)
        entry = struct.pack('<QQ', rel, len(s.encode('utf-8')))
        page[table_off:table_off + 16] = entry

    # Static disassembly sanity: adr start, the two build_vector calls and the
    # PLT calls must all be present with in-range targets.
    insns = list(md.disasm(code, stub_vaddr))
    if not any(i.mnemonic == 'adr' and i.operands[1].type == ARM64_OP_IMM
               and i.operands[1].imm == stub_vaddr for i in insns[:6]):
        raise ValueError('stub base ADR did not resolve to stub_vaddr')
    bl_targets = [i.operands[0].imm for i in insns
                  if i.mnemonic == 'bl' and i.operands[0].type == ARM64_OP_IMM]
    if ZNWM_PLT not in bl_targets or MEMCPY_PLT not in bl_targets:
        raise ValueError('stub is missing operator new / memcpy PLT calls')
    if not any(stub_vaddr <= t < stub_vaddr + PAGE for t in bl_targets):
        raise ValueError('stub build_vector branch did not resolve inside the stub page')
    jetpack_vaddr = stub_vaddr + jetpack_offset
    jetpack_insns = list(md.disasm(jetpack_code, jetpack_vaddr))
    jetpack_bl_targets = [i.operands[0].imm for i in jetpack_insns
                          if i.mnemonic == 'bl' and i.operands[0].type == ARM64_OP_IMM]
    if JETPACK_GET_AXIS_PLT not in jetpack_bl_targets:
        raise ValueError('jetpack stub is missing AMotionEvent_getAxisValue PLT calls')
    if not any(i.mnemonic == 'adrp' and i.operands[1].type == ARM64_OP_IMM
               and i.operands[1].imm == 0x697000 for i in jetpack_insns):
        raise ValueError('jetpack stub ADRP does not resolve the BSS gate page')
    if not any(i.mnemonic == 'ldrb' and '#0xbb0' in i.op_str for i in jetpack_insns):
        raise ValueError('jetpack stub does not read the 0x697bb0 gate')
    if not any(i.mnemonic == 'str' and 'wzr' in i.op_str
               and f'#0x{JETPACK_AXIS_X_FIELD:x}' in i.op_str for i in jetpack_insns):
        raise ValueError('jetpack stub does not zero the x-axis field')
    if not any(i.mnemonic == 'str' and f'#0x{JETPACK_AXIS_Y_FIELD:x}' in i.op_str
               for i in jetpack_insns):
        raise ValueError('jetpack stub does not write the full-forward y-axis field')

    report = {
        'kind': 'out_of_box_native_defaults_stub',
        'stub_vaddr': stub_vaddr,
        'page_size': PAGE,
        'code_size': len(code),
        'code_size_aligned': code_size,
        'data_offset': data_off,
        'pop_table_offset': pop_off,
        'death_table_offset': death_off,
        'strings_offset': strings_off,
        'pop_messages': len(pop),
        'death_messages': len(death),
        'canonical_messages_sha256': hashlib.sha256(json.dumps(
            {'popMessages': pop, 'popDeathMessages': death},
            separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest(),
        'message_lengths': [len(s.encode('utf-8')) for s in pop + death],
        'libcxx_long_string_layout': '+0 ((size|7)+1)|1, +8 size, +16 heap char buffer',
        'pointer_table': 'PC-relative offsets from each table entry (ET_DYN/ASLR safe)',
        'string_offsets': offsets,
        'table_relative_offsets': relative_offsets,
        'jetpack_input_offset': jetpack_offset,
        'jetpack_input_vaddr': stub_vaddr + jetpack_offset,
        'jetpack_gate_vaddr': JETPACK_GATE_VADDR,
        'jetpack_axis_x_field': JETPACK_AXIS_X_FIELD,
        'jetpack_axis_y_field': JETPACK_AXIS_Y_FIELD,
        'jetpack_axis_x_value': JETPACK_AXIS_X_VALUE,
        'jetpack_axis_y_value': JETPACK_AXIS_Y_VALUE,
        'jetpack_get_axis_plt': JETPACK_GET_AXIS_PLT,
        'jetpack_module_replacements': [
            dict(before=a, after=b) for a, b in JETPACK_MODULE_REPLACEMENTS
        ],
        'jetpack_no_sprint': {
            'start_vaddr': JETPACK_NO_SPRINT_START,
            'end_vaddr': JETPACK_NO_SPRINT_END,
        },
        'pop_vector_vaddr': POP_VECTOR_VADDR,
        'death_vector_vaddr': DEATH_VECTOR_VADDR,
        'operator_new_plt': ZNWM_PLT,
        'memcpy_plt': MEMCPY_PLT,
        'ui_label_replacements': [dict(before=a, after=b) for a, b in UI_LABEL_REPLACEMENTS],
        'chat_client_name_initializer': {
            'vaddr': 0x4A0CE4,
            'old_hex': INIT_OLD.hex(),
            'new_hex': INIT_NEW.hex(),
            'sso_string': 'Spiral',
        },
        'stub_sha256': hashlib.sha256(bytes(page)).hexdigest(),
        'verification': 'static only',
        'runtime_proof': False,
        'note': ('The out-of-box initializer is called from the existing global '
                 'constructor, uses PC-relative offsets for its string table, and '
                 'calls operator new / memcpy to build heap-backed std::string '
                 'vectors. The jetpack input stub is called from the existing '
                 'Android input handler and forces axis (0.0, 1.0) while the '
                 'renamed BSS gate is ON; the old setSprinting(true) call is '
                 'removed. No absolute virtual-address qwords are stored in the '
                 'ET_DYN appended segment. No device execution, import/UI test, '
                 'or runtime proof is performed.'),
    }
    return bytes(page), report


def encode_bl(call_vaddr, target_vaddr):
    """Encode AArch64 BL target_vaddr at call_vaddr (little-endian bytes)."""
    delta = target_vaddr - call_vaddr
    if delta & 3 or not -(1 << 27) <= delta < (1 << 27):
        raise ValueError(f'BL target out of range: {delta:#x}')
    return struct.pack('<I', 0x94000000 | ((delta >> 2) & 0x03ffffff))


def encode_b(call_vaddr, target_vaddr):
    """Encode an unconditional AArch64 B target_vaddr at call_vaddr."""
    delta = target_vaddr - call_vaddr
    if delta & 3 or not -(1 << 27) <= delta < (1 << 27):
        raise ValueError(f'B target out of range: {delta:#x}')
    return struct.pack('<I', 0x14000000 | ((delta >> 2) & 0x03ffffff))


def main():
    # Small self-test used by local validation; not used by CI directly.
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--vaddr', type=lambda x: int(x, 0), default=0x6DF000)
    ap.add_argument('--config-dir', default='config')
    ap.add_argument('--out')
    args = ap.parse_args()
    page, report = build_stub(args.vaddr, args.config_dir)
    print(json.dumps(report, indent=2))
    if args.out:
        Path(args.out).write_bytes(page)


if __name__ == '__main__':
    main()
