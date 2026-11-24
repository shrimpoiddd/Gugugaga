// targeting.test.js — the shipped targeting fix must stay present (antiBot OFF)
// and the pop preset must keep sequential rotation plus plain, normalized text.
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

test('the pop-message preset carries the antiBot fix and sequential rotation', () => {
  assert.equal(popPreset.antiBot, false, 'existing-config installs get the fix too');
  assert.equal(popPreset.popSendPop, true);
  assert.equal(popPreset.popSendDeath, true);
  assert.equal(popPreset.popRandomMessage, false, '22 supplied lines rotate in order');
  assert.equal(popPreset.popMessages.length, 22);
  assert.equal(popPreset.popDeathMessages.length, 6);
});

test('no color codes or leftover raw junk anywhere in the shipped message presets', () => {
  const all = [...popPreset.popMessages, ...popPreset.popDeathMessages];
  const rawTokens = ['&gt;', '@{name}', '@name', '#{count}', '{count}', '{junk}'];
  assert.equal(all.length, 28);
  for (const m of all) {
    assert.ok(!m.includes('$') && !m.includes('\u00a7'), `color code left in: ${m}`);
    for (const token of rawTokens) {
      assert.ok(!m.includes(token), `raw token ${token} left in: ${m}`);
    }
    assert.ok(!m.trimEnd().endsWith('|'), `orphan pipe left in: ${m}`);
  }
});
