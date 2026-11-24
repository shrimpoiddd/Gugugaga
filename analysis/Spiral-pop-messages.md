# Spiral — preloaded "Send pop messages"

The in-game **Send pop messages** / **Pop messages** module (config keys
`popMessages` and `popDeathMessages`) is a *config-driven list*. On a fresh
install it starts empty — the ClickGUI shows the `(empty)` placeholder — and the
client reads the list from its `config.json` in the app's private data folder at
runtime. A repacked APK cannot write into that private folder, so "already has
those messages" is delivered in two parts:

1. **Preloaded in the client.** The Spiral client's module now ships with the
   rewritten message lists as its defaults (see `src/popMessages.js` and the
   `sendpopmessages` module in `src/modules.js`). Open the module and the
   messages are already there — no typing or `Add` taps. They remain fully
   editable.
2. **Preset for the in-game phone client.** One-step paste/import files so the
   same messages load into the APK's config-driven list.
3. **Built-in defaults rewritten in the APK.** Both native copies
   (`libReverseSigma.so` and the hidden `assets/assets/icu/demo.dat`) had their
   two compiled-in fallback templates rewritten to the new Spiral messages
   (in-place, length-preserving). Static-verified in
   [`Spiral-pop-verify.json`](Spiral-pop-verify.json).

## The rewritten messages

Source of truth: [`config/spiral-pop-messages.json`](../config/spiral-pop-messages.json)
(mirrored by `src/popMessages.js`; a test keeps them in sync).

- **10 pop messages** — sent when an enemy pops a totem.
- **6 death messages** — sent when an enemy dies after popping.

All are Spiral-branded, **plain text** (all color codes were removed — the
client's `$`/`§` markers did not render reliably in server chat) and use the
placeholders the client documents in its own help text:

| Placeholder | Becomes |
| --- | --- |
| `!player!` | the player who popped |
| `!pops!` | how many totems they have used |
| `!totem!` | `totem` / `totems` (auto-pluralised from `!pops!`) |
| `!clientname!` | `Spiral` |

Example: `[Spiral] !player! just popped !pops! !totem! L` →
`[Spiral] Notch just popped 3 totems L`.

## Load them into the in-game client (one step)

Use whichever matches how your client handles config:

- **Paste (simplest):** open the `Pop messages` / `Death messages` boxes in the
  module and paste the lines from
  [`config/spiral-pop-messages.txt`](../config/spiral-pop-messages.txt) and
  [`config/spiral-death-messages.txt`](../config/spiral-death-messages.txt)
  (one message per line). Then turn on *Send pop message* / *Send death message*.
- **Import preset:** [`config/Spiral-pop-messages.config.json`](../config/Spiral-pop-messages.config.json)
  contains `popMessages`, `popDeathMessages`, the `popSendPop`,
  `popSendDeath`, `popRandomMessage` toggles, and the `antiBot:false` targeting
  fix. Drop those keys into the client's `config.json` (or use its
  Profiles → Import) before launching.
- If the client writes its config to a `Gatyo`/`Spiral` folder on external
  storage, place the preset there as `config.json` on first install.

## Files

| File | Purpose |
| --- | --- |
| `src/popMessages.js` | canonical message lists + `renderMessage()` / `pickMessage()` helpers |
| `src/modules.js` | `sendpopmessages` module with both lists **preloaded** as defaults |
| `config/spiral-pop-messages.json` | canonical lists for the APK preset (source of truth) |
| `config/spiral-pop-messages.txt` | pop messages, one per line (paste-ready) |
| `config/spiral-death-messages.txt` | death messages, one per line (paste-ready) |
| `config/Spiral-pop-messages.config.json` | importable config preset with toggles + `antiBot:false` fix |
| `config/Spiral-targeting-fix.config.json` | targeting-fix preset (`antiBot:false`) |
| `tools/patch_pop_messages.py` | in-place rewrite of the two built-in default templates |
| `tools/patch_targeting_defaults.py` | flip the `antiBot` compiled default OFF in both native copies |
| `tools/verify_pop_messages.py` | static verifier: new defaults + targeting fix + preset sync |

## Verification / limits

- `npm test` — 14/14 pass, including "the module is preloaded by default",
  config round-trip, placeholder resolution, and preset-file sync.
- jsdom render check — the ClickGUI shows `10 mensajes` / `6 mensajes` in the two
  preloaded textareas on first open.
- `tools/verify_pop_messages.py` — run by the workflow against the signed APK.

**Static only:** the APK is never installed/run here, and the in-game list is
populated from `config.json` at runtime, so a device test is needed to confirm
the visible list after import. No 16 KiB-page or Android-loader runtime test.
`Gatyobase` is never overwritten.
