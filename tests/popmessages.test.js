// popmessages.test.js — the 22 supplied D4C-style lines must be normalized,
// preloaded, plain text, mirrored into every shipped preset, and rotated in
// order (popRandomMessage OFF). The six death messages are kept unchanged.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

import { createState, findModule, getSetting } from '../src/modules.js';
import { serializeConfig, applyConfig } from '../src/config.js';
import {
  CLIENT_NAME, POP_RANDOM_MESSAGE, POP_MESSAGES, DEATH_MESSAGES,
  parseMessageList, joinMessageList, renderMessage, pickMessage,
} from '../src/popMessages.js';

const ROOT = fileURLToPath(new URL('../', import.meta.url));
const preset = JSON.parse(readFileSync(new URL('../config/spiral-pop-messages.json', import.meta.url), 'utf8'));
const raw = JSON.parse(readFileSync(new URL('../config/spiral-pop-messages.raw.json', import.meta.url), 'utf8'));
const importable = JSON.parse(readFileSync(new URL('../config/Spiral-pop-messages.config.json', import.meta.url), 'utf8'));
const RAW_TOKENS = ['&gt;', '@{name}', '@name', '#{count}', '{count}', '{junk}'];

test('the 22 supplied lines are normalized, preloaded and plain text', () => {
  assert.equal(CLIENT_NAME, 'Spiral');
  assert.equal(POP_RANDOM_MESSAGE, false, 'rotation is sequential by default');
  assert.equal(raw.popMessages.length, 22, 'raw source has all 22 pop lines');
  assert.equal(raw.popDeathMessages.length, 6, 'six death messages are kept');
  assert.equal(POP_MESSAGES.length, 22, 'all pop lines are preloaded');
  assert.equal(DEATH_MESSAGES.length, 6, 'six death messages are preloaded');
  assert.ok(POP_MESSAGES.every((m) => m.startsWith('> @here ')), 'D4C-style prefix retained');
  assert.ok(DEATH_MESSAGES.every((m) => m.startsWith('[Spiral] ')), 'death messages unchanged');
  assert.ok(!POP_MESSAGES.includes('@!player! just popped !pops! !totem!'));
  for (const m of [...POP_MESSAGES, ...DEATH_MESSAGES]) {
    assert.ok(m.includes('!player!'), `missing player placeholder: ${m}`);
    assert.ok(m.includes('!pops!'), `missing pop-count placeholder: ${m}`);
    assert.ok(!m.includes('$') && !m.includes('\u00a7'), `color code must be removed: ${m}`);
    for (const token of RAW_TOKENS) {
      assert.ok(!m.includes(token), `raw token ${token} must be normalized: ${m}`);
    }
    assert.ok(!m.includes('{') && !m.includes('}'), `unexpected brace token: ${m}`);
    assert.ok(!m.trimEnd().endsWith('|'), `orphan pipe after junk removal: ${m}`);
  }
});

test('the module is preloaded and rotates sequentially by default', () => {
  const state = createState();
  const mod = findModule(state, 'sendpopmessages');
  assert.ok(mod, 'Send pop messages module exists');
  const pops = getSetting(mod, 'popMessages');
  const deaths = getSetting(mod, 'popDeathMessages');
  assert.equal(pops.type, 'textlist');
  assert.deepEqual(pops.value, POP_MESSAGES, '22 pop lines already loaded');
  assert.deepEqual(deaths.value, DEATH_MESSAGES, 'six death lines already loaded');
  assert.equal(getSetting(mod, 'popSendPop').value, true);
  assert.equal(getSetting(mod, 'popSendDeath').value, true);
  assert.equal(getSetting(mod, 'popRandomMessage').value, false, 'random is OFF, so messages are used in order');
});

test('preloaded lists persist in config.json and round-trip', () => {
  const state = createState();
  const json = serializeConfig(state);
  assert.deepEqual(json.modules.sendpopmessages.settings.popMessages, POP_MESSAGES);
  assert.deepEqual(json.modules.sendpopmessages.settings.popDeathMessages, DEATH_MESSAGES);
  assert.equal(json.modules.sendpopmessages.settings.popRandomMessage, false);
  assert.equal(json.modules.sendpopmessages.settings.testPop, undefined, 'actions are never persisted');

  getSetting(findModule(state, 'sendpopmessages'), 'popMessages').value = ['one', 'two'];
  const edited = serializeConfig(state);
  const fresh = createState();
  assert.equal(applyConfig(fresh, edited).status, 'ok');
  assert.deepEqual(getSetting(findModule(fresh, 'sendpopmessages'), 'popMessages').value, ['one', 'two']);
  assert.deepEqual(serializeConfig(fresh), edited);

  const bad = createState();
  applyConfig(bad, { modules: { sendpopmessages: { settings: { popMessages: [1, 2, 3] } } } });
  assert.deepEqual(getSetting(findModule(bad, 'sendpopmessages'), 'popMessages').value, POP_MESSAGES);
});

test('placeholders resolve like the in-game sanitizer (plain text)', () => {
  const expected = POP_MESSAGES[0].replace(/!player!/g, 'Notch').replace(/!pops!/g, '3');
  const r = renderMessage(POP_MESSAGES[0], { player: 'Notch', pops: 3 });
  assert.equal(r, expected);
  assert.ok(!r.includes('\u00a7') && !r.includes('$'), 'no color codes leak into the rendered message');
  assert.equal(renderMessage('!player! popped !pops! !totem! by !clientname!', { player: 'Alex', pops: 1 }),
    'Alex popped 1 totem by Spiral');
  assert.equal(renderMessage('!player! popped !pops! !totem!', { player: 'Alex', pops: 2 }),
    'Alex popped 2 totems');
});

test('sequential rotation walks all 22 lines in order before wrapping', () => {
  let index = 0;
  for (let i = 0; i < POP_MESSAGES.length; i += 1) {
    const pick = pickMessage(POP_MESSAGES, index, false);
    assert.equal(pick.message, POP_MESSAGES[i]);
    index = pick.index;
  }
  assert.equal(index, 0, 'cursor wraps after the 22nd message');
  const wrap = pickMessage(POP_MESSAGES, POP_MESSAGES.length - 1, false);
  assert.equal(wrap.index, 0);
  const rnd = pickMessage(POP_MESSAGES, 0, true);
  assert.ok(POP_MESSAGES.includes(rnd.message));
  assert.equal(pickMessage([], 0, false).message, '');
});

test('preset files mirror the JS lists (single source of truth)', () => {
  assert.equal(preset.rotation, 'sequential (popRandomMessage:false)');
  assert.deepEqual(preset.popMessages, POP_MESSAGES);
  assert.deepEqual(preset.popDeathMessages, DEATH_MESSAGES);
  const popTxt = readFileSync(new URL('../config/spiral-pop-messages.txt', import.meta.url), 'utf8');
  const deathTxt = readFileSync(new URL('../config/spiral-death-messages.txt', import.meta.url), 'utf8');
  assert.deepEqual(parseMessageList(popTxt), POP_MESSAGES);
  assert.deepEqual(parseMessageList(deathTxt), DEATH_MESSAGES);
  assert.equal(joinMessageList(parseMessageList(popTxt)), POP_MESSAGES.join('\n'));
  assert.deepEqual(importable.popMessages, POP_MESSAGES);
  assert.deepEqual(importable.popDeathMessages, DEATH_MESSAGES);
  assert.equal(importable.popSendPop, true);
  assert.equal(importable.popSendDeath, true);
  assert.equal(importable.popRandomMessage, false);
  assert.equal(importable.antiBot, false);
});

test('generated presets are in sync with the raw normalization tool', () => {
  const out = execFileSync('python3', ['tools/normalize_pop_messages.py', '--check'], {
    cwd: ROOT,
    encoding: 'utf8',
  });
  assert.match(out, /OK generated pop presets are in sync/);
});
