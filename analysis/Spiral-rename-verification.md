# Spiral display-name patch — verification

Generated 2026-11-24T10:25:46.882025+00:00 · workflow run [https://github.com/shrimpoiddd/Gugugaga/actions/runs/45374555697](https://github.com/shrimpoiddd/Gugugaga/actions/runs/45374555697).

## Deliverable

- **[Spiral-1.21.111-b190-nukkit-dev.apk](https://github.com/shrimpoiddd/Gugugaga/releases/tag/Spiral-rename)** — published as a GitHub release asset.
- SHA-256: `59bd66965b75fee3a46109ebe16f3357a819349f0c628a5544aaf826d9412a34`
- Size: 330,907,259 bytes (315.58 MiB)
- Original asset SHA-256: `297a216bdc6a277d01aefab1f3d392cb9bef3f225fcea91799ec1a687414814a` (matched before patching)
- Label: **Spiral** (was `Gatyo`)

## What changed

- `AndroidManifest.xml`: rebuilt binary-XML string pool (#63 `Gatyo`→`Spiral`). Both `<application android:label>` and the launcher `<activity android:label>` now resolve to `Spiral`.
- Manifest before: `{'application': ['Gatyo'], 'activity': ['Gatyo']}`; after: `{'application': ['Spiral'], 'activity': ['Spiral']}`.
- `resources.arsc` global string pool: **0** exact Gatyo/Gato values found, so it was left byte-identical.
- Scanned `298` binary/plain XML entries for exact label strings.
- Old signature files removed: `META-INF/ANDROIDD.SF, META-INF/ANDROIDD.RSA, META-INF/MANIFEST.MF`.
- APK was `zipalign -p 4`-ed and re-signed with a fresh `CN=Spiral` key. `apksigner` verified **v2 + v3** for the declared minSdk 26. v1 signature files are present but v1 is not required/verified on Android 8+.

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
V3.0 Signer: certificate SHA-256 digest: 5b3b8ad810d05fd92469b37408ec4f8951a34eee312d650525af477bb5715e02
V3.0 Signer: certificate SHA-1 digest: 1cd50acbdbeece1e6847e50bf7e055f5e3b6e595
V3.0 Signer: certificate MD5 digest: a74fbbc52a65d31afa2f163cf7a4f06f
V3.0 Signer: key algorithm: RSA
V3.0 Signer: key size (bits): 2048
V3.0 Signer: public key SHA-256 digest: b21656c75c1a95064124611a92f5aa44af887d2513e1e8135b7072e41d8d5016
V3.0 Signer: public key SHA-1 digest: 4d851c24ff11037fcdb486d38dec9279788b7916
V3.0 Signer: public key MD5 digest: 940d7ab8eea59d5c23ee3a7c0d3bab88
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
V3.0 Signer: certificate SHA-256 digest: 5b3b8ad810d05fd92469b37408ec4f8951a34eee312d650525af477bb5715e02
V3.0 Signer: certificate SHA-1 digest: 1cd50acbdbeece1e6847e50bf7e055f5e3b6e595
V3.0 Signer: certificate MD5 digest: a74fbbc52a65d31afa2f163cf7a4f06f
V3.0 Signer: key algorithm: RSA
V3.0 Signer: key size (bits): 2048
V3.0 Signer: public key SHA-256 digest: b21656c75c1a95064124611a92f5aa44af887d2513e1e8135b7072e41d8d5016
V3.0 Signer: public key SHA-1 digest: 4d851c24ff11037fcdb486d38dec9279788b7916
V3.0 Signer: public key MD5 digest: 940d7ab8eea59d5c23ee3a7c0d3bab88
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

