#!/usr/bin/env node
/**
 * Soft-lock search: exhaustively explores a scenario with the REAL ScenarioEngine
 * and reports every reachable state from which the goal can no longer be reached.
 *
 * Usage:
 *   node tools/softlock-search.mjs scenarios/the-harvest/scenario.json \
 *     --views act1 --goal "state:airlock_override_panel!=locked"
 *
 * Options:
 *   --views <prefix>   Only explore views whose id starts with this (default: all)
 *   --exclude <prefix> Leave out views whose id starts with this (e.g. act1_v6: the vent maze)
 *   --goal <expr>      win | state:<obj>=<v> | state:<obj>!=<v> | flag:<f>=<v> | item:<id> | view:<prefix>
 *                      (win = any winning game_over effect or matching win_conditions entry: the usual goal)
 *   --max <n>          State cap (default 2,000,000)
 *   --verbose          Print the cone-of-influence variables
 *   --ignore-meters    Meters never cost or run out (sound when running out only ever ends in a death that a checkpoint
 *                      recovers from: then breath can't soft-lock, and leaving it out keeps the state space small)
 *   --then '<json>'    With --from-dev-skip: then run these effects (a JSON array) to set up a later start, e.g. a zone's
 *                      checkpoint (search a maze zone by zone when one-way doors separate them)
 *   --from-dev-skip    Start from the state setting.dev_skip sets up (e.g. the top of the vent maze) instead of the
 *                      scenario's start: search one section on its own
 *   --dev-skip N       With --from-dev-skip, when setting.dev_skip is a list: which shortcut (default 0, the first)
 *   --no-layers        Don't search layer by layer (see "Memory" below; same result, more memory)
 *   --progress <n>     Report progress on stderr every n expanded states (default 1,000,000)
 *
 * Soundness: only variables in the goal's "cone of influence" are tracked — flags,
 * object states, item possession and object visibility that (transitively) gate an
 * interaction which writes a cone variable or changes the view. Everything else
 * (lore flags, flavour text, optional side-quests that never feed the goal) cannot
 * change whether the goal is reachable, so it is dropped from the state and those
 * actions are skipped. Deaths (game_over) are terminal and reported separately;
 * they are not soft-locks.
 *
 * Puzzle widgets (open_widget): while one is open the search tries the correct code, one
 * wrong code, and closing it. The search knows every solution, so it can't tell whether a
 * code is *discoverable* by the player; it only proves no state is mechanically unwinnable.
 * Attempt counters are not tracked (on_max_fail never locks a widget).
 *
 * Memory: a state is stored as a few dozen bytes (each tracked variable as a small number, items and visibilities
 * as bit sets) in byte arenas with their own hash index; the graph is kept as typed arrays (parent, distance, edges).
 * On top of that the search goes layer by layer: a "one-way" variable (a flag or object state only ever set to one
 * value, an object only ever shown or only hidden, an item only ever gained or only ever lost) can only become done,
 * never undone, so every move keeps or raises the number of done one-way variables. States are expanded in order of
 * that number, and when a layer is finished nothing can lead back into it, so its visited set is freed. The graph, the
 * soft-locks and the shortest win are exactly those of a plain search (checked on every move; a variable caught going
 * back is dropped and the search restarts without it). What stays in memory for every state is about 25 bytes plus
 * 4 per transition; only the layers being worked on keep their states' bytes.
 */
import { readFileSync, mkdtempSync, writeFileSync } from 'fs';
import { createRequire } from 'module';
import { tmpdir } from 'os';
import { join, dirname, resolve } from 'path';
import { fileURLToPath } from 'url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const arg = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const scenarioPath = args[0];
if (!scenarioPath || scenarioPath.startsWith('--')) { console.log('Usage: node tools/softlock-search.mjs <scenario.json> [--views prefix] --goal expr'); process.exit(1); }
const viewPrefix = arg('--views', '');
const excludePrefix = arg('--exclude', '');   // skip views with this prefix (e.g. act1_v6 to leave out the maze)
const goalExpr = arg('--goal');
const MAX = +arg('--max', 2000000);
const verbose = args.includes('--verbose');
const fromDevSkip = args.includes('--from-dev-skip');
const ignoreMeters = args.includes('--ignore-meters');
if (!goalExpr) { console.error('--goal is required'); process.exit(1); }

// ---- bundle the real engine --------------------------------------------
const require = createRequire(join(root, 'client', 'package.json'));
const esbuild = require('esbuild');
const out = join(mkdtempSync(join(tmpdir(), 'softlock-')), 'engine.cjs');
esbuild.buildSync({ entryPoints: [join(root, 'client/src/engine/ScenarioEngine.ts')], bundle: true, platform: 'node', format: 'cjs', outfile: out, logLevel: 'error' });
const { ScenarioEngine } = createRequire(out)(out);

const scenario = JSON.parse(readFileSync(scenarioPath, 'utf8'));
const base0Phase = scenario.phases?.[0]?.id;
const inScope = v => v.startsWith(viewPrefix) && !(excludePrefix && v.startsWith(excludePrefix));
const scopeViews = scenario.views.filter(v => inScope(v.id));
const scopeObjs = new Set(scopeViews.flatMap(v => v.objects));

// ---- goal ---------------------------------------------------------------
const [gKind, gRest] = [goalExpr.slice(0, goalExpr.indexOf(':')), goalExpr.slice(goalExpr.indexOf(':') + 1)];
let goal, goalVars;
const WIN_GOAL = goalExpr === 'win';
if (WIN_GOAL) {
  // Winning ends the game, so a win is reached by the winning action itself (see the search loop), not by a state.
  goal = () => false; goalVars = ['win'];
}
else if (gKind === 'view') { goal = e => e.currentViewId.startsWith(gRest); goalVars = []; }
else if (gKind === 'item') { goal = e => e.inventory.includes(gRest); goalVars = ['item:' + gRest]; }
else {
  const neg = gRest.includes('!='); const [name, val] = gRest.split(neg ? '!=' : '=');
  const get = gKind === 'flag' ? e => e.flags[name] : e => e.objectStates[name];
  goal = neg ? e => get(e) !== undefined && get(e) !== val : e => get(e) === val;
  goalVars = [(gKind === 'flag' ? 'flag:' : 'state:') + name];
}

// ---- cone of influence ---------------------------------------------------
const WIDGETS = Object.fromEntries((scenario.puzzle_widgets || []).map(w => [w.id, w]));
const openWidgetSeen = new Set();
const widgetSolution = w => { const s = w.config?.solution; return typeof s === 'string' ? s.split('') : (s || []).map(String); };
function condReads(cs, r) {
  for (const c of cs || []) {
    if (c.type === 'flag_is' || c.type === 'flag_not') r.add('flag:' + c.flag);
    else if (c.type === 'object_state') r.add('state:' + c.object);
    else if (c.type === 'has_item' || c.type === 'not_has_item' || c.type === 'item_count') r.add('item:' + c.item);
    else if (c.type === 'widget_solved') r.add('wsolved:' + c.widget);
    else if (c.type === 'meter_below' || c.type === 'meter_above') r.add('meter:' + c.meter);
    condReads(c.conditions, r);
  }
}
function effRW(es, r, w) {
  for (const e of es || []) {
    switch (e.type) {
      case 'set_flag': w.add('flag:' + e.flag); break;
      case 'set_state': w.add('state:' + e.object); break;
      case 'add_item': case 'remove_item': w.add('item:' + e.item); break;
      case 'transform_item': w.add('item:' + e.item); w.add('item:' + e.into); break;
      case 'show_object': case 'hide_object': w.add('vis:' + e.object); break;
      case 'set_view': w.add('view'); break;
      case 'meter_add': case 'meter_set': w.add('meter:' + e.meter); break;
      case 'meter_transfer': w.add('meter:' + e.meter); w.add('meter:' + e.to); break;
      case 'game_over': w.add('gameover'); if (e.result === 'win') w.add('win'); break;
      case 'show_dialogue': w.add('dialogue'); break;
      case 'open_widget': {
        // Opening a widget can lead to its solve/fail effects, so they count as this group's effects.
        const wd = WIDGETS[e.widget];
        if (wd && !openWidgetSeen.has(e.widget)) {
          openWidgetSeen.add(e.widget);
          w.add('wsolved:' + e.widget);
          for (const k of ['on_solve', 'on_fail', 'on_max_fail']) effRW(wd[k], r, w);
          openWidgetSeen.delete(e.widget);
        }
        break;
      }
    }
    condReads(e.when, r); effRW(e.then, r, w); effRW(e.else, r, w); effRW(e.effects, r, w);
    for (const ch of e.choices || []) { condReads(ch.when, r); effRW(ch.then, r, w); }
  }
}
const groups = new Map(); // key -> {reads, writes}
const addGroup = (k, list, extraReads = []) => {
  const r = new Set(extraReads), w = new Set();
  for (const it of list) { condReads(it.when, r); effRW(it.then, r, w); }
  groups.set(k, { r, w });
};
for (const o of scenario.objects) if (scopeObjs.has(o.id)) {
  const byKey = {};
  for (const it of o.interactions || []) { const v = it.verb === 'take' ? 'hand' : it.verb; (byKey[v + '|' + (it.item || '')] ||= []).push(it); }
  for (const [k, list] of Object.entries(byKey)) addGroup(o.id + '|' + k, list, ['vis:' + o.id, ...(list[0].item ? ['item:' + list[0].item] : [])]);
}
for (const it of scenario.items) if (it.examine?.length) addGroup('#' + it.id, it.examine, ['item:' + it.id]);
// setting.actions (hold your breath, squeeze the lung-sac): buttons the player can press anywhere they are shown
for (const a of scenario.setting.actions || []) { const r = new Set(), w = new Set(); condReads(a.when, r); effRW(a.effects, r, w); groups.set('!' + a.id, { r, w }); }
// meters are always part of the state (every move can cost them, and running out ends the game)
if (ignoreMeters) for (const m of scenario.meters || []) { m.cost_per_move = 0; m.on_empty = []; }
const METERS = ignoreMeters ? [] : (scenario.meters || []).map((m) => m.id);
for (const c of scenario.combinations || []) {
  const w = new Set(['item:' + c.result]); if (c.consumes) c.items.forEach(i => w.add('item:' + i));
  const r = new Set(c.items.map(i => 'item:' + i)); condReads(c.conditions, r);
  groups.set('+' + c.items.join('+'), { r, w });
}
// Items that can actually be obtained within scope; groups that need anything else can never fire.
const obtainable = new Set();
{
  const grants = es => { const out = []; for (const e of es || []) { if (e.type === 'add_item') out.push(e.item); if (e.type === 'transform_item') out.push(e.into); out.push(...grants(e.then), ...grants(e.else), ...grants(e.effects)); for (const ch of e.choices || []) out.push(...grants(ch.then)); } return out; };
  const sources = [];
  for (const o of scenario.objects) if (scopeObjs.has(o.id)) for (const it of o.interactions || []) sources.push([it.item, grants(it.then)]);
  for (const it of scenario.items) for (const x of it.examine || []) sources.push([it.id, grants(x.then)]);
  for (const ph of scenario.phases || []) if (ph.id === base0Phase) sources.push([null, grants(ph.on_enter)]);
  let more = true;
  while (more) {
    more = false;
    for (const [need, out] of sources) if (!need || obtainable.has(need)) for (const i of out) if (!obtainable.has(i)) { obtainable.add(i); more = true; }
    for (const c of scenario.combinations || []) if (c.items.every(i => obtainable.has(i)) && !obtainable.has(c.result)) { obtainable.add(c.result); more = true; }
  }
}
for (const [k] of [...groups]) {
  if (k.startsWith('+')) { if (!k.slice(1).split('+').every(i => obtainable.has(i))) groups.delete(k); continue; }
  const m = k.split('|'); if (m[1] === 'use_item' && !obtainable.has(m[2])) groups.delete(k);
  if (k.startsWith('#') && !obtainable.has(k.slice(1))) groups.delete(k);
}
const cone = new Set(goalVars);
// win_conditions end the game with a win when their conditions hold: what they read leads to the goal
if (WIN_GOAL) for (const wc of scenario.win_conditions || []) { const r = new Set(); condReads(wc.conditions, r); for (const x of r) cone.add(x); }
const relevant = new Set();
let grew = true;
while (grew) {
  grew = false;
  for (const [k, g] of groups) {
    if (relevant.has(k)) continue;
    if ([...g.w].some(x => cone.has(x) || x === 'view' || x.startsWith('meter:'))) {
      relevant.add(k); grew = true;
      for (const x of g.r) cone.add(x);
    }
  }
}
const coneFlags = [...cone].filter(x => x.startsWith('flag:')).map(x => x.slice(5));
const coneStates = [...cone].filter(x => x.startsWith('state:')).map(x => x.slice(6));
const coneItems = new Set([...cone].filter(x => x.startsWith('item:')).map(x => x.slice(5)));
// only visibilities something can change are state (the rest are constant)
const visWritten = new Set(); for (const [, g] of groups) for (const x of g.w) if (x.startsWith('vis:')) visWritten.add(x);
{ const scan = (es) => { for (const e of es || []) { if ((e.type === 'show_object' || e.type === 'hide_object') && e.object) visWritten.add('vis:' + e.object); scan(e.then); scan(e.else); scan(e.effects); for (const ch of e.choices || []) scan(ch.then); } };
  for (const ev of scenario.events || []) scan(ev.effects); for (const m of scenario.meters || []) scan(m.on_empty); for (const v of scenario.views) scan(v.on_enter); }
const coneVis = [...cone].filter(x => x.startsWith('vis:') && visWritten.has(x)).map(x => x.slice(4));
if (verbose) console.log('cone:', [...cone].sort().join(' '), '\nobtainable items:', [...obtainable].sort().join(' '));
console.log(`cone of influence: ${coneFlags.length} flags, ${coneStates.length} object states, ${coneItems.size} items, ${coneVis.length} visibilities; ${relevant.size}/${groups.size} interaction groups relevant`);

// ---- compact state <-> engine ------------------------------------------
const base = new ScenarioEngine(scenario);
base.immediateDelays = true;   // delayed effects (a line coming back, a guard catching you) happen in the same step
base.patrolsEnabled = false;
base.autoCutscenes = true;     // a cutscene's `then` effects apply at once
if (fromDevSkip) {
  const skips = [].concat(scenario.setting.dev_skip ?? []);
  const which = Number(arg('--dev-skip', '0'));
  if (!skips[which]) { console.error(`--from-dev-skip: the scenario has no setting.dev_skip ${which}`); process.exit(1); }
  base.runEffects(skips[which].effects);
  const then = arg('--then', '');
  if (then) base.runEffects(JSON.parse(then));
  base._closeupImage = null; base._messages = [];
  console.log(`starting from setting.dev_skip: ${base._currentViewId}`);
}
const VIEWBACK = new Set(scenario.views.filter((v) => v.back_label).map((v) => v.id));

// A state is a short byte string: every tracked variable is a small number (its value's index in that variable's own
// table of the values seen so far), written as a varint, and items, visibilities are bit sets. Most variables take one
// byte, so a state costs tens of bytes instead of a JSON string, a Map entry and arrays per state.
class Interner {
  constructor() { this.map = new Map(); this.vals = []; }
  id(v) { let i = this.map.get(v); if (i === undefined) { i = this.vals.length; this.vals.push(v); this.map.set(v, i); } return i; }
}
const viewI = new Interner(), dlgI = new Interner(), widgetI = new Interner(), solvedI = new Interner();
const flagI = coneFlags.map(() => new Interner()), stateI = coneStates.map(() => new Interner()), meterI = METERS.map(() => new Interner());
const coneItemList = [...coneItems].sort();
const coneItemBit = new Map(coneItemList.map((it, i) => [it, i]));
const VIS_BYTES = (coneVis.length + 7) >> 3, INV_BYTES = (coneItemList.length + 7) >> 3;
const dlgObjects = [];
viewI.id(''); widgetI.id(0); solvedI.id('');

const coneFlagIdx = new Map(coneFlags.map((n, i) => [n, i])), coneStateIdx = new Map(coneStates.map((n, i) => [n, i]));
const fcodes = new Int32Array(coneFlags.length), scodes = new Int32Array(coneStates.length);
/** Write engine e's state into buf; returns the length. With `t` (the template e was made from), flags and object
 * states the move didn't write (not own properties of e's objects) keep the parent's codes without a lookup. */
function encodeTo(e, buf, t) {
  let p = 0;
  const put = (v) => { while (v >= 128) { buf[p++] = (v & 127) | 128; v >>>= 7; } buf[p++] = v; };
  put(viewI.id(e._currentViewId));
  // the previous view only matters where the game shows a Back button (close-ups with a back_label)
  put(viewI.id((VIEWBACK.has(e._currentViewId) && e.viewHistory.at(-1)) || ''));
  if (t && Object.getPrototypeOf(e.flags) === t.flags) {
    fcodes.set(t.fc);
    for (const k of Object.keys(e.flags)) { const i = coneFlagIdx.get(k); if (i !== undefined) fcodes[i] = flagI[i].id(e.flags[k]); }
  } else for (let i = 0; i < coneFlags.length; i++) fcodes[i] = flagI[i].id(e.flags[coneFlags[i]]);
  if (t && Object.getPrototypeOf(e.objectStates) === t.objectStates) {
    scodes.set(t.sc);
    for (const k of Object.keys(e.objectStates)) { const i = coneStateIdx.get(k); if (i !== undefined) scodes[i] = stateI[i].id(e.objectStates[k]); }
  } else for (let i = 0; i < coneStates.length; i++) scodes[i] = stateI[i].id(e.objectStates[coneStates[i]]);
  for (let i = 0; i < coneFlags.length; i++) put(fcodes[i]);
  for (let i = 0; i < coneStates.length; i++) put(scodes[i]);
  for (let b = 0; b < VIS_BYTES; b++) buf[p + b] = 0;
  for (let i = 0; i < coneVis.length; i++) if (e.objectVisibility[coneVis[i]] !== false) buf[p + (i >> 3)] |= 1 << (i & 7);
  p += VIS_BYTES;
  for (let b = 0; b < INV_BYTES; b++) buf[p + b] = 0;
  for (const it of e.inventory) { const i = coneItemBit.get(it); if (i !== undefined) buf[p + (i >> 3)] |= 1 << (i & 7); }
  p += INV_BYTES;
  if (e._dialoguePrompt) {
    const k = JSON.stringify([e._dialoguePrompt, e._dialogueChoices]);
    const before = dlgI.vals.length, id = dlgI.id(k);
    if (id === before) dlgObjects[id] = [e._dialoguePrompt, e._dialogueChoices];
    put(id + 1);
  } else put(0);
  put(widgetI.id(e._activeWidgetId || 0));
  put(solvedI.id(Object.keys(e.solvedWidgets || {}).filter(k => e.solvedWidgets[k]).sort().join('\n')));
  for (let i = 0; i < METERS.length; i++) put(meterI[i].id(e.meterValues?.[METERS[i]] ?? 0));
  return p;
}
function unpackBytes(bytes, p0) {
  let p = p0;
  const get = () => { let v = 0, s = 0, b; do { b = bytes[p++]; v += (b & 127) * 2 ** s; s += 7; } while (b & 128); return v; };
  const view = viewI.vals[get()], back = viewI.vals[get()];
  const fc = Int32Array.from(coneFlags, get), sc = Int32Array.from(coneStates, get);
  const f = Array.from(fc, (c, i) => flagI[i].vals[c]), s = Array.from(sc, (c, i) => stateI[i].vals[c]);
  const v = coneVis.map((_, i) => (bytes[p + (i >> 3)] >> (i & 7)) & 1); p += VIS_BYTES;
  const inv = coneItemList.filter((_, i) => (bytes[p + (i >> 3)] >> (i & 7)) & 1); p += INV_BYTES;
  const d = get(); const dlg = d ? dlgObjects[d - 1] : 0;
  const aw = widgetI.vals[get()];
  const solvedStr = solvedI.vals[get()]; const solved = solvedStr ? solvedStr.split('\n') : [];
  const meters = METERS.map((_, i) => meterI[i].vals[get()]);
  return { view, back, f, s, v, inv, dlg, aw, solved, meters, fc, sc };
}
// Engines are built from a prototype holding the base engine's fields (scenario, tables, settings), so making one per
// action costs only the few fields that differ. The journal is display-only, so it is switched off.
base.journalLog = null;
const proto = Object.create(ScenarioEngine.prototype); Object.assign(proto, base);
const baseFlags = { ...base.flags }, baseStates = { ...base.objectStates }, baseVis = { ...base.objectVisibility };
const cyclePhase = (id) => ((scenario.cycles || []).find((c) => c.id === id)?.phases?.[0]?.id ?? '');
const pursuerJson = JSON.stringify(base.pursuerState || {});
/** What a state's engines share: built once per state; each action's engine reads through it (prototype chains), so
 * making one copies nothing but the few fields an action replaces. */
const pursuerEmpty = pursuerJson === '{}';
function template({ view, back, f, s, v, inv, dlg, aw, solved, meters, fc, sc }) {
  const flags = Object.create(baseFlags), objectStates = Object.create(baseStates), objectVisibility = Object.create(baseVis);
  coneFlags.forEach((n, i) => { flags[n] = f[i]; });
  coneStates.forEach((n, i) => { objectStates[n] = s[i]; });
  coneVis.forEach((n, i) => { objectVisibility[n] = !!v[i]; });
  return { view, back, flags, objectStates, objectVisibility, fc, sc, inv, dlg, aw, solved: Object.fromEntries(solved.map(id => [id, true])), meters: Object.fromEntries(METERS.map((m, i) => [m, meters[i] ?? 0])) };
}
function materialize(t) {
  const e = Object.create(proto);
  e.flags = Object.create(t.flags); e.objectStates = Object.create(t.objectStates); e.objectVisibility = Object.create(t.objectVisibility);
  e._currentViewId = t.view; e.viewHistory = t.back ? [t.back] : []; e.inventory = t.inv.slice();
  e.objectAnimations = {}; e._gameOver = null; e._messages = []; e._pendingSounds = []; e._noiseLevel = 0; e._characterOverride = null; e.equippedItems = new Map();
  e._dialoguePrompt = t.dlg ? t.dlg[0] : null; e._dialogueChoices = t.dlg ? t.dlg[1] : [];
  e._activeWidgetId = t.aw || null; e.widgetAttempts = {}; e.solvedWidgets = { ...t.solved };
  // meters from the state; cycles always on their in-breath (the player can wait for it); no patrols, pursuers or checkpoints
  e.meterValues = { ...t.meters }; e.meterEmptied = new Set();
  e.pursuerState = pursuerEmpty ? {} : JSON.parse(pursuerJson); e._checkpoint = null; e.patrolsEnabled = false;
  e.getCyclePhase = cyclePhase;
  e._closeupImage = null; e._closeupLayers = [];
  return e;
}
// The relevant interactions per object, worked out once (labels included).
const OBJ_VERBS = new Map(), OBJ_USES = new Map(), COMBOS = new Set();
for (const k of relevant) {
  if (k.startsWith('+')) { const [a, b] = k.slice(1).split('+'); COMBOS.add(a + '+' + b); COMBOS.add(b + '+' + a); continue; }
  const [o, v, it] = k.split('|');
  if (v === undefined || k.startsWith('#') || k.startsWith('!')) continue;
  if (v === 'use_item') { if (!OBJ_USES.has(o)) OBJ_USES.set(o, new Map()); OBJ_USES.get(o).set(it, `USE ${it} ON ${o}`); }
  else if (['look', 'move', 'hand', 'talk'].includes(v) && !it) { if (!OBJ_VERBS.has(o)) OBJ_VERBS.set(o, []); OBJ_VERBS.get(o).push([v, `${v.toUpperCase()} ${o}`]); }
}
for (const l of OBJ_VERBS.values()) l.sort((x, y) => ['look', 'move', 'hand', 'talk'].indexOf(x[0]) - ['look', 'move', 'hand', 'talk'].indexOf(y[0]));
function actions(e) {
  const out = [];
  if (e._activeWidgetId) {
    // The player either knows the code or doesn't: try the solution, one wrong entry, and walking away.
    const w = WIDGETS[e._activeWidgetId]; const sol = widgetSolution(w);
    out.push([`ENTER ${w.id} = ${sol.join(',')}`, x => x.submitWidget(sol)]);
    out.push([`ENTER ${w.id} = (wrong)`, x => x.submitWidget(sol.map((_, i) => (i === 0 ? '__wrong__' : sol[i])))]);
    out.push([`CLOSE ${w.id}`, x => x.closeWidget()]);
    return out;
  }
  if (e._dialoguePrompt) {
    e._dialogueChoices.forEach((ch, i) => out.push([`CHOOSE "${ch.label}"`, x => x.selectDialogueChoice(i)]));
    out.push(['DISMISS dialogue', x => x.dismissDialogue()]);
    return out;
  }
  for (const o of e.getVisibleObjects()) {
    const verbs = OBJ_VERBS.get(o.id);
    if (verbs) for (const [v, label] of verbs) out.push([label, x => x.interact(o.id, v)]);
    const uses = OBJ_USES.get(o.id);
    if (uses) for (const it of e.inventory) { const label = uses.get(it); if (label) out.push([label, x => x.interact(o.id, 'use_item', it)]); }
  }
  const inv = e.inventory;
  for (let i = 0; i < inv.length; i++) {
    if (relevant.has('#' + inv[i])) out.push([`EXAMINE ${inv[i]}`, x => x.examineItem(inv[i], 'look')]);
    for (let j = i + 1; j < inv.length; j++) if (COMBOS.has(inv[i] + '+' + inv[j])) out.push([`COMBINE ${inv[i]} + ${inv[j]}`, x => x.combineItems(inv[i], inv[j])]);
  }
  if (e.canGoBack() && VIEWBACK.has(e._currentViewId)) out.push(['BACK', x => x.navigateBack()]);
  for (const a of e.getActions ? e.getActions() : []) if (relevant.has('!' + a.id)) out.push([`ACTION ${a.id}`, x => x.runAction(a.id)]);
  return out;
}

// ---- storage ----------------------------------------------------------------
// Growable typed arrays and byte arenas with open-addressing hash tables: no per-state JS objects at all.
class Vec {
  constructor(T, n = 1 << 12) { this.T = T; this.a = new T(n); this.n = 0; }
  push(x) { if (this.n === this.a.length) this.reserve(this.n + 1); this.a[this.n++] = x; }
  reserve(m) { if (m <= this.a.length) return; const b = new this.T(Math.max(m, Math.ceil(this.a.length * 1.5))); b.set(this.a); this.a = b; }
}
const CHUNK = 1 << 24;
/** One layer's visited set: the states' bytes, their global ids, and a hash index over them. */
class LayerStore {
  constructor() {
    this.chunks = []; this.pos = CHUNK;
    this.start = new Vec(Float64Array); this.len = new Vec(Uint16Array); this.hash = new Vec(Uint32Array); this.gid = new Vec(Int32Array);
    this.table = new Int32Array(1 << 10); this.mask = this.table.length - 1;
  }
  get size() { return this.gid.n; }
  static hashOf(buf, n) { let h = 0x811c9dc5; for (let i = 0; i < n; i++) h = Math.imul(h ^ buf[i], 0x01000193); h ^= h >>> 15; h = Math.imul(h, 0x2c1b3c6d); return (h ^ (h >>> 12)) >>> 0; }
  bytes(i) { const st = this.start.a[i]; return [this.chunks[Math.floor(st / CHUNK)], st % CHUNK]; }
  same(i, buf, n) {
    if (this.len.a[i] !== n) return false;
    const [c, o] = this.bytes(i);
    for (let k = 0; k < n; k++) if (c[o + k] !== buf[k]) return false;
    return true;
  }
  /** The local index of this state, or -1 after adding it as local index `size - 1` with global id `g`. */
  find(buf, n, g) {
    const h = LayerStore.hashOf(buf, n);
    let i = h & this.mask;
    for (let t; (t = this.table[i]) !== 0; i = (i + 1) & this.mask) if (this.hash.a[t - 1] === h && this.same(t - 1, buf, n)) return t - 1;
    if (this.pos + n > CHUNK) { this.chunks.push(new Uint8Array(CHUNK)); this.pos = 0; }
    this.chunks.at(-1).set(buf.subarray(0, n), this.pos);
    this.start.push((this.chunks.length - 1) * CHUNK + this.pos); this.pos += n;
    this.len.push(n); this.hash.push(h); this.gid.push(g);
    this.table[i] = this.gid.n;
    if (this.gid.n * 2 > this.table.length) {
      const t = new Int32Array(this.table.length * 2), m = t.length - 1;
      for (let k = 0; k < this.gid.n; k++) { let j = this.hash.a[k] & m; while (t[j] !== 0) j = (j + 1) & m; t[j] = k + 1; }
      this.table = t; this.mask = m;
    }
    return -1;
  }
  get bytesUsed() { return this.chunks.length * CHUNK + this.start.a.byteLength + this.len.a.byteLength + this.hash.a.byteLength + this.gid.a.byteLength + this.table.byteLength; }
}

// ---- one-way variables (the layers) ------------------------------------------
// A variable is one-way if the game can only ever move it one way: a flag or object state only ever set to one value,
// an object only ever shown (or only hidden), an item only ever gained (or only ever lost). Its "done" bit can then go
// from 0 to 1 but never back, so the number of done bits never falls along any move. The search expands states in
// order of that number (layer by layer), and once a layer is finished no move can ever lead back into it, so its
// visited set (all its states' bytes and their hash index) is freed. The graph and the result are exactly those of a
// plain search: every state is still found once and expanded once, only sooner forgotten. The static scan below only
// proposes candidates; every single move is checked, and if one ever clears a done bit the search starts over without
// that variable (so a wrong guess costs time, never exactness).
function oneWayCandidates() {
  const flagVals = new Map(), stateVals = new Map(), visDir = new Map(), itemDir = new Map();
  const note = (m, k, v) => { if (!m.has(k)) m.set(k, new Set()); m.get(k).add(v); };
  const walk = (x) => {
    if (Array.isArray(x)) { for (const y of x) walk(y); return; }
    if (!x || typeof x !== 'object') return;
    switch (x.type) {
      case 'set_flag': if (x.flag) note(flagVals, x.flag, x.value ?? 'true'); break;
      case 'set_state': if (x.object && x.state) note(stateVals, x.object, x.state); break;
      case 'show_object': case 'play_animation': if (x.object) note(visDir, x.object, 1); break;
      case 'hide_object': if (x.object) note(visDir, x.object, 0); break;
      case 'add_item': if (x.item) note(itemDir, x.item, 1); break;
      case 'remove_item': if (x.item) note(itemDir, x.item, 0); break;
      case 'transform_item': if (x.item) note(itemDir, x.item, 0); if (x.into) note(itemDir, x.into, 1); break;
    }
    for (const [k, y] of Object.entries(x)) if (k !== 'dev_skip' && y && typeof y === 'object') walk(y);
  };
  walk(scenario);
  for (const c of scenario.combinations || []) { note(itemDir, c.result, 1); if (c.consumes) for (const i of c.items) note(itemDir, i, 0); }
  const out = [];
  for (const f of coneFlags) { const vs = flagVals.get(f); if (vs?.size === 1) { const v = [...vs][0]; out.push({ name: 'flag:' + f, done: (e) => e.flags[f] === v }); } }
  for (const o of coneStates) { const vs = stateVals.get(o); if (vs?.size === 1) { const v = [...vs][0]; out.push({ name: 'state:' + o, done: (e) => e.objectStates[o] === v }); } }
  for (const o of coneVis) { const d = visDir.get(o); if (d?.size === 1) { const show = d.has(1); out.push({ name: 'vis:' + o, done: (e) => (e.objectVisibility[o] !== false) === show }); } }
  for (const it of coneItems) { const d = itemDir.get(it); if (d?.size === 1) { const gain = d.has(1); out.push({ name: 'item:' + it, done: (e) => e.inventory.includes(it) === gain }); } }
  // tests only: force a flag in as one-way (to check that a wrong guess is caught and dropped)
  const force = process.env.SOFTLOCK_TEST_FORCE_ONE_WAY;
  if (force) { const [f, v] = force.slice(5).split('='); out.unshift({ name: 'flag:' + f, done: (e) => e.flags[f] === v }); }
  return out;
}

// ---- the search ----------------------------------------------------------------
const useLayers = !args.includes('--no-layers');
const progressEvery = +arg('--progress', 1000000);
class NotOneWay extends Error { constructor(v) { super(v.name); this.v = v; } }

function search(oneWay) {
  const t0 = Date.now();
  const W = oneWay.length;
  /** The layer of an engine: how many one-way variables are done. With `was` (the parent's done bits), also checks no bit cleared. */
  const layerOf = (e, into, was) => {
    let L = 0;
    for (let i = 0; i < W; i++) {
      const d = oneWay[i].done(e) ? 1 : 0;
      if (was && was[i] && !d) throw new NotOneWay(oneWay[i]);
      if (into) into[i] = d;
      L += d;
    }
    return L;
  };
  const pBits = new Uint8Array(W);
  // per state, global: how it was first reached (shortest), its distance, its edges
  const parent = new Vec(Int32Array), via = new Vec(Int32Array), dist = new Vec(Int32Array), mark = new Vec(Uint8Array);
  const estart = new Vec(Float64Array), elen = new Vec(Uint16Array), edges = new Vec(Int32Array, 1 << 16);
  const TERMINAL = 1, EXPANDED = 2;
  const labelI = new Interner(); labelI.id('');
  const layers = [];            // layer number -> LayerStore (null once finished and freed)
  const layerMask = [];         // a mask of each state's done bits is only kept while its layer is open
  const seen = { views: new Set(), items: new Set(), flags: coneFlags.map(() => new Set()) };
  const newState = (par, label, d, term) => { parent.push(par); via.push(labelI.id(label)); dist.push(d); mark.push(term ? TERMINAL : 0); estart.push(0); elen.push(0); return parent.n - 1; };
  const scratch = new Uint8Array(65536);
  let peakLayerBytes = 0, maxLayer = 0, total = 0, liveStates = 0, peakLive = 0;
  const intern = (e, n, par, label, d, term, L) => {
    if (L > maxLayer) maxLayer = L;
    if (layers[L] === null) throw new Error(`internal: a move led back into finished layer ${L}`);
    const st = (layers[L] ||= new LayerStore());
    const g = parent.n;
    const local = st.find(scratch, n, g);
    if (local >= 0) {
      const id = st.gid.a[local];
      if (d < dist.a[id] && !(mark.a[id] & EXPANDED)) { dist.a[id] = d; parent.a[id] = par; via.a[id] = labelI.id(label); if (!(mark.a[id] & TERMINAL)) pending(L, local, d); }
      return id;
    }
    newState(par, label, d, term); total++; liveStates++; if (liveStates > peakLive) peakLive = liveStates;
    const v = unpackBytes(scratch, 0); seen.views.add(v.view); v.inv.forEach(i => seen.items.add(i)); v.f.forEach((x, j) => seen.flags[j].add(x));
    if (!term) pending(L, st.size - 1, d);
    return g;
  };
  // the open layer's work list: buckets by distance, so parents (and the shortest win) are true shortest paths
  let curLayer = -1, buckets = null, curD = 0;
  const later = [];             // layer -> [local, dist] pairs found before that layer opened (rebuilt into buckets)
  function pending(L, local, d) {
    if (L === curLayer) { (buckets[d] ||= []).push(local); if (d < curD) curD = d; }
    else (later[L] ||= []).push(local);
  }
  intern(base, encodeTo(base, scratch), -1, '', 0, false, layerOf(base));
  let winId = -1, capped = false, nextProgress = progressEvery, expandedCount = 0;
  const deaths = new Map();
  const succ = [];
  outer:
  for (let L = 0; L <= maxLayer; L++) {
    const st = layers[L];
    if (!st) continue;
    curLayer = L; buckets = []; curD = Infinity;
    for (const local of later[L] || []) { const d = dist.a[st.gid.a[local]]; (buckets[d] ||= []).push(local); if (d < curD) curD = d; }
    later[L] = null;
    for (; curD < buckets.length; curD++) {
      const bucket = buckets[curD]; if (!bucket) continue;
      for (let bi = 0; bi < bucket.length; bi++) {
        const local = bucket[bi], qi = st.gid.a[local];
        if (mark.a[qi] & EXPANDED || dist.a[qi] !== curD) continue;
        if (total > MAX) { capped = true; break outer; }
        mark.a[qi] |= EXPANDED; expandedCount++;
        if (expandedCount >= nextProgress) { nextProgress += progressEvery; process.stderr.write(`  … expanded ${expandedCount.toLocaleString()} of ${total.toLocaleString()} states (layer ${L}), ${(process.memoryUsage().rss / 2 ** 30).toFixed(2)} GB, ${((Date.now() - t0) / 1000).toFixed(0)} s\n`); }
        const [bytes, off] = st.bytes(local);
        const vals = template(unpackBytes(bytes, off));
        if (W) layerOf(materialize(vals), pBits);
        succ.length = 0;
        for (const [label, fn] of actions(materialize(vals))) {
          const c = materialize(vals);
          try { fn(c); } catch (err) { console.log('ENGINE THREW on', label, '-', err.message); continue; }
          if (c._gameOver && WIN_GOAL && c._gameOver.won) {
            // the winning action: one shared goal state
            if (winId < 0) { winId = newState(qi, label, curD + 1, true); total++; }
            else if (curD + 1 < dist.a[winId]) { dist.a[winId] = curD + 1; parent.a[winId] = qi; via.a[winId] = labelI.id(label); }
            succ.push(winId); continue;
          }
          if (c._gameOver) { const t = String(c._gameOver.text || c._gameOver.conditionId).replace(/\s+/g, ' '); if (!deaths.has(t)) deaths.set(t, [qi, label]); continue; }
          const id = intern(c, encodeTo(c, scratch, vals), qi, label, curD + 1, goal(c) || !inScope(c._currentViewId), W ? layerOf(c, null, pBits) : 0);
          if (id !== qi) succ.push(id);
        }
        succ.sort((a, b) => a - b);
        estart.a[qi] = edges.n;
        let k = 0;
        for (let i = 0; i < succ.length; i++) if (i === 0 || succ[i] !== succ[i - 1]) { edges.push(succ[i]); k++; }
        elen.a[qi] = k;
      }
      buckets[curD] = null;
    }
    // layer L is finished: no move can lead back into it (done bits never clear), so forget its visited set
    peakLayerBytes = Math.max(peakLayerBytes, st.bytesUsed);
    liveStates -= st.size; layers[L] = null; buckets = null;
  }
  const searchSeconds = (Date.now() - t0) / 1000;
  return { parent, via, dist, mark, estart, elen, edges, labelI, winId, capped, deaths, seen, searchSeconds, peakLive, peakLayerBytes, EXPANDED, TERMINAL };
}

let oneWay = useLayers ? oneWayCandidates() : [];
let R;
for (;;) {
  try { R = search(oneWay); break; }
  catch (err) {
    if (!(err instanceof NotOneWay)) throw err;
    console.log(`  (${err.v.name} is not one-way after all: searching again without it)`);
    oneWay = oneWay.filter((v) => v !== err.v);
  }
}
if (useLayers) console.log(`layers: ${oneWay.length} one-way variables${verbose ? ' (' + oneWay.map((v) => v.name).join(' ') + ')' : ''}; at most ${R.peakLive.toLocaleString()} states held in memory at once`);

// ---- analysis ------------------------------------------------------------------
const { parent, via, dist, mark, estart, elen, edges, labelI, winId, capped, deaths, seen } = R;
const N = parent.n;
const terminal = (i) => mark.a[i] & R.TERMINAL, expanded = (i) => mark.a[i] & R.EXPANDED;
// predecessors (compressed rows)
const predStart = new Float64Array(N + 1), predEdges = new Int32Array(edges.n);
for (let i = 0; i < edges.n; i++) predStart[edges.a[i] + 1]++;
for (let i = 0; i < N; i++) predStart[i + 1] += predStart[i];
{ const fill = predStart.slice(0, N); for (let s = 0; s < N; s++) for (let k = estart.a[s], e = k + elen.a[s]; k < e; k++) predEdges[fill[edges.a[k]]++] = s; }
const edgeCount = edges.n; edges.a = null;
const backward = (seeds, m) => {
  const stack = new Vec(Int32Array);
  for (const g of seeds) { m[g] = 1; stack.push(g); }
  while (stack.n) { const n = stack.a[--stack.n]; for (let k = predStart[n]; k < predStart[n + 1]; k++) { const p = predEdges[k]; if (!m[p]) { m[p] = 1; stack.push(p); } } }
};
const goals = []; for (let i = 0; i < N; i++) if (terminal(i)) goals.push(i);
const win = new Uint8Array(N); backward(goals, win);
const path = i => { const p = []; while (i > 0) { p.push(labelI.vals[via.a[i]]); i = parent.a[i]; } return p.reverse(); };
// A state is soft-locked only if it was fully expanded and cannot reach a goal. Unexpanded frontier
// states (when capped) are unknown, and their ancestors may be judged too pessimistically, so a
// capped run reports only states whose entire forward closure was expanded.
let touchesFrontier = null;
if (capped) { touchesFrontier = new Uint8Array(N); const fr = []; for (let i = 0; i < N; i++) if (!expanded(i) && !terminal(i)) fr.push(i); backward(fr, touchesFrontier); }
const locked = []; for (let i = 0; i < N; i++) if (expanded(i) && !win[i] && !terminal(i) && !(touchesFrontier && touchesFrontier[i])) locked.push(i);

console.log(`\nexplored ${N} states ${capped ? '(CAPPED — results are a lower bound)' : '(exhaustive)'}; ${goals.length} reach the goal`);
console.log(`start state can win: ${win[0] ? 'YES' : 'NO'}`);
console.log(`SOFT-LOCKED states: ${locked.length}${capped ? ' (only states whose whole future was explored are counted)' : ''}`);
const doom = new Map();
for (const i of locked) { const lab = labelI.vals[via.a[i]]; if (parent.a[i] >= 0 && win[parent.a[i]] && !doom.has(lab)) doom.set(lab, i); }
for (const [a, i] of doom) console.log(`\n  ✗ dooming action: ${a}\n    reachable via: ${path(i).join(' → ')}`);
if (goals.length) {
  let best = goals[0]; for (const g of goals) if (dist.a[g] < dist.a[best]) best = g;
  const winPath = path(best);
  console.log(`\nshortest win (${dist.a[best]} goal-relevant actions):\n  ` + winPath.join('\n  '));
  // The search knows every keypad code, so a win that types one proves nothing about the clue. Say so, and suggest
  // the flags the clue probably sets (an interaction that sets a flag named like a clue, or whose text names the code).
  const entered = [...new Set(winPath.filter((l) => /^ENTER /.test(l) && !l.endsWith('(wrong)')).map((l) => l.slice(6).split(' = ')[0]))];
  for (const wid of entered) {
    const w = WIDGETS[wid]; const sol = widgetSolution(w);
    const keys = (w.config?.keys || []).map((k) => (typeof k === 'string' ? { value: k } : k));
    const tokens = [...new Set(sol.flatMap((v) => [v, ...keys.filter((k) => k.value === v).map((k) => k.label)]).filter(Boolean)
      .map((t) => String(t).toLowerCase()).filter((t) => t.length >= 3))];
    const cand = new Map();   // "flag=value" -> score
    const scan = (es, texts, sets) => { for (const e of es || []) {
      if (e.type === 'message' && e.text) texts.push(String(e.text).toLowerCase());
      if (e.type === 'set_flag' && e.flag) sets.push(`${e.flag}=${e.value ?? 'true'}`);
      for (const k of ['then', 'else', 'effects']) scan(e[k], texts, sets);
      for (const b of e.beats || []) scan(b.effects, texts, sets);   // a sequence's beats
      for (const ch of e.choices || []) scan(ch.then, texts, sets);
    } };
    const consider = (es, extra = '') => {
      const texts = extra ? [extra.toLowerCase()] : [], sets = [];
      scan(es, texts, sets);
      const named = new Set(tokens.filter((t) => texts.some((x) => new RegExp(`\\b${t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b`).test(x))));
      for (const f of sets) {
        const score = (named.size >= Math.min(2, tokens.length) ? 2 : 0) + (/code|clue|combination|cipher|sequence|order/i.test(f.split('=')[0]) ? 1 : 0);
        if (score && !goalExpr.includes(f.split('=')[0])) cand.set(f, Math.max(score, cand.get(f) || 0));
      }
    };
    for (const o of scenario.objects) for (const it of o.interactions || []) consider(it.then, it.response || '');
    for (const it of scenario.items || []) for (const x of it.examine || []) consider(x.then);
    for (const ev of scenario.events || []) consider(ev.effects);
    const best3 = [...cand].sort((a, b) => b[1] - a[1]).slice(0, 3).map(([f]) => `--goal flag:${f}`);
    console.log(`\n  note: this win guesses a code: it enters ${wid} (${sol.join(',')}) and the search knows every solution, so it` +
      ` doesn't show the player can find the clue. Prove the clue with ${best3.length ? best3.join(' or ') : '--goal flag:<flag>=<value> (nothing sets a flag where the code is shown: give the clue\'s look a set_flag first)'}` +
      `${best3.length ? ' (flags set near the clue)' : ''}.`);
  }
}
if (!win[0]) {
  // Diagnose: what never happened anywhere in the explored space?
  console.log('\nGOAL UNREACHABLE — diagnostics:');
  console.log('  views never entered:', scopeViews.map(v => v.id).filter(v => !seen.views.has(v)).join(', ') || '(none)');
  console.log('  cone items never obtained:', [...coneItems].filter(i => !seen.items.has(i)).join(', ') || '(none)');
  console.log('  cone flags never changed:', coneFlags.filter((_, j) => seen.flags[j].size < 2).join(', ') || '(none)');
}
console.log(`\ndeaths reachable (${deaths.size}):`);
for (const [t, [, l]] of deaths) console.log(`  ☠ ${l} — ${t.slice(0, 110)}`);
console.log(`\nsearch: ${R.searchSeconds.toFixed(1)} s, ${edgeCount.toLocaleString()} transitions, peak memory ${(process.resourceUsage().maxRSS / 2 ** 20).toFixed(2)} GB`);
