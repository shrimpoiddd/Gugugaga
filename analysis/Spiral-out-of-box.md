# Spiral out-of-box fix — quick guide

This answers: **"It's not sending those pop messages man and also I can't find the chat suffix."**

The previous `Spiral-rename` APK shipped the Chat suffix and 22-line pop rotation
only as separate import presets. The new build changes the compiled defaults of
the **existing** native Chat and PopCounter modules, so a clean install does not
need an import. It also ships one combined import preset for installs with an
old `config.json`. It also adds the `jetpack` Movement module (full-forward
joystick, no sprint flag) to both the APK and the browser preview; see
[Spiral-jetpack.md](Spiral-jetpack.md).

## 1. Install the new APK

Download `Spiral-1.21.111-b190-nukkit-dev.apk` from the
[`Spiral-rename` release](https://github.com/shrimpoiddd/Gugugaga/releases/tag/Spiral-rename).
Each CI rebuild is re-signed with a fresh key: **uninstall the old Gatyo/Spiral
APK first**, or install in a separate Android profile. Keep using a throwaway
profile; the APK still contains the original native hooking client.

## 2. Chat suffix — where it actually is

There is **no module named "Chat suffix"** and no web-port module. Open:

```text
ClickGUI → Chat, commands and utilities → Chat
```

The settings are relabelled:

| Visible label | Native key | Default now |
| --- | --- | --- |
| **Chat suffix** | `chatClientSuffix` | ON |
| **Suffix text** | `chatClientName` | `Spiral` |
| **> prefix** | `chatGreenText` | ON |
| **12 junk** | `chatSuffixTag` | ON |
| **Junk len** | `chatSuffixLength` | 12 |
| **A-Z junk** / **a-z junk** / **0-9 junk** | `chatSuffixUpper/Lower/Nums` | ON |

A non-command chat message should look like:

```text
> hello | Spiral | A1b2C3d4E5f6
```

The last part is **fresh** 12 random alphanumeric characters per message. `/`
commands are untouched. To change `Spiral`, edit **Suffix text**; avoid pipes,
`>`, `<`, `&gt;`, `$`/`§` color codes, and outer spaces.

## 3. Pop messages — already enabled

On a clean install the existing PopCounter module is ON, with:

- `popSendPop:true` and `popSendDeath:true`;
- all 22 supplied pop lines and 6 death lines preloaded in order;
- `popRandomMessage:false` (sequential rotation);
- `antiBot:false` (real multiplayer players are not filtered);
- plain text only, no color codes.

The native initializer sets the five BSS gates (`chatModule`, `chatGreenText`,
`popCounter`, `popSendPop`, `popSendDeath`) and builds the two heap-backed
`std::string` vectors before config load. It is a small stub inside
`libReverseSigma.so` / `demo.dat`, not a standalone native `.so` and not a
web-port Chat module. The separate `jetpack` module is documented in
[Spiral-jetpack.md](Spiral-jetpack.md).

## 4. If you already had a `config.json`

An existing private `config.json` can override compiled defaults. Import one
file once:

- [`Spiral-all.config.json`](../config/Spiral-all.config.json)
- [`Spiral-all.txt`](../config/Spiral-all.txt) — same JSON as plain text

Use **Profiles → Import** (or merge the flat top-level keys into the client's
private `config.json`). This single preset includes Chat suffix, PopCounter,
targeting, `jetpack:false`, and all 22/6 messages. The standalone Chat-only,
pop-only and optional `Spiral-jetpack.*` (`jetpack:true`) presets remain
attached for reference.

## 5. Movement → `jetpack`

The APK and browser preview both expose **ClickGUI → Movement → `jetpack`**.
It forces the joystick fully forward while ON, with **no sprint flag**, and is
OFF by default. The APK reuses the existing `alwaysSprinting` descriptor/BSS
gate, NOPs its sprint call, and routes the Android input handler through a
PC-relative axis stub. Full details and the optional `jetpack:true` preset are
in [Spiral-jetpack.md](Spiral-jetpack.md).

## 6. Why the first out-of-box build could auto-close

`libReverseSigma.so` is `ET_DYN`, so Android loads it with an ASLR load bias.
The first out-of-box stub stored absolute virtual addresses in its appended
string table. That page has no dynamic relocations, so those pointers would
become invalid once the library was relocated — a concrete startup-crash cause.
The corrected build stores **PC-relative offsets** from each table entry to its
string and verifies that no absolute vaddr qwords remain. Use the latest
`Spiral-rename` asset, not the earlier `130fb8b3…` build.

## 7. What is and is not proven

Static verifiers rebuild the native initializer, check both ELF copies, check
the combined/dedicated presets against the canonical 22/6 lists, standalone
Chat preset and `jetpack` keys, confirm the appended PT_LOAD is R+X (not W+X),
and reject absolute string-table pointers. See
[`Spiral-out-of-box-verify.json`](Spiral-out-of-box-verify.json) and
[`Spiral-rename-verification.md`](Spiral-rename-verification.md).

**Static only.** The APK was not launched, installed, or tested against a real
server here. There is no device/runtime proof of ClickGUI visibility, import
flow, pop-message sending, chat-suffix behavior, or `jetpack` movement/axis
direction. If the new build still does
not send pop messages or show the labels on your device, capture a device log;
that would be a runtime issue beyond these static checks.
