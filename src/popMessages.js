// popMessages.js — canonical "Send pop messages" rotation for the Spiral client.
//
// These are the 22 D4C-style lines supplied by the user, normalized only for
// the in-game client: legacy @{name}/@name placeholders became !player!, the
// count placeholders became !pops!, and {junk} (plus its orphan pipes) was
// removed. The jokes, names, tags, literal "totems"/"totem" words and spacing
// are otherwise unchanged. The six death messages are kept as-is.
//
// The lines are plain text: color markers were removed because they did not
// render reliably in server chat. No color code is added here or in the presets.
//
// Placeholders documented by the in-game "Pop messages" help string:
//   !player!      -> the player who popped
//   !pops!        -> how many totems they have used
//   !totem!       -> "totem" or "totems" (pluralised automatically)
//   !clientname!  -> the client name ("Spiral")
//
// The rotation is sequential by default (popRandomMessage OFF). The canonical
// list is mirrored into config/spiral-pop-messages.json by
// tools/normalize_pop_messages.py; tests keep every generated preset in sync.

export const CLIENT_NAME = 'Spiral';
export const POP_RANDOM_MESSAGE = false;

export const POP_MESSAGES = [
  "> @here pop pop who popped? OH!!! !player! Popped !pops! Totems by Spiral | Wonder Of You",
  "> @here !player! popped !pops!x times and went to Hussein Ahmad | Spiral",
  "> @here bro !player! needs !pops! totems to survive the wrath of Spiral",
  "> @here !player! another totem went to Spiral's pop list, !pops! popped | Spiral",
  "> @here !player! is getting shrimpified | !pops!x popped",
  "> @here bro !player! decided to defy shrimp and popped !pops! totems as punishment",
  "> @here killer Queen daisan no bakudan bites za dusto!! !player!  !pops! popped  | Spiral Client, PEAK LIKE JOJO",
  "> @here !player! decided to bow to shrimpp after popping !pops!x totems  | Spiral",
  "> @here his birth was a mistake and im here to fix it !player!  (!pops!) popped",
  "> @here !player! the sword of Spiral won't stop on  !pops! totem | Golden Experience",
  "> @here !player! even the heavens can't save you now !pops! totems popped",
  "> @here !player! totem count: !pops! — Beast just turned you into free xp lol | ANTI NNBIRU",
  "> @here !player! Golden Experience Requim Korega Owari da! !pops! pops | Giorno Giovanna",
  "> @here !player! you should spend 3 years in dangestan | !pops!x pops now | Spiral",
  "> @here !player! totem # !pops! popped — even worse than eli feliciano lol",
  "> @here !player! is the reason for other's high kdr | !pops! popped | Star Platinum",
  "> @here !player! THE TOTEM CANNOT SAVE YOU FOREVER!! !pops! totems lol dawg | Wonder Of You",
  "> @here !player! lost his confidence after popping !pops! totems",
  "> @here !player! popped !pops! times — still like nnbiru(trash)",
  "> @here your totem can save your life, not your pride !player!  !pops! popped | ANTI NNBIRU",
  "> @here !player! THE STAND THAT IS ABOVE ALL SPIRAL MADE HIM POP !pops! TOTEMS LOL DAWG",
  "> @here !player! is a pop star with !pops! totems popped | Spiral",
];

export const DEATH_MESSAGES = [
  "[Spiral] !player! died after popping !pops! !totem! L",
  "[Spiral] !player! ran out of !totem! (!pops! popped)",
  "[Spiral] !player! -> respawn, !pops! !totem! wasted",
  "[Spiral] !player! popped !pops! !totem! and still lost, ouch",
  "[Spiral] !clientname! | !player! is gone after !pops! !totem!",
  "[Spiral] !player! finally ran dry: !pops! !totem!",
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
 * No color-code substitution: messages are plain text.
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
 * popRandomMessage setting; with it OFF (the default) messages are used in
 * order and `index` advances through the full rotation before wrapping.
 * Returns { message, index } where index is the next sequential cursor.
 */
export function pickMessage(list, index = 0, random = false) {
  const items = parseMessageList(list);
  if (!items.length) return { message: '', index: 0 };
  const cursor = ((Math.trunc(index) % items.length) + items.length) % items.length;
  const chosen = random ? Math.floor(Math.random() * items.length) : cursor;
  return { message: items[chosen], index: (cursor + 1) % items.length };
}
