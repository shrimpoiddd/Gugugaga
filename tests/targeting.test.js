// targeting.test.js — the shipped targeting fix preset must stay present and
// correct (antiBot OFF), so real multiplayer players are not filtered out.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const url = (p) => new URL(p, import.meta.url);
const targeting = JSON.parse(readFileSync(url('../config/Spiral-targeting-fix.config.json'), 'utf8'));
const popPreset = JSON.parse(readFileSync(url('../config/Spiral-pop-messages.config.json'), 'utf8'));

test('antiBot is OFF in the targeting-fix preset', () => {
  assert.equal(targeting.antiBot, false);
  assert.ok(JSON.stringify(targeting._about || '').includes('antiBot'));
});

test('the pop-message preset also carries the antiBot fix', () => {
  assert.equal(popPreset.antiBot, false, 'existing-config installs get the fix too');
  assert.equal(popPreset.popSendPop, true);
  assert.equal(popPreset.popSendDeath, true);
});

test('no color codes anywhere in the shipped message presets', () => {
  const all = [...popPreset.popMessages, ...popPreset.popDeathMessages];
  assert.ok(all.length >= 16);
  for (const m of all) {
    assert.ok(!m.includes('$') && !m.includes('\u00a7'), `color code left in: ${m}`);
  }
});
