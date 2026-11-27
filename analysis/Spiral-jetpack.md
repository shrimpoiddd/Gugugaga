# Spiral `jetpack` (Movement)

Clarified behavior: **always full-forward joystick, no sprint flag**. The module
is implemented in **both** the re-signed APK and the browser preview. It is
**OFF by default** so you can toggle it when you want it.

## Where it is

- APK: **ClickGUI → Movement → `jetpack`**.
- Web preview: the **Movement** window contains `jetpack`; with it ON, the
  on-screen joystick knob is pushed fully forward and the status line shows
  `jetpack FULL`. No sprint indicator or sprint flag is added.

## APK behavior

The APK module reuses the existing native `alwaysSprinting` Movement
descriptor and BSS gate (`0x697bb0`). The following length-preserving/static
changes are applied to both native copies (`libReverseSigma.so` and the hidden
`assets/assets/icu/demo.dat` copy):

1. The descriptor key, Spanish/English names and descriptions are rewritten
   in place to `jetpack` and "Forces joystick fully forward; no sprint."
   No new `.data.rel.ro` relocations are introduced.
2. The old `alwaysSprinting → setSprinting(true)` call at `0x33c820` is NOPed.
   The module therefore never sets a sprint flag.
3. The Android SCROLL input branch at `0x204f0c` is routed to a small
   PC-relative stub in the existing appended R+X page. While the `jetpack`
   BSS gate is ON, the stub writes axis values `(x=0.0, y=1.0)` to the
   input-state fields `+0xe50` / `+0xe54` and returns; while OFF it performs
   the original `AMotionEvent_getAxisValue` calls unchanged.
4. The stub uses `ADRP`/`BL` PC-relative addressing, so it remains valid under
   the `ET_DYN` library's ASLR load bias. No absolute virtual-address qwords
   are stored in the appended segment.

No standalone native `.so`, private `config.json`, color-code renderer, or
separate Chat-suffix web module was added. A web `jetpack` module *was* added
because the user selected "both APK + browser preview".

## Config / import

A clean install does **not** require an import: the module is visible in
Movement and its compiled gate starts OFF. Toggle it in ClickGUI.

If an old private `config.json` overrides compiled defaults, use one of these
attached release assets:

- [`Spiral-all.config.json`](../config/Spiral-all.config.json) /
  [`.txt`](../config/Spiral-all.txt) — one-file fallback for Chat suffix,
  PopCounter, targeting, 22/6 messages and `jetpack:false`.
- [`Spiral-jetpack.config.json`](../config/Spiral-jetpack.config.json) /
  [`.txt`](../config/Spiral-jetpack.txt) — single key `jetpack:true` if you
  want the module enabled immediately after import.

Use **Profiles → Import**, or merge the flat key into the client's private
`config.json`. The combined preset deliberately leaves `jetpack` OFF so
importing all settings does not start moving you unexpectedly.

## Validation and limits

Static checks cover the combined/dedicated presets, web module registry,
native descriptor rewrites, NOPed sprint call, input-handler BL/B targets,
jetpack stub rebuild/SHA, ET_DYN-safe PC-relative tables, R+X (not W+X)
mapping, and both identical ELF copies. `npm test` includes
[`tests/jetpack.test.js`](../tests/jetpack.test.js).

**Static only.** This environment never installs or runs the APK. There is no
device/runtime proof of ClickGUI visibility, import flow, actual movement,
joystick-axis sign/direction, or that `+1.0` on axis 10 is the exact "forward"
direction on every controller/device. If the module moves the wrong way or
does nothing on-device, capture a device log; that is a runtime issue beyond
these static verifiers.
