# Spiral — real multiplayer players not targetable (fix)

**Symptom:** auras / target selection work fine on the client's own **FakePlayer**
test dummy, but **real players in multiplayer can't be targeted** (KillAura,
GatoAuraX, TargetHUD, ESP player list all behave as if nobody is there).

## What the binary shows

Static analysis of the injected `libReverseSigma.so` (and its hidden
`assets/assets/icu/demo.dat` copy) found the setting:

| Setting | Help text (verbatim) | Compiled default |
| --- | --- | --- |
| `antiBot` / "Anti bot" | "Detects fake server players and ignores them in the list, the ESP and the aura." | **ON (`1`)** |

The client also persists bot markings ("Mark as bot" / "Remove bot",
"Friends, bots and fake player", "… friends, bots, language and favorites are
kept"): a player flagged once stays ignored. The FakePlayer dummy is created by
the client itself, so it is never filtered — exactly the asymmetry you see.

On a **Nukkit / Geyser / proxy** server (this APK is a `nukkit-dev` build),
real players are spawned via the proxy with entity metadata that naive "fake
server player" heuristics frequently classify as a bot. With `antiBot` ON by
default, they get dropped from the player list and the auras. Other related
settings that exist but are *not* the targeting filter: `useGeyserCooldown`
("Syncs hits with the attack cooldown used by Geyser servers"), `allEspPlayers`,
`targetLock`, `gaxTargetMode`.

## The fix (shipped)

1. **Compiled default flipped OFF in the APK.** `tools/patch_targeting_defaults.py`
   locates the `antiBot` setting-table entry structurally (key string →
   `.data.rel.ro` struct → `.data` value pointer), then changes its single
   default byte `1 → 0` in **both** native copies. It is length-preserving:
   only that one byte differs from the original ELF. A fresh install therefore
   no longer filters real players out of the box. The same structural helper
   also flips `popRandomMessage` OFF for the sequential pop-message rotation;
   that second byte is unrelated to targeting.
2. **Config override** for installs that already have a `config.json`:
   [`config/Spiral-targeting-fix.config.json`](../config/Spiral-targeting-fix.config.json)
   (`{"antiBot": false}`) and `antiBot:false` inside the
   [`Spiral-pop-messages.config.json`](../config/Spiral-pop-messages.config.json)
   preset. Merge into `config.json` / Profiles → Import before launching.
3. **Verification:** `tools/verify_pop_messages.py` asserts byte `0` for both
   `antiBot` and `popRandomMessage` in both native copies of the signed APK, and
   that the normalized pop presets are in sync. Results in
   [`Spiral-pop-verify.json`](Spiral-pop-verify.json).

The `Gatyobase` original is never overwritten; the `Spiral-rename` asset is
refreshed with the fix.

## If it still doesn't target after this

Do these in-game (they need a device, which this workspace can't run):

- **Clear saved bot markings:** open the client's **Bots** panel and remove any
  real players that were flagged ("Remove bot" / "Quitar bot"). Those markings
  persist across sessions and override any default.
- **Check the antiBot toggle** actually reads OFF in the UI after importing the
  preset (a stale `config.json` wins over the compiled default).
- **Confirm which aura** you're testing and what the target HUD says:
  "no players in range" / "No target in range" points at player collection
  (this fix); "no entity draws from the game yet" / hits not landing points at
  attack/cooldown instead (e.g. `useGeyserCooldown`).
- Tell me the exact module (KillAura / GatoAuraX / MobAura / TargetHUD), the
  server type, and any logcat line — then I can target the specific code path.

## Limits

**Static validation only.** The APK is never installed, launched, or played
here; there is no Android device, no multiplayer server, and no runtime
instrumentation. The `antiBot` cause is inferred from the client's own help
text, default value and persisted bot markings — it is the best-supported
explanation, but it must be confirmed on-device. No binary code path (only a
compiled boolean default) was changed, so no game logic was rewritten.
