// Item descriptions (blurbs): the line shown every time the player selects an item, so the game's most-read words.
// A blurb that opens by saying the item's name again ("Steel Mirror: A steel mirror the size of a paperback.") or is a
// bare catalogue tag ("A key.") reads as a machine's inventory list. The blurb is a line in the hero's voice: a use,
// a state, a person, never the name again. One warning class ("item blurbs: N …"), so a known count can be accepted.
// Opt out per item with metadata.lint.item_blurbs: { "<item id>": "why" }.

const ARTICLES = new Set(['a', 'an', 'the', 'some', 'my', 'his', 'her', 'its', 'their', 'one']);
const words = (t) => String(t || '').toLowerCase().replace(/[^a-z0-9' -]+/g, ' ').split(/[\s-]+/).filter(Boolean);
const content = (ws) => { let i = 0; while (i < ws.length && ARTICLES.has(ws[i])) i++; return ws.slice(i); };
const same = (a, b) => a === b || a + 's' === b || a === b + 's' || a + 'es' === b;

/** Why one item's blurb reads as a tag, or null. */
export function problem(item) {
  const d = item?.description;
  if (typeof d !== 'string' || !d.trim()) return null;
  const dw = words(d);
  if (dw.length < 4) return `"${d}" is under four words`;
  const name = content(words(item.name || ''));
  const lead = content(dw);
  if (name.length && name.every((w, i) => lead[i] !== undefined && same(w, lead[i]))) return `"${d.slice(0, 60)}${d.length > 60 ? '…' : ''}" opens with its own name`;
  return null;
}

export function find(s) {
  const ok = s.metadata?.lint?.item_blurbs || {};
  return (s.items || []).filter((i) => !ok[i.id]).map((i) => ({ id: i.id, why: problem(i) })).filter((x) => x.why);
}

export function check(s) {
  const found = find(s);
  if (!found.length) return [];
  const shown = found.slice(0, 6).map((f) => `${f.id}: ${f.why}`);
  return [`item blurbs: ${found.length} item description(s) read as a catalogue tag, shown each time the item is selected (say a use, a state or a person in the hero's voice, never the name again; metadata.lint.item_blurbs accepts one): ${shown.join('; ')}${found.length > 6 ? `; … ${found.length - 6} more` : ''}`];
}
