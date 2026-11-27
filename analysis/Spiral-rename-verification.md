# Spiral rebrand (launcher + in-game) — verification

Generated 2026-11-27T13:38:08.820262+00:00 · workflow run [https://github.com/shrimpoiddd/Gugugaga/actions/runs/46008514114](https://github.com/shrimpoiddd/Gugugaga/actions/runs/46008514114).

## Deliverable

- **[Spiral-1.21.111-b190-nukkit-dev.apk](https://github.com/shrimpoiddd/Gugugaga/releases/tag/Spiral-rename)** — published as a GitHub release asset.
- SHA-256: `96aaf839a46c2d4acd419d307d2bb03d3e5d73cc288c90d3e8c8cba774fc051a`
- Size: 330,915,451 bytes (315.59 MiB)
- Original asset SHA-256: `297a216bdc6a277d01aefab1f3d392cb9bef3f225fcea91799ec1a687414814a` (matched before patching)
- Label: **Spiral** (was `Gatyo`)
- In-game visible branding: **30** strings renamed to `Spiral` too.
- **Out of box on a fresh install:** the existing native Chat and PopCounter gates are ON, the chat suffix is `Spiral` with 12 fresh random alphanumeric chars, and all 22 pop + 6 death messages are preloaded. No import is required for a clean install. If an old private `config.json` overrides the compiled defaults, use the attached `Spiral-all.config.json` / `.txt` one-file import; see [Spiral-out-of-box.md](Spiral-out-of-box.md).
- **Movement → `jetpack`:** forces the joystick fully forward while enabled, with no sprint flag. OFF by default; see [Spiral-jetpack.md](Spiral-jetpack.md). Optional `Spiral-jetpack.config.json` / `.txt` (`jetpack:true`) presets are attached.

## What changed

- `AndroidManifest.xml`: rebuilt binary-XML string pool (#63 `Gatyo`→`Spiral`). Both `<application android:label>` and the launcher `<activity android:label>` now resolve to `Spiral`.
- Manifest before: `{'application': ['Gatyo'], 'activity': ['Gatyo']}`; after: `{'application': ['Spiral'], 'activity': ['Spiral']}`.
- `resources.arsc` global string pool: **0** exact Gatyo/Gato values found, so it was left byte-identical.
- Scanned `298` binary/plain XML entries for exact label strings.
- `lib/arm64-v8a/libReverseSigma.so`: 30 visible branding strings renamed, 121 ADRP+ADD references and 16 `.data.rel.ro` pointers redirected into a new read-only/executable ELF segment at `0x6e0000` (31 appended 4 KiB pages).
- `assets/assets/icu/demo.dat`: 30 visible branding strings renamed, 121 ADRP+ADD references and 16 `.data.rel.ro` pointers redirected into a new read-only/executable ELF segment at `0x6e0000` (31 appended 4 KiB pages).
- Out-of-box defaults: enabled in 2 native copies at stub `0x6fe000`; Chat/PopCounter BSS gates ON, `chatClientName:"Spiral"`, `chatSuffixLength:12`, and 22+6 heap-backed message vectors built before config load. ClickGUI labels renamed to `Chat suffix`, `Suffix text`, `> prefix`, `12 junk`, `Junk len` and the three junk-class toggles.
- Old signature files removed: `META-INF/ANDROIDD.SF, META-INF/ANDROIDD.RSA, META-INF/MANIFEST.MF`.
- APK was `zipalign -p 4`-ed and re-signed with a fresh `CN=Spiral` key. `apksigner` verified **v2 + v3** for the declared minSdk 26. v1 signature files are present but v1 is not required/verified on Android 8+.

### In-game visible strings

The HUD watermark, ClickGUI window title and welcome/intro text are drawn by the injected `libReverseSigma.so` (the APK also hides a byte-identical copy at `assets/assets/icu/demo.dat`). Both copies were patched identically. Examples:

- HUD watermark client name `gatyo` → `Spiral` (the `v… · b190` version/build format strings are untouched)
- `Gatyo | Minecraft 1.21.111 (…)` → `Spiral | Minecraft 1.21.111 (…)` (ClickGUI window title)
- `Welcome to Gatyo` / `Bienvenido a Gatyo` → `Welcome to Spiral` / `Bienvenido a Spiral`
- `GATYO` → `SPIRAL`; welcome-screen intro paragraphs → `Spiral is a client …`; welcome chat banners `§l§d[Gatyo]§r …` → `§l§d[Spiral]§r …`

`Spiral` is one byte longer than `Gatyo`, so strings could not be overwritten in place without overflowing into the next string. Each selected string was copied into its own new page in an appended read-only/executable `PT_LOAD` segment; every code reference was redirected by rewriting only the `ADD` immediate to `ADD xD, xN, #k, LSL #12` (the `ADRP` is left intact, so all other strings on that page keep working), and every absolute 64-bit pointer in `.data.rel.ro` was repointed. The old bytes were scrubbed with same-length text. The ELF was validated with `readelf` and an independent Capstone/pyelftools scan: **121** code references and **18** pointers reach the new strings, and **0** code references / **0** pointers still target old ones.

<details><summary>All renamed display strings</summary>

| Before | After |
| --- | --- |
| `Welcome to Gatyo` | `Welcome to Spiral` |
| `The shader didn't compile in the game's GL context (see logcat Gatyo).` | `The shader didn't compile in the game's GL context (see logcat Spiral).` |
| `El cliente descarta los InventorySlot de la segunda mano. Si el estado de arriba cuenta alguno, prendelo: Gatyo los aplica.\|The client drops offhand InventorySlot packets. If the status above counts any, turn this on: Gatyo applies them.` | `El cliente descarta los InventorySlot de la segunda mano. Si el estado de arriba cuenta alguno, prendelo: Spiral los aplica.\|The client drops offhand InventorySlot packets. If the status above counts any, turn this on: Spiral applies them.` |
| `Agrega " \| Gatyo" (o tu nombre) al final del mensaje.` | `Agrega " \| Spiral" (o tu nombre) al final del mensaje.` |
| `build: Gatyo %s #%d (%s) / session: %s \| install %s / ` | `build: Spiral %s #%d (%s) / session: %s \| install %s / ` |
| `Gatyo doesn't read your ping: Eclipse predicts with this lead only.` | `Spiral doesn't read your ping: Eclipse predicts with this lead only.` |
| `El shader no compiló en el contexto GL del juego (mira logcat Gatyo).` | `El shader no compiló en el contexto GL del juego (mira logcat Spiral).` |
| `[Gatyo Liquid Glass] %s / ` | `[Spiral Liquid Glass] %s / ` |
| `Adds " \| Gatyo" (or your own name) at the end of the message.` | `Adds " \| Spiral" (or your own name) at the end of the message.` |
| `§dGatyo§fBot` | `§dSpiral§fBot` |
| `Gatyo \| Minecraft 1.21.111 (%s)###GatyoMain` | `Spiral \| Minecraft 1.21.111 (%s)###GatyoMain` |
| `Bienvenido a Gatyo` | `Bienvenido a Spiral` |
| `Gatyo Telemetry` | `Spiral Telemetry` |
| `Gatyo###GatyoIntro` | `Spiral###GatyoIntro` |
| `Open Gatyo` | `Open Spiral` |
| `§l§d[Gatyo]§r ¡Buena suerte y diviértete!` | `§l§d[Spiral]§r ¡Buena suerte y diviértete!` |
| `Abrir Gatyo` | `Abrir Spiral` |
| `GATYO` | `SPIRAL` |
| `, Gatyo lo aplica` | `, Spiral lo aplica` |
| `GatyoClient (telemetry, 1.0.0)` | `Spiral (telemetry, 1.0.0)` |
| ` · Gatyo 1.0.0 build ` | ` · Spiral 1.0.0 build ` |
| `gatyo` | `Spiral` |
| `§l§d[Gatyo]§r Good luck, have fun!` | `§l§d[Spiral]§r Good luck, have fun!` |
| `Adds Gatyo's version and build number.` | `Adds Spiral's version and build number.` |
| `Agrega la versión y el número de build de Gatyo.` | `Agrega la versión y el número de build de Spiral.` |
| `Gatyo AutoMapart` | `Spiral AutoMapart` |
| `Gatyo` | `Spiral` |
| `Gatyo is a client for Minecraft Bedrock 1.21.111 on Android. / Pick a section on the left and turn on what you need. / Hold your finger or cursor over a setting to see what it does.` | `Spiral is a client for Minecraft Bedrock 1.21.111 on Android. / Pick a section on the left and turn on what you need. / Hold your finger or cursor over a setting to see what it does.` |
| `Gatyo no lee el ping: Eclipse predice solo con este adelanto.` | `Spiral no lee el ping: Eclipse predice solo con este adelanto.` |
| `Gatyo es un cliente para Minecraft Bedrock 1.21.111 en Android. / Elige una sección a la izquierda y activa lo que necesites. / Deja el dedo o el cursor sobre un ajuste para ver qué hace.` | `Spiral es un cliente para Minecraft Bedrock 1.21.111 en Android. / Elige una sección a la izquierda y activa lo que necesites. / Deja el dedo o el cursor sobre un ajuste para ver qué hace.` |

</details>

### 22-line pop-message rotation ("Send pop messages")

The in-game `Pop messages` / `Death messages` lists are ordinarily config-driven. This build now constructs both vectors from an appended native initializer stub, so a fresh install has the full 22+6 rotation **out of box**. An existing private `config.json` can still override those lists; the attached `Spiral-all.config.json` one-file import restores them in that case.

- `22` supplied D4C-style pop messages (normalized) and `6` unchanged death messages, shipped as `config/spiral-pop-messages.json`, the two `.txt` paste files, and `config/Spiral-pop-messages.config.json`.
- Only legacy syntax was changed: `@{name}`/`@name` → `!player!`, `#{count}`/`{count}` → `!pops!`, and `{junk}` plus its orphan pipes were removed. Jokes, names, tags, literal "totems"/"totem" words and spacing are otherwise kept.
- **Sequential rotation:** the compiled `popRandomMessage` default was flipped **1 → 0** in both native copies (lib/arm64-v8a/libReverseSigma.so, assets/assets/icu/demo.dat), and the importable preset sets it to `false`. The client's own help says "When off, they're used in order", so the 22 lines rotate 1 → 22 → 1 instead of being chosen randomly.
- Placeholders: `!player!`, `!pops!`, `!totem!`, `!clientname!`. **Plain text** — color markers were removed because they did not render reliably in server chat.
- Fixed-size built-in fallback rewritten in both native copies: `@!player! just popped !pops! !totem!` → `[Spiral] !player!: !pops! !totem!` (in-place, length-preserving, offset `0x6b268`). The 22-line rotation itself lives in the config presets.
- Fixed-size built-in fallback rewritten in both native copies: `@!player! just died after popping !pops! !totem!` → `[Spiral] !player! died after !pops! !totem!` (in-place, length-preserving, offset `0x4d977`). The 22-line rotation itself lives in the config presets.

### Fix: real multiplayer players not targetable

Symptom: auras/target selection worked on the local **FakePlayer** test dummy but not on real players in multiplayer. The client ships an `antiBot` setting ("Detects fake server players and ignores them in the list, the ESP and the aura") that defaults to **ON**; on Nukkit/Geyser/proxy servers real players are commonly misclassified, so they get filtered out of the player list and the auras.

- Flipped the compiled `antiBot` default **1 → 0** (one byte, in place) in both native copies (lib/arm64-v8a/libReverseSigma.so, assets/assets/icu/demo.dat).
- Shipped `config/Spiral-targeting-fix.config.json` and `antiBot:false` in the pop-message preset for installs that already have a `config.json`.
- Users who previously flagged players as bots should also clear those markings in the client Bots panel (bot markings are persisted).

> Static fix only: the APK is not run here. A multiplayer device test is still required to confirm real-player targeting.

### User-customizable chat suffix (existing native Chat module)

The new build turns on the APK's existing native Chat module **out of box** on a clean install: `chatModule`, `chatGreenText`, `chatClientSuffix`, `chatSuffixTag`, the three junk-character toggles, `chatClientName:"Spiral"` and `chatSuffixLength:12`. The ClickGUI labels were rewritten to **Chat suffix**, **Suffix text**, **> prefix**, **12 junk**, **Junk len**, **A-Z junk**, **a-z junk** and **0-9 junk** so the settings are findable. No separate "Chat suffix" module exists; open **Chat, commands and utilities → Chat**.

This is **not** a web-port module and **not** a newly compiled native module; it is a small initializer stub inside the existing client plus length-preserving compiled-default/UI-label rewrites. No private `config.json` is baked into the APK. An existing `config.json` can still override the defaults; import the combined `Spiral-all.config.json` once in that case.

- Layout: `> message | <custom suffix> | <12 fresh random alphanumeric chars>`. The prefix is a decoded `>` (`chatGreenText`), not literal `&gt;`; both `|` separators and the custom suffix come from `chatClientSuffix` / `chatClientName` and `chatSuffixTag`.
- Custom suffix: `Spiral` — edit `chatClientName` in the preset to change it. Junk: `12` fresh random alphanumeric characters per non-command message.
- Preset files: `Spiral-chat-suffix.config.json` / `.txt` (Chat only) and `Spiral-all.config.json` / `.txt` (Chat + PopCounter + targeting + all 22/6 messages); all are attached to the release.
- Static verifier: `tools/verify_chat_suffix.py`, `tools/verify_out_of_box.py` and `tests/chatsuffix.test.js` / `tests/outofbox.test.js`. The presets disable Chat features that would add extra words, extra pipes, small-caps substitutions, fake names or commands.
- Sample: `> hello | Spiral | F9xaYDqKerLz`
- Sample: `> Spiral pop test | Spiral | 2i9Ms1929Bf3`
- Sample: `> GG | Spiral | yKTUOfUpLycQ`

> Static verification only: send a non-command chat message on a device to confirm the visible layout. No runtime/device proof is claimed here.

### One-file import + compiled-default report

- Combined import verifier: **OK**, errors: `[]`; `22` pop + `6` death messages.
- Clean-install import required: **False**. Existing-config fallback: **True** (import `Spiral-all.config.json` once if an old `config.json` overrides defaults).
- Native initializer verified in 2 ELF copies. The stub sets the BSS gates `chatModule`, `chatGreenText`, `popCounter`, `popSendPop` and `popSendDeath`; sets the `.data` `chatPrefixLength:1` / `chatSuffixLength:12` defaults; and builds heap-backed `std::string` vectors from the canonical 22+6 messages before config load.
- Movement → **`jetpack`**: forces the joystick fully forward while the module is ON, with **no sprint flag**. It is OFF by default; toggle it in **ClickGUI → Movement → jetpack**. The old `setSprinting(true)` call is removed and the Android input handler is routed to a PC-relative axis stub. See [Spiral-jetpack.md](Spiral-jetpack.md).
- The appended PT_LOAD is R+X, not W+X. The initializer calls only the existing `operator new` and `memcpy` PLT entries; the jetpack stub calls only the existing `AMotionEvent_getAxisValue` PLT. No standalone native `.so`, web-port Chat module, color-code renderer or private config file was added.
- Crash fix: the injected library is `ET_DYN`, so the stub stores PC-relative offsets to its strings instead of absolute virtual-address qwords. An earlier absolute-pointer table would be invalid after ASLR and could auto-close the app at startup; the verifier now rejects it.

> Static verification only. No device/runtime proof of ClickGUI visibility, import flow, pop-message sending, chat-suffix behavior, or jetpack axis direction/speed is claimed here.

## What did NOT change

- **33,391 non-signature ZIP entries are byte-identical** to the original by CRC, uncompressed size, compression method and ZIP metadata.
- All 3 intentionally patched entries were verified by CRC/size.
- DEX files, `libminecraftpe.so`, `libmaesdk.so`, all other native libraries, `res/`, resource IDs, package name and version are untouched.
- Package `com.mojang.minecraftpe`, versionName `1.21.111.1`, versionCode `952111101` unchanged.
- Deliberately preserved inside the native library: Java class names (`GatyoVideo`, …), C++ symbols, config keys and filenames (`/gatyo`, `Gatyo.json`, `gatyo_install_id`), filesystem paths and folder hints, telemetry tags, ImGui window IDs (`###GatyoMain`), and third-party `GatoClient` comparison descriptions in module tooltips. These are not the app’s own branding; rewriting them would change behaviour or mislead about real paths. Internal identifiers were never broadly replaced.
- No new compiled native Chat module, no standalone native `.so`, and no web-port chat-suffix module were added. The out-of-box behavior reuses the APK's existing native Chat/PopCounter modules with a small initializer stub; `jetpack` reuses the existing Movement `alwaysSprinting` descriptor and input path with a small axis stub. No private `config.json` is baked into the APK.
- The APK was never executed, installed, decompiled to source, or repackaged with apktool.

## Verification results

- Structural verifier: **OK**, errors: `[]`
- In-game native-string verifier: **OK**, errors: `[]`
- Pop-message verifier: **OK**, errors: `[]` (22 normalized pop + 6 death messages, color codes removed (plain text messages); plain fallback templates present in both native copies).
- Sequential rotation verified: `popRandomMessage default OFF in both native copies + config override; 22 lines rotate in order`.
- Targeting fix verified: `antiBot default OFF in both native copies + config override` (antiBot default OFF in both native copies).
- Chat-suffix preset verifier: **OK**, errors: `[]` (layout `> message | <custom suffix> | <12 fresh random alphanumeric chars>`, `12` fresh random alphanumeric chars, custom suffix `Spiral`; static only, no runtime/device proof).
- Combined import + compiled-default verifier: **OK**, errors: `[]` (22 pop + 6 death messages; jetpack `jetpack` / `always full-forward joystick, no sprint`; fresh-install import required `False`; static only, no runtime/device proof).
- AndroidManifest parse: 125 events, labels `[['application', 'Spiral'], ['activity', 'Spiral']]`
- New signature files: `META-INF/MANIFEST.MF, META-INF/SPIRAL.RSA, META-INF/SPIRAL.SF`
- Signature schemes verified for minSdk 26: `['v2', 'v3']`.
- Signature schemes verified for minSdk 21: `['v1', 'v2', 'v3']`.

### `apksigner verify --min-sdk-version 26`

```
WARNING: A restricted method in java.lang.System has been called
WARNING: java.lang.System::loadLibrary has been called by org.conscrypt.NativeLibraryUtil in an unnamed module (file:/usr/local/lib/android/sdk/build-tools/37.0.0/lib/apksigner.jar)
WARNING: Use --enable-native-access=ALL-UNNAMED to avoid a warning for callers in this module
WARNING: Restricted methods will be blocked in a future release unless native access is enabled
Verifies
Verified using v1 scheme (JAR signing): false
Verified using v2 scheme (APK Signature Scheme v2): true
Verified using v3 scheme (APK Signature Scheme v3): true
Verified using v3.1 scheme (APK Signature Scheme v3.1): false
Verified using v3.2 scheme (APK Signature Scheme v3.2): false
Verified using v4 scheme (APK Signature Scheme v4): false
Verified for SourceStamp: false
Number of signers: 1
V3.0 Signer: certificate DN: CN=Spiral, O=Spiral, C=US
V3.0 Signer: certificate SHA-256 digest: dd97e3c30de8dcbb2202fe4a737c38ff59ac13d0a14a5a977b01911a73f27258
V3.0 Signer: certificate SHA-1 digest: cd1de8afac20fe85047bf238f9e3d702ab356fc5
V3.0 Signer: certificate MD5 digest: 8f6132a622c6a777f8b79144ed378434
V3.0 Signer: key algorithm: RSA
V3.0 Signer: key size (bits): 2048
V3.0 Signer: public key SHA-256 digest: 678b65b0f39fb2cb454b9471f238b2f16c235b5623b2e440db086a08157b1a53
V3.0 Signer: public key SHA-1 digest: c3f88799515248c84b08cecac333f7ab475618d7
V3.0 Signer: public key MD5 digest: f0dd9b24f599b0f427dcfb7f00c96116
```

### `apksigner verify --min-sdk-version 21`

```
WARNING: A restricted method in java.lang.System has been called
WARNING: java.lang.System::loadLibrary has been called by org.conscrypt.NativeLibraryUtil in an unnamed module (file:/usr/local/lib/android/sdk/build-tools/37.0.0/lib/apksigner.jar)
WARNING: Use --enable-native-access=ALL-UNNAMED to avoid a warning for callers in this module
WARNING: Restricted methods will be blocked in a future release unless native access is enabled
Verifies
Verified using v1 scheme (JAR signing): true
Verified using v2 scheme (APK Signature Scheme v2): true
Verified using v3 scheme (APK Signature Scheme v3): true
Verified using v3.1 scheme (APK Signature Scheme v3.1): false
Verified using v3.2 scheme (APK Signature Scheme v3.2): false
Verified using v4 scheme (APK Signature Scheme v4): false
Verified for SourceStamp: false
Number of signers: 1
V3.0 Signer: certificate DN: CN=Spiral, O=Spiral, C=US
V3.0 Signer: certificate SHA-256 digest: dd97e3c30de8dcbb2202fe4a737c38ff59ac13d0a14a5a977b01911a73f27258
V3.0 Signer: certificate SHA-1 digest: cd1de8afac20fe85047bf238f9e3d702ab356fc5
V3.0 Signer: certificate MD5 digest: 8f6132a622c6a777f8b79144ed378434
V3.0 Signer: key algorithm: RSA
V3.0 Signer: key size (bits): 2048
V3.0 Signer: public key SHA-256 digest: 678b65b0f39fb2cb454b9471f238b2f16c235b5623b2e440db086a08157b1a53
V3.0 Signer: public key SHA-1 digest: c3f88799515248c84b08cecac333f7ab475618d7
V3.0 Signer: public key MD5 digest: f0dd9b24f599b0f427dcfb7f00c96116
WARNING: META-INF/androidx.savedstate_savedstate.version not protected by signature. Unauthorized modifications to this JAR entry will not be detected. Delete or move the entry outside of META-INF/.
WARNING: META-INF/androidx.browser_browser.version not protected by signature. Unauthorized modifications to this JAR entry will not be detected. Delete or move the entry outside of META-INF/.
WARNING: META-INF/androidx.emoji2_emoji2.version not protected by signature. Unauthorized modifications to this JAR entry will not be detected. Delete or move the entry outside of META-INF/.
WARNING: META-INF/androidx.activity_activity.version not protected by signature. Unauthorized modifications to this JAR entry will not be detected. Delete or move the entry outside of META-INF/.
WARNING: META-INF/androidx.legacy_legacy-support-core-utils.version not protected by signature. Unauthorized modifications to this JAR entry will not be detected. Delete or move the entry outside of META-INF/.
WARNING: META-INF/androidx.lifecycle_lifecycle-viewmodel-savedstate.version not protected by signature. Unauthorized modifications to this JAR entry will not be detected. Delete or move the entry outside of META-INF/.
WARNING: META-INF/androidx.drawerlayout_drawerlayout.version not protected by signature. Unauthorized modifications to this JAR entry will not be detected. Delete or move the entry outside of META-INF/.
WARNING: META-INF/androidx.lifecycle_lifecycle-livedata-core.version not protected by signature. Unauthorized modifications to this JAR entry will not be detected. Delete or move the entry outside of META-INF/.
```

### `aapt2 dump badging` (key lines)

```
package: name='com.mojang.minecraftpe' versionCode='952111101' versionName='1.21.111.1' platformBuildVersionName='14' platformBuildVersionCode='34' compileSdkVersion='34' compileSdkVersionCodename='14'
targetSdkVersion:'34'
application-label:'Spiral'
application-label-ru:'Spiral'
application-label-ru-RU:'Spiral'
launchable-activity: name='com.mojang.minecraftpe.MainActivity'  label='Spiral' icon=''
```

### `unzip -t` (tail)

```
    testing: org/spongycastle/x509/CertPathReviewerMessages.properties   OK
    testing: org/conscrypt/conscrypt.properties   OK
    testing: org/apache/http/entity/mime/version.properties   OK
    testing: org/apache/http/version.properties   OK
    testing: org/apache/http/client/version.properties   OK
    testing: classes6.dex             OK
    testing: lib/arm64-v8a/libReverseSigma.so   OK
    testing: assets/assets/icu/demo.dat   OK
    testing: META-INF/SPIRAL.SF       OK
    testing: META-INF/SPIRAL.RSA      OK
    testing: META-INF/MANIFEST.MF     OK
No errors detected in compressed data of /tmp/Spiral-1.21.111-b190-nukkit-dev.apk.
```

## Install note

Because the signing key changed, Android will refuse an in-place update over the existing Gatyo APK (`INSTALL_FAILED_UPDATE_INCOMPATIBLE`). **Uninstall the old app first**, or install on a separate profile/device. This is expected signature behaviour, not corruption. Keep using a throwaway profile — the APK still contains the original native hooking client.

The library was validated statically (`readelf`, pyelftools, Capstone, `unzip -t`, `apksigner`, `aapt2`); the APK was **not** launched on a device here. If your device rejects the appended ELF segment, the untouched original release remains available at `Gatyobase`.

