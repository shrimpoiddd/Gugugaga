# Static analysis — `Gatyo-1.21.111-b190-nukkit-dev.apk`

Generated 2026-11-24T09:49:17.800043+00:00 · read-only analysis, the APK was never executed or installed.

## 1. Identity & provenance

| Field | Value |
| --- | --- |
| File | `Gatyo-1.21.111-b190-nukkit-dev.apk` |
| Size | 330,907,263 bytes (315.58 MiB) |
| MD5 | `311d03c47784a546f87c3758d1e8b03e` |
| SHA-1 | `4d967195d417927325b12eb1854f453824c38d2c` |
| SHA-256 | `297a216bdc6a277d01aefab1f3d392cb9bef3f225fcea91799ec1a687414814a` |
| Magic | `504b03041400000808009ca6695df372` (PK = ZIP/APK) |
| sha256_expected | `297a216bdc6a277d01aefab1f3d392cb9bef3f225fcea91799ec1a687414814a` |
| sha256_match | `True` |
| md5_expected | `311d03c47784a546f87c3758d1e8b03e` |
| md5_match | `True` |

Interpretation of the filename: `Gatyo-1.21.111-b190-nukkit-dev.apk` → a **Minecraft Bedrock 1.21.111, build 190** client build, development build, named Gatyo. "nukkit" is a build label in the filename; see the deep-dive report for whether that string appears anywhere inside the APK.

## 2. APK container

| Field | Value |
| --- | --- |
| ZIP entries | 33,397 |
| Compressed / uncompressed | 308.11 MiB / 765.59 MiB (40.2% of raw) |
| Compression methods | {'deflate': 23396, 'stored': 10001} |
| Encrypted entries | 0 |
| ZIP64 | False |
| ZIP comment | '' |
| zipalign (stored entries) | 2545 aligned, 7456 unaligned |

Top-level layout (entry count): `assets` (32907), `res` (385), `META-INF` (45), `(root)` (36), `lib` (7), `kotlin` (7), `org` (6), `okhttp3` (2), `junit` (2)

Extensions: `.json` (12477), `.png` (9145), `.fsb` (3955), `.tga` (3295), `.brarchive` (1344), `.txt` (1144), `.nbt` (1014), `.xml` (298), `.lang` (208), `.bin` (151), `.fragment` (54), `.version` (39), `.jpg` (35), `.h` (33), `.properties` (31), `.vertex` (28), `.gif` (19), `.material` (19), `.ttf` (13), `.hdr` (12)

### Largest entries

| File | Uncompressed | Compressed | Method |
| --- | ---: | ---: | --- |
| `lib/arm64-v8a/libminecraftpe.so` | 267.22 MiB | 78.32 MiB | deflate |
| `assets/assets/renderer/materials/MeshFallbackForwardPBR.material.bin` | 18.70 MiB | 3.05 MiB | deflate |
| `assets/assets/renderer/materials/ActorPatternForwardPBR.material.bin` | 12.59 MiB | 1.72 MiB | deflate |
| `assets/assets/renderer/materials/ActorPatternGlintForwardPBR.material.bin` | 10.03 MiB | 1.70 MiB | deflate |
| `classes2.dex` | 9.82 MiB | 3.78 MiB | deflate |
| `assets/assets/gui/dist/hbui/fonts/NotoSansSC-Regular-a4317c614d07055b56ed.otf` | 7.98 MiB | 6.92 MiB | deflate |
| `assets/assets/renderer/materials/ActorForwardPBR.material.bin` | 7.36 MiB | 1.24 MiB | deflate |
| `classes.dex` | 6.56 MiB | 2.57 MiB | deflate |
| `lib/arm64-v8a/libReverseSigma.so` | 6.49 MiB | 4.09 MiB | deflate |
| `assets/assets/icu/demo.dat` | 6.49 MiB | 4.09 MiB | deflate |
| `lib/arm64-v8a/libmaesdk.so` | 6.31 MiB | 1.65 MiB | deflate |
| `assets/assets/gui/dist/hbui/fonts/NotoSansTC-Regular-2eeafb04c562f274e44b.otf` | 5.39 MiB | 4.65 MiB | deflate |
| `assets/assets/resource_packs/vanilla/textures/ui/promo_axolotl.png` | 5.19 MiB | 5.19 MiB | stored |
| `assets/assets/gui/dist/hbui/fonts/NotoSansMerged-Regular-5df70ade1ecaa8cdc5e2.ttf` | 5.18 MiB | 2.22 MiB | deflate |
| `assets/assets/renderer/materials/ActorMultiTextureForwardPBR.material.bin` | 4.93 MiB | 847.90 KiB | deflate |
| `META-INF/ANDROIDD.SF` | 4.86 MiB | 1.32 MiB | deflate |
| `META-INF/MANIFEST.MF` | 4.86 MiB | 1.28 MiB | deflate |
| `assets/assets/gui/dist/hbui/fonts/NotoSansKR-Regular-8625bb7c3e1813759ad0.otf` | 4.35 MiB | 3.47 MiB | deflate |
| `assets/assets/gui/dist/hbui/fonts/NotoSansJP-Regular-aaed512b00984a945133.otf` | 4.27 MiB | 3.67 MiB | deflate |
| `assets/assets/renderer/materials/ActorPatternPrepass.material.bin` | 3.48 MiB | 69.86 KiB | deflate |

Complete entry-by-entry inventory: [`apk-file-inventory.txt`](apk-file-inventory.txt) (33,397 lines).

## 3. AndroidManifest.xml (parsed binary AXML)

| Field | Value |
| --- | --- |
| Package | `com.mojang.minecraftpe` |
| versionName | `1.21.111.1` |
| versionCode | `952111101` |
| compileSdkVersion | `34` |
| platformBuildVersionCode | `34` |
| installLocation | `2` |
| minSdkVersion | `26` |
| targetSdkVersion | `34` |
| maxSdkVersion | — |

### `<application>`

| Attribute | Value |
| --- | --- |
| `android:label` | `Gatyo` |
| `android:icon` | `@0x7f07009e` |
| `android:name` | `com.modscraft.mcpepatch.KillerApplication` |
| `android:networkSecurityConfig` | `@0x7f100003` |
| `android:appCategory` | `0` |
| `android:appComponentFactory` | `androidx.core.app.CoreComponentFactory` |
| `android:hasFragileUserData` | `true` |
| `android:requestLegacyExternalStorage` | `true` |
| `android:preserveLegacyExternalStorage` | `true` |

### Permissions (14)

- `android.permission.INTERNET`
- `com.android.vending.CHECK_LICENSE`
- `android.permission.CHANGE_WIFI_MULTICAST_STATE`
- `android.permission.ACCESS_NETWORK_STATE`
- `android.permission.WRITE_EXTERNAL_STORAGE`
- `android.permission.VIBRATE`
- `android.permission.POST_NOTIFICATIONS`
- `android.permission.READ_MEDIA_IMAGES`
- `android.permission.WAKE_LOCK`
- `android.permission.ACCESS_WIFI_STATE`
- `android.permission.FOREGROUND_SERVICE`
- `com.google.android.finsky.permission.BIND_GET_INSTALL_REFERRER_SERVICE`
- `com.google.android.c2dm.permission.RECEIVE`
- `com.android.vending.BILLING`

### Features / libraries / metadata

- uses-feature: 2 → `None`, `android.hardware.touchscreen`
- uses-library: ['org.apache.http.legacy', 'xperiaplaycertified']
- meta-data: [{'name': 'android.app.lib_name', 'value': 'minecraftpe', 'resource': None}, {'name': 'game_display_name', 'value': None, 'resource': '@0x7f0d00d2'}, {'name': 'game_icon', 'value': None, 'resource': '@0x7f07009e'}, {'name': 'appcenter_android_id', 'value': '@0x7f0d00d6', 'resource': None}, {'name': 'io.sentry.anr.enable', 'value': 'true', 'resource': None}, {'name': 'io.sentry.anr.timeout-interval-millis', 'value': '5000', 'resource': None}, {'name': 'xperiaplayoptimized_content', 'value': None, 'resource': '@0x7f0d014b'}, {'name': 'appcenter_android_trial_id', 'value': '@0x7f0d00d6', 'resource': None}, {'name': 'com.google.android.gms.version', 'value': '@0x7f090006', 'resource': None}, {'name': 'android.support.FILE_PROVIDER_PATHS', 'value': None, 'resource': '@0x7f100001'}, {'name': 'com.google.firebase.components:com.google.firebase.messaging.FirebaseMessagingRegistrar', 'value': 'com.google.firebase.components.ComponentRegistrar', 'resource': None}, {'name': 'com.google.firebase.components:com.google.firebase.datatransport.TransportRegistrar', 'value': 'com.google.firebase.components.ComponentRegistrar', 'resource': None}, {'name': 'com.google.firebase.components:com.google.firebase.installations.FirebaseInstallationsRegistrar', 'value': 'com.google.firebase.components.ComponentRegistrar', 'resource': None}, {'name': 'com.google.android.play.billingclient.version', 'value': '7.1.1', 'resource': None}, {'name': 'androidx.emoji2.text.EmojiCompatInitializer', 'value': 'androidx.startup', 'resource': None}, {'name': 'androidx.lifecycle.ProcessLifecycleInitializer', 'value': 'androidx.startup', 'resource': None}, {'name': 'backend:com.google.android.datatransport.cct.CctBackendFactory', 'value': 'cct', 'resource': None}]

### Components

| Type | Count |
| --- | ---: |
| `activity` | 11 |
| `activity-alias` | 0 |
| `service` | 6 |
| `receiver` | 4 |
| `provider` | 4 |

**activity** (first 25):
- `com.mojang.minecraftpe.MainActivity` exported=true
- `com.microsoft.xal.browser.IntentHandler` exported=true
- `com.microsoft.xal.browser.BrowserLaunchActivity` exported=false
- `com.microsoft.xal.browser.WebKitWebViewController` exported=false
- `com.android.billingclient.api.ProxyBillingActivity` exported=false
- `com.android.billingclient.api.ProxyBillingActivityV2` exported=false
- `com.braze.ui.BrazeWebViewActivity` exported=false
- `com.braze.ui.activities.BrazeFeedActivity` exported=false
- `com.braze.ui.activities.ContentCardsActivity` exported=false
- `com.braze.push.NotificationTrampolineActivity` exported=false
- `com.google.android.gms.common.api.GoogleApiActivity` exported=false

**service** (first 25):
- `com.mojang.minecraftpe.NotificationListenerService` exported=false
- `com.mojang.minecraftpe.ImportService` exported=true
- `com.google.firebase.messaging.FirebaseMessagingService` exported=false
- `com.google.firebase.components.ComponentDiscoveryService` exported=false
- `com.google.android.datatransport.runtime.backends.TransportBackendDiscovery` exported=false
- `com.google.android.datatransport.runtime.scheduling.jobscheduling.JobInfoSchedulerService` exported=false permission=android.permission.BIND_JOB_SERVICE

**receiver** (first 25):
- `com.amazon.device.iap.ResponseReceiver` exported=true
- `com.google.firebase.iid.FirebaseInstanceIdReceiver` exported=true permission=com.google.android.c2dm.permission.SEND
- `com.braze.push.BrazePushReceiver` exported=false
- `com.google.android.datatransport.runtime.scheduling.jobscheduling.AlarmManagerSchedulerBroadcastReceiver` exported=false

**provider** (first 25):
- `com.mojang.minecraftpe.platforms.Bootstrap` exported=false
- `androidx.core.content.FileProvider` exported=false
- `com.google.firebase.provider.FirebaseInitProvider` exported=false
- `androidx.startup.InitializationProvider` exported=false

- intent-filter `<action>` values (14): `android.intent.action.TTS_SERVICE`, `android.intent.action.VIEW`, `com.android.vending.billing.InAppBillingService.BIND`, `com.google.android.apps.play.billingtestcompanion.BillingOverrideService.BIND`, `android.intent.action.MAIN`, `android.intent.action.VIEW`, `android.intent.action.VIEW`, `xbox_live_game_invite`, `xbox_live_achievement_unlock`, `android.intent.action.VIEW`, `com.amazon.inapp.purchasing.NOTIFY`, `com.google.firebase.MESSAGING_EVENT`, `com.google.android.c2dm.intent.RECEIVE`, `com.google.firebase.MESSAGING_EVENT`
- intent-filter `<category>` values: `android.intent.category.LAUNCHER`, `android.intent.category.DEFAULT`, `android.intent.category.DEFAULT`, `android.intent.category.BROWSABLE`, `android.intent.category.DEFAULT`, `android.intent.category.DEFAULT`, `android.intent.category.BROWSABLE`

Full parsed element list: [`AndroidManifest.parsed.txt`](AndroidManifest.parsed.txt) (125 events).

## 4. DEX / code

6 dex file(s), totals: {'string_ids': 142252, 'type_ids': 25514, 'proto_ids': 32752, 'field_ids': 58611, 'method_ids': 141324, 'class_defs': 18374}

- `classes3.dex` 286.88 KiB (compressed 132.73 KiB) dex 038, strings=2456, types=467, methods=2456, classes=158
- `classes.dex` 6.56 MiB (compressed 2.57 MiB) dex 038, strings=48514, types=10620, methods=59013, classes=8692
- `classes4.dex` 1.69 MiB (compressed 733.55 KiB) dex 038, strings=20990, types=3625, methods=13702, classes=545
- `classes5.dex` 39.12 KiB (compressed 18.26 KiB) dex 038, strings=578, types=194, methods=356, classes=83
- `classes2.dex` 9.82 MiB (compressed 3.78 MiB) dex 038, strings=69173, types=10483, methods=65454, classes=8876
- `classes6.dex` 30.39 KiB (compressed 15.15 KiB) dex 035, strings=541, types=125, methods=343, classes=20

Sampled class-package prefixes (from bounded string scans): `com/google/android` (2473), `com/google/common` (2393), `org/spongycastle/jcajce` (1084), `java/lang/Object` (1007), `org/spongycastle/asn1` (808), `com/braze/ui` (667), `org/spongycastle/crypto` (660), `kotlin/jvm/functions` (656), `com/microsoft/xbox` (611), `kotlinx/coroutines/flow` (495), `com/google/firebase` (446), `org/apache/http` (412), `org/simpleframework/xml` (399), `org/spongycastle/pqc` (378), `com/android/billingclient` (340), `java/lang/String` (339), `androidx/core/view` (326), `androidx/appcompat/widget` (286), `androidx/fragment/app` (272), `org/checkerframework/checker` (254), `androidx/recyclerview/widget` (251), `com/braze/push` (251), `kotlinx/coroutines/channels` (229), `androidx/core/app` (217), `org/apache/james` (207)

## 5. Native libraries

**`arm64-v8a`** — 7 libs, 285.51 MiB

- `libminecraftpe.so` — 267.22 MiB
- `libReverseSigma.so` — 6.49 MiB
- `libmaesdk.so` — 6.31 MiB
- `libconscrypt_jni.so` — 2.13 MiB
- `libMediaDecoders_Android.so` — 1.28 MiB
- `libfmod.so` — 1.11 MiB
- `libc++_shared.so` — 1003.33 KiB


## 6. Assets & resources

- assets/: 32,907 files, 451.08 MiB
- resources.arsc: 266.74 KiB
- res/ by type: {'drawable': 199, 'layout': 114, 'color': 27, 'anim': 25, 'interpolator': 7, 'animator': 6, 'xml': 4, 'raw': 3}
- asset extensions: {'.json': 12477, '.png': 9060, '.fsb': 3955, '.tga': 3295, '.brarchive': 1344, '.txt': 1141, '.nbt': 1014, '.lang': 208, '.bin': 150, '.fragment': 54, '.jpg': 35, '.h': 33, '.vertex': 28, '.material': 19, '.gif': 17, '.ttf': 13, '.hdr': 12, '.otf': 8, '.jpeg': 7, '.webm': 6}
- asset roots: {'assets/assets': 32903, 'assets/dexopt': 2, 'assets/fontawesome-webfont.ttf': 1, 'assets/braze-html-in-app-message-bridge.js': 1}

Largest assets:

| File | Size |
| --- | ---: |
| `assets/assets/renderer/materials/MeshFallbackForwardPBR.material.bin` | 18.70 MiB |
| `assets/assets/renderer/materials/ActorPatternForwardPBR.material.bin` | 12.59 MiB |
| `assets/assets/renderer/materials/ActorPatternGlintForwardPBR.material.bin` | 10.03 MiB |
| `assets/assets/gui/dist/hbui/fonts/NotoSansSC-Regular-a4317c614d07055b56ed.otf` | 7.98 MiB |
| `assets/assets/renderer/materials/ActorForwardPBR.material.bin` | 7.36 MiB |
| `assets/assets/icu/demo.dat` | 6.49 MiB |
| `assets/assets/gui/dist/hbui/fonts/NotoSansTC-Regular-2eeafb04c562f274e44b.otf` | 5.39 MiB |
| `assets/assets/resource_packs/vanilla/textures/ui/promo_axolotl.png` | 5.19 MiB |
| `assets/assets/gui/dist/hbui/fonts/NotoSansMerged-Regular-5df70ade1ecaa8cdc5e2.ttf` | 5.18 MiB |
| `assets/assets/renderer/materials/ActorMultiTextureForwardPBR.material.bin` | 4.93 MiB |
| `assets/assets/gui/dist/hbui/fonts/NotoSansKR-Regular-8625bb7c3e1813759ad0.otf` | 4.35 MiB |
| `assets/assets/gui/dist/hbui/fonts/NotoSansJP-Regular-aaed512b00984a945133.otf` | 4.27 MiB |
| `assets/assets/renderer/materials/ActorPatternPrepass.material.bin` | 3.48 MiB |
| `assets/assets/renderer/materials/ActorBannerForwardPBR.material.bin` | 3.35 MiB |
| `assets/assets/icu/full.dat` | 3.24 MiB |
| `assets/assets/resource_packs/vanilla_1.21.90/textures/ui/panoramahdr_0.hdr` | 3.15 MiB |
| `assets/assets/resource_packs/vanilla/__brarchive/ui.brarchive` | 2.96 MiB |
| `assets/assets/icu/partial.dat` | 2.52 MiB |
| `assets/assets/renderer/materials/ActorGlintForwardPBR.material.bin` | 2.49 MiB |
| `assets/assets/resource_packs/vanilla_1.21.90/textures/ui/panoramahdr_1.hdr` | 2.39 MiB |

Small text/config assets (snippets):

- `assets/assets/definitions/disconnection_errors/disconnection_error_messaging.json`: `{ "FallbackStrings": {     "Codeword": "Terracotta",     "Title": "disconnectionScreen.title.errorOccurred",     "Body": "",     "WebUrl": "" }, "Themes": [     {         "ThemeName": "OneOff`
- `assets/assets/definitions/persona/02_ Noor_Dcast.json`: `{   "name": "persona.noor_name.title",   "uuid": "f15a3e5c-26ce-48fc-a2b1-080d18d2acfa",   "thumbnailPath": "textures/ui/default_cast/noor_icon.png",   "appearance": [     {       "arm": "wide",`
- `assets/assets/definitions/persona/04_Sunny_Dcast.json`: `{   "name": "persona.sunny_name.title",   "uuid": "a3dd013e-2f63-4379-b17e-3c35450305ca",   "thumbnailPath": "textures/ui/default_cast/sunny_icon.png",   "appearance": [     {       "arm": "wide`
- `assets/assets/definitions/persona/01_Alex_Dcast.json`: `{   "name": "persona.alex_name.title",   "uuid": "b789cb38-5f14-4dc9-be15-e10dc52ba91b",   "thumbnailPath": "textures/ui/default_cast/alex_icon.png",   "appearance": [     {       "arm": "wide",`
- `assets/assets/definitions/persona/05_Makena_Dcast.json`: `{   "name": "persona.makena_name.title",   "uuid": "fd5c1e0a-5ba3-4467-951b-17103e740a94",   "thumbnailPath": "textures/ui/default_cast/makena_icon.png",   "appearance": [     {       "arm": "wi`
- `assets/assets/definitions/persona/09_Steve_Dcast.json`: `{   "name": "persona.steve_name.title",   "uuid": "6c8f57cb-fb91-42d2-b621-cd806784cdab",   "thumbnailPath": "textures/ui/default_cast/steve_icon.png",   "appearance": [     {       "arm": "wide`
- `assets/assets/definitions/persona/08_Kai_Dcast.json`: `{   "name": "persona.kai_name.title",   "uuid": "a40ade20-c28a-4d34-973b-233ec1284d5a",   "thumbnailPath": "textures/ui/default_cast/kai_icon.png",   "appearance": [     {       "arm": "wide", `
- `assets/assets/definitions/persona/03_Ari_Dcast.json`: `{   "name": "persona.ari_name.title",   "uuid": "2e662265-1aab-40ce-80c2-934a0a20d41a",   "thumbnailPath": "textures/ui/default_cast/ari_icon.png",   "appearance": [     {       "arm": "wide", `
- `assets/assets/definitions/persona/06_Efe_Dcast.json`: `{   "name": "persona.efe_name.title",   "uuid": "399bae94-f074-4d64-af8a-b4634ef0fc15",   "thumbnailPath": "textures/ui/default_cast/efe_icon.png",   "appearance": [     {       "arm": "wide", `
- `assets/assets/definitions/persona/07_Zuri_Dcast.json`: `{   "name": "persona.zuri_name.title",   "uuid": "820a57a6-6eb4-4c1a-9a8d-328c107b477d",   "thumbnailPath": "textures/ui/default_cast/zuri_icon.png",   "appearance": [     {       "arm": "wide",`
- `assets/assets/definitions/sdl_layouts/expandedAppearanceView.json`: `{ 	"result": { 		"pageId": "DressingRoom_ExpandedAppearanceView", 		"addToRecentlyViewed": false, 		"rows": [ 			{ 				"controlId": "Layout", 				"components": [ 					{ 						"type": "appeara`
- `assets/assets/definitions/sdl_layouts/DressingRoom_ColorPicker.json`: `{   "result": {     "pageId": "DressingRoom_ColorPicker",     "addToRecentlyViewed": false,     "rows": [       {         "controlId": "Layout",         "components": [           {           `
- `assets/assets/definitions/sdl_layouts/personaProfile.json`: `{   "result": {     "pageId": "DressingRoom_PersonaProfile_Offline",     "addToRecentlyViewed": false,     "rows": [       {         "controlId": "CharacterSelectorRow",         "components": [`
- `assets/assets/definitions/sdl_layouts/MultiItemPage_PersonaSkinSelectorExpanded.json`: `{   "result": {     "pageId": "MultiItemPage_PersonaSkinSelectorExpanded",     "addToRecentlyViewed": false,     "rows": [       {         "controlId": "Layout",         "components": [       `
- `assets/assets/definitions/sdl_layouts/MultiItemPage_PersonaCharacterCreator.json`: `{   "result": {     "pageId": "DressingRoom_All_Owned",     "addToRecentlyViewed": false,     "rows": [       {         "controlId": "Layout",         "components": [           {             `

## 7. Signing

META-INF entries: `META-INF/androidx.savedstate_savedstate.version`, `META-INF/androidx.browser_browser.version`, `META-INF/androidx.emoji2_emoji2.version`, `META-INF/androidx.activity_activity.version`, `META-INF/androidx.legacy_legacy-support-core-utils.version`, `META-INF/androidx.lifecycle_lifecycle-viewmodel-savedstate.version`, `META-INF/androidx.drawerlayout_drawerlayout.version`, `META-INF/androidx.lifecycle_lifecycle-livedata-core.version`, `META-INF/androidx.fragment_fragment.version`, `META-INF/androidx.core_core-splashscreen.version`, `META-INF/androidx.lifecycle_lifecycle-runtime.version`, `META-INF/com/android/build/gradle/app-metadata.properties`, `META-INF/services/kotlinx.coroutines.internal.MainDispatcherFactory`, `META-INF/services/kotlinx.coroutines.CoroutineExceptionHandler`, `META-INF/androidx.documentfile_documentfile.version`, `META-INF/androidx.startup_startup-runtime.version`, `META-INF/androidx.versionedparcelable_versionedparcelable.version`, `META-INF/androidx.annotation_annotation-experimental.version`, `META-INF/kotlinx_coroutines_core.version`, `META-INF/androidx.lifecycle_lifecycle-viewmodel.version`

APK Signing Block present: **True**

- `0x7109871a` — APK Signature Scheme v2 (1454 bytes)
- `0xf05368c0` — APK Signature Scheme v3 (1454 bytes)
- `0x42726577` — verity padding block (1132 bytes)

### `META-INF/ANDROIDD.RSA` (1223 bytes)

```
subject=C=US, O=Android, CN=Android Debug
issuer=C=US, O=Android, CN=Android Debug
notBefore=Oct 23 07:02:03 2026 GMT
notAfter=Mar 10 07:02:03 2054 GMT
serial=F0BD260FB0995C4F
sha256 Fingerprint=A7:25:AC:5A:CA:FC:03:29:FC:6A:CD:3C:C7:3F:D6:A0:95:CD:A4:31:66:7D:2F:69:B8:BC:D3:9D:65:AF:35:E8
```
- certificate SHA-256: `a725ac5acafc0329fc6acd3cc73fd6a095cda431667d2f69b8bcd39d65af35e8`
- certificate MD5: `940884c3e59b486d41b02d6d74c40d83`


## 8. String / identifier clues

- `b190` found in: `classes2.dex`
- `bedrock` found in: `classes2.dex`
- `debug` found in: `classes.dex`, `classes2.dex`, `classes4.dex`, `classes6.dex`, `lib/arm64-v8a/libminecraftpe.so`
- `dev` found in: `classes.dex`, `classes2.dex`, `classes4.dex`, `classes6.dex`, `lib/arm64-v8a/libminecraftpe.so`
- `fmod` found in: `classes2.dex`, `lib/arm64-v8a/libminecraftpe.so`
- `gatyo` found in: `classes6.dex`
- `libminecraftpe` found in: `lib/arm64-v8a/libminecraftpe.so`
- `minecraft` found in: `classes2.dex`, `classes4.dex`, `classes5.dex`, `classes6.dex`, `lib/arm64-v8a/libminecraftpe.so`
- `mojang` found in: `classes2.dex`, `classes3.dex`, `classes4.dex`, `classes5.dex`, `classes6.dex`, `lib/arm64-v8a/libminecraftpe.so`
- `realms` found in: `classes2.dex`, `classes4.dex`
- `xbl` found in: `classes.dex`, `classes2.dex`, `classes4.dex`, `lib/arm64-v8a/libminecraftpe.so`
- `xbox` found in: `classes.dex`, `classes2.dex`, `classes3.dex`, `classes4.dex`, `lib/arm64-v8a/libminecraftpe.so`

## 9. Observations

- This is a **static** analysis: hashes, ZIP structure, manifest, dex headers, native libs, assets, resources and signing metadata. Dynamic behaviour was not observed.
- No code from the APK was executed, decompiled to source, or repackaged.
- The APK is ~315 MiB, dominated by the game native library (`libminecraftpe.so`, 267 MiB) plus ~451 MiB of uncompressed assets; see largest entries.
- Full machine-readable results: [`gatyo-apk.json`](gatyo-apk.json).

