// Shared helpers for the lint modules (tools/lint/*.mjs). Each module exports check(adventure, ctx) -> warnings[];
// ctx = { prefix, objOf, viewOf } (index.mjs builds it).

/** Effect lists nested in an effect: branches, delays, beats, dialogue choices, a pose's `then` and its steps' `effects`. */
export function children(e) {
  const out = [];
  if (!e || typeof e !== 'object') return out;
  // play_pose steps' deeds first: they land while the pose plays, before its `then` (Halfmoon's round 24: the payoff's
  // schooner run on the hold step read as coming after the win in its `then`)
  for (const st of e.steps || []) if (st && Array.isArray(st.effects)) out.push(st.effects);
  for (const k of ['then', 'else', 'effects']) if (Array.isArray(e[k])) out.push(e[k]);
  for (const b of e.beats || []) if (Array.isArray(b.effects)) out.push(b.effects);
  for (const c of e.choices || []) if (Array.isArray(c.then)) out.push(c.then);
  return out;
}

/** Every effect inside a list, however deep. */
export function deep(es, out = []) {
  for (const e of es || []) {
    if (!e || typeof e !== 'object') continue;
    out.push(e);
    for (const l of children(e)) deep(l, out);
  }
  return out;
}

/** Does this effect list (or anything nested in it) change the view? */
export const reachesView = (es) => deep(es).some((e) => e.type === 'set_view');

/** Condition types anywhere in a condition list (all_of / any_of opened). */
export function condsDeep(cs, out = []) {
  for (const c of cs || []) { if (!c) continue; out.push(c); condsDeep(c.conditions, out); }
  return out;
}

export function levenshtein(a, b) {
  const d = Array.from({ length: a.length + 1 }, (_, i) => [i]);
  for (let j = 1; j <= b.length; j++) d[0][j] = j;
  for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++)
    d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
  return d[a.length][b.length];
}

/** The closest known name, if it is close enough to be a typo (or the same words in another order). */
export function didYouMean(word, known) {
  let best = null, bestD = Infinity;
  const parts = (w) => w.toLowerCase().split(/[_\s]+/).sort().join('_');
  for (const k of known) {
    if (parts(k) === parts(word)) return k;
    const d = levenshtein(word.toLowerCase(), k.toLowerCase());
    if (d < bestD) { bestD = d; best = k; }
  }
  return best && bestD <= Math.max(1, Math.min(3, Math.floor(word.length / 3))) ? best : null;
}

/** "a, b, c, … 4 more" */
export const list = (xs, n = 5) => xs.slice(0, n).join(', ') + (xs.length > n ? `, … ${xs.length - n} more` : '');

/** Which view lists this object (first one), for messages. */
export function viewsOf(s) {
  const m = new Map();
  for (const v of s.views || []) for (const id of v.objects || []) if (!m.has(id)) m.set(id, v.id);
  return m;
}
