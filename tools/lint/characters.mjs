// One character reads the same in every room (opt-in): metadata.lint.characters maps a character to the phrases its
// lines must never use, e.g. {"keth": {"forbid": ["four-armed", "four hands"]}} when the game drew it with two
// long hands. A line is about the character when it names it (a word that starts with the key, or one of `names`),
// when it sits on the character's object (its id or name names it, or it is listed in `objects`), or when the
// character speaks it (`speaker`). Every line the player can read is walked (tools/lint/reveals.mjs texts()), plus
// each object's name and description. Warnings only.
//   "characters": {"keth": {"names": ["Keth-Vari"], "objects": ["caged_prisoner"], "forbid": ["four-armed"]}}
import { texts } from './reveals.mjs';
import { list } from './util.mjs';

const esc = (x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
/** A name at a word start ("keth" finds "Keth-Vari" and "v6_keth", not "teketh"). */
const nameRe = (n) => new RegExp(`(?<![A-Za-z0-9])${esc(n)}`, 'i');
/** A forbidden phrase as whole words, any case. */
const phraseRe = (p) => new RegExp(`(?<![A-Za-z0-9])${esc(p)}(?![A-Za-z0-9])`, 'i');

export function check(s) {
  const cfg = s.metadata?.lint?.characters;
  if (!cfg || typeof cfg !== 'object') return [];
  const { lines } = texts(s);
  const objIds = new Set((s.objects || []).map((o) => o.id));
  // who speaks each message (texts() keeps the words; the speaker comes from the effect itself)
  const speakers = new Map();
  (function walk(x) {
    if (Array.isArray(x)) x.forEach(walk);
    else if (x && typeof x === 'object') {
      if (x.type === 'message' && typeof x.text === 'string' && x.speaker) speakers.set(x.text, [...(speakers.get(x.text) || []), x.speaker]);
      Object.values(x).forEach(walk);
    }
  })(s);
  const out = [];
  for (const [key, c] of Object.entries(cfg)) {
    const forbid = (c?.forbid || []).filter((p) => typeof p === 'string' && p);
    if (!forbid.length) continue;
    const names = [key, ...(c.names || [])].map(nameRe);
    const named = (t) => typeof t === 'string' && names.some((re) => re.test(t));
    const own = new Set(c.objects || []);
    for (const o of s.objects || []) if (named(o.id) || named(o.name)) own.add(o.id);
    const about = [];
    for (const l of lines) {
      const obj = l.where.split(' ')[0];
      if (named(l.text) || (objIds.has(obj) && own.has(obj)) || (speakers.get(l.text) || []).some(named)) about.push({ text: l.text, where: l.where });
    }
    for (const o of s.objects || []) if (own.has(o.id)) for (const k of ['name', 'description']) if (typeof o[k] === 'string') about.push({ text: o[k], where: `${o.id} ${k}` });
    for (const p of forbid) {
      const re = phraseRe(p);
      const hits = about.filter((t) => re.test(t.text));
      if (!hits.length) continue;
      const ex = [...new Set(hits.map((t) => { const i = t.text.search(re); return `${t.where}: "${t.text.slice(Math.max(0, i - 30), i + p.length + 30).trim()}"`; }))];
      out.push(`characters: ${hits.length} line(s) about "${key}" say "${p}", which metadata.lint.characters forbids (the game shows it otherwise): reword them to match how it is drawn and described elsewhere: ${list(ex, 4)}`);
    }
  }
  return out;
}
