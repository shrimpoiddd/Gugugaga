// popMessages.js — the "Send pop messages" module's preloaded default messages
// for the Spiral client.
//
// These are a rewrite of the old client's single built-in pop template
// ("@!player! just popped !pops! !totem!") into a real, ready-to-use list, so
// the module already has messages the moment it is first opened: no typing or
// "Add" taps required. They are still fully editable in the module.
//
// The placeholders/color convention is the one the in-game client documents in
// its own "Pop messages" help string:
//   !player!      -> the player who popped
//   !pops!        -> how many totems they have used
//   !totem!       -> "totem" or "totems" (pluralised automatically)
//   !clientname!  -> the client name ("Spiral")
//   $             -> Minecraft color code marker (converted to the section
//                    sign by the client; e.g. $c = red, $f = white, $7 = grey)
//
// The same list is mirrored to config/spiral-pop-messages.json (kept in sync by
// tests/popmessages.test.js) so it can be imported / pasted into the in-game APK.

export const CLIENT_NAME = 'Spiral';

// Sent when an enemy pops a totem (module setting: popMessages).
export const POP_MESSAGES = [
  '$c[Spiral] $f!player! just popped !pops! !totem! $7L',
  '$c[Spiral] $f!player! is burning through !totem! like crazy',
  "$c[Spiral] $fpopped again, !player!? that's !pops! !totem! now",
  '$c[Spiral] $f!player! $7-> $f!pops! !totem! popped, keep trying',
  '$c[Spiral] $f!player! got saved by !pops! !totem!, cute',
  '$c[Spiral] $fone more !totem! down, !player! $7(!pops! total)',
  '$c[Spiral] $f!clientname! $7| $f!player! popped !pops! !totem!',
  "$c[Spiral] $f!player! can't stop popping, !pops! !totem! gone",
  '$c[Spiral] $f!player! $7rerouting... $f!pops! !totem! and dropping',
  '$c[Spiral] $f!player! $7has $f!pops! !totem! $7left, maybe',
];

// Sent when an enemy dies after popping (module setting: popDeathMessages).
export const DEATH_MESSAGES = [
  '$c[Spiral] $f!player! died after popping !pops! !totem! $7L',
  '$c[Spiral] $f!player! ran out of !totem! $7(!pops! popped)',
  '$c[Spiral] $f!player! $7-> $frespawn, !pops! !totem! wasted',
  '$c[Spiral] $f!player! popped !pops! !totem! and still lost, ouch',
  '$c[Spiral] $f!clientname! $7| $f!player! is gone after !pops! !totem!',
  '$c[Spiral] $f!player! $7finally ran dry: $f!pops! !totem!',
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
 * $ -> section sign, then the four placeholders. !totem! is pluralised from
 * the pop count (1 -> "totem", otherwise "totems").
 */
export function renderMessage(template, { player = 'Player', pops = 1, clientName = CLIENT_NAME } = {}) {
  const count = Number.isFinite(pops) ? Math.max(0, Math.trunc(pops)) : 0;
  const totemWord = count === 1 ? 'totem' : 'totems';
  return String(template)
    .replace(/\$/g, '\u00a7')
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
