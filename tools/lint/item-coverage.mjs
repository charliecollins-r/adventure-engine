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
// The things: every object shown in such a room that answers at least one verb, minus exits (a Move that changes the
// room) and the object the item came from. A pair is covered when the object has a use_item interaction for that item
// (any condition: a "not now" line counts; it was written for this pair).
//
// Warnings: coverage under COVERAGE_MIN in a one-room game (one room plus close-ups), and any pair in the opt-in
// metadata.lint.item_affinity ({"magnet": ["lantern", "tin_soldiers"]}: an item → objects a player will surely try it
// on) that has no answer. Everything else is information: coverage() and format() (the validator prints it under
// --showcase), and the CLI:
//   node tools/lint/item-coverage.mjs <scenario.json> [--views prefix] [--exclude prefix] [--json] [--all]
import { deep, list } from './util.mjs';

export const COVERAGE_MIN = 0.7;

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
  // the pairs
  const answers = (o, item) => (o.interactions || []).some((i) => i.verb === 'use_item' && i.item === item);
  const things = new Map(views.map((v) => [v.id, (v.objects || []).map((id) => objs.get(id)).filter((o) => o && (o.interactions || []).length && !isExit(o))]));
  const rows = [];
  for (const item of items) {
    const where = [...(held.get(item) || [])];
    const seen = new Map();
    for (const vid of where) for (const o of things.get(vid) || []) {
      if (seen.has(o.id) || from.get(item)?.sources.has(o.id)) continue;
      seen.set(o.id, { object: o.id, view: vid, covered: answers(o, item) });
    }
    rows.push({ item, views: where, pairs: [...seen.values()] });
  }
  const pairs = rows.flatMap((r) => r.pairs);
  const covered = pairs.filter((p) => p.covered).length;
  const rooms = views.filter((v) => !v.back_label).length;
  return { items: rows, pairs: pairs.length, covered, ratio: pairs.length ? covered / pairs.length : 1, oneRoom: rooms <= 1, views: views.length };
}

const pct = (x) => `${Math.round(x * 100)}%`;

/** A few lines for a terminal: the total, the items least covered, and their uncovered things (not a flood). */
export function format(cv, { all = false, n = 6 } = {}) {
  const out = [`item coverage: ${cv.covered} of ${cv.pairs} item × thing pairs answer use_item (${pct(cv.ratio)}), ${cv.items.length} item(s) across ${cv.views} view(s)${cv.oneRoom ? ', one room' : ''}`];
  const rows = cv.items.filter((r) => r.pairs.length).map((r) => ({ ...r, c: r.pairs.filter((p) => p.covered).length }))
    .sort((a, b) => a.c / a.pairs.length - b.c / b.pairs.length || b.pairs.length - a.pairs.length);
  for (const r of all ? rows : rows.slice(0, n)) {
    const miss = r.pairs.filter((p) => !p.covered).map((p) => p.object);
    out.push(`  ${r.item}: ${r.c}/${r.pairs.length}${miss.length ? `; fallback only on ${all ? miss.join(', ') : list(miss, 6)}` : ''}`);
  }
  if (!all && rows.length > n) out.push(`  … ${rows.length - n} more item(s) (all: node tools/lint/item-coverage.mjs <scenario.json> --all)`);
  return out.join('\n');
}

export function check(s, ctx = {}) {
  const cv = coverage(s, ctx);
  const out = [];
  if (cv.oneRoom && cv.pairs && cv.ratio < COVERAGE_MIN) {
    const worst = cv.items.map((r) => ({ item: r.item, miss: r.pairs.filter((p) => !p.covered).length })).filter((r) => r.miss).sort((a, b) => b.miss - a.miss);
    out.push(`item coverage: ${pct(cv.ratio)} of item × thing pairs answer use_item in a one-room game (under ${pct(COVERAGE_MIN)}; the player tries everything on everything): most fallbacks on ${list(worst.map((r) => `${r.item} (${r.miss})`), 5)}. Give the likely tries a line of their own (U(item, M("...")))`);
  }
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
  if (!a[0]) { console.log('Usage: node tools/lint/item-coverage.mjs <scenario.json> [--views prefix] [--exclude prefix] [--json] [--all]'); process.exit(1); }
  const opt = (k) => (a.indexOf(k) >= 0 ? a[a.indexOf(k) + 1] : '');
  const s = JSON.parse(readFileSync(a[0], 'utf8'));
  const ctx = { prefix: opt('--views'), exclude: opt('--exclude') };
  const cv = coverage(s, ctx);
  if (a.includes('--json')) console.log(JSON.stringify(cv, null, 2));
  else {
    console.log(format(cv, { all: a.includes('--all') }));
    for (const w of check(s, ctx)) console.log('⚠ ' + w);
  }
}
