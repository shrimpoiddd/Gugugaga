# Gatux Web

A **runnable web port of the Gatux client** found in your Google Drive as `Gatux-main.zip`.

The ZIP contains `Gatux-main/`: a C++20 **Android x86_64 (bionic) shared library** (`gatux.so`)
for Minecraft Bedrock on Linux via [mcpelauncher](https://github.com/minecraft-linux). It is
loaded by the launcher's ModLoader (`mod_preinit` / `mod_init`) and draws a Dear ImGui
ClickGUI + HUD overlay from the game-window swap-buffers callback. Version `0.2.0`.

## Why this is a web port, not `gatux.so`

The original build needs the Android NDK 27.2.12479018, `cmake >= 3.22`, `ninja`, GL/SDL
headers, the `io.mrarm.mcpelauncher` flatpak and a Minecraft Bedrock installation. This
sandbox has none of those (no NDK, no cmake/ninja, no GL/SDL dev headers, no Minecraft),
so the native `.so` cannot be compiled or run here. Instead this app **re-implements the
mod's engine and UI in the browser**, transcribed from the C++ sources: same module
registry, same settings/defaults, same geometry, same key codes, same `config.json`.

## Run it

```sh
npm start            # http://0.0.0.0:3000  (PORT=8080 npm start to change port)
npm test             # config-schema + server integration tests (no dependencies)
```

No install step: the server (`server.js`) is plain Node with zero npm dependencies, and the
client is plain ES modules + CSS. The dev preview is already running in this session.

The preview opens with the ClickGUI visible (the mod itself starts in-game). Use
`?menu=0` to start in game, and `?menu=1&expand=fps,clock` to open with those
modules' settings expanded — the equivalent of `GATUX_DEBUG_MENU` / `GATUX_DEBUG_EXPAND`.

## Controls (same as the mod)

| Action | Key / mouse |
| --- | --- |
| Open / close ClickGUI | **Right Shift** or **Insert** (also the `MENÚ` button) |
| Close menu | **Esc** |
| Toggle a module | Left click on its row |
| Open a module's settings | Right click on its row |
| Drag a category window | Drag its header |
| Collapse a window | Right click on its header |
| Bool / action setting | Left click |
| Float / int setting | Click or drag horizontally on the row |
| Enum setting | Left click = next, right click = previous |
| Color setting | Left click opens the picker (RGB + alpha) |
| Keybind | Click the `Tecla` row, press a key; **Esc** clears, right click removes |
| Move HUD elements | Open the menu, then drag any HUD element |
| Chat (keybind suppression demo) | **T**, then type; Esc/Enter closes |

Keybinds only fire while "in game" (menu closed, not typing), matching `input.cpp`.
Right Shift / Insert cannot be bound, and Esc clears a capture.

## What is ported

| Original C++ | Web port | Notes |
| --- | --- | --- |
| `modules/hud/hud_modules.cpp` | `src/modules.js`, `src/hud.js` | Watermark, FPS, CPS, Keystrokes, Reloj with all settings/defaults |
| `modules/client/clickgui_module.cpp` | `src/modules.js` | Gato palette + scale/backdrop/descriptions/reset actions |
| `modules/manager.cpp`, `module.cpp` | `src/main.js` | `frame()`: keybind presses → toggles, `onFrame()` actions |
| `ui/clickgui.cpp` | `src/clickgui.js`, `styles.css` | 5 category windows, W=215·s, header 32·s, rows 26·s, settings 22·s, icons, counts, descriptions tooltip |
| `ui/ui.cpp`, `hud/hud_common.cpp` | `src/hud.js`, `styles.css` | HUD editing with drag, 18·s text, 9×5·s padding, 6·s rounding, shadow text |
| `input/input.cpp`, `sdk/.../gamewindow_api.h` | `src/input.js` | GameWindow KeyCodes, CPS ring buffer, key capture, Spanish key names |
| `config/config.cpp` | `src/config.js`, `server.js` | `config.json` v1 schema, type checks, clamping, 1 s debounce, atomic tmp+rename, `.broken` recovery |
| `third_party/imgui`, `nlohmann/json` | DOM + CSS, `JSON` | visual equivalents, no vendored C++ |
| `tools/gatuxctl`, `render/overlay.cpp` | `server.js`, `src/world.js` | procedural "game view" instead of the real game framebuffer |

`Visual` still shows `Proximamente`; `Utilidad` contains Send pop messages, and
`Movement` contains the `jetpack` module (forces the preview joystick fully
forward, no sprint flag, OFF by default). ClickGUI is always on
(`canToggle() == false`).

## config.json compatibility

`data/config.json` is written by the server with the exact shape from `config.cpp::save()`:

```json
{
  "version": 1,
  "gui": { "windows": { "hud": [x, y, collapsed], "...": [] } },
  "modules": {
    "fps": { "enabled": true, "key": 0, "pos": [0.01, 0.09],
             "settings": { "scale": 1, "background": true, "text": [0.96, 0.94, 1, 1], "bg": [0.07, 0.05, 0.11, 0.55] } }
  }
}
```

- Colors are ImVec4 `[r,g,b,a]` floats, rounded to 4 decimals. Actions are never stored.
- `EXPORTAR` downloads it, `IMPORTAR` loads one, `CONFIG` shows it live, `RESET` restores defaults.
- A broken file is renamed to `config.json.broken` and the app starts with defaults (never crashes).
- Key codes are the GameWindow Windows-virtual-key values, so binds survive a round trip to the mod.

## Building the original `gatux.so` (on a real machine)

The extracted ZIP is kept locally at `.gatux-src/Gatux-main/` (gitignored). From there:

```sh
cmake --preset x86_64          # needs ANDROID_NDK (see CMakePresets.json)
cmake --build --preset x86_64
tools/gatuxctl run             # installs gatux.so into the flatpak profile and launches the game
```

See `.gatux-src/Gatux-main/README.md` for the full Spanish documentation, debug switches
(`GATUX_DEBUG_MENU`, `GATUX_DEBUG_DUMP`, `GATUX_DEBUG_EXPAND`, …) and module descriptions.

## Files

```
index.html          app shell            styles.css        ClickGUI/HUD styling
src/main.js         frame loop           src/modules.js    module + setting registry
src/clickgui.js     category windows     src/hud.js        HUD modules + drag editing
src/input.js        keys/CPS/binds       src/config.js     config.json load/save
src/world.js        procedural backdrop  server.js         zero-dep static + config API
tests/              node:test suite      data/             generated config.json (gitignored)
```

Third-party credits from the ZIP: Dear ImGui v1.93.0 (MIT), nlohmann/json v3.12.0 (MIT).
