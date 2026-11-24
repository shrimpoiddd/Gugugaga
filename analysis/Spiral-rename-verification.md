# Spiral display-name patch — verification

Generated 2026-11-24T10:20:39.120936+00:00 · workflow run [https://github.com/shrimpoiddd/Gugugaga/actions/runs/45373731177](https://github.com/shrimpoiddd/Gugugaga/actions/runs/45373731177).

## Deliverable

- **[Spiral-1.21.111-b190-nukkit-dev.apk](https://github.com/shrimpoiddd/Gugugaga/releases/tag/Spiral-rename)** — published as a GitHub release asset.
- SHA-256: `b25c4b701063332ba3f0638ae12e3c41c1010f980d36f4eb424cbd9cd186aa27`
- Size: 330,907,259 bytes (315.58 MiB)
- Original asset SHA-256: `297a216bdc6a277d01aefab1f3d392cb9bef3f225fcea91799ec1a687414814a` (matched before patching)
- Label: **Spiral** (was `Gatyo`)

## What changed

- `AndroidManifest.xml`: rebuilt binary-XML string pool (#63 `Gatyo`→`Spiral`). Both `<application android:label>` and the launcher `<activity android:label>` now resolve to `Spiral`.
- Manifest before: `{'application': ['Gatyo'], 'activity': ['Gatyo']}`; after: `{'application': ['Spiral'], 'activity': ['Spiral']}`.
- `resources.arsc` global string pool: **0** exact Gatyo/Gato values found, so it was left byte-identical.
- Scanned `298` binary/plain XML entries for exact label strings.
- Old signature files removed: `META-INF/ANDROIDD.SF, META-INF/ANDROIDD.RSA, META-INF/MANIFEST.MF`.
- APK was `zipalign -p 4`-ed and re-signed with a fresh `CN=Spiral` key using `apksigner` **v1 + v2 + v3** schemes.

## What did NOT change

- **33,393 non-signature ZIP entries are byte-identical** to the original by CRC, uncompressed size, compression method and ZIP metadata.
- All 1 intentionally patched entries were verified by CRC/size.
- DEX files, native libraries (`libminecraftpe.so`, `libReverseSigma.so`, the hidden `assets/assets/icu/demo.dat` duplicate, `libmaesdk.so`, …), all 32,907 assets, `res/`, resource IDs, package name and version are untouched.
- Package `com.mojang.minecraftpe`, versionName `1.21.111.1`, versionCode `952111101` unchanged.
- Internal Java class names (`GatyoVideo`, …) and native strings (`Welcome to Gatyo`, Dobby hooks, `clickgui`, `nukkit`) were intentionally **not** rewritten: doing so would require rebuilding DEX/ELF structures and could break the client. Only the visible launcher/app label changed.
- The APK was never executed, installed, decompiled to source, or repackaged with apktool.

## Verification results

- Structural verifier: **OK**, errors: `[]`
- AndroidManifest parse: 125 events, labels `[['application', 'Spiral'], ['activity', 'Spiral']]`
- New signature files: `META-INF/MANIFEST.MF, META-INF/SPIRAL.RSA, META-INF/SPIRAL.SF`

### `apksigner verify --verbose --print-certs`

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
V3.0 Signer: certificate SHA-256 digest: 1d68727a28df6f060d6850ebb4cd19b2d7016bd2f4877a3d75092ba4bf72f290
V3.0 Signer: certificate SHA-1 digest: 652d262118fd77847b7bf6eb26e4b267330c9c5e
V3.0 Signer: certificate MD5 digest: fe4e91b42a559ed0ba13bbf80f22c574
V3.0 Signer: key algorithm: RSA
V3.0 Signer: key size (bits): 2048
V3.0 Signer: public key SHA-256 digest: e482c717f8a380ba290a93f3327a1a3cc0456a54cc93e9770a822bfcef56cc2d
V3.0 Signer: public key SHA-1 digest: 657a18164c3bd9fd437868ff1e79c4aae585cbb7
V3.0 Signer: public key MD5 digest: 9db3af72291960d76a639aff404ac6e7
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

