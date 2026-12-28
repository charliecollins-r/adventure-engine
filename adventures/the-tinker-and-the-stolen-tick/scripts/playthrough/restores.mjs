/** Every autosave a player gets on the way, restored and played on from: the player saves on each room change and each point
 *  scored, wherever the staging has got to, and a restored game never plays the beats that were still to come. The soft-lock
 *  search can't see this (it applies every beat at once). So: the route is played through the engine on a pretend clock, each
 *  autosave is taken as the player takes it, and the rest of the route has to win from it (the step tried again, or the next).
 *
 *      node scripts/playthrough/restores.mjs */
import { readFileSync, mkdtempSync } from 'fs';
import { dirname, join, resolve } from 'path';
import { tmpdir } from 'os';
import { createRequire } from 'module';
import { fileURLToPath } from 'url';
const here = dirname(fileURLToPath(import.meta.url)), scn = resolve(here, '../..'), root = process.env.ADVENTURE_ENGINE ?? resolve(scn, '../..');
const need = createRequire(join(root, 'client/package.json'));
const out = join(mkdtempSync(join(tmpdir(), 'restores-')), 'engine.cjs');
need('esbuild').buildSync({ entryPoints: [join(root, 'client/src/engine/AdventureEngine.ts')], bundle: true, platform: 'node', format: 'cjs', outfile: out, logLevel: 'error' });

// the pretend clock
let now = 1e6, ids = 1;
const timers = new Map();
globalThis.setTimeout = (fn, ms = 0) => { timers.set(ids, { at: now + Math.max(0, ms), fn, seq: ids }); return ids++; };
globalThis.setInterval = (fn, ms = 0) => { const id = ids++; const again = () => { timers.set(id, { at: now + Math.max(1, ms), fn: () => { again(); fn(); }, seq: ids++ }); }; again(); return id; };
globalThis.clearTimeout = globalThis.clearInterval = (id) => { timers.delete(id); };
Date.now = () => now;
Object.defineProperty(globalThis, 'performance', { value: { now: () => now } });

const { AdventureEngine } = createRequire(out)(out);
const adventure = JSON.parse(readFileSync(join(scn, 'adventure.json'), 'utf8')), route = JSON.parse(readFileSync(join(here, 'route.json'), 'utf8'));
const labels = (e) => { const d = e.getDialogue(); return d ? [...d.choices.map((c) => c.label), d.leave] : []; };
/** One step of the route; why it couldn't be taken, or null. */
function step(e, s) {
  if (['note', 'wait', 'start'].includes(s.do)) return null;
  if (e.getCloseupImage?.()) e.dismissCloseup();
  if (!e.getDialogue() && e.hasDialogueReturn?.()) e.reopenDialogue();
  if (s.obj === 'witch_hold' && !e.getVisibleObjects().some((o) => o.id === s.obj)) s = { ...s, obj: 'witch_glare' };  // up, and her needle not yet out
  if (s.do === 'interact') { if (!e.getVisibleObjects().some((o) => o.id === s.obj)) return `${s.obj} is not in ${e.getCurrentView().id}`; e.interact(s.obj, s.verb, s.item); }
  else if (s.do === 'combine') e.combineItems(s.a, s.b);
  else if (s.do === 'choose') { const k = labels(e).indexOf(s.label); if (k < 0) return `no choice ${s.label}`; e.selectDialogueChoice(k); }
  return null;
}
const fresh = (snap) => {
  const e = new AdventureEngine(adventure, { begin: false });
  e.immediateDelays = true; e.patrolsEnabled = false; e.autoCutscenes = true;
  e.beginGame(); if (snap) e.restore(snap);
  return e;
};
function finish(snap, from, before = []) {
  const e = fresh(snap);
  for (const s of before) { const no = step(e, s); if (no) return `before: ${no}`; }
  for (let i = from; i < route.length; i++) { const no = step(e, route[i]); if (no) return `step ${i}: ${no}`; const g = e.getGameOverResult(); if (g) return e.getFlag?.('seven') === 'true' || g.won || g.result === 'win' ? 'win' : 'dies'; }
  return e.getGameOverResult() ? 'win' : 'no end';
}
const e = new AdventureEngine(adventure, { begin: false });
e.patrolsEnabled = false;
const saves = [];
let view = '', score = 0, at = 0;
const look = () => { const v = e.getCurrentView().id, p = e.getScore(); if (v !== view || p > score) { if (view && !e.getCutscene()) saves.push({ at, why: v !== view ? `into ${v}` : `${p} points in ${v}`, snap: e.snapshot() }); view = v; score = p; } };
const runOn = (_, ms) => run(ms, () => {});
const run = (ms, seen = look) => { const end = now + ms; for (;;) { let id = 0, t = null; for (const [k, x] of timers) if (x.at <= end && (!t || x.at < t.at || (x.at === t.at && x.seq < t.seq))) { id = k; t = x; } if (!t) break; timers.delete(id); now = Math.max(now, t.at); t.fn(); seen(); } now = end; };
e.beginGame(); run(60000); look();
for (at = 0; at < route.length && !e.getGameOverResult(); at++) { const no = step(e, route[at]); if (no) { console.log(`!! step ${at}: ${no}`); process.exit(1); } look(); run(40000); while (e.getCutscene()) { e.finishCutscene(); look(); run(40000); } }
console.log(`${saves.length} autosaves on the route; the route ${e.getGameOverResult() ? 'ends' : 'does not end'} with ${e.getScore()} points`);
let bad = 0;
for (const s of saves) {
  const again = finish(s.snap, s.at), next = finish(s.snap, s.at + 1), ok = again === 'win' || next === 'win';
  if (!ok) { bad += 1; console.log(`!! ${s.why} (step ${s.at}, ${JSON.stringify(route[s.at])})\n     again: ${again}\n     next:  ${next}`); }
}
// and out to her with the pan still black, which is a death: its Restore puts him on the step with nothing to show her
{
  const scour = route.findIndex((s) => s.do === 'combine'), out = route.findIndex((s, i) => i > 60 && s.obj === 'parlour_out' && route.slice(i, i + 3).some((x) => x.item === 'skillet_bright'));
  const e = fresh();
  for (let i = 0; i < out; i++) if (i !== scour) step(e, route[i]);
  e.immediateDelays = false;
  let snap = null;
  for (let k = 0; k < 2 && !snap; k++) { step(e, route[out]); for (let t = 0; t < 3000 && !snap; t++) { runOn(e, 10); if (e.getCurrentView().id === 'garden') snap = e.snapshot(); } }
  const how = snap ? finish(snap, out, [{ do: 'interact', obj: 'door', verb: 'move' }, route[scour]]) : 'he never went out';
  if (how !== 'win') { bad += 1; console.log(`!! out to her with a black pan, restored: ${how}`); }
}
console.log(bad ? `${bad} autosave(s) can't be finished from` : 'every one can be finished from');
process.exit(bad || !e.getGameOverResult() ? 1 : 0);
