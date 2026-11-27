# Chat suffix + pop messages — out of box and one-file import

**Scope:** the user chose the **APK**, not a web-port module and not a new native
module. The latest `Spiral-rename` build reuses the existing native Chat and
PopCounter modules in `libReverseSigma.so` / `assets/assets/icu/demo.dat`. A
small initializer stub inside that existing client turns the gates ON and
preloads the 22+6 message vectors on a clean install. It adds no color-code
renderer and no private `config.json` to the APK.

## Exact visible chat layout

```text
> message | <custom suffix> | <12 fresh random alphanumeric chars>
```

- `>` is the **decoded** character produced by `chatGreenText`, not literal
  `&gt;`.
- `<custom suffix>` is the user-editable `chatClientName` string (`Spiral` by
  default).
- `<12 fresh random alphanumeric chars>` is produced by `chatSuffixTag` once per
  non-command chat message, using `A-Z`, `a-z` and `0-9`.
- Commands are left alone by the native Chat module.

Static samples from `tools/verify_chat_suffix.py`:

```text
> hello | Spiral | LHaNknlnTxUg
> Spiral pop test | Spiral | ZKNyhr0hRh26
> GG | Spiral | yx28LBzP7KNF
```

The junk strings are verifier samples; the APK generates a fresh 12-character
string for each message at runtime.

## Where to find it on a phone

There is **no separate "Chat suffix" module**. Open:

**ClickGUI → `Chat, commands and utilities` → `Chat`**

The settings were relabelled in the new build so they are discoverable:

| Old native label | New label | What it does |
| --- | --- | --- |
| `Client name suffix` | **Chat suffix** | adds the first ` | ` and the custom suffix |
| `Client name` | **Suffix text** | edit this text field to change `chatClientName` |
| `Green text` | **> prefix** | prepends decoded `> ` |
| `Tag after` | **12 junk** | adds the second ` | ` and fresh junk |
| `Tag length` | **Junk len** | set to **12** |
| `Uppercase (after)` / `Lowercase (after)` / `Numbers (after)` | **A-Z junk** / **a-z junk** / **0-9 junk** | all ON |

The compiled defaults now set `chatModule:true`, `chatGreenText:true`,
`chatClientSuffix:true`, `chatSuffixTag:true`, `chatSuffixLength:12`, the three
junk-class toggles `true`, and `chatClientName:"Spiral"`. The prefix and custom
phrase/fake-name features stay OFF. The ClickGUI help text still uses some old
internal names; the labels above are the visible ones.

For pop messages, the existing **PopCounter** module is also ON out of box, with
`popSendPop:true`, `popSendDeath:true`, `popRandomMessage:false`,
`antiBot:false`, and the full 22 pop + 6 death lines preloaded in order.

## Do I still need to import/paste?

- **Clean install / no old `config.json`: no.** The new APK enables the gates
  and builds the message vectors from the appended native initializer before
  the config loader runs. No import is required for the default behavior.
- **Install with an existing private `config.json`: yes, once.** The config
  loader can override compiled defaults. Use the attached
  [`Spiral-all.config.json`](../config/Spiral-all.config.json) /
  [`Spiral-all.txt`](../config/Spiral-all.txt) one-file preset via
  **Profiles → Import**, or merge its flat top-level keys into the client's
  private `config.json`. This single file contains the Chat suffix, PopCounter,
  targeting fix, and all 22/6 messages.
- The standalone
  [`Spiral-chat-suffix.config.json`](../config/Spiral-chat-suffix.config.json) /
  [`.txt`](../config/Spiral-chat-suffix.txt) preset remains available if you
  only want the Chat suffix settings.

To change the suffix, edit `chatClientName` in the preset or the **Suffix text**
field. Keep `chatClientSuffix:true`, `chatSuffixLength:12`, and the three junk
toggles ON. Avoid `|`, `>`, `<`, `&gt;`, `$`/`§` color codes, or outer spaces;
they would break the exact two-pipe layout. Turn `chatModule` off to disable the
whole Chat transformation.

Because each CI rebuild is re-signed with a fresh key, uninstall the previous
Spiral/Gatyo APK first or use a separate Android profile.

## Files

- [`config/Spiral-all.config.json`](../config/Spiral-all.config.json) — one-file import (Chat + PopCounter + targeting + 22/6 messages).
- [`config/Spiral-all.txt`](../config/Spiral-all.txt) — same JSON as plain text for paste/import.
- [`config/Spiral-chat-suffix.config.json`](../config/Spiral-chat-suffix.config.json) / [`.txt`](../config/Spiral-chat-suffix.txt) — Chat-only preset.
- [`config/spiral-pop-messages.json`](../config/spiral-pop-messages.json) — canonical 22+6 plain-message lists.
- [`tools/verify_chat_suffix.py`](../tools/verify_chat_suffix.py), [`tools/verify_out_of_box.py`](../tools/verify_out_of_box.py) — static verifiers.
- [`tests/chatsuffix.test.js`](../tests/chatsuffix.test.js), [`tests/outofbox.test.js`](../tests/outofbox.test.js) — JS guards against a web-port module and validate the combined preset.
- [`Spiral-out-of-box.md`](Spiral-out-of-box.md) — focused step-by-step guide.
- [`Spiral-out-of-box-verify.json`](Spiral-out-of-box-verify.json), [`Spiral-chat-suffix-verify.json`](Spiral-chat-suffix-verify.json) — machine-readable verifier outputs, refreshed by the workflow.

The combined and standalone preset files are attached to the `Spiral-rename`
release.

## Why these keys produce the layout

Static reverse-engineering of the AArch64 native library:

| Behavior | Native setting | Evidence |
| --- | --- | --- |
| Decoded `> ` at the very start | `chatGreenText:true` | Help: `Adds "> " at the start of the message.` Code at `0x2f8d54`–`0x2f8d9c` prepends the literal `'> '` at `0x55001`. |
| First separator plus suffix | `chatClientSuffix:true`, `chatClientName:"Spiral"` | Code at `0x2f89cc`–`0x2f8ac4` appends `' | '` from `0x6c704` plus the BSS `0x697f50` string. The compiled SSO initializer at `0x4a0ce4`–`0x4a0d10` was rewritten from `Gatyo` to `Spiral`. |
| Second separator plus 12 junk chars | `chatSuffixTag:true`, `chatSuffixLength:12`, upper/lower/nums `true` | Generator `0x383ee8` builds from `A-Z` (`0x825b8`), `a-z` (`0x5944d`) and `0-9` (`0x3ea2a`); append code at `0x2f8ac4`–`0x2f8b28`. `.data 0x551df8` default `8 → 12`. |
| Flat config keys | `chatClientName`, `chatSuffixLength`, … | Save `0x29a8bc`–`0x29a954`; load `0x2aab58`–`0x2aabec`. `chatClientName` is a JSON string (type 3). |
| Out-of-box gates | BSS `chatModule 0x697f20`, `chatGreenText 0x697f24`, `popCounter 0x697fa8`, `popSendPop 0x697fb4`, `popSendDeath 0x697fb8` | The appended initializer writes `1` to each gate before config load. Those addresses are BSS and cannot be patched as file-backed bytes; the stub uses real instructions instead. |
| Preloaded 22+6 vectors | BSS `popMessages 0x697fc0`, `popDeathMessages 0x697fd8` | The stub allocates `count*24` bytes with the existing `operator new` PLT and builds long libc++ `std::string` objects with `memcpy`, matching the native helper at `0x27be60`. String-table entries are PC-relative offsets, not absolute vaddrs, so the `ET_DYN` library stays valid under ASLR/load bias. |

The native client has a duplicate guard: if a message already ends with the exact
`chatClientName` suffix, it omits the client-name suffix. Choose a suffix that
does not already appear at the end of your messages.

## Verification and limits

`tools/verify_chat_suffix.py` checks the flat key set, exact toggles, custom
suffix constraints, `.json`/`.txt` mirror, absence of literal `&gt;`/color
markers, and renders the two-pipe layout with fresh random alphanumeric junk.
`tools/verify_out_of_box.py` additionally rebuilds the native initializer stub
from the canonical config, checks the combined preset against the standalone
Chat preset and canonical 22/6 lists, and verifies the native patch reports for
both ELF copies.

**All of this is static.** The APK was not launched, installed, or tested
against a real server in this environment. No device/runtime proof is claimed
for ClickGUI visibility, the import flow, pop-message sending, or the visible
chat suffix. The previous release only shipped import presets; this build adds
compiled out-of-box defaults and the one-file fallback. A later rebuild also
replaced absolute string-table pointers with PC-relative offsets after finding
they would be invalid under the `ET_DYN` library's ASLR load bias and could
auto-close the app. If it still does not behave on your device, that is a
runtime issue requiring a device log, not something the static verifiers can
prove here.
