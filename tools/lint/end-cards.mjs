// End cards read whole: every card a player can get, as the card shows it (its reason, then each epilogue part whose
// `when` holds, in order), checked for a content word said three or more times on one card.
//
// Why: The Light at Halfmoon Ledge's round 14 cut a repeated "schooner" from the quiet win card only; the white-water
// card a player gets for the most dramatic finish kept three in one paragraph, because nothing read each card a
// player can get (round 15). A card's parts are written one at a time, often in different rounds, so only the
// assembled card shows the echo.
//
// The variants: each `when` is read as a conjunction of conditions over a few variables (a flag and the values it is
// compared with; an item held or not; an object shown or hidden; an object's state; any other condition is a yes/no
// of its own). Every assignment of those variables is tried and each distinct set of shown parts is one variant;
// parts with no `when` are on every card. Assignments the game can't reach are pruned where the file says so:
//   - a clock ladder: flag A set only by one-shot events triggered at time_after tA, flag B only by one-shot events at
//     time_after tB < tA whose other conditions are among A's and are each a flag_not on a flag nothing ever sets
//     false (so if it held at tA it held at tB), and neither A nor B ever set false: then A implies B (Halfmoon's
//     schooner_4 implies schooner_3, so the card with the stage-4 part and "Her crew never knew" isn't read);
//   - metadata.lint.end_cards.implies: { "a": ["b", …] } for what the ladder can't see (a true implies each b true).
//
// The warning, one per card variant with a hit (class "end-card", counted by words):
//   end card: 1 word(s) said 3+ times on the win card "The Light at Halfmoon Ledge" (schooner_4): "schooner" ×3
// Content words: three letters or more, not a stop word, not a word of the game's title or the hero's name; a
// possessive 's and a plural s are folded ("schooner's" counts as "schooner").
//
// Settings, all optional: "metadata": { "lint": { "end_cards": { "times": 3, "allow": ["light"], "implies": {…} } } }
// (`allow`: words said that often on purpose), or "end_cards": false to switch it off. A known count can also be
// accepted in metadata.lint.accept ("end-card"). `cards(s)` gives every variant's text for the --showcase checklist's
// by-eye rows (showcase-checklist.mjs). Used by tools/validate-adventure.mjs through index.mjs; tests in
// tools/test/lint.test.mjs.

const STOP = new Set(('the and but for nor yet his her hers him she they them their theirs our ours you your yours its ' +
  'was were are has have had been being not all any some one two three each every both few more most other such own ' +
  'same than too very can will just don should now then there here when where why how what who whom which that this ' +
  'these those with from into onto upon about above below over under again further once off out down for till until ' +
  'while because before after since during through across along around against between among also only even ever never ' +
  'still back away come came get got make made like well much many way did does doing done say said says let let\'s ' +
  "i'd i'm i've i'll he'd he's she'd she's it's that's there's they'd they're we'd we're you'd you're isn't wasn't didn't " +
  "don't doesn't can't couldn't won't wouldn't hadn't hasn't haven't ain't aren't weren't shouldn't o'clock " +
  'would could might must shall may into whose own himself herself itself myself yourself themselves ourselves').split(/\s+/));

const words = (t) => String(t).toLowerCase().replace(/[‘’]/g, "'").match(/[a-z][a-z'-]*[a-z]|[a-z]/g) || [];
/** A word's counting form: possessive 's and a plain plural s folded ("schooner's", "schooners" → "schooner"). */
const stem = (w) => {
  let x = w.replace(/'s$/, '').replace(/'$/, '');
  if (x.length > 3 && x.endsWith('s') && !/(ss|us|is)$/.test(x)) x = x.slice(0, -1);
  return x;
};

/** Every game_over in scope, with where it is: [{ e, where }]. Views and objects follow the --views prefix; events,
 *  items, combinations, meters, patrols and the setting (but not its tester shortcuts and passwords) always count. */
function endCards(s, prefix = '') {
  const out = [];
  const walk = (x, where) => {
    if (Array.isArray(x)) { x.forEach((y) => walk(y, where)); return; }
    if (!x || typeof x !== 'object') return;
    if (x.type === 'game_over') out.push({ e: x, where });
    for (const v of Object.values(x)) walk(v, where);
  };
  const inScope = (vid) => !prefix || String(vid).startsWith(prefix);
  const objView = new Map();
  for (const v of s.views || []) for (const o of v.objects || []) if (!objView.has(o)) objView.set(o, v.id);
  for (const o of s.objects || []) { const v = objView.get(o.id); if (!v || inScope(v)) walk(o, `object ${o.id}`); }
  for (const v of s.views || []) if (inScope(v.id)) walk({ ...v, objects: undefined }, `view ${v.id}`);
  for (const [k, v] of Object.entries(s)) {
    if (['views', 'objects', 'setting', 'metadata'].includes(k)) continue;
    walk(v, k);
  }
  for (const [k, v] of Object.entries(s.setting || {})) if (!['dev_skip', 'passwords'].includes(k)) walk(v, `setting.${k}`);
  return out;
}

const OTHER = '\u0000other';
/** A condition → [{ v: variable, test(value) }] (a conjunction), and the variables' domains filled in `dom`. */
function atoms(c, dom) {
  if (!c || typeof c !== 'object') return [];
  const add = (v, vals) => { if (!dom.has(v)) dom.set(v, new Set([OTHER])); for (const x of vals) dom.get(v).add(x); };
  const t = c.type;
  if (t === 'all_of') return (c.conditions || []).flatMap((x) => atoms(x, dom));
  if (t === 'flag_is' || t === 'flag_not') {
    const v = `flag:${c.flag}`, val = String(c.value ?? 'true');
    add(v, [val]);
    return [{ v, test: t === 'flag_is' ? (x) => x === val : (x) => x !== val }];
  }
  if (t === 'has_item' || t === 'not_has_item') {
    const v = `item:${c.item}`; add(v, ['yes']);
    return [{ v, test: t === 'has_item' ? (x) => x === 'yes' : (x) => x !== 'yes' }];
  }
  if (t === 'object_visible' || t === 'object_hidden') {
    const v = `shown:${c.object}`; add(v, ['yes']);
    return [{ v, test: t === 'object_visible' ? (x) => x === 'yes' : (x) => x !== 'yes' }];
  }
  if (t === 'object_state') {
    const v = `state:${c.object}`, val = String(c.state); add(v, [val]);
    return [{ v, test: (x) => x === val }];
  }
  const v = `cond:${JSON.stringify(c)}`; add(v, ['yes']);
  return [{ v, test: (x) => x === 'yes' }];
}

/** How a part's `when` reads in a variant's label: "schooner_3, not schooner_4". */
function describe(when) {
  const one = (c) => {
    if (!c || typeof c !== 'object') return '?';
    const val = c.value == null || String(c.value) === 'true' ? '' : `=${c.value}`;
    if (c.type === 'flag_is') return `${c.flag}${val}`;
    if (c.type === 'flag_not') return `not ${c.flag}${val}`;
    if (c.type === 'has_item') return `holding ${c.item}`;
    if (c.type === 'not_has_item') return `not holding ${c.item}`;
    if (c.type === 'object_visible') return `${c.object} shown`;
    if (c.type === 'object_hidden') return `${c.object} hidden`;
    if (c.type === 'object_state') return `${c.object} ${c.state}`;
    if (c.type === 'all_of') return (c.conditions || []).map(one).join(', ');
    return c.type;
  };
  return (Array.isArray(when) ? when : [when]).map(one).join(', ');
}

/** Flag implications the file shows: Map flag → Set of flags it implies (the clock ladder, plus metadata). */
export function implications(s) {
  const imp = new Map();
  const put = (a, b) => { if (!imp.has(a)) imp.set(a, new Set()); imp.get(a).add(b); };
  for (const [a, bs] of Object.entries(s.metadata?.lint?.end_cards?.implies || {})) for (const b of [].concat(bs)) put(a, b);
  // every set_flag in the file, with the event it sits in (if any)
  const sets = new Map();    // flag → [{ value, ev }]
  const walk = (x, ev) => {
    if (Array.isArray(x)) { x.forEach((y) => walk(y, ev)); return; }
    if (!x || typeof x !== 'object') return;
    if (x.type === 'set_flag' && x.flag != null && x.add == null) {
      if (!sets.has(x.flag)) sets.set(x.flag, []);
      sets.get(x.flag).push({ value: String(x.value ?? 'true'), ev });
    }
    for (const v of Object.values(x)) walk(v, ev);
  };
  for (const [k, v] of Object.entries(s)) if (k !== 'events' && k !== 'metadata') walk(v, null);
  for (const ev of s.events || []) walk(ev.effects, ev);
  const monotone = (f) => (sets.get(f) || []).every((x) => x.value === 'true');
  // a flag on the ladder: set only to true, only by one-shot events at time_after t (the trigger's other conditions kept)
  const ladder = new Map();
  for (const [f, xs] of sets) {
    if (!xs.length || !monotone(f)) continue;
    let t = null, others = null, ok = true;
    for (const { ev } of xs) {
      if (!ev || !ev.one_shot) { ok = false; break; }
      const tr = ev.trigger || {};
      const cs = tr.type === 'all_of' ? tr.conditions || [] : [tr];
      const time = cs.filter((c) => c?.type === 'time_after');
      if (time.length !== 1) { ok = false; break; }
      const rest = cs.filter((c) => c?.type !== 'time_after').map((c) => JSON.stringify(c));
      if (t != null && (t !== time[0].seconds || JSON.stringify(rest) !== JSON.stringify(others))) { ok = false; break; }
      t = time[0].seconds; others = rest;
    }
    if (ok && typeof t === 'number') ladder.set(f, { t, others });
  }
  for (const [a, A] of ladder) for (const [b, B] of ladder) {
    if (a === b || !(B.t < A.t)) continue;
    const fine = B.others.every((c) => {
      if (!A.others.includes(c)) return false;
      const o = JSON.parse(c);
      return o.type === 'flag_not' && String(o.value ?? 'true') === 'true' && monotone(o.flag);
    });
    if (fine) put(a, b);
  }
  return imp;
}

const MAX_ASSIGNMENTS = 4096;

/** Every card variant: [{ result, title, label, variant, text, where, places, parts (shown), epilogue (has any) }]. */
export function cards(s, prefix = '') {
  const imp = implications(s);
  const seen = new Map();
  for (const { e, where } of endCards(s, prefix)) {
    const result = e.result || (e.win ? 'win' : 'lose');
    const parts = (e.epilogue || []).map((p) => (typeof p === 'string' ? { text: p } : p)).filter((p) => p && typeof p.text === 'string');
    const reason = typeof e.reason === 'string' ? e.reason : '';
    const title = typeof e.title === 'string' ? e.title : '';
    const dom = new Map();
    const tests = parts.map((p) => (p.when ? (Array.isArray(p.when) ? p.when : [p.when]).flatMap((c) => atoms(c, dom)) : []));
    const vars = [...dom.keys()];
    const doms = vars.map((v) => [...dom.get(v)]);
    const total = doms.reduce((n, d) => n * d.length, 1);
    const shownSets = new Map();   // key → parts shown
    const tryAssign = (val) => {
      for (const [a, bs] of imp) {
        if (val[`flag:${a}`] === undefined || val[`flag:${a}`] !== 'true') continue;
        for (const b of bs) if (val[`flag:${b}`] !== undefined && val[`flag:${b}`] !== 'true') return;
      }
      const shown = parts.map((p, i) => tests[i].every(({ v, test }) => test(val[v])));
      const k = shown.map(Number).join('');
      if (!shownSets.has(k)) shownSets.set(k, shown);
    };
    if (total <= MAX_ASSIGNMENTS) {
      const val = {};
      (function rec(i) {
        if (i === vars.length) { tryAssign(val); return; }
        for (const x of doms[i]) { val[vars[i]] = x; rec(i + 1); }
      })(0);
    } else {
      shownSets.set('*', parts.map((p) => !p.when));   // too many conditions: the parts every card shows, then each alone
      parts.forEach((p, i) => { if (p.when) shownSets.set(`p${i}`, parts.map((q, j) => !q.when || j === i)); });
    }
    if (!shownSets.size) shownSets.set('', parts.map(() => false));
    for (const shown of shownSets.values()) {
      const on = parts.filter((_, i) => shown[i]);
      const text = [reason, ...on.map((p) => p.text)].filter((t) => t.trim()).join(' ');
      const conds = on.filter((p) => p.when).map((p) => describe(p.when));
      const variant = parts.some((p) => p.when) ? (conds.length ? conds.join('; ') : 'no conditional part') : '';
      const key = `${result}\u0001${title}\u0001${text}`;
      if (seen.has(key)) { seen.get(key).places.add(where); continue; }
      const label = `the ${result === 'win' ? 'win' : 'end'} card "${title || reason.slice(0, 40)}"`;
      seen.set(key, { result, title, label, variant, text, where, places: new Set([where]), parts: on.length, epilogue: parts.length > 0 });
    }
  }
  return [...seen.values()];
}

/** The repeated content words on one card's text: [[word, n]] with n ≥ times. */
export function repeats(text, { times = 3, skip = new Set() } = {}) {
  const n = new Map();
  for (const w of words(text)) {
    if (w.length < 3 || STOP.has(w)) continue;
    const k = stem(w);
    if (k.length < 3 || STOP.has(k) || skip.has(k) || skip.has(w) || skip.has(stem(w))) continue;
    n.set(k, (n.get(k) || 0) + 1);
  }
  return [...n].filter(([, c]) => c >= times).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}

export function check(s, ctx = {}) {
  const cfg = s.metadata?.lint?.end_cards;
  if (cfg === false) return [];
  const times = Number.isInteger(cfg?.times) && cfg.times >= 2 ? cfg.times : 3;
  const skip = new Set([
    ...words(s.metadata?.title || s.title || ''),
    ...words(s.character?.name || s.setting?.character?.name || ''),
    ...(cfg?.allow || []).flatMap(words),
  ].map(stem));
  const out = [];
  for (const c of cards(s, ctx.prefix || '')) {
    const hits = repeats(c.text, { times, skip });
    if (!hits.length) continue;
    out.push(`end card: ${hits.length} word(s) said ${times}+ times on ${c.label}${c.variant ? ` (${c.variant})` : ''}: `
      + `${hits.map(([w, k]) => `"${w}" ×${k}`).join(', ')} (${c.where}; read the card whole and say it once, or "she"/"it"; `
      + 'metadata.lint.end_cards.allow keeps a word on purpose)');
  }
  return out;
}
