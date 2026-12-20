// Item coverage (--showcase): for each item, the things in the rooms where it can be held that have no `use_item`
// interaction for it, so the player trying it there gets only the generic fallback. Review panels found Tilly's items
// answered only by "That doesn't seem to work." in three rounds; nothing checked it.
//
// Where an item can be held: the rooms reachable (set_view anywhere in a room's objects, on_enter and its dialogues;
// a close-up's back_label returns to the rooms that open it) from where it is granted (add_item / transform_item into
// it, in a room's objects or on_enter; on an item's examine = where that item is held; a combination's result =
// where all its parts are held; an event = the rooms its view_is names, or anywhere). An over-estimate: an item
// spent on the way still counts as held after.
//
// Pairs no player can try are left out: an item spent (remove_item, transform_item, a consuming combination) before a
// room can open is never held there (Tilly's chest close-up opens only with the key, which the opening uses up, and the
// key exists only once the fishing rod is spent). spentBefore() proves it conservatively from what each place that runs
// effects requires (a held item, an object state, a flag, the state an earlier first-match interaction rules out) and
// only for an item every grant of which can happen once; anything it can't prove stays counted.
//
// The things: every object shown in such a room that answers at least one verb, minus exits (a Move that changes the
// room) and the object the item came from. A pair is covered when the object has a use_item interaction for that item
// (any condition: a "not now" line counts; it was written for this pair). It is half covered when the object has its
// own `fallbacks.use_item` lines, naming `{item}` or not (a guard who answers any item in his own voice), or the item has its
// own `fallback` ("The scalpel's too fine for the {object}."): better than the generic shrug, not as good as a line
// written for the pair. The ratio counts a half-covered pair as one half.
//
// Warnings: coverage under COVERAGE_MIN in a one-room game (one room plus close-ups), a person answering under
// PERSON_MIN of the items tried on him in any game (a person: an object whose Talk opens a dialogue or says a line of
// someone else's, a `speaker` that isn't the hero; or one listed in the opt-in metadata.lint.people; a blanket the hero
// talks to is not one), and any pair in the opt-in
// metadata.lint.item_affinity ({"magnet": ["lantern", "tin_soldiers"]}: an item → objects a player will surely try it
// on) that has no answer. Everything else is information: coverage() and format() (the validator prints it under
// --showcase), and the CLI:
//   node tools/lint/item-coverage.mjs <adventure.json> [--views prefix] [--exclude prefix] [--json] [--all] [--all-rooms]
// (--all-rooms keeps the pairs in rooms that open only after the item is spent.)
import { deep, list } from './util.mjs';

export const COVERAGE_MIN = 0.7;
/** A person (an object with a talk interaction) should answer at least half the items tried on him in his own voice. */
export const PERSON_MIN = 0.5;

/** A person: his Talk opens a dialogue or someone other than the hero speaks (or metadata.lint.people names him). */
const personTest = (s) => {
  const hero = s.character?.name ?? s.setting?.character?.name;
  const listed = new Set(s.metadata?.lint?.people || []);
  return (o) => listed.has(o.id) || (o.interactions || []).some((i) => i.verb === 'talk'
    && deep(i.then).some((e) => e.type === 'show_dialogue' || ((e.type === 'message' || e.type === 'show_dialogue') && e.speaker && e.speaker !== hero)));
};
/** The object's own fallbacks.use_item has a line: every item gets an answer in his voice, whether or not the line
 *  names the item with {item} (Blackmarsh's guards: "Put that away before I make it evidence, Mulvaney."). */
const halfAnswers = (o) => (o.fallbacks?.use_item || []).some((l) => (typeof l === 'string' ? l : l?.text || '').trim());
/** The item's own `fallback`: it answers every thing it doesn't fit in its own words. */
const ownFallback = (def) => (def?.fallback || []).some((l) => (typeof l === 'string' ? l : l?.text || '').trim());
const score = (p) => (p.covered ? 1 : p.half ? 0.5 : 0);

const isExit = (o) => (o.interactions || []).some((i) => i.verb === 'move' && deep(i.then).some((e) => e.type === 'set_view' || e.type === 'game_over'));
const inScope = (id, { prefix = '', exclude = '' } = {}) => (!prefix || id.startsWith(prefix)) && !(exclude && id.startsWith(exclude));
const viewIsOf = (conds, out = []) => { for (const c of conds || []) { if (!c) continue; if (c.type === 'view_is' && c.view) out.push(c.view); viewIsOf(c.conditions, out); } return out; };

/** The item × object picture: per item the rooms it can be held in and the things there, covered or not. */
export function coverage(s, opts = {}) {
  const views = (s.views || []).filter((v) => inScope(v.id, opts));
  const vids = new Set(views.map((v) => v.id));
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const items = (s.items || []).map((i) => i.id);
  // the room graph
  const edges = new Map(views.map((v) => [v.id, new Set()]));
  const effectsOfView = (v) => [...(v.on_enter || []), ...(v.objects || []).flatMap((id) => (objs.get(id)?.interactions || []).flatMap((i) => i.then || []))];
  for (const v of views) for (const e of deep(effectsOfView(v))) if (e.type === 'set_view' && vids.has(e.view)) edges.get(v.id).add(e.view);
  for (const v of views) if (v.back_label) for (const [from, to] of edges) if (to.has(v.id) && from !== v.id) edges.get(v.id).add(from);
  const reach = (starts) => {
    const seen = new Set(starts.filter((x) => vids.has(x)));
    const q = [...seen];
    while (q.length) for (const n of edges.get(q.shift()) || []) if (!seen.has(n)) { seen.add(n); q.push(n); }
    return seen;
  };
  // where each item is granted: rooms (or another item's held rooms, or "anywhere")
  const grants = (es) => deep(es).flatMap((e) => (e.type === 'add_item' ? [e.item] : e.type === 'transform_item' ? [e.into] : [])).filter(Boolean);
  const from = new Map(items.map((i) => [i, { views: new Set(), viaItems: new Set(), combos: [], anywhere: false, sources: new Set() }]));
  const at = (item) => from.get(item) || (from.set(item, { views: new Set(), viaItems: new Set(), combos: [], anywhere: false, sources: new Set() }), from.get(item));
  for (const v of views) {
    for (const it of grants(v.on_enter)) at(it).views.add(v.id);
    for (const id of v.objects || []) for (const i of objs.get(id)?.interactions || []) for (const it of grants(i.then)) { at(it).views.add(v.id); at(it).sources.add(id); }
  }
  for (const def of s.items || []) for (const ex of [...(def.examine || []), ...(def.interactions || [])]) for (const it of grants(ex.then)) at(it).viaItems.add(def.id);
  for (const c of s.combinations || []) {
    if (c.result) at(c.result).combos.push(c.items || []);
    for (const it of grants(c.then)) at(it).combos.push(c.items || []);
  }
  for (const ev of s.events || []) {
    const es = [...(ev.effects || []), ...(ev.then || [])];
    const named = viewIsOf(ev.trigger?.conditions || ev.conditions || ev.when).filter((x) => vids.has(x));
    for (const it of grants(es)) { if (named.length) named.forEach((x) => at(it).views.add(x)); else at(it).anywhere = true; }
  }
  for (const it of s.setting?.initial_inventory || s.setting?.initial_items || []) at(typeof it === 'string' ? it : it.id).views.add(s.setting.initial_view);
  // held rooms, to a fixed point (items from items, combinations)
  const held = new Map([...from.keys()].map((i) => [i, new Set()]));
  for (let changed = true, n = 0; changed && n < 50; n++) {
    changed = false;
    for (const [i, f] of from) {
      const starts = f.anywhere ? [...vids] : [...f.views];
      for (const j of f.viaItems) starts.push(...held.get(j) || []);
      for (const parts of f.combos) {
        const sets = parts.map((p) => held.get(p) || new Set());
        if (sets.length) starts.push(...[...sets[0]].filter((x) => sets.every((st) => st.has(x))));
      }
      const r = reach(starts);
      if (r.size !== held.get(i).size) { held.set(i, r); changed = true; }
    }
  }
  // the pairs (rooms opened only after the item is spent are left out: no player can try it there)
  const spent = opts.allRooms ? new Map() : spentBefore(s, opts);
  const isPerson = personTest(s);
  const answers = (o, item) => (o.interactions || []).some((i) => i.verb === 'use_item' && i.item === item);
  const itemDefs = new Map((s.items || []).map((d) => [d.id, d]));
  const things = new Map(views.map((v) => [v.id, (v.objects || []).map((id) => objs.get(id)).filter((o) => o && (o.interactions || []).length && !isExit(o))]));
  const rows = [];
  for (const item of items) {
    const gone = spent.get(item) || new Set();
    const where = [...(held.get(item) || [])].filter((v) => !gone.has(v));
    const seen = new Map();
    for (const vid of where) for (const o of things.get(vid) || []) {
      if (seen.has(o.id) || from.get(item)?.sources.has(o.id)) continue;
      const covered = answers(o, item);
      seen.set(o.id, { object: o.id, view: vid, covered, half: !covered && (halfAnswers(o) || ownFallback(itemDefs.get(item))), person: isPerson(o) });
    }
    let untryable = 0;
    for (const vid of [...(held.get(item) || [])].filter((v) => gone.has(v))) for (const o of things.get(vid) || []) if (!seen.has(o.id) && !from.get(item)?.sources.has(o.id)) untryable++;
    rows.push({ item, views: where, pairs: [...seen.values()], spentBefore: [...gone], untryable });
  }
  const pairs = rows.flatMap((r) => r.pairs);
  const covered = pairs.filter((p) => p.covered).length;
  const half = pairs.filter((p) => p.half).length;
  const rooms = views.filter((v) => !v.back_label).length;
  // per person: the items tried on him and how many he answers (an {item} fallback counts half)
  const people = new Map();
  for (const p of pairs) if (p.person) {
    const r = people.get(p.object) || people.set(p.object, { object: p.object, view: p.view, pairs: 0, score: 0 }).get(p.object);
    r.pairs++; r.score += score(p);
  }
  const persons = [...people.values()].map((r) => ({ ...r, ratio: r.pairs ? r.score / r.pairs : 1 }));
  return { items: rows, pairs: pairs.length, covered, half, untryable: rows.reduce((n, r) => n + r.untryable, 0), ratio: pairs.length ? pairs.reduce((n, p) => n + score(p), 0) / pairs.length : 1, oneRoom: rooms <= 1, views: views.length, persons };
}

const TRUE = (v) => v === undefined || v === true || v === 'true';
/** A condition list's must-hold atoms (a top-level conjunction; all_of opened, any_of ignored). */
function atoms(cs, out = []) {
  for (const c of Array.isArray(cs) ? cs : cs ? [cs] : []) {
    if (!c) continue;
    if (c.type === 'all_of') atoms(c.conditions, out);
    else if (c.type === 'has_item' && c.item) out.push({ k: 'item', id: c.item });
    else if (c.type === 'object_state' && c.object) out.push({ k: 'state', obj: c.object, state: c.state });
    else if (c.type === 'flag_is' && c.flag && TRUE(c.value)) out.push({ k: 'flag', flag: c.flag });
    else if (c.type === 'flag_not' && c.flag) out.push({ k: 'noflag', flag: c.flag });
  }
  return out;
}

/** Every place effects run: { req: atoms, views: Set | null (anywhere), all: every effect, top, spends, grants, oneShot }. */
function sites(s, views) {
  const out = [];
  const inView = new Map();
  for (const v of views) for (const id of v.objects || []) (inView.get(id) || inView.set(id, new Set()).get(id)).add(v.id);
  // effects that surely run: the list itself and a sequence's beats (only its first beat when in_view may stop the rest)
  const sure = (es) => (es || []).flatMap((e) => (e?.type === 'sequence' ? [e, ...sure((e.in_view ? (e.beats || []).slice(0, 1) : e.beats || []).flatMap((b) => b.effects || []))] : [e]));
  const spendsOf = (top) => sure(top).flatMap((e) => ((e?.type === 'remove_item' || e?.type === 'transform_item') && e.item ? [e.item] : []));
  const add = (x) => { const all = deep(x.top); out.push({ ...x, all, spends: new Set([...(x.spends || []), ...spendsOf(x.top)]), grants: [...(x.grants || []), ...all.flatMap((e) => (e.type === 'add_item' ? [e.item] : e.type === 'transform_item' ? [e.into] : [])).filter(Boolean)] }); };
  for (const o of s.objects || []) {
    const where = inView.get(o.id);
    if (!where) continue;
    (o.interactions || []).forEach((i, k) => {
      const req = atoms(i.when);
      if (i.verb === 'use_item' && i.item) req.push({ k: 'item', id: i.item });
      // first match: an earlier interaction for the same verb (and item) with one object_state condition rules that state out
      for (const j of (o.interactions || []).slice(0, k)) {
        if (j.verb !== i.verb || (i.verb === 'use_item' && j.item !== i.item)) continue;
        const a = atoms(j.when);
        if ((j.when || []).length === 1 && a.length === 1 && a[0].k === 'state') req.push({ k: 'notstate', obj: a[0].obj, state: a[0].state });
      }
      add({ req, views: where, top: i.then || [] });
    });
  }
  for (const v of views) if ((v.on_enter || []).length) add({ req: [], views: new Set([v.id]), top: v.on_enter });
  for (const def of s.items || []) for (const ex of [...(def.examine || []), ...(def.interactions || [])]) add({ req: [{ k: 'item', id: def.id }, ...atoms(ex.when)], views: null, top: ex.then || [] });
  for (const c of s.combinations || []) add({ req: (c.items || []).map((id) => ({ k: 'item', id })), views: null, top: c.then || [], spends: c.consumes ? c.items || [] : [], grants: c.result ? [c.result] : [], combo: c });
  for (const ev of s.events || []) add({ req: atoms(ev.trigger || ev.conditions || ev.when), views: null, top: [...(ev.effects || []), ...(ev.then || [])], oneShot: ev.one_shot === true });
  return out;
}

/**
 * The views each item can never be held in: rooms that open only after it is spent. Conservative (a proof, not a
 * guess): a place is "after" the item when it spends it, needs something that exists only after (a held item all of
 * whose grants are after, an object state or flag only set after, a state an earlier first-match interaction catches
 * that only an after place leaves), or stands only in after rooms; a room is after when every way into it is. The
 * item must also be one you get once (each grant guarded by a state or flag it ends for good, or a one_shot event, or
 * a consuming combination of once-only parts), and no grant may come after.
 */
export function spentBefore(s, opts = {}) {
  const views = (s.views || []).filter((v) => inScope(v.id, opts));
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const S = sites(s, views);
  const initial = (id) => objs.get(id)?.initial_state;
  const startItems = new Set((s.setting?.initial_inventory || s.setting?.initial_items || []).map((x) => (typeof x === 'string' ? x : x.id)));
  const where = (pred) => S.map((x, n) => (x.all.some(pred) ? n : -1)).filter((n) => n >= 0);
  const memo = new Map();
  const m = (key, f) => (memo.has(key) ? memo.get(key) : (memo.set(key, f()), memo.get(key)));
  const grantSites = (id) => m(`g:${id}`, () => S.map((x, n) => (x.grants.includes(id) ? n : -1)).filter((n) => n >= 0));
  const setters = (obj, st) => m(`s:${obj}=${st}`, () => where((e) => e.type === 'set_state' && e.object === obj && e.state === st));
  const leavers = (obj, st) => m(`l:${obj}=${st}`, () => where((e) => e.type === 'set_state' && e.object === obj && e.state !== st));
  const flagOn = (f) => m(`f:${f}`, () => where((e) => e.type === 'set_flag' && e.flag === f && TRUE(e.value)));
  const flagOff = (f) => m(`F:${f}`, () => where((e) => e.type === 'set_flag' && e.flag === f && !TRUE(e.value)));
  const entries = new Map(views.map((v) => [v.id, where((e) => e.type === 'set_view' && e.view === v.id)]));
  // once-only grants
  const once = (id, seen = new Set()) => {
    if (seen.has(id) || startItems.has(id)) return false;
    seen.add(id);
    const gs = grantSites(id);
    return gs.length > 0 && gs.every((n) => {
      const x = S[n];
      if (x.oneShot) return true;
      if (x.combo && x.combo.consumes && (x.combo.items || []).length && x.combo.items.every((p) => once(p, new Set(seen)))) return true;
      return x.req.some((a) => (a.k === 'state' && x.all.some((e) => e.type === 'set_state' && e.object === a.obj && e.state !== a.state) && setters(a.obj, a.state).length === 0 && initial(a.obj) === a.state)
        || (a.k === 'noflag' && x.all.some((e) => e.type === 'set_flag' && e.flag === a.flag && TRUE(e.value)) && flagOff(a.flag).length === 0));
    });
  };
  const out = new Map();
  for (const item of (s.items || []).map((i) => i.id)) {
    if (!once(item)) continue;
    const A = new Set();
    const vAfter = new Set();
    const all = (ns) => ns.length > 0 && ns.every((n) => A.has(n));
    const after = (a) => (a.k === 'item' ? a.id !== item && !startItems.has(a.id) && all(grantSites(a.id))
      : a.k === 'state' ? initial(a.obj) !== a.state && all(setters(a.obj, a.state))
      : a.k === 'notstate' ? initial(a.obj) === a.state && all(leavers(a.obj, a.state))
      : a.k === 'flag' ? all(flagOn(a.flag)) : false);
    for (let changed = true; changed;) {
      changed = false;
      S.forEach((x, n) => {
        if (A.has(n)) return;
        if (x.spends.has(item) || x.req.some(after) || (x.views && [...x.views].every((v) => vAfter.has(v)))) { A.add(n); changed = true; }
      });
      for (const v of views) if (!vAfter.has(v.id) && v.id !== s.setting?.initial_view && all(entries.get(v.id))) { vAfter.add(v.id); changed = true; }
    }
    if (vAfter.size && !grantSites(item).some((n) => A.has(n))) out.set(item, vAfter);
  }
  return out;
}

const pct = (x) => `${Math.round(x * 100)}%`;

/** A few lines for a terminal: the total, the items least covered, and their uncovered things (not a flood). */
export function format(cv, { all = false, n = 6 } = {}) {
  const out = [`item coverage: ${cv.covered} of ${cv.pairs} item × thing pairs answer use_item${cv.half ? `, ${cv.half} half (a use_item fallback line of the thing's own, or the item's own fallback)` : ''} (${pct(cv.ratio)}), ${cv.items.length} item(s) across ${cv.views} view(s)${cv.oneRoom ? ', one room' : ''}${cv.untryable ? `; ${cv.untryable} pair(s) no player can try left out (the item is spent before the room opens)` : ''}`];
  const rows = cv.items.filter((r) => r.pairs.length).map((r) => ({ ...r, c: r.pairs.reduce((n, p) => n + score(p), 0) }))
    .sort((a, b) => a.c / a.pairs.length - b.c / b.pairs.length || b.pairs.length - a.pairs.length);
  for (const r of all ? rows : rows.slice(0, n)) {
    const miss = r.pairs.filter((p) => !p.covered && !p.half).map((p) => p.object);
    out.push(`  ${r.item}: ${r.c}/${r.pairs.length}${miss.length ? `; fallback only on ${all ? miss.join(', ') : list(miss, 6)}` : ''}`);
  }
  if (!all && rows.length > n) out.push(`  … ${rows.length - n} more item(s) (all: node tools/lint/item-coverage.mjs <adventure.json> --all)`);
  return out.join('\n');
}

export function check(s, ctx = {}) {
  const cv = coverage(s, ctx);
  const out = [];
  if (cv.oneRoom && cv.pairs && cv.ratio < COVERAGE_MIN) {
    const worst = cv.items.map((r) => ({ item: r.item, miss: r.pairs.filter((p) => !p.covered).length })).filter((r) => r.miss).sort((a, b) => b.miss - a.miss);
    out.push(`item coverage: ${pct(cv.ratio)} of item × thing pairs answer use_item in a one-room game (under ${pct(COVERAGE_MIN)}; the player tries everything on everything): most fallbacks on ${list(worst.map((r) => `${r.item} (${r.miss})`), 5)}. Give the likely tries a line of their own (U(item, M("...")))`);
  }
  const low = (cv.persons || []).filter((r) => r.pairs && r.ratio < PERSON_MIN).sort((a, b) => a.ratio - b.ratio);
  if (low.length) out.push(`item coverage: ${low.length} person(s) answer under ${pct(PERSON_MIN)} of the items tried on them with anything but the generic fallback: ${list(low.map((r) => `${r.object} (${pct(r.ratio)} of ${r.pairs})`), 6)}. Give each one fallbacks.use_item in his own voice ("{item}? Put that away.") or lines for the likely items (ADVENTURE_SCHEMA → object fallbacks)`);
  const aff = s.metadata?.lint?.item_affinity || {};
  const objIds = new Set((s.objects || []).map((o) => o.id));
  const missing = [];
  for (const [item, targets] of Object.entries(aff)) for (const t of targets || []) {
    if (!objIds.has(t)) { out.push(`item coverage: metadata.lint.item_affinity names "${t}" for ${item}, but there is no such object`); continue; }
    const o = (s.objects || []).find((x) => x.id === t);
    if (!(o.interactions || []).some((i) => i.verb === 'use_item' && i.item === item)) missing.push(`${item} → ${t}`);
  }
  if (missing.length) out.push(`item coverage: ${missing.length} pair(s) in metadata.lint.item_affinity answer only with the fallback: ${list(missing, 8)}`);
  return out;
}

// CLI
if (import.meta.url === `file://${process.argv[1]}`) {
  const { readFileSync } = await import('fs');
  const a = process.argv.slice(2);
  if (!a[0]) { console.log('Usage: node tools/lint/item-coverage.mjs <adventure.json> [--views prefix] [--exclude prefix] [--json] [--all]'); process.exit(1); }
  const opt = (k) => (a.indexOf(k) >= 0 ? a[a.indexOf(k) + 1] : '');
  const s = JSON.parse(readFileSync(a[0], 'utf8'));
  const ctx = { prefix: opt('--views'), exclude: opt('--exclude'), allRooms: a.includes('--all-rooms') };
  const cv = coverage(s, ctx);
  if (a.includes('--json')) console.log(JSON.stringify(cv, null, 2));
  else {
    console.log(format(cv, { all: a.includes('--all') }));
    for (const w of check(s, ctx)) console.log('⚠ ' + w);
  }
}
