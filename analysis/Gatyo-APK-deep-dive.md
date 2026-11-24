# Deep probe — `Gatyo-1.21.111-b190-nukkit-dev.apk`

Read-only second pass focused on **what was added to the stock Minecraft PE APK**.

## Executive summary

**Verdict:** a **repacked / modded Minecraft Bedrock 1.21.111.1 client**, not a Nukkit server and not a Play Store build. Stock game + a stock SDK library set + an injected `libReverseSigma.so` client (Dobby/Inline-hook + ImGui ClickGUI) + a ModsCraft/vologhat patcher shim + Gatyo UI/video/glass helpers, re-signed with the Android debug key.

| Layer | Evidence |
| --- | --- |
| Stock base | package `com.mojang.minecraftpe`, version `1.21.111.1` / `952111101`, `libminecraftpe.so` 267 MiB, 32,907 vanilla assets |
| Patcher | `com.modscraft.mcpepatch.KillerApplication` in manifest; `• ModsCraft • 1.1-1.21:craft.pe:19132:156812` in `classes5.dex` |
| Injected client | `libReverseSigma.so` (6.49 MiB, added at 20:53:22) with Dobby hooks, `Welcome to Gatyo`, `clickgui`, ImGui JNI, `Faltan firmas o hooks de Bedrock 1.21.111 arm64.` |
| Hidden copy | byte-identical duplicate at `assets/assets/icu/demo.dat` |
| Java shim | `classes6.dex` (dex 035, 20 classes) — `GatyoVideo`, `GlassBackdrop`, `GatyoFileCopy`, `Platform2` |
| Signature | `CN=Android Debug`, serial `F0BD260FB0995C4F`, v1/v2/v3 |
| Risk posture | debug-signed, cleartext HTTP allowed, user-CA trust in debug-overrides, legacy external storage, hooking framework inside a game APK |

> **Bottom line:** it is a side-loaded Bedrock **client mod / cheat-style client** labelled "Gatyo". Nothing here is a Nukkit server implementation; "nukkit" is only a string inside the injected native library. Because it is debug-signed and contains native hooking code, treat it as untrusted: install only on a throwaway device/profile, never with a real Microsoft/Xbox account.

## 1. The injected DEX payload (`classes6.dex`, `classes5.dex`)

### `classes6.dex` — 31,120 bytes, 541 DEX strings

Keyword-matching strings (27):

```
GatyoFileCopy
GatyoGlassBackdrop
GatyoVideo.java
Lcom/mojang/minecraftpe/platforms/Bootstrap$1;
Lcom/mojang/minecraftpe/platforms/Bootstrap$2;
Lcom/mojang/minecraftpe/platforms/Bootstrap;
Lcom/mojang/minecraftpe/platforms/GatyoVideo$1;
Lcom/mojang/minecraftpe/platforms/GatyoVideo$2;
Lcom/mojang/minecraftpe/platforms/GatyoVideo$3;
Lcom/mojang/minecraftpe/platforms/GatyoVideo$4;
Lcom/mojang/minecraftpe/platforms/GatyoVideo;
Lcom/mojang/minecraftpe/platforms/GlassBackdrop$$ExternalSyntheticLambda0;
Lcom/mojang/minecraftpe/platforms/GlassBackdrop;
Lcom/mojang/minecraftpe/platforms/Platform1$1;
Lcom/mojang/minecraftpe/platforms/Platform1$2;
Lcom/mojang/minecraftpe/platforms/Platform1$3;
Lcom/mojang/minecraftpe/platforms/Platform1$4;
Lcom/mojang/minecraftpe/platforms/Platform1$5;
Lcom/mojang/minecraftpe/platforms/Platform1$6;
Lcom/mojang/minecraftpe/platforms/Platform1$FilePickerFragment$1;
Lcom/mojang/minecraftpe/platforms/Platform1$FilePickerFragment;
Lcom/mojang/minecraftpe/platforms/Platform1;
Lcom/mojang/minecraftpe/platforms/Platform2;
ReverseSigma
gatyo_file_picker
loadLibrary
setEGLContextClientVersion
```

All classes / descriptors in this dex:

```
Landroid/app/Activity;
Landroid/app/AlertDialog$Builder;
Landroid/app/AlertDialog;
Landroid/app/Application$ActivityLifecycleCallbacks;
Landroid/app/Application;
Landroid/app/Dialog;
Landroid/app/Fragment;
Landroid/app/FragmentManager;
Landroid/app/FragmentTransaction;
Landroid/content/ClipData$Item;
Landroid/content/ClipData;
Landroid/content/ClipboardManager;
Landroid/content/ContentProvider;
Landroid/content/ContentResolver;
Landroid/content/ContentValues;
Landroid/content/Context;
Landroid/content/DialogInterface$OnCancelListener;
Landroid/content/DialogInterface;
Landroid/content/Intent;
Landroid/content/res/AssetManager;
Landroid/database/Cursor;
Landroid/graphics/Bitmap$CompressFormat;
Landroid/graphics/Bitmap$Config;
Landroid/graphics/Bitmap;
Landroid/graphics/BitmapFactory$Options;
Landroid/graphics/BitmapFactory;
Landroid/graphics/Rect;
Landroid/graphics/SurfaceTexture$OnFrameAvailableListener;
Landroid/graphics/SurfaceTexture;
Landroid/graphics/drawable/ColorDrawable;
Landroid/graphics/drawable/Drawable;
Landroid/media/AudioAttributes$Builder;
Landroid/media/AudioAttributes;
Landroid/media/MediaPlayer$OnErrorListener;
Landroid/media/MediaPlayer$OnPreparedListener;
Landroid/media/MediaPlayer$OnVideoSizeChangedListener;
Landroid/media/MediaPlayer;
Landroid/net/Uri;
Landroid/opengl/GLSurfaceView$Renderer;
Landroid/opengl/GLSurfaceView;
Landroid/os/Build$VERSION;
Landroid/os/Bundle;
Landroid/os/Handler;
Landroid/os/HandlerThread;
Landroid/os/Looper;
Landroid/os/SystemClock;
Landroid/text/Editable;
Landroid/text/TextWatcher;
Landroid/view/KeyEvent;
Landroid/view/MotionEvent;
Landroid/view/PixelCopy$OnPixelCopyFinishedListener;
Landroid/view/PixelCopy;
Landroid/view/Surface;
Landroid/view/SurfaceHolder;
Landroid/view/SurfaceView;
Landroid/view/View$OnTouchListener;
Landroid/view/View;
Landroid/view/ViewGroup$LayoutParams;
Landroid/view/ViewGroup;
Landroid/view/Window;
Landroid/view/WindowManager$LayoutParams;
Landroid/view/WindowManager;
Landroid/widget/EditText;
Landroid/widget/TextView$OnEditorActionListener;
Landroid/widget/TextView;
Lcom/mojang/minecraftpe/platforms/Bootstrap$1;
Lcom/mojang/minecraftpe/platforms/Bootstrap$2;
Lcom/mojang/minecraftpe/platforms/Bootstrap;
Lcom/mojang/minecraftpe/platforms/GatyoVideo$1;
Lcom/mojang/minecraftpe/platforms/GatyoVideo$2;
Lcom/mojang/minecraftpe/platforms/GatyoVideo$3;
Lcom/mojang/minecraftpe/platforms/GatyoVideo$4;
Lcom/mojang/minecraftpe/platforms/GatyoVideo;
Lcom/mojang/minecraftpe/platforms/GlassBackdrop$$ExternalSyntheticLambda0;
Lcom/mojang/minecraftpe/platforms/GlassBackdrop;
Lcom/mojang/minecraftpe/platforms/Platform1$1;
Lcom/mojang/minecraftpe/platforms/Platform1$2;
Lcom/mojang/minecraftpe/platforms/Platform1$3;
Lcom/mojang/minecraftpe/platforms/Platform1$4;
Lcom/mojang/minecraftpe/platforms/Platform1$5;
Lcom/mojang/minecraftpe/platforms/Platform1$6;
Lcom/mojang/minecraftpe/platforms/Platform1$FilePickerFragment$1;
Lcom/mojang/minecraftpe/platforms/Platform1$FilePickerFragment;
Lcom/mojang/minecraftpe/platforms/Platform1;
Lcom/mojang/minecraftpe/platforms/Platform2;
Ldalvik/annotation/EnclosingClass;
Ldalvik/annotation/EnclosingMethod;
Ldalvik/annotation/InnerClass;
Ldalvik/annotation/MemberClasses;
Ldalvik/annotation/Signature;
Ljava/io/File;
Ljava/io/FileDescriptor;
Ljava/io/FileInputStream;
Ljava/io/FileOutputStream;
Ljava/io/IOException;
Ljava/io/InputStream;
Ljava/io/OutputStream;
Ljava/lang/CharSequence;
Ljava/lang/Exception;
Ljava/lang/Integer;
Ljava/lang/Math;
Ljava/lang/NumberFormatException;
Ljava/lang/Object;
Ljava/lang/Runnable;
Ljava/lang/String;
Ljava/lang/StringBuilder;
Ljava/lang/System;
Ljava/lang/Thread;
Ljava/lang/Throwable;
Ljava/nio/Buffer;
Ljava/nio/ByteBuffer;
Ljava/nio/charset/Charset;
Ljava/nio/charset/StandardCharsets;
Ljava/util/ArrayList;
Ljavax/microedition/khronos/egl/EGLConfig;
Ljavax/microedition/khronos/opengles/GL10;
```

All remaining strings (first 250):

```


()V
1
;
<clinit>
<init>
>;
ARGB_8888
Bootstrap.java
D8$$SyntheticClass
F
FF
FFF
FilePickerFragment
GatyoFileCopy
GatyoGlassBackdrop
GatyoVideo.java
GlassBackdrop.java
I
IF
II
III
IL
ILLL
ILLLL
J
L
LI
LIIL
LL
LLI
LLL
LLLL
LLLLLL
LLZ
Landroid/app/Activity;
Landroid/app/AlertDialog$Builder;
Landroid/app/AlertDialog;
Landroid/app/Application$ActivityLifecycleCallbacks;
Landroid/app/Application;
Landroid/app/Dialog;
Landroid/app/Fragment;
Landroid/app/FragmentManager;
Landroid/app/FragmentTransaction;
Landroid/content/ClipData$Item;
Landroid/content/ClipData;
Landroid/content/ClipboardManager;
Landroid/content/ContentProvider;
Landroid/content/ContentResolver;
Landroid/content/ContentValues;
Landroid/content/Context;
Landroid/content/DialogInterface$OnCancelListener;
Landroid/content/DialogInterface;
Landroid/content/Intent;
Landroid/content/res/AssetManager;
Landroid/database/Cursor;
Landroid/graphics/Bitmap$CompressFormat;
Landroid/graphics/Bitmap$Config;
Landroid/graphics/Bitmap;
Landroid/graphics/BitmapFactory$Options;
Landroid/graphics/BitmapFactory;
Landroid/graphics/Rect;
Landroid/graphics/SurfaceTexture$OnFrameAvailableListener;
Landroid/graphics/SurfaceTexture;
Landroid/graphics/drawable/ColorDrawable;
Landroid/graphics/drawable/Drawable;
Landroid/media/AudioAttributes$Builder;
Landroid/media/AudioAttributes;
Landroid/media/MediaPlayer$OnErrorListener;
Landroid/media/MediaPlayer$OnPreparedListener;
Landroid/media/MediaPlayer$OnVideoSizeChangedListener;
Landroid/media/MediaPlayer;
Landroid/net/Uri;
Landroid/opengl/GLSurfaceView$Renderer;
Landroid/opengl/GLSurfaceView;
Landroid/os/Build$VERSION;
Landroid/os/Bundle;
Landroid/os/Handler;
Landroid/os/HandlerThread;
Landroid/os/Looper;
Landroid/os/SystemClock;
Landroid/text/Editable;
Landroid/text/TextWatcher;
Landroid/view/KeyEvent;
Landroid/view/MotionEvent;
Landroid/view/PixelCopy$OnPixelCopyFinishedListener;
Landroid/view/PixelCopy;
Landroid/view/Surface;
Landroid/view/SurfaceHolder;
Landroid/view/SurfaceView;
Landroid/view/View$OnTouchListener;
Landroid/view/View;
Landroid/view/ViewGroup$LayoutParams;
Landroid/view/ViewGroup;
Landroid/view/Window;
Landroid/view/WindowManager$LayoutParams;
Landroid/view/WindowManager;
Landroid/widget/EditText;
Landroid/widget/TextView$OnEditorActionListener;
Landroid/widget/TextView;
Lcom/mojang/minecraftpe/platforms/Bootstrap$1;
Lcom/mojang/minecraftpe/platforms/Bootstrap$2;
Lcom/mojang/minecraftpe/platforms/Bootstrap;
Lcom/mojang/minecraftpe/platforms/GatyoVideo$1;
Lcom/mojang/minecraftpe/platforms/GatyoVideo$2;
Lcom/mojang/minecraftpe/platforms/GatyoVideo$3;
Lcom/mojang/minecraftpe/platforms/GatyoVideo$4;
Lcom/mojang/minecraftpe/platforms/GatyoVideo;
Lcom/mojang/minecraftpe/platforms/GlassBackdrop$$ExternalSyntheticLambda0;
Lcom/mojang/minecraftpe/platforms/GlassBackdrop;
Lcom/mojang/minecraftpe/platforms/Platform1$1;
Lcom/mojang/minecraftpe/platforms/Platform1$2;
Lcom/mojang/minecraftpe/platforms/Platform1$3;
Lcom/mojang/minecraftpe/platforms/Platform1$4;
Lcom/mojang/minecraftpe/platforms/Platform1$5;
Lcom/mojang/minecraftpe/platforms/Platform1$6;
Lcom/mojang/minecraftpe/platforms/Platform1$FilePickerFragment$1;
Lcom/mojang/minecraftpe/platforms/Platform1$FilePickerFragment;
Lcom/mojang/minecraftpe/platforms/Platform1;
Lcom/mojang/minecraftpe/platforms/Platform2;
Ldalvik/annotation/EnclosingClass;
Ldalvik/annotation/EnclosingMethod;
Ldalvik/annotation/InnerClass;
Ldalvik/annotation/MemberClasses;
Ldalvik/annotation/Signature;
Ljava/io/File;
Ljava/io/FileDescriptor;
Ljava/io/FileInputStream;
Ljava/io/FileOutputStream;
Ljava/io/IOException;
Ljava/io/InputStream;
Ljava/io/OutputStream;
Ljava/lang/CharSequence;
Ljava/lang/Exception;
Ljava/lang/Integer;
Ljava/lang/Math;
Ljava/lang/NumberFormatException;
Ljava/lang/Object;
Ljava/lang/Runnable;
Ljava/lang/String;
Ljava/lang/StringBuilder;
Ljava/lang/System;
Ljava/lang/Thread;
Ljava/lang/Throwable;
Ljava/nio/Buffer;
Ljava/nio/ByteBuffer;
Ljava/nio/charset/Charset;
Ljava/nio/charset/StandardCharsets;
Ljava/util/ArrayList;
Ljava/util/ArrayList<
Ljavax/microedition/khronos/egl/EGLConfig;
Ljavax/microedition/khronos/opengles/GL10;
MAX_IMPORT
MAX_VIDEO
MotionEventClick
PNG
Platform1.java
Platform2.java
REQUEST
ReverseSigma
SDK_INT
UTF_8
V
VF
VFF
VI
VII
VIIIIII
VIIL
VIZZL
VL
VLI
VLII
VLIII
VLIIIIIII
VLL
VLLIIIIII
VLLIIIIIII
VLLLL
VLLLLL
VLZ
VZ
VZFF
Z
ZILFZZ
ZL
ZLII
ZLIL
ZLJ
ZLL
ZLLL
ZLLZLJ
ZLZ
ZZ
[B
[F
[I
[Ljava/lang/String;
\|
_display_name
access$000
access$002
access$100
access$102
access$200
access$202
access$300
access$302
access$400
access$402
access$500
access$600
accessFlags
add
addCategory
addFlags
addSuppressed
addTextChangedListener
addView
afterTextChanged
allocateDirect
android.intent.action.CREATE_DOCUMENT
android.intent.action.OPEN_DOCUMENT
android.intent.category.OPENABLE
android.intent.extra.TITLE
append
appliedBlur
assets/icu/
beforeTextChanged
beginTransaction
bitmap
blurDialog
build
clamp
clear
clearFlags
clipboard
close
coerceToText
commitAllowingStateLoss
compress
context
copy
copyImage
copyPixelsToBuffer
create
createBitmap
createBlurWindow
decodeStream
```

### `classes5.dex` — 40,060 bytes, 578 DEX strings

Keyword-matching strings (7):

```
:• ModsCraft • 1.1-1.21:craft.pe:19132:156812
Lcom/modscraft/mcpepatch/KillerApplication;
Lcom/modscraft/mcpepatch/Patches;
Lcom/vologhat/mcpepatch/KillerApplication;
games/com.mojang/minecraftpe/external_servers.txt
games/com.mojang/minecraftpe/options.txt
patch
```

### `classes4.dex` — 1,776,336 bytes, 20,990 DEX strings

Keyword-matching strings (510):

```
 (https://developer.android.com/reference/com/google/android/play/core/integrity/model/IntegrityErrorCode.html#
, clientNoContextTakeover=
, clients=
, inAppMessageWebViewClientMaxOnPageFinishedWaitMs=
, injection=
Already managing a GoogleApiClient with id 
AndroidClientInfo{sdkVersion=
Attempted to call failure callbacks in CONNECTION_MODE_NONE. Callbacks should be disabled via GmsClientSupervisor
Attempted to call success callbacks in CONNECTION_MODE_NONE. Callbacks should be disabled via GmsClientSupervisor
AutoManageLifecycleHelper received onErrorResolutionFailed callback but no failing client ID is set
AutoValue_AndroidClientInfo.java
Billing Override Service Client was already closed and can't be reused. Please create another instance.
Billing client should have a valid listener but the provided is null.
BillingClient
BillingClientTesting
CLIENT_KEY
Cannot convert to JSON on client side.
Cannot inject members into a null reference
CejOszOKtwQmaE
Client does not support ProductDetails.
Client does not support extra params.
Client does not support get purchase history.
Client does not support in-app messages.
Client does not support multi-item purchases.
Client does not support offer_id_token.
Client does not support price change confirmation.
Client does not support subscriptions update.
Client does not support subscriptions.
Client does not support user choice billing.
Client is already in the process of connecting to Billing Override Service.
Client is already in the process of connecting to billing service.
Client state no longer CONNECTING, returning service disconnected.
Client was already closed and can't be reused. Please create another instance.
ClientSettings must not be null
CompositeGoogleApiClient should not be used without any APIs that require sign-in.
Context class loader is null. Must be running in test mode. Skip patching.
Current client doesn't support alternative billing only.
Current client doesn't support external offer.
Current client doesn't support extra params for buy intent.
Current client doesn't support get billing config.
Current client doesn't support multi-item purchases.
Current client doesn't support purchases with ProductDetails.
Current client doesn't support showing in-app messages.
Current client doesn't support subscriptions.
CustomTabsClient
CustomTabsClient.java
DefaultExecutor was shut down. This error indicates that Dispatchers.shutdown() was invoked prior to completion of exiting coroutines, leaving coroutines in incomplete state. Please refer to Dispatchers.shutdown documentation for more details
DefaultInAppMessageWebViewClientListener.kt
Dispatchers.Main[missing
Each API in the isOptionalMap must have a corresponding client in the clients map.
Each ClientCallbacks must have a corresponding API in the isOptionalMap
Failure while trying to obtain ApplicationInfo from Context. Must be running in test mode. Skip patching.
Failure while trying to obtain Context class loader. Must be running in test mode. Skip patching.
GET_WEB_CHROME_CLIENT
GET_WEB_VIEW_CLIENT
GmsClientEvents
GoogleApiClient #
GoogleApiClient instance cannot be null
GoogleApiClient is not configured to use the API required for this call.
HTTP GET of {}
HTTP context may not be null
HTTP message may not be null
HTTP parameters may not be null
HTTP request may not be null
HTTP response code was 
HTTP response may not be null
HoOkGmkrMSiXg
IN_APP_MESSAGE_WEBVIEW_CLIENT_MAX_ONPAGEFINISHED_WAIT_KEY
IS_FLOW_FROM_FIRST_PARTY_CLIENT
InAppMessageWebViewClient.kt
Landroid/view/KeyEvent$DispatcherState;
Landroid/webkit/WebChromeClient;
Landroid/webkit/WebViewClient;
Landroid/webkit/WebViewRenderProcessClient;
Landroidx/activity/OnBackPressedDispatcher;
Landroidx/activity/OnBackPressedDispatcherOwner;
Landroidx/activity/ViewTreeOnBackPressedDispatcherOwner;
Landroidx/appcompat/widget/ResourceManagerInternal$ResourceManagerHooks;
Landroidx/browser/customtabs/CustomTabsClient$1;
Landroidx/browser/customtabs/CustomTabsClient$2;
Landroidx/browser/customtabs/CustomTabsClient;
Landroidx/core/view/KeyEventDispatcher$Component;
Landroidx/core/view/KeyEventDispatcher;
Landroidx/emoji2/text/EmojiCompat$ListenerDispatcher;
Landroidx/fragment/app/FragmentLifecycleCallbacksDispatcher;
Landroidx/webkit/ServiceWorkerClientCompat;
Landroidx/webkit/WebViewRenderProcessClient;
Landroidx/webkit/internal/ServiceWorkerClientAdapter;
Landroidx/webkit/internal/WebViewRenderProcessClientFrameworkAdapter;
Lcom/android/billingclient/api/AccountIdentifiers;
Lcom/android/billingclient/api/AcknowledgePurchaseParams$Builder;
Lcom/android/billingclient/api/AcknowledgePurchaseParams;
Lcom/android/billingclient/api/AcknowledgePurchaseResponseListener;
Lcom/android/billingclient/api/AlternativeBillingOnlyAvailabilityListener;
Lcom/android/billingclient/api/AlternativeBillingOnlyInformationDialogListener;
Lcom/android/billingclient/api/AlternativeBillingOnlyReportingDetails;
Lcom/android/billingclient/api/AlternativeBillingOnlyReportingDetailsListener;
Lcom/android/billingclient/api/BillingClient$Builder;
Lcom/android/billingclient/api/BillingClient;
Lcom/android/billingclient/api/BillingClientImpl;
Lcom/android/billingclient/api/BillingClientStateListener;
Lcom/android/billingclient/api/BillingConfig;
Lcom/android/billingclient/api/BillingConfigResponseListener;
Lcom/android/billingclient/api/BillingFlowParams$Builder;
Lcom/android/billingclient/api/BillingFlowParams$ProductDetailsParams$Builder;
Lcom/android/billingclient/api/BillingFlowParams$ProductDetailsParams;
Lcom/android/billingclient/api/BillingFlowParams$SubscriptionUpdateParams$Builder;
Lcom/android/billingclient/api/BillingFlowParams$SubscriptionUpdateParams$ReplacementMode;
Lcom/android/billingclient/api/BillingFlowParams$SubscriptionUpdateParams;
Lcom/android/billingclient/api/BillingFlowParams;
Lcom/android/billingclient/api/BillingResult$Builder;
Lcom/android/billingclient/api/BillingResult;
Lcom/android/billingclient/api/ConsumeParams$Builder;
Lcom/android/billingclient/api/ConsumeParams;
Lcom/android/billingclient/api/ConsumeResponseListener;
Lcom/android/billingclient/api/ExternalOfferAvailabilityListener;
Lcom/android/billingclient/api/ExternalOfferInformationDialogListener;
Lcom/android/billingclient/api/ExternalOfferReportingDetails;
Lcom/android/billingclient/api/ExternalOfferReportingDetailsListener;
Lcom/android/billingclient/api/GetBillingConfigParams$Builder;
```

### `classes3.dex` — 293,764 bytes, 2,456 DEX strings

Keyword-matching strings (3):

```
Ljava/net/HttpURLConnection;
http
https
```

## 2. Custom native libraries

### `lib/arm64-v8a/libReverseSigma.so`

- size 6,804,944 B (6.49 MiB), compressed 4.09 MiB, CRC `32df5904`, zip timestamp `(2026, 11, 9, 20, 53, 22)`
- ELF magic `7f454c46`, class=2 (64-bit), data=1, machine=0x00b7
- keyword counts in first 6.49 MiB: {'gatyo': 76, 'nukkit': 6, 'minecraft': 54, 'mojang': 29, 'libminecraftpe': 1, 'dobby': 13, 'gdb': 1, 'dlopen': 1, 'hook': 18, 'clickgui': 15, '1.21.111': 10, 'dev': 35, 'debug': 22, 'http://': 1, 'https://': 5}
- matching printable strings (27 shown, max 60):

```
A64HookFunctionV
A64HookFunction
MSHookFunction
MSHookX86_64
MSHookThumb
DobbyHook
Java_com_mojang_minecraftpe_platforms_Platform2_init
Java_com_mojang_minecraftpe_platforms_Platform2_resize
Java_com_mojang_minecraftpe_platforms_Platform2_pollTextRequest
Java_com_mojang_minecraftpe_platforms_Platform2_pollMapartClose
Java_com_mojang_minecraftpe_platforms_Platform2_pollFileRequest
Java_com_mojang_minecraftpe_platforms_Platform2_fileResult
Java_com_mojang_minecraftpe_platforms_Platform2_submitText
Java_com_mojang_minecraftpe_platforms_Platform2_getBlurRadius
Java_com_mojang_minecraftpe_platforms_Platform2_setBlurSupported
Java_com_mojang_minecraftpe_platforms_Platform2_setStorageDirs
Java_com_mojang_minecraftpe_platforms_Platform2_pollIrisClipboard
Java_com_mojang_minecraftpe_platforms_Platform2_submitIrisClipboard
Java_com_mojang_minecraftpe_platforms_Platform2_getExtraRects
Java_com_mojang_minecraftpe_platforms_Platform2_step
Java_com_mojang_minecraftpe_platforms_Platform2_imgui_Shutdown
Java_com_mojang_minecraftpe_platforms_Platform2_MotionEventClick
Java_com_mojang_minecraftpe_platforms_Platform2_getWindowRect
Java_com_mojang_minecraftpe_platforms_Platform2_getGlassCaptureRate
Java_com_mojang_minecraftpe_platforms_Platform2_submitGlassBackdrop
Faltan firmas o hooks de Bedrock 1.21.111 arm64.
Welcome to Gatyo
```

### `lib/arm64-v8a/libmaesdk.so`

- size 6,621,376 B (6.31 MiB), compressed 1.65 MiB, CRC `e800cd08`, zip timestamp `(2026, 11, 9, 20, 53, 10)`
- ELF magic `7f454c46`, class=2 (64-bit), data=1, machine=0x00b7
- keyword counts in first 6.31 MiB: {'maesdk': 2, 'dlopen': 1, 'hook': 4, 'dev': 285, 'debug': 153, 'http://': 2, 'https://': 4}
- matching printable strings (1 shown, max 60):

```
libmaesdk.so
```

### `lib/arm64-v8a/libminecraftpe.so`

- size 280,201,408 B (267.22 MiB), compressed 78.32 MiB, CRC `35cee462`, zip timestamp `(2026, 11, 9, 20, 53, 10)`
- ELF magic `7f454c46`, class=2 (64-bit), data=1, machine=0x00b7
- keyword counts in first 80.00 MiB: {'maesdk': 2, 'minecraft': 19585, 'mojang': 162, 'libminecraftpe': 2, 'xhook': 1, 'frida': 1, 'gdb': 46, 'dlopen': 2, 'hook': 112, 'inject': 110, 'dev': 4242, 'debug': 2350, 'http://': 36, 'https://': 270}
- matching printable strings (2 shown, max 60):

```
libmaesdk.so
libminecraftpe.so
```

### `lib/arm64-v8a/libfmod.so`

- size 1,159,088 B (1.11 MiB), compressed 556.57 KiB, CRC `c2eda8f6`, zip timestamp `(2026, 11, 9, 20, 53, 10)`
- ELF magic `7f454c46`, class=2 (64-bit), data=1, machine=0x00b7
- keyword counts in first 1.11 MiB: {'dlopen': 1, 'dev': 6, 'debug': 5, 'http://': 1, 'https://': 2}
- matching printable strings (0 shown, max 60):

```
```

## 3. Hidden / duplicated payload

| | `lib/arm64-v8a/libReverseSigma.so` | `assets/assets/icu/demo.dat` |
| --- | ---: | ---: |
| size | 6,804,944 | 6,804,944 |
| SHA-256 | `12ab609dde72b0443c0d438ef46f6ced524e85cc58da252c60a0011ce6e59cc5` | `12ab609dde72b0443c0d438ef46f6ced524e85cc58da252c60a0011ce6e59cc5` |
| identical bytes | **True** | |

The custom `libReverseSigma.so` is **also embedded a second time** disguised as `assets/assets/icu/demo.dat` — a common trick to smuggle an extra native payload or to satisfy a loader that reads an asset path.

## 4. Decoded `res/xml` resources

### `res/xml/file_provider_paths.xml` (2080 B)

```xml
<paths  />
<files-path name="screenshots" path="../games/com.mojang/Screenshots/" />
<files-path name="screenshotsVr" path="../games/com.mojang/vr/Screenshots/" />
<files-path name="screenshotsTrial" path="../games/com.mojang.trial/Screenshots/" />
<files-path name="screenshotsVrTrial" path="../games/com.mojang.trial/vr/Screenshots/" />
<external-files-path name="screenshotsExternal" path="games/com.mojang/Screenshots" />
<external-files-path name="screenshotsExternalVr" path="games/com.mojang/vr/Screenshots" />
<external-files-path name="screenshotsExternalTrial" path="games/com.mojang.trial/Screenshots" />
<external-files-path name="screenshotsExternalVrTrial" path="games/com.mojang.trial/vr/Screenshots" />
<external-path name="screenshotsExternalLegacy" path="games/com.mojang/Screenshots" />
<external-path name="screenshotsExternalLegacyVr" path="games/com.mojang/vr/Screenshots" />
<external-path name="screenshotsExternalLegacyTrial" path="games/com.mojang.trial/Screenshots" />
<external-path name="screenshotsExternalLegacyVrTrial" path="games/com.mojang.trial/vr/Screenshots" />
```

### `res/xml/image_share_filepaths.xml` (308 B)

```xml
<paths  />
<files-path name="image_provider_images" path="image_provider/" />
```

### `res/xml/network_security_config.xml` (700 B)

```xml
<network-security-config  />
<base-config cleartextTrafficPermitted="true" />
<trust-anchors  />
<certificates src="system" />
<debug-overrides  />
<trust-anchors  />
<certificates src="user" />
```

(4 binary XML resources under `res/xml/` scanned.)

## 5. Build / packaging metadata

### `META-INF/com/android/build/gradle/app-metadata.properties` (56 B)

```
appMetadataVersion=1.1
androidGradlePluginVersion=8.1.2

```

### `META-INF/MANIFEST.MF` (5,093,763 B)

```
Manifest-Version: 1.0

Name: AndroidManifest.xml
SHA-256-Digest: aiUn81A1tG257hHZjENLqkWYiIRSHFmslFwKMqglatk=

Name: DebugProbesKt.bin
SHA-256-Digest: rhvucBnNEU+ZCwHnUxbVyA7AobB9XKmn7+fEZvf5z+U=

Name: LICENSE-junit.txt
SHA-256-Digest: lki7KJG5gTlwvdto1L6KXm7IKA0BgKU9+ykja1ecVbs=

Name: META-INF/androidx.activity_activity.version
SHA-256-Digest: rLV6cTWy19bmZfZ/BW4hNTAjuTg19U3vGuUjv3bxv7M=

Name: META-INF/androidx.annotation_annotation-experimental.version
SHA-256-Digest: FXXhr0qV8S9wtO5qatzoFglT2T6hfcJhG5CIPMw607g=

Name: META-INF/androidx.appcompat_appcompat-resources.version
SHA-256-Digest: rLV6cTWy19bmZfZ/BW4hNTAjuTg19U3vGuUjv3bxv7M=

Name: META-INF/androidx.appcompat_appcompat.version
SHA-256-Digest: rLV6cTWy19bmZfZ/BW4hNTAjuTg19U3vGuUjv3bxv7M=

Name: META-INF/androidx.arch.core_core-runtime.version
SHA-256-Digest: yJuHwmLp1f/SDnOqx0oXcq3Mn1ohaCzDOtz1CG5f71w=

Name: META-INF/androidx.browser_browser.version
SHA-256-Digest: ZNI/hY71Gw+Zbklm1OJ8A3G0N+LSeHiQsfetItTsVmM=

Name: META-INF/androidx.core_core-ktx.version
SHA-256-Digest: PrHvlLWJDKcnFYsQYUJoXIczsKzlvLTPPwrBT58GQ/Q=

Name: META-INF/androidx.core_core-splashscreen.version
SHA-256-Digest: Ag/J4FT8okY0N4F0LNUnwx4cpd4yf4y0QVBGTMBGS5U=

Name: META-INF/androidx.core_core.version
SHA-256-Digest: PrHvlLWJDKcnFYsQYUJoXIczsKzlvLTPPwrBT58GQ/Q=

Name: META-INF/androidx.cursoradapter_cursoradapter.version
SHA-256-Digest: WYVJhIUxBN9cNT4vaBoV/HkkdC+aLkaMKa8kjc5FzgM=

Name: META-INF/androidx.customview_customview.version
SHA-256-Digest: WYVJhIUxBN9cNT4vaBoV/HkkdC+aLkaMKa8kjc5FzgM=

Name: META-INF/androidx.documentfile_documentfile.version
SHA-256-Digest: WYVJhIUxBN9cNT4vaBoV/HkkdC+aLkaMKa8kjc5FzgM=

Name: META-INF/androidx.drawerlayout_drawerlayout.version
SHA-256-Digest: WY
```

### `internal_class_list.txt` (19,085 B)

```
com.braze.analytics.ContentCardsAnalyticsProvider
com.braze.analytics.ContentCardsAnalyticsProvider$Companion
com.braze.analytics.FeedAnalyticsProvider
com.braze.analytics.FeedAnalyticsProvider$Companion
com.braze.analytics.ICardAnalyticsProvider
com.braze.analytics.ICardAnalyticsProvider$Companion
com.braze.communication.HttpConnector
com.braze.communication.HttpConnector$Companion
com.braze.communication.HttpConnectorFactory
com.braze.communication.HttpConnectorFactory$Companion
com.braze.communication.IHttpConnector
com.braze.communication.IHttpConnector$Companion
com.braze.communication.LoggedHttpDecorator
com.braze.communication.LoggedHttpDecorator$Companion
com.braze.communication.RequestHeaderProvider
com.braze.communication.RequestHeaderProvider$Companion
com.braze.communication.TLSSocketFactory
com.braze.communication.TLSSocketFactory$Companion
com.braze.communication.UrlConnectionProvider
com.braze.communication.UrlConnectionProvider$Companion
com.braze.configuration.OfflineUserStorageProvider
com.braze.configuration.OfflineUserStorageProvider$Companion
com.braze.coroutine.SerialCoroutineScope
com.braze.coroutine.SerialCoroutineScope$Companion
com.braze.dispatch.AutomaticDispatchDecorator
com.braze.dispatch.AutomaticDispatchDecorator$Companion
com.braze.dispatch.DataSyncConfigurationProvider
com.braze.dispatch.DataSyncConfigurationProvider$Companion
com.braze.dispatch.DataSyncPolicyProvider
com.braze.dispatch.DataSyncPolicyProvider$Companion
com.braze.dispatch.DispatchManager
com.braze.dispatch.DispatchManager$Companion
com.braze.dispatch.IDispatchManager
com.braze.dispatch.IDispatchManager$Companion
com.braze.enums.EventType
com.braze.enums.EventType$Companion
com.braze.enums.NetworkLevel
com.braze.enums.NetworkLevel$Companion
com.braze.enums.SessionState
com
```

## 6. Global keyword sweep (bounded per entry)

Scanned 14,385 entries (≤4 MiB each).

- **`nukkit`**: 12 occurrences in 2 files → `lib/arm64-v8a/libReverseSigma.so` (6), `assets/assets/icu/demo.dat` (6)
- **`gatyo`**: 161 occurrences in 3 files → `lib/arm64-v8a/libReverseSigma.so` (76), `assets/assets/icu/demo.dat` (76), `classes6.dex` (9)
- **`gatux`**: 0 occurrences in 0 files → not found
- **`reversesigma`**: 1 occurrences in 1 files → `classes6.dex` (1)
- **`sigma`**: 10 occurrences in 2 files → `classes2.dex` (9), `classes6.dex` (1)
- **`maesdk`**: 6 occurrences in 4 files → `classes2.dex` (2), `lib/arm64-v8a/libmaesdk.so` (2), `classes4.dex` (1), `lib/arm64-v8a/libminecraftpe.so` (1)
- **`modscraft`**: 4 occurrences in 2 files → `classes5.dex` (3), `classes2.dex` (1)
- **`mcpepatch`**: 4 occurrences in 2 files → `classes5.dex` (3), `classes2.dex` (1)
- **`dobby`**: 26 occurrences in 2 files → `lib/arm64-v8a/libReverseSigma.so` (13), `assets/assets/icu/demo.dat` (13)
- **`and64inlinehook`**: 0 occurrences in 0 files → not found
- **`xhook`**: 0 occurrences in 0 files → not found
- **`frida`**: 13 occurrences in 8 files → `classes.dex` (4), `assets/assets/resource_packs/vanilla/splashes.json` (2), `assets/assets/resource_packs/vanilla/contents.json` (2), `assets/assets/resource_packs/oreui/texts/en_GB.lang` (1), `assets/assets/resource_packs/oreui/texts/en_US.lang` (1), `assets/assets/resource_packs/vanilla/textures/textures_list.json` (1), `assets/assets/credits/credits.json` (1), `lib/arm64-v8a/libc++_shared.so` (1)
- **`b190`**: 6 occurrences in 1 files → `classes2.dex` (6)

## 7. What this APK actually is

- Base: **stock Minecraft Bedrock / PE 1.21.111.1 (versionCode 952111101)**, package `com.mojang.minecraftpe`, arm64-v8a only, `libminecraftpe.so` 267 MiB.
- It was **repacked**: the ZIP carries a late-stage timestamp group (20:53:20–20:53:22) that injected `classes6.dex`, `libReverseSigma.so`, a duplicate copy under `assets/assets/icu/demo.dat`, and a fresh `META-INF/ANDROIDD.{RSA,SF}` + `MANIFEST.MF`.
- Manifest patched: app label `Gatyo`, custom `Application` class `com.modscraft.mcpepatch.KillerApplication`, custom `networkSecurityConfig`, `requestLegacyExternalStorage` / `preserveLegacyExternalStorage` / `hasFragileUserData`.
- Signed with the public **Android Debug** key (`CN=Android Debug`), v1 + v2 + v3 signature schemes. That is a development/sideload signature, not a Play Store key, and anyone with the standard debug key can re-sign it.
- `libmaesdk.so`, `libfmod.so`, `libconscrypt_jni.so`, `libc++_shared.so` and `libMediaDecoders_Android.so` are **stock Bedrock SDK libraries** (they are `DT_NEEDED` dependencies of `libminecraftpe.so`). The only clearly injected native payload is `libReverseSigma.so`.
- `libReverseSigma.so` is the client: it contains `Welcome to Gatyo`, `Faltan firmas o hooks de Bedrock 1.21.111 arm64.` (Spanish: "missing signatures or hooks for Bedrock 1.21.111 arm64"), Dobby / `A64HookFunction` / `MSHookFunction` hooking symbols, `clickgui`, `nukkit`, and a JNI bridge to `com.mojang.minecraftpe.platforms.Platform2` with an ImGui overlay, glass/blur backdrop, file picker, video, clipboard and mapart helpers.
- `classes5.dex` carries the patcher signature `• ModsCraft • 1.1-1.21:craft.pe:19132:156812` and `com.modscraft.mcpepatch.KillerApplication` / `com.vologhat.mcpepatch.KillerApplication`; `classes6.dex` is the Gatyo Java-side shim added last.
- "nukkit" is real: it appears 12 times inside `libReverseSigma.so` and its hidden duplicate (section 6). "gatux" appears **0 times**, so despite the similar name this APK is unrelated to the Gatux Linux/mcpelauncher C++ mod analysed earlier.
- `frida` hits in section 6 are false positives from vanilla splash/credits text, not anti-instrumentation code.
- `res/xml/network_security_config.xml` allows cleartext HTTP and trusts user CAs in debug-overrides — typical for a sideloaded dev build and useful for proxy/MITM debugging.
- Static analysis only: nothing was executed, installed, decompiled to source, or modified.

