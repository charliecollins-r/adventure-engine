// The item tip naming a side of the screen (Halfmoon Ledge's first-room panel, round 3, the Builder): "My pockets are
// on the right" was said aloud while the Items tab sat top-left (a way out filling the right edge moves it) or under
// the picture (a tall window), so the first instruction a new player heard pointed the wrong way. Where the tray sits
// is the player's layout, not the adventure's: say what to do with an item, never where the tray is ("Whatever I carry
// goes in my pockets: click an item, then the thing to use it on.").
//
// Reads setting.item_tip (a string or {text, voice}). An advisory note ("hud words advisory", never failing --strict);
// `metadata.lint.hud_words: true` makes it a warning that counts. Every shipped game with a tip of its own words opts in
// (Follow the Water, the Marguerite, Halfmoon, As Big as It Looks, the Millpond, Tilly; Dec 27 2026).

const SIDE = /\b(left|right|top|bottom|upper|lower|corner)\b(?!-click)/gi;

export function find(s) {
  const tip = s?.setting?.item_tip;
  const text = typeof tip === 'string' ? tip : tip && typeof tip.text === 'string' ? tip.text : '';
  const words = [...new Set((text.match(SIDE) || []).map((w) => w.toLowerCase()))];
  return words.length ? [{ where: 'setting.item_tip', words, text }] : [];
}

export function check(s) {
  const label = s?.metadata?.lint?.hud_words ? 'hud words' : 'hud words advisory';
  return find(s).map((f) => `${label}: ${f.where} names a side of the screen (${f.words.join(', ')}): "${f.text}". ` +
    `The Items tab moves (left when a way out fills the right edge, under the picture in a tall window): say what to ` +
    `do with an item, not where the tray is`);
}
