// popmessages.test.js — the "Send pop messages" module must ship PRELOADED
// (non-empty) message lists, keep them in config.json, resolve placeholders
// like the in-game client, and stay in sync with the shipped preset files.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { createState, findModule, getSetting } from '../src/modules.js';
import { serializeConfig, applyConfig } from '../src/config.js';
import {
  CLIENT_NAME, POP_MESSAGES, DEATH_MESSAGES,
  parseMessageList, joinMessageList, renderMessage, pickMessage,
} from '../src/popMessages.js';

const preset = JSON.parse(readFileSync(new URL('../config/spiral-pop-messages.json', import.meta.url), 'utf8'));

test('the message lists are rewritten, non-empty and Spiral-branded', () => {
  assert.equal(CLIENT_NAME, 'Spiral');
  assert.ok(POP_MESSAGES.length >= 5, 'pop messages are preloaded');
  assert.ok(DEATH_MESSAGES.length >= 3, 'death messages are preloaded');
  assert.ok(POP_MESSAGES.every((m) => m.includes('[Spiral]')));
  assert.ok(DEATH_MESSAGES.every((m) => m.includes('[Spiral]')));
  // Not the old single built-in template anymore.
  assert.ok(!POP_MESSAGES.includes('@!player! just popped !pops! !totem!'));
  // Every message uses the client's placeholders and is PLAIN TEXT (no color codes).
  for (const m of [...POP_MESSAGES, ...DEATH_MESSAGES]) {
    assert.ok(m.includes('!player!'), `missing player placeholder: ${m}`);
    assert.ok(!m.includes('$') && !m.includes('\u00a7'), `color code must be removed: ${m}`);
    assert.ok(m.startsWith('[Spiral] '), `missing plain [Spiral] prefix: ${m}`);
  }
});

test('the module is preloaded by default (no typing needed)', () => {
  const state = createState();
  const mod = findModule(state, 'sendpopmessages');
  assert.ok(mod, 'Send pop messages module exists');
  const pops = getSetting(mod, 'popMessages');
  const deaths = getSetting(mod, 'popDeathMessages');
  assert.equal(pops.type, 'textlist');
  assert.deepEqual(pops.value, POP_MESSAGES, 'pop list already has messages');
  assert.deepEqual(deaths.value, DEATH_MESSAGES, 'death list already has messages');
  assert.equal(getSetting(mod, 'popSendPop').value, true);
  assert.equal(getSetting(mod, 'popSendDeath').value, true);
});

test('preloaded lists persist in config.json and round-trip', () => {
  const state = createState();
  const json = serializeConfig(state);
  assert.deepEqual(json.modules.sendpopmessages.settings.popMessages, POP_MESSAGES);
  assert.deepEqual(json.modules.sendpopmessages.settings.popDeathMessages, DEATH_MESSAGES);
  assert.equal(json.modules.sendpopmessages.settings.testPop, undefined, 'actions are never persisted');

  // A user edit survives save -> load -> save.
  getSetting(findModule(state, 'sendpopmessages'), 'popMessages').value = ['one', 'two'];
  const edited = serializeConfig(state);
  const fresh = createState();
  assert.equal(applyConfig(fresh, edited).status, 'ok');
  assert.deepEqual(getSetting(findModule(fresh, 'sendpopmessages'), 'popMessages').value, ['one', 'two']);
  assert.deepEqual(serializeConfig(fresh), edited);

  // Invalid list values are ignored (defaults kept), like config.cpp type checks.
  const bad = createState();
  applyConfig(bad, { modules: { sendpopmessages: { settings: { popMessages: [1, 2, 3] } } } });
  assert.deepEqual(getSetting(findModule(bad, 'sendpopmessages'), 'popMessages').value, POP_MESSAGES);
});

test('placeholders resolve like the in-game sanitizer (plain text)', () => {
  const r = renderMessage('[Spiral] !player! just popped !pops! !totem! L', { player: 'Notch', pops: 2 });
  assert.equal(r, '[Spiral] Notch just popped 2 totems L');
  assert.ok(!r.includes('\u00a7') && !r.includes('$'), 'no color codes leak into the rendered message');
  const one = renderMessage('!player! popped !pops! !totem! by !clientname!', { player: 'Alex', pops: 1 });
  assert.equal(one, 'Alex popped 1 totem by Spiral');
});

test('sequential and random pick from the preloaded list', () => {
  const { message, index } = pickMessage(POP_MESSAGES, 0, false);
  assert.equal(message, POP_MESSAGES[0]);
  assert.equal(index, 1);
  const wrap = pickMessage(POP_MESSAGES, POP_MESSAGES.length - 1, false);
  assert.equal(wrap.index, 0, 'cursor wraps');
  const rnd = pickMessage(POP_MESSAGES, 0, true);
  assert.ok(POP_MESSAGES.includes(rnd.message));
  assert.equal(pickMessage([], 0, false).message, '');
});

test('preset files mirror the JS lists (single source of truth)', () => {
  assert.deepEqual(preset.popMessages, POP_MESSAGES);
  assert.deepEqual(preset.popDeathMessages, DEATH_MESSAGES);
  const popTxt = readFileSync(new URL('../config/spiral-pop-messages.txt', import.meta.url), 'utf8');
  const deathTxt = readFileSync(new URL('../config/spiral-death-messages.txt', import.meta.url), 'utf8');
  assert.deepEqual(parseMessageList(popTxt), POP_MESSAGES);
  assert.deepEqual(parseMessageList(deathTxt), DEATH_MESSAGES);
  assert.equal(joinMessageList(parseMessageList(popTxt)), POP_MESSAGES.join('\n'));
  const importable = JSON.parse(readFileSync(new URL('../config/Spiral-pop-messages.config.json', import.meta.url), 'utf8'));
  assert.deepEqual(importable.popMessages, POP_MESSAGES);
  assert.deepEqual(importable.popDeathMessages, DEATH_MESSAGES);
  assert.equal(importable.popSendPop, true);
  assert.equal(importable.popSendDeath, true);
});
