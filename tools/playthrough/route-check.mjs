#!/usr/bin/env node
// Route check: replays an adventure's winning route (scripts/playthrough/route.json, the one play.cjs plays in a browser)
// through the real AdventureEngine in Node, in a second, with no dev server. A puzzle change that breaks the route
// (a choice reworded, a talk that now leaves a dialogue open, an object hidden until a new flag) shows up here, in
// make.py check and CI, instead of the next time someone runs play.cjs.
//
//   node tools/playthrough/route-check.mjs <adventure-id | folder | adventure.json> [route.json] [--verbose]
//
// The engine runs as the soft-lock search runs it: delays and sequence beats at once, patrols off, cutscenes skipped
// to their effects. Steps (tools/playthrough/README.md → route.json):
//   interact   the object is shown in the current room, the item (if any) is held, and an interaction answers the
//              verb (use_item for an item; Hand falls back to take). A Look with none still answers (the object's
//              description); any other verb with none is an error (the click would only get a fallback line).
//   choose     a dialogue is open and one of its choices is named: exact label, then id, then a label prefix, then
//              the one label containing it (play.cjs's own pickChoice).
//   combine, examine   both items (the item) held; a combination that exists.
//   back       a close-up with a back button.
//   keypad     a keypad is open: the keys are entered (submitted every solution-length keys, as the widget does).
//   closewidget  closes an open widget (nothing open is fine).
//   rhythm     a rhythm widget is open: it is played right (finishRhythm(true), the widget's on_solve), so a route
//              can pass a song without clapping it.
//   waitcycle  advances the game clock (up to `timeout` ms, default 20 s) until the cycle is in the phase.
//   answers    from then on, a dialogue whose prompt starts with a key is answered with that choice.
//   reach      the last step of a route that proves a part of the game, not the win (The Harvest's first floor, to
//              the vent): the room is `view` (if given) and the `when` conditions (if given) hold; then it passes.
//   start      (first, before any action) where the route starts: {"password": "<id>"} (a setting.passwords state, as
//              the player gets it by typing its code), {"dev_skip": N} (setting.dev_skip N's state, past the opening, as
//              a password with from_dev_skip N), or {"opening": "skip"} (the game's start, the prologue and intro
//              skipped as the skip button does). Without it a route starts from a fresh game.
//   note, wait nothing to check.
// Before every action step no dialogue may be open (a player can't act past one), as in play.cjs.
// Passwords: at the step a password's reveal_when first holds, its state must have the route's counters (every flag a
// set_flag `add` changes: the day on Blackmarsh's status chip); a code that starts on another day fails the check. A
// code that starts with fewer points than the route has there is a warning (more points, other items: a note).
// Exits 1 at the first step that can't be taken (printing the room, what is shown, the dialogue's choices) or when
// the route ends anywhere but a win; 0 with a one-line summary otherwise.
//
//   --state [--reveal '<conditions JSON>']   a password's state from a route (advkit.adventure.password_from_route):
//              the route may end anywhere; prints, as JSON, the effects that build the state it ends in from a fresh
//              game (flags, object states, shown and hidden things, animations, the points by id, items, a set_view
//              last), the shape of setting.passwords[].effects. With --reveal, exits 1 unless those conditions hold
//              there (the password's reveal_when: the code is shown where it starts). With --seen-views it prints
//              {"effects": [...], "seen_views": [...]} instead: the rooms the route has been in before it ends there (a
//              password's seen_views, so the exit hints after the code name the rooms a player has seen).
//   --states <out.json>   the engine's state (snapshot(), as a saved game holds it) where the route first enters each
//              room, before its last step a player takes (no dialogue or widget open) and at its win (with the game_over
//              effects that ended it): tools/test-starts.mjs builds the ☰ menu's testing list from it.
import { readFileSync, writeFileSync, existsSync, mkdtempSync, statSync } from 'fs';
import { join, dirname, resolve } from 'path';
import { tmpdir } from 'os';
import { createRequire } from 'module';
import { fileURLToPath } from 'url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
const args = process.argv.slice(2);
const verbose = args.includes('--verbose');
const stateMode = args.includes('--state');
const voiceJsonAt = args.indexOf('--voice-json');   // --voice-json <file>: the lines said along the route and their voices
const statesAt = args.indexOf('--states');           // --states <file>: a snapshot per room the route enters (tools/test-starts.mjs)
const revealAt = args.indexOf('--reveal');
const revealWhen = revealAt >= 0 ? JSON.parse(args[revealAt + 1]) : null;
const pos = args.filter((a, i) => !a.startsWith('--') && !(revealAt >= 0 && i === revealAt + 1) && !(voiceJsonAt >= 0 && i === voiceJsonAt + 1) && !(statesAt >= 0 && i === statesAt + 1));
if (!pos.length) {
  console.error('usage: node tools/playthrough/route-check.mjs <adventure-id | folder | adventure.json> [route.json] [--verbose]');
  process.exit(2);
}

/** adventure.json and route.json from an id, a folder or an adventure.json path. */
function locate(arg) {
  let file = arg;
  if (!arg.endsWith('.json')) {
    const dir = existsSync(arg) && statSync(arg).isDirectory() ? arg : join(root, 'adventures', arg);
    file = join(dir, 'adventure.json');
  }
  return { adventureFile: resolve(file), routeFile: resolve(dirname(resolve(file)), 'scripts', 'playthrough', 'route.json') };
}
const { adventureFile, routeFile: defaultRoute } = locate(pos[0]);
const routeFile = pos[1] ? resolve(pos[1]) : defaultRoute;
for (const f of [adventureFile, routeFile]) if (!existsSync(f)) { console.error(`route-check: no ${f}`); process.exit(2); }

// the real engine, bundled as tools/softlock-search.mjs bundles it
const require = createRequire(join(root, 'client', 'package.json'));
const esbuild = require('esbuild');
const out = join(mkdtempSync(join(tmpdir(), 'route-check-')), 'engine.cjs');
esbuild.buildSync({ entryPoints: [join(root, 'client/src/engine/AdventureEngine.ts')], bundle: true, platform: 'node', format: 'cjs', outfile: out, logLevel: 'error' });
const { AdventureEngine } = createRequire(out)(out);
const { pickChoice, routeStart } = createRequire(import.meta.url)('./play.cjs');

const adventure = JSON.parse(readFileSync(adventureFile, 'utf8'));
const route = JSON.parse(readFileSync(routeFile, 'utf8'));
const e = new AdventureEngine(adventure, { begin: false });
e.immediateDelays = true; e.patrolsEnabled = false; e.autoCutscenes = true;
// a route's first step may say where it starts (README → route.json): a password's state, a dev_skip milestone, or the
// game's start with the opening skipped; otherwise a fresh game (a prologue's game begins when the route leaves it)
const startAt = route.findIndex((s) => s.do === 'start');
const start = startAt >= 0 ? route[startAt] : null;
if (start && route.slice(0, startAt).some((s) => !['note', 'answers'].includes(s.do))) {
  console.log(`route-check: step ${startAt + 1}: a "start" step must come before every action`); process.exit(1);
}
const startPoint = start ? routeStart(adventure, start) : null;
if (startPoint?.error) { console.log(`route-check: step ${startAt + 1} (start): ${startPoint.error}`); process.exit(1); }
// every line said along the route, with its voice or none (--voice-json; the showcase checklist's route row)
const said = [];
let stepNow = 0;
// --states: the rooms entered during the step being taken (a step can pass through one), the game_over effects it ran
const stepViews = new Set();
let stepEnds = [];
{
  const apply = e.applyEffects;
  e.applyEffects = function (effects, ...rest) {
    for (const x of effects || []) {
      if (!x || typeof x !== 'object') continue;
      if (x.type === 'game_over') stepEnds.push(x);
      if (x.type === 'message' && x.text && x.spoken !== false) said.push({ step: stepNow, text: x.text, voice: x.voice || null });
      if (x.type === 'show_dialogue' && x.prompt) said.push({ step: stepNow, text: x.prompt, voice: x.voice || null });
      if (x.type === 'game_over' && x.reason) said.push({ step: stepNow, text: x.reason, voice: x.voice || (x.epilogue || []).find((p) => p?.voice)?.voice || null });
    }
    const r = apply.call(this, effects, ...rest);
    stepViews.add(this.getCurrentView().id);
    return r;
  };
  const nav = e.navigateToView;
  e.navigateToView = function (id) { const r = nav.call(this, id); stepViews.add(this.getCurrentView().id); return r; };
}
if (startPoint?.password) e.startFromPassword(startPoint.password);
else if (start || !adventure.setting?.prologue) e.beginGame();

const ACTS = new Set(['interact', 'combine', 'examine', 'back', 'keypad', 'rhythm']);
const what = (s) => (s.do === 'interact' ? `${s.verb}${s.item ? ` ${s.item} on` : ''} ${s.obj}`
  : s.do === 'combine' ? `combine ${s.a} + ${s.b}` : s.do === 'examine' ? `look at ${s.item}`
  : s.do === 'reach' ? `reach ${s.view ?? ''}` : s.do === 'choose' ? `choose "${s.label ?? s.id}"` : s.do === 'keypad' ? `keypad ${(s.keys || []).join(', ')}` : s.do);
const view = () => e.getCurrentView().id;
const held = () => e.getInventoryIds();
const shown = () => e.getVisibleObjects().map((o) => o.id);
const over = () => e.getGameOverResult();

/** Stop at step n: what went wrong, and what the game looked like then. */
function fail(n, step, why) {
  const d = e.getDialogue();
  (stateMode ? console.error : console.log)(`route-check: ${adventure.metadata?.id ?? adventureFile}: step ${n} (${what(step)}) fails: ${why}`);
  console.log(`  room: ${view()}`);
  console.log(`  shown here: ${shown().join(', ') || '(nothing)'}`);
  console.log(`  holding: ${held().join(', ') || '(nothing)'}`);
  if (d) console.log(`  dialogue open: "${d.prompt}": ${d.choices.map((c) => `"${c.label}"`).join(', ') || '(no choices)'}`);
  const g = over();
  if (g) console.log(`  game over (${g.won ? 'win' : 'lose'}): ${g.text}`);
  process.exit(1);
}

/** Does an interaction on the object answer this verb (and item) right now? (the engine's own first match) */
function answers(objId, verb, item) {
  const o = adventure.objects.find((x) => x.id === objId);
  const v = verb === 'use' && item ? 'use_item' : verb;
  return !!(e.findMatchingInteraction(o.interactions || [], v, item) ?? (v === 'hand' ? e.findMatchingInteraction(o.interactions || [], 'take', item) : null));
}

// A password must start where the route is when its code is shown: the counters a status line counts (a flag any
// set_flag `add` changes, Blackmarsh's day), the score (without bonus points) and the items in hand, checked at the
// step its reveal_when first holds (round 13 found three Blackmarsh codes starting on the wrong day; round 17 one
// starting with fewer points). Checked for passwords whose code the route reaches.
const counters = new Set();
(function walk(x) {
  if (Array.isArray(x)) x.forEach(walk);
  else if (x && typeof x === 'object') { if (x.type === 'set_flag' && x.add != null && x.flag) counters.add(x.flag); Object.values(x).forEach(walk); }
})(adventure);
const pwList = [].concat(adventure.setting?.passwords ?? []).filter((p) => Array.isArray(p.reveal_when) && p.reveal_when.length);
const pwSeen = new Set(pwList.filter((p) => e.conditionsHold(p.reveal_when)).map((p) => p.id));
const pwProblems = [];
const pwNotes = [];
const pwWarnings = [];
function checkPasswords(n) {
  for (const p of pwList) {
    if (pwSeen.has(p.id) || !e.conditionsHold(p.reveal_when)) continue;
    pwSeen.add(p.id);
    const pe = new AdventureEngine(adventure, { begin: false });
    pe.immediateDelays = true; pe.patrolsEnabled = false; pe.autoCutscenes = true;
    pe.startFromPassword(p);
    for (const f of counters) {
      const here = String(e.flags[f] ?? ''), there = String(pe.flags[f] ?? '');
      if (here !== there) pwProblems.push(`password "${p.id}" starts with ${f} = ${there || '(unset)'}, but the route has ${f} = ${here || '(unset)'} at step ${n}, where its code is shown`);
    }
    // the score (bonus points are kept apart: a route may find more or fewer secrets); the items in hand only as a
    // note (a route-neutral password may hold another route's items)
    const main = (x) => x.getScore();
    // fewer points than the route: a player who types the code loses points he had earned (a warning until every
    // showcase passes, then an error); more: the code holds points from steps this route skips (a note)
    if (main(pe) < main(e)) pwWarnings.push(`password "${p.id}" starts with ${main(pe)} point(s), but the route has ${main(e)} at step ${n}, where its code is shown`);
    else if (main(pe) > main(e)) pwNotes.push(`password "${p.id}" starts with ${main(pe)} point(s), more than the route's ${main(e)} at step ${n} (points from steps this route skips?)`);
    const held = new Set(pe.getInventoryIds()), route = new Set(e.getInventoryIds());
    const missing = [...route].filter((i) => !held.has(i)), extra = [...held].filter((i) => !route.has(i));
    if (missing.length || extra.length) pwNotes.push(`password "${p.id}" holds other items than the route at step ${n}, where its code is shown:${missing.length ? ` missing ${missing.join(', ')}` : ''}${extra.length ? `${missing.length ? ';' : ''} extra ${extra.join(', ')}` : ''}`);
  }
}

// --states (tools/test-starts.mjs): a snapshot where the route first enters each room, the last state before a step a
// player takes with nothing open (the ending's last click), and the win's state with the game_over effects that ended it
const visits = [];
const visited = new Set();
let lastClick = null;
let win = null;
/** A snapshot without the journal (cosmetic, and most of a snapshot's size); a checkpoint's own snapshot likewise. */
function slimSnap(gameOverToo = true) {
  const s = e.snapshot();
  delete s.journal; delete s.journalPinned; delete s.journalSeq;
  if (s.checkpoint?.snap) { delete s.checkpoint.snap.journal; delete s.checkpoint.snap.journalPinned; delete s.checkpoint.snap.journalSeq; }
  if (gameOverToo) s.gameOver = null;
  return s;
}
// nothing on screen a snapshot can't hold: a dialogue (or one coming back), a widget (a close-up picture is closed by a click)
const busy = () => !!(e.getDialogue() || e.getActiveWidget() || e.hasDialogueReturn?.());
let settling = null;   // the room just entered with a question open: its snapshot is taken again once it is answered there
function recordVisits(n) {
  if (statesAt < 0) return;
  const now = view();
  if (settling && (settling.view !== now || !busy())) {
    if (settling.view === now) { settling.snap = slimSnap(); settling.step = n; settling.settled_after = true; }
    settling = null;
  }
  for (const v of [...stepViews, now]) {
    if (visited.has(v)) continue;
    visited.add(v);
    const snap = slimSnap();
    if (v !== now) { snap.view = v; snap.characterPos = null; }   // passed through during the step: the state after it, in that room
    const visit = { view: v, step: n, ...(v !== now ? { passed_through: true } : {}), snap };
    visits.push(visit);
    if (v === now && busy()) settling = visit;   // e.g. Tank's question as Gus sits down in the chow hall
  }
  stepViews.clear();
}
const writeStates = () => {
  if (statesAt < 0) return;
  writeFileSync(args[statesAt + 1], JSON.stringify({ route_steps: route.length, visits, last_click: lastClick, win }));
};
process.on('exit', writeStates);
stepViews.clear();
recordVisits(0);

let answersMap = {};
let n = 0;
const writeVoices = () => {
  if (voiceJsonAt < 0) return;
  const seen = new Map();
  for (const l of said) if (!seen.has(l.text) || l.voice) seen.set(l.text, l);
  writeFileSync(args[voiceJsonAt + 1], JSON.stringify({ lines: [...seen.values()], voiced: [...seen.values()].filter((l) => l.voice).length }, null, 1));
};
process.on('exit', writeVoices);
for (const step of route) {
  n += 1; stepNow = n;
  if (step.do === 'answers') { answersMap = { ...answersMap, ...(step.map || {}) }; continue; }
  if (step.do === 'note' || step.do === 'wait' || step.do === 'start') continue;
  if (step.do === 'reach') {
    if (n !== route.length) fail(n, step, 'a "reach" step must be the route\'s last');
    if (step.view && view() !== step.view) fail(n, step, `the route is in ${view()}, not ${step.view}`);
    if (step.when && !e.conditionsHold(step.when)) fail(n, step, `its conditions don't hold: ${JSON.stringify(step.when)}`);
    if (over()) fail(n, step, 'the game is already over');
    if (stateMode) break;   // --state: the state where the route's part of the game ends
    for (const m of new Set(pwNotes)) console.log(`route-check: note: ${m}`);
    for (const m of new Set(pwWarnings)) console.log(`route-check: warning: ${m}`);
    if (pwProblems.length) { for (const m of pwProblems) console.log(`route-check: ${m}`); process.exit(1); }
    console.log(`route-check: ${adventure.metadata?.id ?? adventureFile}: ${route.length} steps, reaches ${step.view ?? JSON.stringify(step.when)} (a part of the game), score ${e.getScore()}`);
    process.exit(0);
  }
  const g = over();
  if (g) fail(n, step, `the game is already over (${g.won ? 'won' : 'lost'}) with route steps left`);
  // a close-up still up from the last step is closed by the player's next click, as play.cjs closes it after each step's
  // shot (left open, it kept a returning conversation from coming back here while the browser brought it back)
  if (e.getCloseupImage?.()) e.dismissCloseup();
  // a returning conversation (show_dialogue.return) is back by the next step, as in the browser once the words are said:
  // the route leaves it with its way out (a "choose" step naming its leave label) before doing anything else
  if (!e.getDialogue() && e.hasDialogueReturn?.()) e.reopenDialogue();
  stepViews.clear(); stepEnds = [];
  // the last moment a player could take over: nothing open, before an action (the ending's last click starts here)
  if (statesAt >= 0 && ACTS.has(step.do) && !busy()) lastClick = { step: n, snap: slimSnap() };
  if (ACTS.has(step.do)) {
    let d = e.getDialogue();
    const key = d && Object.keys(answersMap).find((k) => d.prompt.toLowerCase().startsWith(k.toLowerCase()));
    if (key) {
      const pick = pickChoice(d.choices.map((c) => ({ label: c.label, id: c.id })), { label: answersMap[key] });
      if (pick.error) fail(n, step, `the answers map: ${pick.error}`);
      e.selectDialogueChoice(pick.index);
      d = e.getDialogue();
    }
    if (d) fail(n, step, `a dialogue is still open ("${d.prompt}"): answer it first (a "choose" step, or an "answers" map)`);
  }
  switch (step.do) {
    case 'interact': {
      if (!shown().includes(step.obj)) fail(n, step, `${step.obj} is not shown in ${view()}`);
      const item = step.item;
      if (item && !held().includes(item)) fail(n, step, `not holding ${item}`);
      if (step.verb !== 'look' && !answers(step.obj, step.verb, item)) fail(n, step, `nothing on ${step.obj} answers ${step.verb}${item ? ` with ${item}` : ''} now (only a fallback line)`);
      e.interact(step.obj, step.verb, item);
      break;
    }
    case 'choose': {
      const d = e.getDialogue();
      if (!d) fail(n, step, 'no dialogue is open');
      // a returning conversation's way out (show_dialogue.return) is one past its choices
      const pick = pickChoice([...d.choices.map((c) => ({ label: c.label, id: c.id })), ...(d.leave ? [{ label: d.leave }] : [])], { label: step.label, id: step.id });
      if (pick.error) fail(n, step, pick.error);
      e.selectDialogueChoice(pick.index);
      break;
    }
    case 'combine': {
      for (const it of [step.a, step.b]) if (!held().includes(it)) fail(n, step, `not holding ${it}`);
      const r = e.combineItems(step.a, step.b);
      if (!r.success) fail(n, step, `they don't combine: ${r.messages.join(' ')}`);
      break;
    }
    case 'examine':
      if (!held().includes(step.item)) fail(n, step, `not holding ${step.item}`);
      e.examineItem(step.item, step.verb || 'look');
      break;
    case 'back':
      if (!e.canGoBack()) fail(n, step, 'no back button here');
      e.navigateBack();
      break;
    case 'walk': {
      // walk across the floor to a point; he ends on the nearest floor point, as a click on the floor does
      if (!Array.isArray(step.to) || step.to.length !== 2) fail(n, step, 'a walk step needs "to": [x, y]');
      e.setCharacterPosition({ x: step.to[0], y: step.to[1] });
      break;
    }
    case 'keypad': {
      const w = e.getActiveWidget();
      if (!w) fail(n, step, 'no keypad is open');
      const sol = w.config?.solution;
      const len = (typeof sol === 'string' ? sol.split('') : sol ?? []).length || (step.keys || []).length;
      const valid = new Set((w.config?.keys || []).map((k) => String(k.value ?? k)));
      for (const k of step.keys || []) if (valid.size && !valid.has(String(k))) fail(n, step, `no keypad button "${k}" (has ${[...valid].join(', ')})`);
      for (let i = 0; i + len <= (step.keys || []).length && e.getActiveWidget(); i += len) e.submitWidget(step.keys.slice(i, i + len).map(String));
      break;
    }
    case 'closewidget':
      if (e.getActiveWidget()) e.closeWidget();
      break;
    case 'rhythm':
      if (!e.getRhythmSetup()) fail(n, step, 'no rhythm widget is open');
      else e.finishRhythm(true);
      break;
    case 'waitcycle': {
      const cap = (step.timeout ?? 20000) / 1000;
      let t = 0;
      while (e.getCyclePhase(step.cycle) !== step.phase && t < cap) { e.advanceClock(0.25); t += 0.25; }
      if (e.getCyclePhase(step.cycle) !== step.phase) fail(n, step, `the ${step.cycle} never reached ${step.phase} in ${cap} s`);
      break;
    }
    default:
      fail(n, step, `unknown step "do": ${JSON.stringify(step.do)}`);
  }
  checkPasswords(n);
  recordVisits(n);
  if (statesAt >= 0 && over()?.won) win = { step: n, snap: slimSnap(), then: stepEnds.slice(-1) };
  if (verbose) console.log(`${String(n).padStart(3, '0')}. ${what(step)} → ${view()}${e.getMessages().length ? `: ${e.getMessages()[0].slice(0, 80)}` : ''}`);
  const end = over();
  if (end && !end.won) fail(n, step, `the route dies here: ${end.text}`);
}
/** --state: the effects that build the engine's state from a fresh game (setting.passwords[].effects). */
function stateEffects() {
  const fresh = new AdventureEngine(adventure, { begin: false });
  fresh.immediateDelays = true; fresh.patrolsEnabled = false; fresh.autoCutscenes = true;
  if (!adventure.setting?.prologue) fresh.beginGame();
  const a = fresh.snapshot(), b = e.snapshot();
  const points = new Map();
  (function walk(x) {
    if (Array.isArray(x)) x.forEach(walk);
    else if (x && typeof x === 'object') { if (x.type === 'add_score' && x.id) points.set(x.id, x); Object.values(x).forEach(walk); }
  })({ objects: adventure.objects, items: adventure.items, combinations: adventure.combinations, events: adventure.events,
    views: adventure.views, phases: adventure.phases, puzzle_widgets: adventure.puzzle_widgets });
  const out = [];
  const keys = (x, y) => [...new Set([...Object.keys(x), ...Object.keys(y)])].sort();
  for (const f of keys(a.flags, b.flags)) if (a.flags[f] !== b.flags[f] && b.flags[f] !== undefined) out.push({ type: 'set_flag', flag: f, value: b.flags[f] });
  for (const o of keys(a.objectStates, b.objectStates)) if (a.objectStates[o] !== b.objectStates[o] && b.objectStates[o] !== undefined) out.push({ type: 'set_state', object: o, state: b.objectStates[o] });
  for (const o of keys(a.objectVisibility, b.objectVisibility)) {
    const was = a.objectVisibility[o] !== false, now = b.objectVisibility[o] !== false;
    if (was !== now) out.push({ type: now ? 'show_object' : 'hide_object', object: o });
  }
  for (const o of keys(a.objectAnimations, b.objectAnimations)) if ((a.objectAnimations[o] ?? null) !== (b.objectAnimations[o] ?? null)) out.push({ type: 'set_animation', object: o, value: b.objectAnimations[o] ?? '' });
  const scored = new Set(a.scoredIds);
  for (const id of b.scoredIds) if (!scored.has(id)) {
    const p = points.get(id);
    out.push({ type: 'add_score', id, points: p?.points ?? 0, ...(p?.bonus === true ? { bonus: true } : {}) });
  }
  for (const it of a.inventory) if (!b.inventory.includes(it)) out.push({ type: 'remove_item', item: it });
  for (const it of b.inventory) if (!a.inventory.includes(it)) out.push({ type: 'add_item', item: it });
  out.push({ type: 'set_view', view: b.view });
  return out;
}
if (stateMode) {
  const g = over();
  if (g) { console.error(`route-check --state: the route ends the game (${g.won ? 'won' : 'lost'}): a password needs a state to start in`); process.exit(1); }
  if (e.getDialogue()) { console.error(`route-check --state: the route ends with a dialogue open ("${e.getDialogue().prompt}")`); process.exit(1); }
  if (revealWhen && !e.conditionsHold(revealWhen)) { console.error(`route-check --state: reveal_when ${JSON.stringify(revealWhen)} does not hold where the route ends (in ${view()}): the code would never be shown there`); process.exit(1); }
  if (args.includes('--seen-views')) {
    const here = e.getCurrentView().id;
    const seen = [...new Set(e.getViewStack())].filter((id) => id !== here);
    console.log(JSON.stringify({ effects: stateEffects(), seen_views: seen }));
  } else console.log(JSON.stringify(stateEffects()));
  process.exit(0);
}
for (const m of new Set(pwNotes)) console.log(`route-check: note: ${m}`);
for (const m of new Set(pwWarnings)) console.log(`route-check: warning: ${m}`);
if (pwProblems.length) { for (const m of pwProblems) console.log(`route-check: ${m}`); process.exit(1); }
const end = over();
if (!end) {
  console.log(`route-check: ${adventure.metadata?.id ?? adventureFile}: the route ends without a win (in ${view()}, holding ${held().join(', ') || 'nothing'})`);
  process.exit(1);
}
console.log(`route-check: ${adventure.metadata?.id ?? adventureFile}: ${route.length} steps, wins ("${end.title ?? ''}"), score ${e.getScore()}`);
// setting.secrets: which the route happens to find (a note, never a failure: secrets are for replays)
if ((adventure.setting?.secrets ?? []).length) {
  const found = e.getSecretsFound();
  console.log(`route-check: secrets found on the route: ${found.length} of ${adventure.setting.secrets.length}${found.length ? ` (${found.join(', ')})` : ''}`);
  // a secret the winning route finds is found on every first play: not a secret (the Marguerite's round 15). Opt in
  // with metadata.lint.secrets_off_route: true (every secret off the route: a failure) or a list of the ids that
  // may stay on it; without it, a warning.
  const rule = adventure.metadata?.lint?.secrets_off_route;
  const allowed = new Set(Array.isArray(rule) ? rule : []);
  const onRoute = found.filter((id) => !allowed.has(id));
  if (onRoute.length) {
    const say = `secret${onRoute.length > 1 ? 's' : ''} on the winning route, found on every first play: ${onRoute.join(', ')} (make ${onRoute.length > 1 ? 'them' : 'it'} an off-route deed)`;
    if (rule) { console.log(`route-check: ${say}`); process.exitCode = 1; }
    else console.log(`route-check: warning: ${say}`);
  }
}
// a win short of setting.max_score (bonus points are apart): the route skips points, or a winning player can't get
// them all (a warning, not a failure: the soft-lock search's --goal win says which)
{ const max = adventure.setting?.max_score;
  if (typeof max === 'number' && e.getScore() < max) console.log(`route-check: warning: the route wins with ${e.getScore()} of ${max} points: put the missing points on the route, or check that a player can still earn them all before winning`); }
