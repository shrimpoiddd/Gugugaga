// jetpack.test.js — Movement -> jetpack in both the APK preset and web preview.
// Clarified behavior: always full forward, no sprint flag, OFF by default.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

import { CATEGORIES, createState, findModule } from '../src/modules.js';
import { serializeConfig } from '../src/config.js';

const ROOT = fileURLToPath(new URL('../', import.meta.url));
const read = (p) => readFileSync(new URL('../' + p, import.meta.url), 'utf8');
const all = JSON.parse(read('config/Spiral-all.config.json'));
const allTxt = JSON.parse(read('config/Spiral-all.txt'));
const jetpackCfg = JSON.parse(read('config/Spiral-jetpack.config.json'));
const jetpackTxt = JSON.parse(read('config/Spiral-jetpack.txt'));

test('web preview has a Movement category and a jetpack module', () => {
  assert.ok(CATEGORIES.some((c) => c.id === 'movement' && c.title === 'Movement'));
  const state = createState();
  const jp = findModule(state, 'jetpack');
  assert.ok(jp, 'jetpack module exists');
  assert.equal(jp.category, 'movement');
  assert.equal(jp.name, 'jetpack');
  assert.equal(jp.enabled, false, 'jetpack is OFF by default');
  assert.equal(jp.canToggle, true);
  assert.deepEqual(jp.settings, [], 'no speed or sprint settings');
  assert.match(jp.description, /full.forward/i);
  assert.match(jp.description, /no sprint/i);
  assert.equal(serializeConfig(state).modules.jetpack.enabled, false);
});

test('combined and dedicated presets carry the jetpack flat key', () => {
  assert.equal(all.jetpack, false, 'combined fallback keeps jetpack OFF');
  assert.equal(allTxt.jetpack, false, '.txt matches combined JSON');
  assert.equal(jetpackCfg.jetpack, true, 'dedicated preset enables jetpack');
  assert.deepEqual(jetpackTxt, jetpackCfg, '.txt parses to the same object');
  assert.match(jetpackCfg._about, /jetpack/i);
  assert.match(jetpackCfg._about, /no sprint/i);
});

test('native patch tools implement jetpack without a sprint flag', () => {
  const stub = read('tools/spiral_native_defaults.py');
  assert.match(stub, /JETPACK_MODULE_REPLACEMENTS/);
  assert.match(stub, /jetpack_input/);
  assert.match(stub, /no sprint/);
  const runtime = read('tools/patch_runtime_defaults.py');
  assert.match(runtime, /jetpack:no-sprint/);
  assert.match(runtime, /jetpack:input-BL->stub/);
  assert.match(runtime, /no sprint flag/);
});

test('web preview visualizes a full-forward joystick', () => {
  const html = read('index.html');
  const css = read('styles.css');
  const main = read('src/main.js');
  assert.match(html, /id="joystick"/);
  assert.match(html, /id="joystick-knob"/);
  assert.match(css, /#app\.jetpack-on #joystick-knob/);
  assert.match(main, /findModule\(state, 'jetpack'\)/);
  assert.match(main, /translate\(0px, -30px\)/);
  assert.match(main, /full forward · no sprint/);
});
