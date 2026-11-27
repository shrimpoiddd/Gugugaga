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
    ap.add_argument('--native-report', required=True)
    ap.add_argument('--native-verify-report', required=True)
    ap.add_argument('--pop-verify-report', help='optional preloaded pop-message verifier JSON')
    ap.add_argument('--chat-suffix-verify-report', help='optional chat-suffix preset verifier JSON')
    ap.add_argument('--out-of-box-verify-report',
                    help='optional combined import + compiled-default verifier JSON')
    ap.add_argument('--release-url', required=True)
    ap.add_argument('--run-url', required=True)
    ap.add_argument('--readme', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    patch = json.load(open(args.patch_report, encoding='utf-8'))
    verify = json.load(open(args.verify_report, encoding='utf-8'))
    native_reports = json.load(open(args.native_report, encoding='utf-8'))
    native_verify = json.load(open(args.native_verify_report, encoding='utf-8'))
    pop_verify = (json.load(open(args.pop_verify_report, encoding='utf-8'))
                  if args.pop_verify_report and os.path.exists(args.pop_verify_report) else None)
    chat_verify = (json.load(open(args.chat_suffix_verify_report, encoding='utf-8'))
                   if args.chat_suffix_verify_report and os.path.exists(args.chat_suffix_verify_report) else None)
    out_of_box_verify = (json.load(open(args.out_of_box_verify_report, encoding='utf-8'))
                         if args.out_of_box_verify_report and os.path.exists(args.out_of_box_verify_report) else None)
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
    native_first = next(iter(native_reports.values())) if native_reports else {}
    native_strings = native_first.get('strings', [])
    native_summary = patch.get('native_patch', [])
    native_entry = native_verify.get('entries', [{}])[0] if native_verify.get('entries') else {}
    key_examples = [
        'HUD watermark client name `gatyo` → `Spiral` (the `v… · b190` version/build '
        'format strings are untouched)',
        '`Gatyo | Minecraft 1.21.111 (…)` → `Spiral | Minecraft 1.21.111 (…)` (ClickGUI window title)',
        '`Welcome to Gatyo` / `Bienvenido a Gatyo` → `Welcome to Spiral` / `Bienvenido a Spiral`',
        '`GATYO` → `SPIRAL`; welcome-screen intro paragraphs → `Spiral is a client …`; '
        'welcome chat banners `§l§d[Gatyo]§r …` → `§l§d[Spiral]§r …`',
    ]

    md = []
    A = md.append
    A('# Spiral rebrand (launcher + in-game) — verification')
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
    A(f'- In-game visible branding: **{len(native_strings)}** strings renamed to `{expected}` too.')
    if out_of_box_verify and out_of_box_verify.get('status') == 'OK':
        A('- **Out of box on a fresh install:** the existing native Chat and PopCounter '
          'gates are ON, the chat suffix is `Spiral` with 12 fresh random alphanumeric '
          'chars, and all 22 pop + 6 death messages are preloaded. No import is required '
          'for a clean install. If an old private `config.json` overrides the compiled '
          'defaults, use the attached `Spiral-all.config.json` / `.txt` one-file import; '
          'see [Spiral-out-of-box.md](Spiral-out-of-box.md).')
        A('- **Movement → `jetpack`:** forces the joystick fully forward while enabled, '
          'with no sprint flag. OFF by default; see [Spiral-jetpack.md](Spiral-jetpack.md). '
          'Optional `Spiral-jetpack.config.json` / `.txt` (`jetpack:true`) presets are attached.')
    elif chat_verify and chat_verify.get('status') == 'OK':
        A('- Importable chat-suffix preset: `Spiral-chat-suffix.config.json` and '
          '`Spiral-chat-suffix.txt` are attached to this release; see '
          '[Spiral-chat-suffix.md](Spiral-chat-suffix.md).')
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
    for name in native_reports:
        s = next((x for x in native_summary if x['name'] == name), {})
        A(f'- `{name}`: {s.get("strings_redirected", "?")} visible branding strings '
          f'renamed, {s.get("code_references_redirected", "?")} ADRP+ADD references and '
          f'{s.get("pointers_redirected", "?")} `.data.rel.ro` pointers redirected into a new '
          f'read-only/executable ELF segment at `{hex(s.get("new_segment_vaddr", 0))}` '
          f'({s.get("appended_pages", "?")} appended 4 KiB pages).')
    oob = patch.get('out_of_box_defaults', {})
    if oob.get('status') == 'OK':
        A(f'- Out-of-box defaults: enabled in {len(oob.get("entries", []))} native copies '
          f'at stub `{hex(next((s.get("stub_vaddr") or 0 for s in native_summary), 0))}`; '
          'Chat/PopCounter BSS gates ON, `chatClientName:"Spiral"`, '
          '`chatSuffixLength:12`, and 22+6 heap-backed message vectors built before '
          'config load. ClickGUI labels renamed to `Chat suffix`, `Suffix text`, '
          '`> prefix`, `12 junk`, `Junk len` and the three junk-class toggles.')
    A(f'- Old signature files removed: `{", ".join(patch["removed_signature_files"])}`.')
    A(f'- APK was `zipalign -p 4`-ed and re-signed with a fresh `CN=Spiral` key. '
      f'`apksigner` verified **{scheme_summary}** for the declared minSdk 26. {v1_note}')
    A('')
    A('### In-game visible strings')
    A('')
    A('The HUD watermark, ClickGUI window title and welcome/intro text are drawn by the '
      'injected `libReverseSigma.so` (the APK also hides a byte-identical copy at '
      '`assets/assets/icu/demo.dat`). Both copies were patched identically. Examples:')
    A('')
    for x in key_examples:
        A(f'- {x}')
    A('')
    A(f'`Spiral` is one byte longer than `Gatyo`, so strings could not be overwritten in place '
      f'without overflowing into the next string. Each selected string was copied into its own '
      f'new page in an appended read-only/executable `PT_LOAD` segment; every code reference was redirected '
      f'by rewriting only the `ADD` immediate to `ADD xD, xN, #k, LSL #12` (the `ADRP` is left '
      f'intact, so all other strings on that page keep working), and every absolute 64-bit '
      f'pointer in `.data.rel.ro` was repointed. The old bytes were scrubbed with same-length '
      f'text. The ELF was validated with `readelf` and an independent Capstone/pyelftools scan: '
      f'**{native_entry.get("code_refs_to_new_strings", "?")}** code references and '
      f'**{native_entry.get("pointers_to_new_strings", "?")}** pointers reach the new strings, '
      f'and **{native_entry.get("code_refs_to_old_strings", "?")}** code references / '
      f'**{native_entry.get("pointers_to_old_strings", "?")}** pointers still target old ones.')
    A('')
    A('<details><summary>All renamed display strings</summary>')
    A('')
    A('| Before | After |')
    A('| --- | --- |')
    for it in native_strings:
        before = it['old'].replace('|', '\\|').replace('\n', ' / ')
        after = it['new'].replace('|', '\\|').replace('\n', ' / ')
        A(f'| `{before}` | `{after}` |')
    A('')
    A('</details>')
    A('')
    pop = patch.get('pop_message_patch', {})
    rfix = patch.get('rotation_fix', {})
    if pop.get('status') == 'OK':
        A('### 22-line pop-message rotation ("Send pop messages")')
        A('')
        A('The in-game `Pop messages` / `Death messages` lists are ordinarily config-driven. '
          'This build now constructs both vectors from an appended native initializer stub, '
          'so a fresh install has the full 22+6 rotation **out of box**. An existing private '
          '`config.json` can still override those lists; the attached `Spiral-all.config.json` '
          'one-file import restores them in that case.')
        A('')
        A(f'- `{pop.get("preloaded_pop_messages", "?")}` supplied D4C-style pop messages '
          f'(normalized) and `{pop.get("preloaded_death_messages", "?")}` unchanged death '
          'messages, shipped as `config/spiral-pop-messages.json`, the two `.txt` paste files, '
          'and `config/Spiral-pop-messages.config.json`.')
        A('- Only legacy syntax was changed: `@{name}`/`@name` → `!player!`, '
          '`#{count}`/`{count}` → `!pops!`, and `{junk}` plus its orphan pipes were removed. '
          'Jokes, names, tags, literal "totems"/"totem" words and spacing are otherwise kept.')
        A('- **Sequential rotation:** the compiled `popRandomMessage` default was flipped '
          f'**{rfix.get("before", "?")} → {rfix.get("after", "?")}** in both native copies '
          f'({", ".join(rfix.get("entries", []))}), and the importable preset sets it to '
          '`false`. The client\'s own help says "When off, they\'re used in order", so the '
          '22 lines rotate 1 → 22 → 1 instead of being chosen randomly.')
        A('- Placeholders: `!player!`, `!pops!`, `!totem!`, `!clientname!`. **Plain text** — '
          'color markers were removed because they did not render reliably in server chat.')
        for a in pop.get('rewritten_defaults', []):
            A(f'- Fixed-size built-in fallback rewritten in both native copies: '
              f'`{a["before"]}` → `{a["after"]}` (in-place, length-preserving, offset '
              f'`{hex(a["offset"])}`). The 22-line rotation itself lives in the config presets.')
        A('')
    tfix = patch.get('targeting_fix', {})
    if tfix.get('status') == 'OK':
        A('### Fix: real multiplayer players not targetable')
        A('')
        A('Symptom: auras/target selection worked on the local **FakePlayer** test dummy but '
          'not on real players in multiplayer. The client ships an `antiBot` setting '
          '("Detects fake server players and ignores them in the list, the ESP and the aura") '
          'that defaults to **ON**; on Nukkit/Geyser/proxy servers real players are commonly '
          'misclassified, so they get filtered out of the player list and the auras.')
        A('')
        A(f'- Flipped the compiled `antiBot` default **{tfix.get("before")} → '
          f'{tfix.get("after")}** (one byte, in place) in both native copies '
          f'({", ".join(tfix.get("entries", []))}).')
        A('- Shipped `config/Spiral-targeting-fix.config.json` and `antiBot:false` in the '
          'pop-message preset for installs that already have a `config.json`.')
        A('- Users who previously flagged players as bots should also clear those markings '
          'in the client Bots panel (bot markings are persisted).')
        A('')
        A('> Static fix only: the APK is not run here. A multiplayer device test is still '
          'required to confirm real-player targeting.')
        A('')
    if chat_verify and chat_verify.get('status') == 'OK':
        A('### User-customizable chat suffix (existing native Chat module)')
        A('')
        A("The new build turns on the APK's existing native Chat module **out of box** on a "
          "clean install: `chatModule`, `chatGreenText`, `chatClientSuffix`, `chatSuffixTag`, "
          "the three junk-character toggles, `chatClientName:\"Spiral\"` and "
          "`chatSuffixLength:12`. The ClickGUI labels were rewritten to **Chat suffix**, "
          "**Suffix text**, **> prefix**, **12 junk**, **Junk len**, **A-Z junk**, "
          "**a-z junk** and **0-9 junk** so the settings are findable. No separate "
          "\"Chat suffix\" module exists; open **Chat, commands and utilities → Chat**.")
        A('')
        A('This is **not** a web-port module and **not** a newly compiled native module; '
          'it is a small initializer stub inside the existing client plus length-preserving '
          'compiled-default/UI-label rewrites. No private `config.json` is baked into the APK. '
          'An existing `config.json` can still override the defaults; import the combined '
          '`Spiral-all.config.json` once in that case.')
        A('')
        A(f'- Layout: `{chat_verify.get("layout", "?")}`. The prefix is a decoded `>` '
          '(`chatGreenText`), not literal `&gt;`; both `|` separators and the custom '
          'suffix come from `chatClientSuffix` / `chatClientName` and `chatSuffixTag`.')
        A(f'- Custom suffix: `{chat_verify.get("custom_suffix", "?")}` — edit '
          '`chatClientName` in the preset to change it. Junk: '
          f'`{chat_verify.get("junk_length", "?")}` fresh random alphanumeric characters '
          'per non-command message.')
        A('- Preset files: `Spiral-chat-suffix.config.json` / `.txt` (Chat only) and '
          '`Spiral-all.config.json` / `.txt` (Chat + PopCounter + targeting + all 22/6 '
          'messages); all are attached to the release.')
        A('- Static verifier: `tools/verify_chat_suffix.py`, '
          '`tools/verify_out_of_box.py` and `tests/chatsuffix.test.js` / '
          '`tests/outofbox.test.js`. The presets disable Chat features that would add '
          'extra words, extra pipes, small-caps substitutions, fake names or commands.')
        for sample in chat_verify.get('static_samples', []):
            A(f'- Sample: `{sample}`')
        A('')
        A('> Static verification only: send a non-command chat message on a device to '
          'confirm the visible layout. No runtime/device proof is claimed here.')
        A('')
    if out_of_box_verify and out_of_box_verify.get('status') == 'OK':
        A('### One-file import + compiled-default report')
        A('')
        A(f'- Combined import verifier: **{out_of_box_verify["status"]}**, '
          f'errors: `{out_of_box_verify["errors"]}`; '
          f'`{out_of_box_verify.get("pop_messages", "?")}` pop + '
          f'`{out_of_box_verify.get("death_messages", "?")}` death messages.')
        A(f'- Clean-install import required: **{out_of_box_verify.get("fresh_install_import_required", True)}**. '
          f'Existing-config fallback: **{out_of_box_verify.get("existing_config_import_fallback", False)}** '
          '(import `Spiral-all.config.json` once if an old `config.json` overrides defaults).')
        A(f'- Native initializer verified in {len(out_of_box_verify.get("native_stub_checks", []))} '
          'ELF copies. The stub sets the BSS gates `chatModule`, `chatGreenText`, '
          '`popCounter`, `popSendPop` and `popSendDeath`; sets the `.data` '
          '`chatPrefixLength:1` / `chatSuffixLength:12` defaults; and builds heap-backed '
          '`std::string` vectors from the canonical 22+6 messages before config load.')
        A('- Movement → **`jetpack`**: forces the joystick fully forward while the module '
          'is ON, with **no sprint flag**. It is OFF by default; toggle it in '
          '**ClickGUI → Movement → jetpack**. The old `setSprinting(true)` call is '
          'removed and the Android input handler is routed to a PC-relative axis stub. '
          'See [Spiral-jetpack.md](Spiral-jetpack.md).')
        A('- The appended PT_LOAD is R+X, not W+X. The initializer calls only the existing '
          '`operator new` and `memcpy` PLT entries; the jetpack stub calls only the existing '
          '`AMotionEvent_getAxisValue` PLT. No standalone native `.so`, web-port Chat '
          'module, color-code renderer or private config file was added.')
        A('- Crash fix: the injected library is `ET_DYN`, so the stub stores '
          'PC-relative offsets to its strings instead of absolute virtual-address '
          'qwords. An earlier absolute-pointer table would be invalid after ASLR '
          'and could auto-close the app at startup; the verifier now rejects it.')
        A('')
        A('> Static verification only. No device/runtime proof of ClickGUI visibility, '
          'import flow, pop-message sending, chat-suffix behavior, or jetpack axis '
          'direction/speed is claimed here.')
        A('')
    A('## What did NOT change')
    A('')
    A(f'- **{counts["unchanged_non_signature"]:,} non-signature ZIP entries are byte-identical** '
      'to the original by CRC, uncompressed size, compression method and ZIP metadata.')
    A(f'- All {counts["patched_verified"]} intentionally patched entries were verified by CRC/size.')
    A('- DEX files, `libminecraftpe.so`, `libmaesdk.so`, all other native libraries, `res/`, '
      'resource IDs, package name and version are untouched.')
    A(f'- Package `{verify["manifest"]["package"]}`, versionName '
      f'`{verify["manifest"]["versionName"]}`, versionCode `{verify["manifest"]["versionCode"]}` unchanged.')
    A('- Deliberately preserved inside the native library: Java class names (`GatyoVideo`, …), '
      'C++ symbols, config keys and filenames (`/gatyo`, `Gatyo.json`, `gatyo_install_id`), '
      'filesystem paths and folder hints, telemetry tags, ImGui window IDs (`###GatyoMain`), '
      'and third-party `GatoClient` comparison descriptions in module tooltips. These are not '
      'the app’s own branding; rewriting them would change behaviour or mislead about real '
      'paths. Internal identifiers were never broadly replaced.')
    A('- No new compiled native Chat module, no standalone native `.so`, and no web-port '
      'chat-suffix module were added. The out-of-box behavior reuses the APK\'s existing '
      'native Chat/PopCounter modules with a small initializer stub; `jetpack` reuses the '
      'existing Movement `alwaysSprinting` descriptor and input path with a small axis '
      'stub. No private `config.json` is baked into the APK.')
    A('- The APK was never executed, installed, decompiled to source, or repackaged with apktool.')
    A('')
    A('## Verification results')
    A('')
    A(f'- Structural verifier: **{verify["status"]}**, errors: `{verify["errors"]}`')
    A(f'- In-game native-string verifier: **{native_verify["status"]}**, '
      f'errors: `{native_verify["errors"]}`')
    if pop_verify:
        A(f'- Pop-message verifier: **{pop_verify["status"]}**, '
          f'errors: `{pop_verify["errors"]}` '
          f'({pop_verify.get("preloaded_pop_messages", "?")} normalized pop + '
          f'{pop_verify.get("preloaded_death_messages", "?")} death messages, '
          f'color codes {pop_verify.get("color_codes", "removed")}; '
          'plain fallback templates present in both native copies).')
        A(f'- Sequential rotation verified: `{pop_verify.get("rotation_fix", "?")}`.')
        A(f'- Targeting fix verified: `{pop_verify.get("targeting_fix", "?")}` '
          '(antiBot default OFF in both native copies).')
    if chat_verify:
        A(f'- Chat-suffix preset verifier: **{chat_verify["status"]}**, '
          f'errors: `{chat_verify["errors"]}` '
          f'(layout `{chat_verify.get("layout", "?")}`, '
          f'`{chat_verify.get("junk_length", "?")}` fresh random alphanumeric chars, '
          f'custom suffix `{chat_verify.get("custom_suffix", "?")}`; '
          'static only, no runtime/device proof).')
    if out_of_box_verify:
        A(f'- Combined import + compiled-default verifier: '
          f'**{out_of_box_verify["status"]}**, errors: `{out_of_box_verify["errors"]}` '
          f'({out_of_box_verify.get("pop_messages", "?")} pop + '
          f'{out_of_box_verify.get("death_messages", "?")} death messages; '
          f'jetpack `{out_of_box_verify.get("jetpack_module", "?")}` / '
          f'`{out_of_box_verify.get("jetpack_behavior", "?")}`; '
          f'fresh-install import required '
          f'`{out_of_box_verify.get("fresh_install_import_required", True)}`; '
          'static only, no runtime/device proof).')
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
    A('The library was validated statically (`readelf`, pyelftools, Capstone, `unzip -t`, '
      '`apksigner`, `aapt2`); the APK was **not** launched on a device here. If your device '
      'rejects the appended ELF segment, the untouched original release remains available '
      'at `Gatyobase`.')
    A('')
    text = '\n'.join(md) + '\n'
    open(args.out, 'w', encoding='utf-8').write(text)

    # Add a stable section to analysis/README.md.
    marker = '## Spiral display-name patch'
    readme = open(args.readme, encoding='utf-8').read()
    block = (f'{marker}\n\n'
             f'- [Verification report](Spiral-rename-verification.md)\n'
             f'- [Download the re-signed Spiral APK]({args.release_url})\n'
             f'- Launcher label and visible in-game branding changed from `Gatyo`/`gato` to '
             f'`Spiral`; plain pop/death fallback templates and the '
             f'`antiBot`/`popRandomMessage` defaults were patched in both native copies. '
             f'All other entries are byte-identical.\n'
             f'- Chat suffix + pop rotation: see [Spiral-out-of-box.md]'
             f'(Spiral-out-of-box.md) and [Spiral-chat-suffix.md](Spiral-chat-suffix.md). '
             f'A clean install enables the existing native Chat/PopCounter modules out of '
             f'box; the `ET_DYN` stub uses PC-relative offsets to avoid ASLR startup '
             f'crashes. If an old `config.json` overrides them, import the attached '
             f'`Spiral-all.config.json` / `.txt` one-file preset.\n'
             f'- Movement → `jetpack`: see [Spiral-jetpack.md](Spiral-jetpack.md). '
             f'Forces the joystick fully forward while ON, no sprint flag, OFF by default; '
             f'optional `Spiral-jetpack.*` presets are attached.\n')
    if marker in readme:
        readme = re.sub(re.escape(marker) + r'.*?(?=\n## |\Z)', block.rstrip() + '\n',
                        readme, flags=re.S)
    else:
        readme = readme.rstrip() + '\n\n' + block
    open(args.readme, 'w', encoding='utf-8').write(readme)
    print('OK', args.out)


if __name__ == '__main__':
    main()
