// popMessages.js — the "Send pop messages" module's preloaded default messages
// for the Spiral client.
//
// These are a rewrite of the old client's single built-in pop template
// ("@!player! just popped !pops! !totem!") into a real, ready-to-use list, so
// the module already has messages the moment it is first opened: no typing or
// "Add" taps required. They are still fully editable in the module.
//
// NOTE: color codes were intentionally removed — the client's $ / section-sign
// color markers didn't render reliably in server chat, so every message is
// plain text with just the [Spiral] prefix.
//
// The placeholders are the ones the in-game client documents in its own
// "Pop messages" help string:
//   !player!      -> the player who popped
//   !pops!        -> how many totems they have used
//   !totem!       -> "totem" or "totems" (pluralised automatically)
//   !clientname!  -> the client name ("Spiral")
//
// The same list is mirrored to config/spiral-pop-messages.json (kept in sync by
// tests/popmessages.test.js) so it can be imported / pasted into the in-game APK.

export const CLIENT_NAME = 'Spiral';

// Sent when an enemy pops a totem (module setting: popMessages).
export const POP_MESSAGES = [
  '[Spiral] !player! just popped !pops! !totem! L',
  '[Spiral] !player! is burning through !totem! like crazy',
  "[Spiral] popped again, !player!? that's !pops! !totem! now",
  '[Spiral] !player! -> !pops! !totem! popped, keep trying',
  '[Spiral] !player! got saved by !pops! !totem!, cute',
  '[Spiral] one more !totem! down, !player! (!pops! total)',
  '[Spiral] !clientname! | !player! popped !pops! !totem!',
  "[Spiral] !player! can't stop popping, !pops! !totem! gone",
  '[Spiral] !player! rerouting... !pops! !totem! and dropping',
  '[Spiral] !player! has !pops! !totem! left, maybe',
];

// Sent when an enemy dies after popping (module setting: popDeathMessages).
export const DEATH_MESSAGES = [
  '[Spiral] !player! died after popping !pops! !totem! L',
  '[Spiral] !player! ran out of !totem! (!pops! popped)',
  '[Spiral] !player! -> respawn, !pops! !totem! wasted',
  '[Spiral] !player! popped !pops! !totem! and still lost, ouch',
  '[Spiral] !clientname! | !player! is gone after !pops! !totem!',
  '[Spiral] !player! finally ran dry: !pops! !totem!',
];

/** Splits a pasted/edited textarea value into a clean list of messages. */
export function parseMessageList(text) {
  if (Array.isArray(text)) return text.map((s) => String(s)).filter((s) => s.trim().length);
  return String(text ?? '')
    .split(/\r?\n/)
    .map((s) => s.trim())
    .filter((s) => s.length);
}

/** Joins a message list back into the textarea representation. */
export function joinMessageList(list) {
  return (Array.isArray(list) ? list : []).join('\n');
}

/**
 * Resolves a message template exactly like the in-game sanitizer.
 * !totem! is pluralised from the pop count (1 -> "totem", otherwise "totems").
 * No color-code substitution: the $ markers were removed because they didn't
 * render reliably, so messages are plain text.
 */
export function renderMessage(template, { player = 'Player', pops = 1, clientName = CLIENT_NAME } = {}) {
  const count = Number.isFinite(pops) ? Math.max(0, Math.trunc(pops)) : 0;
  const totemWord = count === 1 ? 'totem' : 'totems';
  return String(template)
    .replace(/!clientname!/g, clientName)
    .replace(/!player!/g, player)
    .replace(/!pops!/g, String(count))
    .replace(/!totem!/g, totemWord);
}

/**
 * Picks one message from the list. `random` mirrors the in-game
 * popRandomMessage setting; otherwise messages are used in order (advancing
 * `index`), which mirrors the default sequential behaviour.
 * Returns { message, index } where index is the next sequential cursor.
 */
export function pickMessage(list, index = 0, random = false) {
  const items = parseMessageList(list);
  if (!items.length) return { message: '', index: 0 };
  const cursor = ((Math.trunc(index) % items.length) + items.length) % items.length;
  const chosen = random ? Math.floor(Math.random() * items.length) : cursor;
  return { message: items[chosen], index: (cursor + 1) % items.length };
}
