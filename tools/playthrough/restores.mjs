#!/usr/bin/env node
// Restores: every autosave a player gets along an adventure's winning route, restored and played on from.
//
//   node tools/playthrough/restores.mjs <adventure-id | folder | adventure.json> [route.json] [--immediate] [--verbose]
//
// The player autosaves on each room change and each point scored (client/src/saves.ts). A save holds the engine's
// snapshot, never the timed work still to come (a delay's effects, a sequence's next beats, a pose's or walk's `then`),
// and restore() drops that work; so a save taken mid-moment comes back half played (the Tinker's build, Dec 28 2026: a
// standoff with nothing to click, an item lost for good). The player therefore waits for AdventureEngine.canSave()
// before it writes a save. route-check and the soft-lock search can't see any of this (they apply every beat at once).
//
// So: the route (scripts/playthrough/route.json, the one route-check and play.cjs play) runs through the real engine on
// a pretend clock, timers, voices (each clip "plays" for 1.5 s), walks and cutscenes playing out as in the browser; an
// autosave is due as the player's is (a room change, a score) and taken the first time canSave() holds, as the player
// takes it. Each save is then restored into a fresh engine (as ☰ Restore and the card's Continue do) and the rest of
// the route must win from it (from the next step, or the step under way taken again). Exits 1 if one can't.
//   --immediate   take each autosave the moment it is due, as the player did before Dec 28 2026 (shows the dead ends)
import { readFileSync, existsSync, mkdtempSync, statSync } from 'fs';
import { join, dirname, resolve } from 'path';
import { tmpdir } from 'os';
import { createRequire } from 'module';
import { fileURLToPath } from 'url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
const args = process.argv.slice(2);
const immediate = args.includes('--immediate');
const verbose = args.includes('--verbose');
const pos = args.filter((a) => !a.startsWith('--'));
if (!pos.length) { console.error('usage: node tools/playthrough/restores.mjs <adventure-id | folder | adventure.json> [route.json] [--immediate]'); process.exit(2); }
let adventureFile = pos[0];
if (!adventureFile.endsWith('.json')) {
  const dir = existsSync(adventureFile) && statSync(adventureFile).isDirectory() ? adventureFile : join(root, 'adventures', adventureFile);
  adventureFile = join(dir, 'adventure.json');
}
adventureFile = resolve(adventureFile);
const routeFile = pos[1] ? resolve(pos[1]) : join(dirname(adventureFile), 'scripts', 'playthrough', 'route.json');
for (const f of [adventureFile, routeFile]) if (!existsSync(f)) { console.error(`restores: no ${f}`); process.exit(2); }

// the pretend clock, installed before the engine is loaded
let now = 1e9, ids = 1;
const timers = new Map();
globalThis.setTimeout = (fn, ms = 0, ...a) => { const id = ids++; timers.set(id, { at: now + Math.max(0, +ms || 0), fn: () => fn(...a), seq: id }); return id; };
globalThis.setInterval = (fn, ms = 0) => {
  const id = ids++;
  const again = () => timers.set(id, { at: now + Math.max(1, +ms || 0), fn: () => { again(); fn(); }, seq: ids++ });
  again(); return id;
};
globalThis.clearTimeout = globalThis.clearInterval = (id) => { timers.delete(id); };
Date.now = () => now;
Object.defineProperty(globalThis, 'performance', { value: { now: () => now }, configurable: true });

const require = createRequire(join(root, 'client', 'package.json'));
const out = join(mkdtempSync(join(tmpdir(), 'restores-')), 'engine.cjs');
require('esbuild').buildSync({ entryPoints: [join(root, 'client/src/engine/AdventureEngine.ts')], bundle: true, platform: 'node', format: 'cjs', outfile: out, logLevel: 'error' });
const { AdventureEngine } = createRequire(out)(out);
const { pickChoice, routeStart } = createRequire(import.meta.url)('./play.cjs');

const adventure = JSON.parse(readFileSync(adventureFile, 'utf8'));
const route = JSON.parse(readFileSync(routeFile, 'utf8'));
const id = adventure.metadata?.id ?? adventureFile;
const startStep = route.find((s) => s.do === 'start');
const start = startStep ? routeStart(adventure, startStep) : null;
if (start?.error) { console.log(`restores: ${id}: start: ${start.error}`); process.exit(1); }

/** One route step on an engine; why it couldn't be taken, or null. `answers` is the route's answers map so far. */
function step(e, s, answers) {
  if (['note', 'wait', 'start', 'answers', 'reach'].includes(s.do)) return null;
  if (e.getCloseupImage?.()) e.dismissCloseup();
  if (!e.getDialogue() && e.hasDialogueReturn?.()) e.reopenDialogue();
  let d = e.getDialogue();
  if (d && s.do !== 'choose') {
    const key = Object.keys(answers).find((k) => d.prompt.toLowerCase().startsWith(k.toLowerCase()));
    if (!key) return `a dialogue is open ("${d.prompt}")`;
    const pick = pickChoice(d.choices.map((c) => ({ label: c.label, id: c.id })), { label: answers[key] });
    if (pick.error) return pick.error;
    e.selectDialogueChoice(pick.index);
    if ((d = e.getDialogue())) return `a dialogue is open ("${d.prompt}")`;
  }
  switch (s.do) {
    case 'interact':
      if (!e.getVisibleObjects().some((o) => o.id === s.obj)) return `${s.obj} is not shown in ${e.getCurrentView().id}`;
      if (s.item && !e.getInventoryIds().includes(s.item)) return `not holding ${s.item}`;
      e.interact(s.obj, s.verb, s.item); return null;
    case 'choose': {
      if (!d) return 'no dialogue is open';
      const pick = pickChoice([...d.choices.map((c) => ({ label: c.label, id: c.id })), ...(d.leave ? [{ label: d.leave }] : [])], { label: s.label, id: s.id });
      if (pick.error) return pick.error;
      e.selectDialogueChoice(pick.index); return null;
    }
    case 'combine':
      for (const it of [s.a, s.b]) if (!e.getInventoryIds().includes(it)) return `not holding ${it}`;
      return e.combineItems(s.a, s.b).success ? null : `${s.a} and ${s.b} don't combine`;
    case 'examine':
      if (!e.getInventoryIds().includes(s.item)) return `not holding ${s.item}`;
      e.examineItem(s.item, s.verb || 'look'); return null;
    case 'back': if (!e.canGoBack()) return 'no back button'; e.navigateBack(); return null;
    case 'walk': e.setCharacterPosition({ x: s.to[0], y: s.to[1] }); return null;
    case 'keypad': {
      const w = e.getActiveWidget();
      if (!w) return 'no keypad is open';
      const sol = w.config?.solution;
      const len = (typeof sol === 'string' ? sol.split('') : sol ?? []).length || (s.keys || []).length;
      for (let i = 0; i + len <= (s.keys || []).length && e.getActiveWidget(); i += len) e.submitWidget(s.keys.slice(i, i + len).map(String));
      return null;
    }
    case 'closewidget': if (e.getActiveWidget()) e.closeWidget(); return null;
    case 'rhythm': if (!e.getRhythmSetup()) return 'no rhythm widget is open'; e.finishRhythm(true); return null;
    case 'waitcycle': {
      let t = 0; const cap = (s.timeout ?? 20000) / 1000;
      while (e.getCyclePhase(s.cycle) !== s.phase && t < cap) { e.advanceClock(0.25); t += 0.25; }
      return e.getCyclePhase(s.cycle) === s.phase ? null : `the ${s.cycle} never reached ${s.phase}`;
    }
    default: return `unknown step ${JSON.stringify(s.do)}`;
  }
}
const answersBefore = (k) => route.slice(0, k).filter((s) => s.do === 'answers').reduce((m, s) => ({ ...m, ...(s.map || {}) }), {});

/** The rest of the route from step `from` on an engine restored from `snap` (delays at once, as route-check plays). */
function finish(snap, from) {
  const e = new AdventureEngine(adventure, { begin: false });
  e.immediateDelays = true; e.patrolsEnabled = false; e.autoCutscenes = true;
  e.beginGame(); if (e.getCutscene()) e.finishCutscene();
  e.restore(snap);
  let answers = answersBefore(from);
  for (let i = from; i < route.length; i++) {
    const s = route[i];
    if (s.do === 'answers') { answers = { ...answers, ...(s.map || {}) }; continue; }
    if (s.do === 'reach') return (!s.view || e.getCurrentView().id === s.view) && (!s.when || e.conditionsHold(s.when)) ? 'win' : `reach not met in ${e.getCurrentView().id}`;
    const no = step(e, s, answers);
    if (no) return `step ${i + 1}: ${no}`;
    const g = e.getGameOverResult();
    if (g) return g.won ? 'win' : `dies at step ${i + 1}: ${g.text ?? g.title ?? ''}`;
  }
  return 'no end';
}

// the route played in time, as a player plays it
const e = new AdventureEngine(adventure, { begin: false });
e.patrolsEnabled = false;
if (start?.password) e.startFromPassword(start.password);
else e.beginGame();
const saves = [];
let due = null, view = e.getCurrentView().id, score = e.getScore(), at = 0, voiceUntil = 0, voiceOn = null, longest = 0;
const ui = () => {
  // what the browser does each frame: takes the walks it animates, plays the voices, plays cutscenes out
  e.takeTraverse(); e.takeWalkIn();
  if (e.hasDialogueReturn() && e.isAtRest()) e.reopenDialogue();   // a conversation back once its words are said
  const pending = e.getPendingSounds();
  if (pending.length) {
    const v = pending.find((x) => x === e.talkVoice || e.voiceWaiters.some((w) => w.voice === x) || e.voiceStarters.some((w) => w.voice === x));
    e.clearPendingSounds();
    if (v) { if (voiceOn) e.voiceEnded(voiceOn); voiceOn = v; voiceUntil = now + 1500; e.voiceStarted(v); }
  }
  if (voiceOn && now >= voiceUntil) { const v = voiceOn; voiceOn = null; e.voiceEnded(v); }
  if (e.getCutscene() && !e.cutsceneFrom) e.cutsceneFrom = now;
  if (e.getCutscene() && now - e.cutsceneFrom > 4000) { e.cutsceneFrom = 0; e.finishCutscene(); }
};
const look = () => {
  const v = e.getCurrentView().id, p = e.getScore();
  if (!e.getGameOverResult() && (v !== view || p > score)) due ??= { why: v !== view ? `into ${v}` : `${p} points in ${v}`, since: now, step: at };
  view = v; score = Math.max(score, p);
  if (due && !e.getGameOverResult() && (immediate || e.canSave())) {
    longest = Math.max(longest, now - due.since);
    saves.push({ ...due, at, waited: now - due.since, snap: e.snapshot() });
    due = null;
  }
};
/** Run the pretend clock until the game is quiet (or `cap` ms). */
function run(cap = 120000) {
  const end = now + cap;
  for (;;) {
    ui(); look();
    // quiet: nothing more will happen without the player (a save still due waits on, unless a question waits for him)
    const asks = !!(e.getDialogue() || e.getActiveWidget());
    const quiet = !e.isBusy() && !e.getCutscene() && !voiceOn && (!due || asks);
    if (quiet || now >= end) break;
    let next = Math.min(now + 100, end);   // the browser's frames: a tenth of a second at most
    for (const t of timers.values()) if (t.at < next) next = t.at;
    now = Math.max(now, next);
    for (;;) {
      let k = 0, t = null;
      for (const [i, x] of timers) if (x.at <= now && (!t || x.at < t.at || (x.at === t.at && x.seq < t.seq))) { k = i; t = x; }
      if (!t) break;
      timers.delete(k); t.fn(); ui(); look();
    }
  }
}
run();
let answers = {};
for (at = 0; at < route.length && !e.getGameOverResult(); at++) {
  const s = route[at];
  if (s.do === 'answers') { answers = { ...answers, ...(s.map || {}) }; continue; }
  if (s.do === 'reach') break;
  const no = step(e, s, answers);
  if (no) { console.log(`restores: ${id}: the route itself stops at step ${at + 1}: ${no}`); process.exit(1); }
  run();
  if (verbose) console.log(`${String(at + 1).padStart(3, '0')} ${s.do} ${s.obj ?? s.label ?? ''} → ${e.getCurrentView().id}`);
}
const g = e.getGameOverResult();
const routeEnds = g?.won || route.at(-1)?.do === 'reach';
console.log(`restores: ${id}: ${saves.length} autosaves along the route${immediate ? ' (taken at once, --immediate)' : `, the longest wait for rest ${(longest / 1000).toFixed(1)} s`}; the route ${routeEnds ? 'ends' : 'does not end'}${g ? ` (${g.won ? 'won' : 'lost'})` : ''}`);
for (const s of saves) if (verbose || s.waited > 30000) console.log(`   autosave ${s.why} (due at step ${s.step + 1}) waited ${(s.waited / 1000).toFixed(1)} s for rest, taken at step ${s.at + 1}`);
let bad = 0;
for (const s of saves) {
  const next = finish(s.snap, s.at + 1);
  if (next === 'win') continue;
  const again = finish(s.snap, s.at);
  if (again === 'win') continue;
  bad += 1;
  console.log(`!! autosave ${s.why} (taken at step ${s.at + 1}: ${JSON.stringify(route[s.at])})\n     from the next step: ${next}\n     the step again:     ${again}`);
}
console.log(bad ? `restores: ${id}: ${bad} of ${saves.length} autosave(s) can't be finished from` : `restores: ${id}: every autosave can be finished from`);
process.exit(bad || !routeEnds ? 1 : 0);
