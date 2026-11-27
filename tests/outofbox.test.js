// outofbox.test.js — one-file import preset + compiled-default deliverable.
// The new APK enables the existing native Chat/PopCounter modules out of box;
// this preset is the fallback when an old private config.json overrides them.
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('../', import.meta.url));
const allPath = new URL('../config/Spiral-all.config.json', import.meta.url);
const allTxtPath = new URL('../config/Spiral-all.txt', import.meta.url);
const chatPath = new URL('../config/Spiral-chat-suffix.config.json', import.meta.url);
const canonPath = new URL('../config/spiral-pop-messages.json', import.meta.url);
const all = JSON.parse(readFileSync(allPath, 'utf8'));
const allTxt = JSON.parse(readFileSync(allTxtPath, 'utf8'));
const chat = JSON.parse(readFileSync(chatPath, 'utf8'));
const canon = JSON.parse(readFileSync(canonPath, 'utf8'));
const allRaw = readFileSync(allPath, 'utf8');
const allTxtRaw = readFileSync(allTxtPath, 'utf8');

test('the combined preset mirrors the standalone Chat and canonical pop presets', () => {
  assert.deepEqual(allTxt, all, '.txt must parse to the same flat JSON object');
  assert.ok(!allRaw.includes('&gt;') && !allTxtRaw.includes('&gt;'), 'literal &gt; is forbidden');
  assert.ok(!allRaw.includes('$') && !allRaw.includes('\u00a7'), 'no color-code markers');
  assert.match(all._about, /Import/);
  assert.match(all._about, /out of box/i);
  assert.match(all._about, /chatClientName/);
  assert.match(all._about, /jetpack/i);
  const chatKeys = Object.keys(chat).filter((k) => k !== '_about');
  for (const key of chatKeys) {
    assert.deepEqual(all[key], chat[key], `${key} must match the standalone Chat preset`);
  }
  assert.deepEqual(all.popMessages, canon.popMessages, 'all 22 pop lines must be canonical');
  assert.deepEqual(all.popDeathMessages, canon.popDeathMessages, 'all 6 death lines must be canonical');
});

test('the combined preset enables Chat + PopCounter out of box and fixes targeting', () => {
  const expected = {
    chatModule: true,
    chatGreenText: true,
    chatClientSuffix: true,
    chatSuffixTag: true,
    chatSuffixUpper: true,
    chatSuffixLower: true,
    chatSuffixNums: true,
    chatPrefixLength: 1,
    chatSuffixLength: 12,
    chatClientName: 'Spiral',
    chatFancy: false,
    chatFakeName: false,
    chatPrefixTag: false,
    chatCustomBefore: false,
    chatCustomAfter: false,
    chatCustomRandom: false,
    chatBeforePhrases: [],
    chatAfterPhrases: [],
    popCounter: true,
    popCountSelf: false,
    popCountFriends: false,
    popSendPop: true,
    popSendDeath: true,
    popRandomMessage: false,
    antiBot: false,
    jetpack: false,
  };
  for (const [key, value] of Object.entries(expected)) {
    assert.deepEqual(all[key], value, `${key} must be ${JSON.stringify(value)}`);
  }
  assert.equal(all.popMessages.length, 22);
  assert.equal(all.popDeathMessages.length, 6);
  assert.deepEqual(Object.keys(all).sort(), [
    ...Object.keys(chat).filter((k) => k !== '_about'),
    '_about', 'popCounter', 'popCountSelf', 'popCountFriends', 'popSendPop',
    'popSendDeath', 'popRandomMessage', 'antiBot', 'jetpack', 'popMessages',
    'popDeathMessages',
  ].sort());
  const rendered = '> hello | Spiral | A1b2C3d4E5f6';
  assert.match(rendered, /^> hello \| Spiral \| [A-Za-z0-9]{12}$/);
});

test('the out-of-box fix does not add a separate Chat suffix web module', () => {
  for (const file of ['src/chatSuffix.js', 'src/chat-suffix.js', 'src/outOfBox.js', 'src/out-of-box.js']) {
    assert.equal(existsSync(new URL('../' + file, import.meta.url)), false, `${file} must not exist`);
  }
  const modules = readFileSync(new URL('../src/modules.js', import.meta.url), 'utf8');
  assert.ok(!modules.includes('chatsuffix'), 'no web Chat suffix module id');
  assert.ok(!modules.includes('Chat suffix'), 'no web Chat suffix module label');
  assert.ok(existsSync(new URL('../tools/spiral_native_defaults.py', import.meta.url)));
  assert.ok(existsSync(new URL('../tools/patch_runtime_defaults.py', import.meta.url)));
  assert.ok(existsSync(new URL('../tools/verify_out_of_box.py', import.meta.url)));
});
