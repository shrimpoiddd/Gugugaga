// chatsuffix.test.js — the APK chat-suffix deliverable is a config preset for
// the existing native Chat module, now also enabled out of box. It is not a
// web-port module or a new native module. Layout:
// > message | <custom suffix> | <12 fresh random alnum chars>.
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('../', import.meta.url));
const configPath = new URL('../config/Spiral-chat-suffix.config.json', import.meta.url);
const txtPath = new URL('../config/Spiral-chat-suffix.txt', import.meta.url);
const preset = JSON.parse(readFileSync(configPath, 'utf8'));
const txt = JSON.parse(readFileSync(txtPath, 'utf8'));
const raw = readFileSync(configPath, 'utf8');
const txtRaw = readFileSync(txtPath, 'utf8');
const EXPECTED = {
  chatModule: true,
  chatGreenText: true,
  chatClientSuffix: true,
  chatFancy: false,
  chatFakeName: false,
  chatPrefixTag: false,
  chatPrefixUpper: false,
  chatPrefixLower: false,
  chatPrefixNums: false,
  chatSuffixTag: true,
  chatSuffixUpper: true,
  chatSuffixLower: true,
  chatSuffixNums: true,
  chatPrefixLength: 1,
  chatSuffixLength: 12,
  chatFakeNameValue: '',
  chatCustomBefore: false,
  chatCustomAfter: false,
  chatCustomRandom: false,
  chatBeforePhrases: [],
  chatAfterPhrases: [],
};

test('the chat-suffix preset is a flat native config with the exact toggles', () => {
  assert.deepEqual(txt, preset, 'the .txt paste file must be identical JSON');
  assert.ok(!raw.includes('&gt;'), 'literal &gt; must not appear; use decoded >');
  assert.ok(!txtRaw.includes('&gt;'), 'literal &gt; must not appear in .txt either');
  assert.ok(!raw.includes('$') && !raw.includes('\u00a7'), 'no color-code markers');
  assert.equal(typeof preset._about, 'string');
  assert.match(preset._about, /chatClientName/);
  assert.match(preset._about, /Import/);
  assert.match(preset._about, /out of box/i);
  assert.deepEqual(Object.keys(preset).sort(), [...Object.keys(EXPECTED), '_about', 'chatClientName'].sort());
  for (const [key, value] of Object.entries(EXPECTED)) {
    assert.deepEqual(preset[key], value, `${key} must be ${JSON.stringify(value)}`);
  }
});

test('the custom suffix is user-changeable and does not break the two pipes', () => {
  const suffix = preset.chatClientName;
  assert.equal(typeof suffix, 'string');
  assert.ok(suffix.trim().length > 0, 'suffix must be non-empty');
  assert.equal(suffix, suffix.trim(), 'suffix must not have outer whitespace');
  for (const forbidden of ['|', '>', '<', '&gt;', '$', '\u00a7', '\n', '\r']) {
    assert.ok(!suffix.includes(forbidden), `suffix must not contain ${forbidden}`);
  }
  // A static layout check with deterministic 12-char alnum junk.
  const rendered = `> hello | ${suffix} | A1b2C3d4E5f6`;
  assert.match(rendered, new RegExp(`^> hello \\| ${suffix.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')} \\| [A-Za-z0-9]{12}$`));
  assert.equal(preset.chatSuffixLength, 12);
  assert.equal(preset.chatSuffixUpper, true);
  assert.equal(preset.chatSuffixLower, true);
  assert.equal(preset.chatSuffixNums, true);
});

test('no web-port or newly compiled chat-suffix module was added', () => {
  assert.equal(existsSync(new URL('../src/chatSuffix.js', import.meta.url)), false);
  assert.equal(existsSync(new URL('../src/chat-suffix.js', import.meta.url)), false);
  const modules = readFileSync(new URL('../src/modules.js', import.meta.url), 'utf8');
  assert.ok(!modules.includes('chatsuffix'), 'no chat-suffix module id in the web port');
  assert.ok(!modules.includes('Chat suffix'), 'no web Chat suffix module label');
  const main = readFileSync(new URL('../src/main.js', import.meta.url), 'utf8');
  assert.ok(!main.includes('chatSuffix'), 'no web chatSuffix wiring in main.js');
});
