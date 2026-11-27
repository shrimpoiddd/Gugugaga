import test from 'node:test';
import assert from 'node:assert/strict';

import {
  CONFIG_VERSION, createState, findModule, getSetting, resetState,
} from '../src/modules.js';
import { applyConfig, parseConfigText, serializeConfig } from '../src/config.js';
import { codeToKey, keyName, GW, isToggleKey } from '../src/input.js';

test('default config matches config.cpp save() schema', () => {
  const state = createState();
  const json = serializeConfig(state);
  assert.equal(json.version, CONFIG_VERSION);
  assert.deepEqual(Object.keys(json.gui.windows).sort(), ['client', 'hud', 'movement', 'utility', 'visual']);
  assert.deepEqual(Object.keys(json.modules).sort(), ['clickgui', 'clock', 'cps', 'fps', 'jetpack', 'keystrokes', 'sendpopmessages', 'watermark']);
  assert.equal(json.modules.watermark.enabled, true);
  assert.equal(json.modules.fps.enabled, true);
  assert.equal(json.modules.clickgui.enabled, true);
  assert.deepEqual(json.modules.watermark.pos, [0.01, 0.04]);
  assert.equal(json.modules.clickgui.settings.resetHud, undefined, 'actions are never persisted');
  assert.equal(json.modules.clickgui.settings.resetLayout, undefined);
  assert.deepEqual(json.modules.clickgui.settings.accent, [0.6588, 0.3333, 0.9686, 1]);
  assert.equal(json.modules.keystrokes.settings.rounding, 5);
  assert.equal(json.modules.keystrokes.settings.mode, undefined);
  assert.equal(json.modules.cps.settings.mode, 1);
});

test('serialize -> apply -> serialize is lossless', () => {
  const a = createState();
  findModule(a, 'cps').enabled = true;
  findModule(a, 'clock').key = 67; // 'C'
  getSetting(findModule(a, 'watermark'), 'version').value = true;
  getSetting(findModule(a, 'keystrokes'), 'scale').value = 1.75;
  getSetting(findModule(a, 'clickgui'), 'accent').value = [0.1, 0.2, 0.3, 0.4];
  a.guiWindows.hud = { x: 120, y: 240, collapsed: true };
  a.modules.find((m) => m.hud).pos = [0.4321, 0.8765];

  const json = serializeConfig(a);
  const b = createState();
  assert.equal(applyConfig(b, json).status, 'ok');
  assert.deepEqual(serializeConfig(b), json);
});

test('invalid / out-of-range values are ignored or clamped, like config.cpp', () => {
  const state = createState();
  const fps = findModule(state, 'fps');
  fps.enabled = false; // so an invalid `enabled` is proven to be ignored
  const cfg = {
    version: 1,
    gui: { windows: { hud: [10, 20, true], visual: ['bad', 2, false] } },
    modules: {
      fps: { enabled: 'yes', key: 65, pos: [5, -3], settings: { scale: 99, background: 'no', text: [1, 2, 3] } },
      cps: { enabled: true, settings: { mode: 42 } },
      clock: { enabled: true, settings: { format: 1, seconds: true } },
    },
  };
  const res = applyConfig(state, cfg);
  assert.equal(res.status, 'ok');
  assert.equal(state.guiWindows.hud.collapsed, true);
  assert.equal(state.guiWindows.visual.x, -1, 'malformed window entry is skipped');
  assert.equal(fps.enabled, false, 'non-boolean enabled ignored');
  assert.equal(fps.key, 65);
  assert.deepEqual(fps.pos, [1, 0], 'HUD pos clamped to 0..1');
  assert.equal(getSetting(fps, 'scale').value, 3, 'float clamped to max');
  assert.equal(getSetting(fps, 'background').value, true, 'non-boolean setting ignored');
  assert.equal(getSetting(fps, 'text').value.length, 4, 'bad color array ignored');
  assert.equal(getSetting(findModule(state, 'cps'), 'mode').value, 1, 'enum clamped to last option');
  assert.equal(getSetting(findModule(state, 'clock'), 'seconds').value, true);
  assert.equal(findModule(state, 'clickgui').enabled, true, 'ClickGUI is always on');
});

test('broken configs fall back to defaults', () => {
  const state = createState();
  assert.equal(applyConfig(state, null).status, 'broken');
  assert.equal(applyConfig(state, []).status, 'broken');
  assert.equal(applyConfig(state, { version: 1 }).status, 'ok');
  assert.throws(() => parseConfigText('{not json'));
  assert.deepEqual(parseConfigText('{"version":1}'), { version: 1 });
});

test('resetState restores defaults in place', () => {
  const state = createState();
  const fps = findModule(state, 'fps');
  const scale = getSetting(fps, 'scale');
  fps.enabled = false;
  scale.value = 2.5;
  state.guiWindows.hud = { x: 99, y: 99, collapsed: true };
  resetState(state);
  assert.equal(findModule(state, 'fps'), fps, 'module identity preserved');
  assert.equal(getSetting(fps, 'scale'), scale, 'setting identity preserved');
  assert.equal(fps.enabled, true);
  assert.equal(scale.value, 1);
  assert.deepEqual(state.guiWindows.hud, { x: -1, y: -1, collapsed: false });
});

test('key codes and names match the GameWindow ABI', () => {
  assert.equal(codeToKey('KeyW'), 87);
  assert.equal(codeToKey('Digit5'), 53);
  assert.equal(codeToKey('F3'), 114);
  assert.equal(codeToKey('ShiftRight'), GW.RIGHT_SHIFT);
  assert.equal(codeToKey('Insert'), GW.INSERT);
  assert.equal(codeToKey('Escape'), GW.ESCAPE);
  assert.equal(codeToKey('Unknown'), null);
  assert.equal(isToggleKey(GW.RIGHT_SHIFT), true);
  assert.equal(isToggleKey(GW.INSERT), true);
  assert.equal(keyName(0), 'Ninguna');
  assert.equal(keyName(87), 'W');
  assert.equal(keyName(GW.ESCAPE), '#27', 'not in the C++ keyName switch');
  assert.equal(keyName(GW.SPACE), 'Espacio');
  assert.equal(keyName(GW.PAGE_UP), 'RePag');
  assert.equal(keyName(200), '#200');
});
