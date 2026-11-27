# Spiral — 22-line "Send pop messages" rotation

The in-game **Send pop messages** / **Pop messages** module (config keys
`popMessages` and `popDeathMessages`) is a *config-driven list*. In the original
client it started empty on a fresh install and read the list from its private
`config.json` at runtime. The new `Spiral-rename` build changes that: an
appended native initializer constructs both heap-backed `std::string` vectors
before config load, so a clean install has all 22 pop + 6 death lines **out of
box**. An existing private `config.json` can still override them. The supplied
rotation is delivered as:

1. **Canonical normalized lists.** [`config/spiral-pop-messages.json`](../config/spiral-pop-messages.json)
   is generated from the verbatim raw source
   [`config/spiral-pop-messages.raw.json`](../config/spiral-pop-messages.raw.json)
   by [`tools/normalize_pop_messages.py`](../tools/normalize_pop_messages.py).
2. **Paste/import presets for the APK.** The same lists are in
   [`config/spiral-pop-messages.txt`](../config/spiral-pop-messages.txt),
   [`config/spiral-death-messages.txt`](../config/spiral-death-messages.txt) and
   [`config/Spiral-pop-messages.config.json`](../config/Spiral-pop-messages.config.json).
   Import or paste them to populate the APK's config-driven list.
3. **Web-port defaults.** [`src/popMessages.js`](../src/popMessages.js) and the
   `sendpopmessages` module in [`src/modules.js`](../src/modules.js) preload the
   lists, so the browser port already shows them on first open. This is auxiliary
   sync; it is not proof of the APK's visible in-game list.
4. **Built-in fallbacks + compiled initializer.** Both native copies
   (`libReverseSigma.so` and the hidden `assets/assets/icu/demo.dat`) had their
   two fixed-size compiled fallback templates rewritten to plain Spiral text.
   Those short slots cannot hold the longer supplied lines; the full 22-line
   rotation is now built at startup by a small initializer stub in the existing
   client, and the presets remain as import/override files.
5. **One-file import fallback.** [`config/Spiral-all.config.json`](../config/Spiral-all.config.json)
   combines Chat suffix, PopCounter, targeting and all 22/6 messages. Import it
   once if an old `config.json` overrides the compiled out-of-box defaults.

## Exactly what changed in the supplied text

The 22 D4C-style lines are kept as supplied, with only these mechanical
conversions needed by the in-game client:

| Raw | Shipped |
| --- | --- |
| `&gt;` | `>` |
| `@{name}` / `@name` | `!player!` |
| `#{count}` / `{count}` | `!pops!` |
| `{junk}` | removed, together with orphan `|` separators left behind |

Jokes, names, tags, literal `totems`/`totem` words, `@here`, internal spacing
and the order of all 22 lines are unchanged. The six existing death messages are
kept unchanged. Every message is **plain text**; color markers were removed
because they did not render reliably in server chat.

Placeholders documented by the in-game help string:

| Placeholder | Becomes |
| --- | --- |
| `!player!` | the player who popped |
| `!pops!` | how many totems they have used |
| `!totem!` | `totem` / `totems` (auto-pluralised from `!pops!`) |
| `!clientname!` | `Spiral` |

Example: `> @here !player! lost his confidence after popping !pops! totems` →
`> @here Notch lost his confidence after popping 3 totems`.

## Rotation

`popRandomMessage` was **ON** by default; the client's own help text says
"Picks a random message from the list. When off, they're used in order."

- The compiled `popRandomMessage` default is flipped `1 → 0` in both native
  copies by [`tools/patch_targeting_defaults.py`](../tools/patch_targeting_defaults.py).
- The importable preset sets `popRandomMessage:false`.
- The web port's `pickMessage()` advances a cursor through all 22 lines in order
  before wrapping; its `Random messages` setting is OFF by default.

Result: the rotation is **line 1 → line 22 → line 1**, not random. Turn *Random
messages* back ON in-game only if you deliberately want random selection.

## Load them into the in-game client

- **Clean install:** do nothing. The new APK enables `popCounter`,
  `popSendPop`, `popSendDeath`, sets `popRandomMessage:false` / `antiBot:false`,
  and preloads all 22/6 lines before config load.
- **Existing `config.json`:** use Profiles → Import on
  [`config/Spiral-all.config.json`](../config/Spiral-all.config.json), or merge
  its flat top-level keys into the client's private `config.json`. This is the
  one-file fallback when a stale config overrides compiled defaults.
- **Manual paste (optional):** open the `Pop messages` / `Death messages` boxes
  and paste the lines from
  [`config/spiral-pop-messages.txt`](../config/spiral-pop-messages.txt) and
  [`config/spiral-death-messages.txt`](../config/spiral-death-messages.txt)
  (one message per line). Then turn on *Send pop message* / *Send death message*
  and leave *Random messages* OFF.
- **Pop-only preset:** [`config/Spiral-pop-messages.config.json`](../config/Spiral-pop-messages.config.json)
  still contains just `popMessages`, `popDeathMessages`, `popSendPop`,
  `popSendDeath`, `popRandomMessage:false`, and `antiBot:false`.

## Files

| File | Purpose |
| --- | --- |
| `config/spiral-pop-messages.raw.json` | verbatim supplied 22 lines + six death messages (edit this, then regenerate) |
| `tools/normalize_pop_messages.py` | map legacy placeholders, remove junk, generate all presets, `--check` in CI |
| `src/popMessages.js` | canonical JS lists + `renderMessage()` / `pickMessage()` helpers |
| `src/modules.js` | `sendpopmessages` module with both lists preloaded and random OFF |
| `config/spiral-pop-messages.json` | canonical normalized lists |
| `config/spiral-pop-messages.txt` | 22 pop messages, one per line (paste-ready) |
| `config/spiral-death-messages.txt` | six death messages, one per line (paste-ready) |
| `config/Spiral-pop-messages.config.json` | importable config preset with sequential rotation + `antiBot:false` |
| `config/Spiral-all.config.json` / `.txt` | one-file import: Chat suffix + PopCounter + targeting + 22/6 messages |
| `config/Spiral-targeting-fix.config.json` | separate targeting-fix preset (`antiBot:false`) |
| `tools/spiral_native_defaults.py` | builds the appended out-of-box initializer stub from the canonical 22/6 lists |
| `tools/patch_runtime_defaults.py` | length-preserving Chat/PopCounter default and ClickGUI-label rewrites |
| `tools/verify_out_of_box.py` | static verifier for the combined preset and native stub reports |
| `tools/patch_pop_messages.py` | in-place rewrite of the two fixed-size built-in fallback templates |
| `tools/patch_targeting_defaults.py` | flip `antiBot` and `popRandomMessage` compiled defaults OFF in both native copies |
| `tools/verify_pop_messages.py` | static verifier: normalized presets, fallback templates, both compiled defaults |

## Verification / limits

- `python3 tools/normalize_pop_messages.py --check` — generated files exactly
  match the normalized raw source.
- `npm test` — all tests pass, including 22/6 counts, no leftover raw tokens,
  sequential rotation, config round-trip, placeholder resolution and preset sync.
- jsdom render check — the ClickGUI shows `22 mensajes` / `6 mensajes` in the two
  preloaded web-port textareas on first open.
- `tools/verify_pop_messages.py` — run by the workflow against the signed APK;
  checks both native copies for the plain fallbacks and `antiBot` /
  `popRandomMessage` OFF, plus exact preset sync.
- `tools/verify_out_of_box.py` — rebuilds the native initializer stub from the
  canonical 22/6 lists and checks the combined preset, native patch reports,
  R+X PT_LOAD, ET_DYN-safe PC-relative string offsets and final ELF SHAs.

**Static only:** the APK is never installed/run here. A clean install should now
have the visible 22-line list and sequential rotation without an import; an old
`config.json` still needs the one-file preset. No device/runtime, 16 KiB-page or
Android-loader test is claimed. `Gatyobase` is never overwritten.
