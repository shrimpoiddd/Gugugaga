# Spiral rebrand (launcher + in-game) — verification

Generated 2026-11-24T13:32:12.057369+00:00 · workflow run [https://github.com/shrimpoiddd/Gugugaga/actions/runs/45404074601](https://github.com/shrimpoiddd/Gugugaga/actions/runs/45404074601).

## Deliverable

- **[Spiral-1.21.111-b190-nukkit-dev.apk](https://github.com/shrimpoiddd/Gugugaga/releases/tag/Spiral-rename)** — published as a GitHub release asset.
- SHA-256: `492b5d99a0b28f3ce3f91d3c939e1a53edb9b44c13f2fe04cfb5237eaa10b364`
- Size: 330,911,355 bytes (315.58 MiB)
- Original asset SHA-256: `297a216bdc6a277d01aefab1f3d392cb9bef3f225fcea91799ec1a687414814a` (matched before patching)
- Label: **Spiral** (was `Gatyo`)
- In-game visible branding: **30** strings renamed to `Spiral` too.

## What changed

- `AndroidManifest.xml`: rebuilt binary-XML string pool (#63 `Gatyo`→`Spiral`). Both `<application android:label>` and the launcher `<activity android:label>` now resolve to `Spiral`.
- Manifest before: `{'application': ['Gatyo'], 'activity': ['Gatyo']}`; after: `{'application': ['Spiral'], 'activity': ['Spiral']}`.
- `resources.arsc` global string pool: **0** exact Gatyo/Gato values found, so it was left byte-identical.
- Scanned `298` binary/plain XML entries for exact label strings.
- `lib/arm64-v8a/libReverseSigma.so`: 30 visible branding strings renamed, 121 ADRP+ADD references and 16 `.data.rel.ro` pointers redirected into a new read-only ELF segment at `0x6e0000` (30 appended 4 KiB pages).
- `assets/assets/icu/demo.dat`: 30 visible branding strings renamed, 121 ADRP+ADD references and 16 `.data.rel.ro` pointers redirected into a new read-only ELF segment at `0x6e0000` (30 appended 4 KiB pages).
- Old signature files removed: `META-INF/ANDROIDD.SF, META-INF/ANDROIDD.RSA, META-INF/MANIFEST.MF`.
- APK was `zipalign -p 4`-ed and re-signed with a fresh `CN=Spiral` key. `apksigner` verified **v2 + v3** for the declared minSdk 26. v1 signature files are present but v1 is not required/verified on Android 8+.

### In-game visible strings

The HUD watermark, ClickGUI window title and welcome/intro text are drawn by the injected `libReverseSigma.so` (the APK also hides a byte-identical copy at `assets/assets/icu/demo.dat`). Both copies were patched identically. Examples:

- HUD watermark client name `gatyo` → `Spiral` (the `v… · b190` version/build format strings are untouched)
- `Gatyo | Minecraft 1.21.111 (…)` → `Spiral | Minecraft 1.21.111 (…)` (ClickGUI window title)
- `Welcome to Gatyo` / `Bienvenido a Gatyo` → `Welcome to Spiral` / `Bienvenido a Spiral`
- `GATYO` → `SPIRAL`; welcome-screen intro paragraphs → `Spiral is a client …`; welcome chat banners `§l§d[Gatyo]§r …` → `§l§d[Spiral]§r …`

`Spiral` is one byte longer than `Gatyo`, so strings could not be overwritten in place without overflowing into the next string. Each selected string was copied into its own new page in an appended read-only `PT_LOAD` segment; every code reference was redirected by rewriting only the `ADD` immediate to `ADD xD, xN, #k, LSL #12` (the `ADRP` is left intact, so all other strings on that page keep working), and every absolute 64-bit pointer in `.data.rel.ro` was repointed. The old bytes were scrubbed with same-length text. The ELF was validated with `readelf` and an independent Capstone/pyelftools scan: **121** code references and **18** pointers reach the new strings, and **0** code references / **0** pointers still target old ones.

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

### Preloaded pop messages ("Send pop messages")

The in-game `Pop messages` / `Death messages` module is a config-driven list that starts empty. The Spiral client now ships a preloaded message set so the module **already has its messages** instead of showing an empty list:

- `10` pop messages and `6` death messages, preloaded as defaults in the client and shipped as `config/spiral-pop-messages.json` plus a paste/import preset (`config/Spiral-pop-messages.config.json`).
- Placeholders: `!player!`, `!pops!`, `!totem!`, `!clientname!`; `$` is the color-code marker.
- Built-in default rewritten in both native copies: `@!player! just popped !pops! !totem!` → `$c[Spiral] !player!: !pops! !totem!` (in-place, length-preserving, offset `0x6b268`).
- Built-in default rewritten in both native copies: `@!player! just died after popping !pops! !totem!` → `$c[Spiral] !player! died after !pops! !totem!` (in-place, length-preserving, offset `0x4d977`).

## What did NOT change

- **33,391 non-signature ZIP entries are byte-identical** to the original by CRC, uncompressed size, compression method and ZIP metadata.
- All 3 intentionally patched entries were verified by CRC/size.
- DEX files, `libminecraftpe.so`, `libmaesdk.so`, all other native libraries, `res/`, resource IDs, package name and version are untouched.
- Package `com.mojang.minecraftpe`, versionName `1.21.111.1`, versionCode `952111101` unchanged.
- Deliberately preserved inside the native library: Java class names (`GatyoVideo`, …), C++ symbols, config keys and filenames (`/gatyo`, `Gatyo.json`, `gatyo_install_id`), filesystem paths and folder hints, telemetry tags, ImGui window IDs (`###GatyoMain`), and third-party `GatoClient` comparison descriptions in module tooltips. These are not the app’s own branding; rewriting them would change behaviour or mislead about real paths. Internal identifiers were never broadly replaced.
- The APK was never executed, installed, decompiled to source, or repackaged with apktool.

## Verification results

- Structural verifier: **OK**, errors: `[]`
- In-game native-string verifier: **OK**, errors: `[]`
- Preloaded pop-message verifier: **OK**, errors: `[]` (10 pop + 6 death messages, new defaults present in both native copies).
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
V3.0 Signer: certificate SHA-256 digest: 4aefcaa69057efcd7fba5749bcd8c3b1fe5ebef48403f43a433e881c3c8a2502
V3.0 Signer: certificate SHA-1 digest: 3ad57aa76e009382386918ac139705f11df23082
V3.0 Signer: certificate MD5 digest: 52a4caa768a0ad0dc9d27b657bbc83a0
V3.0 Signer: key algorithm: RSA
V3.0 Signer: key size (bits): 2048
V3.0 Signer: public key SHA-256 digest: d03d6aa7049454e24de970984115710526bc3eb677feef33d808fd0354f7faa5
V3.0 Signer: public key SHA-1 digest: 1c2f9f94f83ffbf94a96c93d7acee621bc9d7022
V3.0 Signer: public key MD5 digest: 4dabafba7c31649ba8de1a6e8699e31f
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
V3.0 Signer: certificate SHA-256 digest: 4aefcaa69057efcd7fba5749bcd8c3b1fe5ebef48403f43a433e881c3c8a2502
V3.0 Signer: certificate SHA-1 digest: 3ad57aa76e009382386918ac139705f11df23082
V3.0 Signer: certificate MD5 digest: 52a4caa768a0ad0dc9d27b657bbc83a0
V3.0 Signer: key algorithm: RSA
V3.0 Signer: key size (bits): 2048
V3.0 Signer: public key SHA-256 digest: d03d6aa7049454e24de970984115710526bc3eb677feef33d808fd0354f7faa5
V3.0 Signer: public key SHA-1 digest: 1c2f9f94f83ffbf94a96c93d7acee621bc9d7022
V3.0 Signer: public key MD5 digest: 4dabafba7c31649ba8de1a6e8699e31f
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

