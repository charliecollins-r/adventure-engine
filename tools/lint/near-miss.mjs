// Near-miss combinations: two items a player will try together, with no `combinations` entry, so they get only the
// generic combine line. A recipe makes a player think in its terms: if thread + bread pawn makes a fishing line, he
// tries the thread on the spork too (Blackmarsh, round 17). Two kinds of pair are listed:
//   chain    both are ingredients of the same chain of recipes (one ends in the other's product, or they share one),
//            neither is made from the other, and they are not a recipe already;
//   alike    one shares a word of its id or name with the other's recipe partner (spork beside bent_spork, the line's
//            partner), so the player reaches for the wrong one of two look-alikes.
// A near-miss entry is a combination whose `result` is one of its own items (nothing is used up) with a line in the
// hero's voice ("The spork bends, but the thread just slides off."), as Blackmarsh's are. Items in `metadata.lint.
// near_miss.allow` ("a+b" or an item id) are left out. One warning class ("near-miss combinations: …"); opt-in with
// "metadata": { "lint": { "near_miss": true } } while the showcases adopt it. Alone: the list is also printed by
// `node tools/lint/near-miss.mjs <adventure.json>`.
import { list } from './util.mjs';

const STOP = new Set(['the', 'a', 'an', 'of', 'old', 'new', 'small', 'big', 'piece', 'bit']);
const words = (it) => new Set(`${it.id} ${it.name || ''}`.toLowerCase().split(/[^a-z]+/).filter((w) => w.length > 2 && !STOP.has(w)));

export function nearMisses(s) {
  const items = new Map((s.items || []).map((i) => [i.id, i]));
  const combos = s.combinations || [];
  const key = (a, b) => [a, b].sort().join('+');
  const entries = new Set(combos.map((c) => key(...c.items)));
  const recipes = combos.filter((c) => c.result && !c.items.includes(c.result));
  const cfg = s.metadata?.lint?.near_miss;
  const allow = new Set(typeof cfg === 'object' ? cfg.allow || [] : []);
  // made from: every item a product is made from, however deep
  const madeFrom = new Map();
  const from = (id, seen = new Set()) => {
    if (madeFrom.has(id)) return madeFrom.get(id);
    const out = new Set();
    for (const c of recipes) if (c.result === id) for (const i of c.items) if (!seen.has(i)) { out.add(i); for (const j of from(i, new Set([...seen, id]))) out.add(j); }
    madeFrom.set(id, out);
    return out;
  };
  // chains: connected parts of the recipe graph
  const parent = new Map();
  const find = (x) => { while (parent.has(x) && parent.get(x) !== x) x = parent.get(x); return x; };
  const join = (a, b) => { if (!parent.has(a)) parent.set(a, a); if (!parent.has(b)) parent.set(b, b); parent.set(find(a), find(b)); };
  for (const c of recipes) { for (const i of c.items) join(i, c.result); join(c.items[0], c.items[1]); }
  const ingredients = [...new Set(recipes.flatMap((c) => c.items))].filter((i) => items.has(i));
  const partners = new Map();
  for (const c of recipes) for (const [a, b] of [c.items, [...c.items].reverse()]) { if (!partners.has(a)) partners.set(a, new Set()); partners.get(a).add(b); }
  const out = [];
  const consider = (a, b, why) => {
    if (a === b || !items.has(a) || !items.has(b) || entries.has(key(a, b))) return;
    if (allow.has(a) || allow.has(b) || allow.has(`${a}+${b}`) || allow.has(`${b}+${a}`)) return;
    if (from(a).has(b) || from(b).has(a)) return;   // one is made from the other: never held together
    if (!out.some((p) => p.key === key(a, b))) out.push({ key: key(a, b), a, b, why });
  };
  for (let i = 0; i < ingredients.length; i++) for (let j = i + 1; j < ingredients.length; j++) {
    const [a, b] = [ingredients[i], ingredients[j]];
    if (find(a) === find(b)) consider(a, b, 'chain');
  }
  for (const [a, ps] of partners) for (const p of ps) {
    const pw = words(items.get(p) || { id: p });
    for (const [b, it] of items) if (b !== p && [...words(it)].some((w) => pw.has(w))) consider(a, b, `alike ${p}`);
  }
  return out;
}

export function check(s) {
  if (!s.metadata?.lint?.near_miss) return [];
  const pairs = nearMisses(s);
  return pairs.length ? [`near-miss combinations: ${pairs.length} pair(s) of items a recipe invites the player to try together have no combinations entry, so they get the generic combine line; give each a near miss (a combination whose result is one of its own items, with a line in the hero's voice) or allow it in metadata.lint.near_miss.allow: ${list(pairs.map((p) => `${p.a} + ${p.b} (${p.why})`), 8)}`] : [];
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const { readFileSync } = await import('fs');
  const s = JSON.parse(readFileSync(process.argv[2], 'utf8'));
  const pairs = nearMisses(s);
  console.log(`near-miss combinations: ${pairs.length} pair(s) with no entry`);
  for (const p of pairs) console.log(`  ${p.a} + ${p.b}  (${p.why})`);
}
