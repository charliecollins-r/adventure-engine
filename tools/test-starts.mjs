#!/usr/bin/env node
// Test starts: a way into every room of an adventure in one click, for testing (the owner, Dec 19 2026: "get to the
// chow hall in one go, or get deep within an adventure with one go, like to the ending state"). A temporary testing
// aid: the player shows the list in its ☰ menu ("Test: go to a room…") while TEST_STARTS_ON in AdventurePlayer.tsx is
// true and the adventure has a test-starts.json beside it.
//
//   node tools/test-starts.mjs <adventure-id | all> [--check]
//
// The adventure's winning route (scripts/playthrough/route.json) is replayed once through the real engine
// (route-check.mjs --states), which keeps the engine's state, as a saved game holds it, where the route first enters
// each room. Rooms the route never enters (side rooms, close-ups, death rooms) start from the state of the room with a
// way into them that the route reaches first, moved into them (a room reached only from such a room, likewise). Two
// endings close the list: the state before the route's last click (the hint says what to do), and the win card (the
// world as the last step left it, then the game_over that ended it); a room the route enters only with its winning step
// is the win card's. Rooms nothing leads into (the opening's and the cutscenes' pictures, a prologue) are left out and
// listed.
//
// Writes adventures/<id>/test-starts.json: {generated_by, route_steps, starts: [{label, view, step, hint?, snap, then?}]}.
// Packages leave it out (pack-adventure packs only what adventure.json uses); the validator doesn't count it as an
// unreferenced file. --check: exit 1 if a file differs from what would be written (nothing is written).
import { readFileSync, writeFileSync, existsSync, mkdtempSync } from 'fs';
import { join, dirname, resolve } from 'path';
import { tmpdir } from 'os';
import { execFileSync } from 'child_process';
import { fileURLToPath } from 'url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');

/** Every set_view target inside a value (nested effects, dialogue choices, delays, conditionals). */
export function viewTargets(x, out = new Set()) {
  if (Array.isArray(x)) for (const y of x) viewTargets(y, out);
  else if (x && typeof x === 'object') {
    if (x.type === 'set_view' && typeof x.view === 'string') out.add(x.view);
    for (const v of Object.values(x)) viewTargets(v, out);
  }
  return out;
}

/** view id → the views its objects (and events bound to it by view_is) lead into. */
export function exitsByView(adventure) {
  const objects = new Map((adventure.objects || []).map((o) => [o.id, o]));
  const exits = new Map();
  for (const v of adventure.views || []) {
    const to = new Set();
    for (const id of v.objects || []) viewTargets(objects.get(id)?.interactions, to);
    to.delete(v.id);
    exits.set(v.id, to);
  }
  // an event whose trigger names its room (view_is) leads from that room
  for (const ev of [].concat(adventure.events || [])) {
    const rooms = new Set();
    (function walk(c) {
      if (Array.isArray(c)) c.forEach(walk);
      else if (c && typeof c === 'object') { if (c.type === 'view_is' && c.view) rooms.add(c.view); Object.values(c).forEach(walk); }
    })(ev.trigger ?? ev.when ?? ev.conditions);
    const to = viewTargets(ev.effects ?? ev.then);
    for (const r of rooms) for (const t of to) if (t !== r && exits.has(r)) exits.get(r).add(t);
  }
  return exits;
}

const nameOf = (adventure, kind, id) => (adventure[kind] || []).find((x) => x.id === id)?.name ?? id;

/** A route step as a player would say it ("hand on the Lamp", "choose “Light it”"). */
export function describeStep(adventure, s) {
  const obj = (id) => nameOf(adventure, 'objects', id);
  const item = (id) => nameOf(adventure, 'items', id);
  switch (s.do) {
    case 'interact': return s.item ? `use the ${item(s.item)} on ${obj(s.obj)}` : `${s.verb} ${obj(s.obj)}`;
    case 'choose': return `choose “${s.label ?? s.id}”`;
    case 'combine': return `combine the ${item(s.a)} with the ${item(s.b)}`;
    case 'examine': return `look at the ${item(s.item)}`;
    case 'keypad': return `enter ${(s.keys || []).join(' ')}`;
    case 'rhythm': return 'play the rhythm';
    case 'back': return 'go back';
    case 'walk': return `walk to ${s.to}`;
    default: return s.do;
  }
}

/**
 * The starts from route-check's --states output (pure: no files). Returns { starts, report } where report says how
 * many rooms got the route's own state, how many a neighbour's, and which were left out.
 */
export function planStarts(adventure, states, route) {
  const views = adventure.views || [];
  const byId = new Map(views.map((v) => [v.id, v]));
  const names = new Map();
  for (const v of views) names.set(v.name, (names.get(v.name) || 0) + 1);
  const label = (id) => { const v = byId.get(id); const n = v?.name || id; return names.get(n) > 1 ? `${n} (${id})` : n; };
  const exits = exitsByView(adventure);
  const starts = [];
  const have = new Map();   // view → { step, snap }
  const winRooms = [];
  for (const v of states.visits || []) {
    if (!byId.has(v.view) || have.has(v.view)) continue;
    // a room the route only enters with its winning step (the ending's room): the win card shows it, a player never stands there
    if (states.win && v.step === states.win.step) { winRooms.push(v.view); continue; }
    have.set(v.view, v);
    starts.push({ label: label(v.view), view: v.view, step: v.step,
      hint: v.step === 0 ? 'where the route starts' : `route step ${v.step}${v.passed_through ? ' (passed through)' : ''}${v.settled_after ? ' (its question answered)' : ''}`, snap: v.snap });
  }
  const fromRoute = starts.length;
  // rooms the route doesn't enter: from the room with a way in that has a state soonest (by route step), repeatedly
  const order = (id) => have.get(id).step;
  const neighbours = [];
  for (;;) {
    const round = [];
    for (const v of views) {
      if (have.has(v.id) || winRooms.includes(v.id)) continue;
      const from = [...have.keys()].filter((r) => exits.get(r)?.has(v.id)).sort((a, b) => order(a) - order(b) || (a < b ? -1 : 1))[0];
      if (!from) continue;
      const base = have.get(from);
      const snap = structuredClone(base.snap);
      snap.viewHistory = [...(snap.viewHistory || []), from];
      snap.posHistory = [...(snap.posHistory || []), snap.characterPos ?? null];
      snap.view = v.id; snap.characterPos = null;
      const entry = { label: label(v.id), view: v.id, step: base.step, hint: `not on the route: from ${label(from)}`, snap };
      round.push(entry);
    }
    if (!round.length) break;
    // each round in route order (a room reached from a room reached this way comes in a later round)
    round.sort((a, b) => a.step - b.step || (a.view < b.view ? -1 : 1));
    for (const r of round) have.set(r.view, r);
    neighbours.push(...round);
  }
  starts.push(...neighbours);
  const left = views.filter((v) => !have.has(v.id) && !winRooms.includes(v.id)).map((v) => v.id);
  // the endings
  const steps = (from) => (route || []).slice(from - 1).filter((s) => !['note', 'wait', 'answers', 'start'].includes(s.do)).map((s) => describeStep(adventure, s));
  if (states.last_click) {
    const todo = steps(states.last_click.step);
    starts.push({ label: 'Ending: the last step', view: states.last_click.snap.view, step: states.last_click.step,
      hint: `then: ${todo.join(', then ')}`, snap: states.last_click.snap });
  }
  if (states.win && states.win.then?.length) {
    starts.push({ label: 'Ending: the win card', view: states.win.snap.view, step: states.win.step, hint: 'the end card, as the route wins', snap: states.win.snap, then: states.win.then });
  }
  return { starts, report: { fromRoute, fromNeighbour: neighbours.length, left, endings: starts.length - fromRoute - neighbours.length, winRooms } };
}

/** A snapshot with the object states and visibility that differ from the adventure's start only (the player's
 *  fullSnap() fills the rest back in from adventure.objects); a checkpoint's snapshot likewise. */
export function compactSnap(adventure, snap) {
  const s = structuredClone(snap);
  const shrink = (x) => {
    const states = {}, shown = {};
    for (const o of adventure.objects || []) {
      if (x.objectStates && x.objectStates[o.id] !== o.initial_state && x.objectStates[o.id] !== undefined) states[o.id] = x.objectStates[o.id];
      if (x.objectVisibility && x.objectVisibility[o.id] !== o.initially_visible && x.objectVisibility[o.id] !== undefined) shown[o.id] = x.objectVisibility[o.id];
    }
    x.objectStates = states; x.objectVisibility = shown; x.compact = true;
  };
  shrink(s);
  if (s.checkpoint?.snap) shrink(s.checkpoint.snap);
  return s;
}

/** Replay an adventure's route once and plan its starts. */
export function buildFor(id) {
  const dir = join(root, 'adventures', id);
  const adventure = JSON.parse(readFileSync(join(dir, 'adventure.json'), 'utf8'));
  const routeFile = join(dir, 'scripts', 'playthrough', 'route.json');
  if (!existsSync(routeFile)) return { error: 'no scripts/playthrough/route.json' };
  const route = JSON.parse(readFileSync(routeFile, 'utf8'));
  const tmp = join(mkdtempSync(join(tmpdir(), 'test-starts-')), 'states.json');
  try {
    execFileSync(process.execPath, [join(root, 'tools/playthrough/route-check.mjs'), id, '--states', tmp], { stdio: ['ignore', 'pipe', 'pipe'], maxBuffer: 64 << 20 });
  } catch (err) {
    return { error: `route-check failed: ${String(err.stdout || '').trim().split('\n').slice(0, 4).join(' | ')}` };
  }
  const states = JSON.parse(readFileSync(tmp, 'utf8'));
  const { starts, report } = planStarts(adventure, states, route);
  const file = { generated_by: 'tools/test-starts.mjs', route_steps: states.route_steps,
    starts: starts.map((st) => ({ ...st, snap: compactSnap(adventure, st.snap) })) };
  return { file, report, out: join(dir, 'test-starts.json') };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const check = args.includes('--check');
  const which = args.find((a) => !a.startsWith('--'));
  if (!which) { console.error('usage: node tools/test-starts.mjs <adventure-id | all> [--check]'); process.exit(2); }
  const ids = which === 'all' ? JSON.parse(readFileSync(join(root, 'adventures/manifest.json'), 'utf8')) : [which];
  let bad = 0;
  for (const id of ids) {
    const r = buildFor(id);
    if (r.error) { console.log(`${id}: ${r.error}`); bad++; continue; }
    const text = JSON.stringify(r.file) + '\n';
    const { fromRoute, fromNeighbour, left, endings, winRooms } = r.report;
    const summary = `${id}: ${r.file.starts.length} starts (${fromRoute} on the route, ${fromNeighbour} from a neighbour, ${endings} endings)` +
      `${winRooms.length ? `; shown by the win card: ${winRooms.join(', ')}` : ''}${left.length ? `; nothing leads into: ${left.join(', ')}` : ''}; ${(text.length / 1024).toFixed(0)} KB`;
    if (check) {
      const same = existsSync(r.out) && readFileSync(r.out, 'utf8') === text;
      if (!same) { console.log(`${id}: test-starts.json is stale: run node tools/test-starts.mjs ${id}`); bad++; } else console.log(`${summary}: up to date`);
    } else { writeFileSync(r.out, text); console.log(summary); }
  }
  process.exit(bad ? 1 : 0);
}
