const { chromium } = require('playwright');
const VERBS = ['look', 'move', 'hand', 'talk'];
// the dev server: PLAYTHROUGH_BASE (default http://localhost:5173), as the shared tools/playthrough suites read it
const BASE = (process.env.PLAYTHROUGH_BASE || 'http://localhost:5173').replace(/\/$/, '');
async function start(opts = {}) {
  const b = await chromium.launch();
  // tall enough for the framed layout's whole column: in the vents the bar above the picture wraps onto many rows
  // (player actions, meters, eight dev skips; in the Purge Core it pushes the picture about 470 px down), and at
  // 900 px the item tray below it covered the picture's bottom, so a click on a low exit (the Warren ledge's east
  // duct, the Core's floor vents) landed on the tray or off the page
  const p = await b.newPage({ viewport: { width: 1400, height: 1400 } });
  p.on('console', m => { if (m.type() === 'error') console.log('CONSOLE ERR', m.text()); });
  p.on('pageerror', e => console.log('PAGE ERR', e.message));
  // patrols (scenario.patrols) are off unless a suite asks for them: long suites would get caught
  await p.goto(BASE + (opts.patrols ? '/?dev' : '/?dev&noPatrols'));
  await p.waitForTimeout(2500);
  const vp = await p.evaluate(() => { const d = [...document.querySelectorAll('div')].find(d => { const r = d.getBoundingClientRect(); return Math.round(r.width) === 960 && Math.round(r.height) === 540; }); const r = d.getBoundingClientRect(); return { x: r.x, y: r.y }; });
  const g = { b, p, vp, verb: 'look', log: [] };
  return g;
}
const sp = (g, x, y) => ({ x: g.vp.x + x, y: g.vp.y + y * 0.75 });
/** Where the picture is now: the bar above it wraps onto more rows as buttons come and go (the vents' player actions,
 *  the dev skips), which moves the picture down, so a position read once at the start goes stale and a right-click
 *  meant for the picture lands on a button (the verb never changes and the next click runs the wrong verb). */
async function refreshVp(g) {
  const r = await g.p.evaluate(() => { const v = document.querySelector('[data-game-view]'); if (!v) return null; const b = v.getBoundingClientRect(); return { x: b.x, y: b.y }; });
  if (r) g.vp = r;
  return g.vp;
}
/** Wait until the character has stopped walking (walking views animate before an action runs). The cap is long: at his
 *  walk pace (walk_speed 54, the far floor's depth_scale 0.3) crossing the corridor from the lab door to the Security
 *  Hub's takes about 11 s, and a 10 s cap read the door's line before he got there (alarm.cjs, "no warning (null)"). */
async function settle(g, maxMs = 30000) {
  const t0 = Date.now(); let still = 0;
  while (Date.now() - t0 < maxMs) {
    const walking = await g.p.evaluate(() => [...document.querySelectorAll('div')].some((d) => /_walk/.test(d.style.backgroundImage)));
    still = walking ? 0 : still + 1;
    if (still >= 2) return;
    await g.p.waitForTimeout(120);
  }
}
async function msg(g) {
  await g.p.waitForTimeout(250);
  await settle(g);
  await g.p.waitForTimeout(250);
  return await g.p.evaluate(() => { const h = [...document.querySelectorAll('div')].find(d => d.children.length === 0 && d.textContent.trim() === 'click to dismiss'); return h ? h.parentElement.innerText.replace(/\s*click to dismiss\s*$/, '').trim() : null; });
}
async function dismiss(g) {
  for (let i = 0; i < 6; i++) {
    const ok = await g.p.evaluate(() => { const h = [...document.querySelectorAll('div')].find(d => d.children.length === 0 && d.textContent.trim() === 'click to dismiss'); if (!h) return false; h.parentElement.click(); return true; });
    if (!ok) return;
    await g.p.waitForTimeout(250);
  }
}
async function setVerb(g, v) {
  await dismiss(g);
  while (g.verb !== v) {
    await refreshVp(g);
    const pt = sp(g, 950, 10);
    await g.p.mouse.click(pt.x, pt.y, { button: 'right' });
    g.verb = VERBS[(VERBS.indexOf(g.verb) + 1) % 4];
    await g.p.waitForTimeout(120);
  }
}
async function act(g, verb, x, y, label) {
  await setVerb(g, verb);
  await refreshVp(g);
  const pt = sp(g, x, y);
  await g.p.mouse.click(pt.x, pt.y);
  const t = await msg(g);
  g.log.push(`[${verb} ${label}] ${t}`);
  return t;
}
async function openInv(g) {
  // The tray can open by itself (an item just arrived) while we look: let renders settle, then trust the toggle's arrow.
  await g.p.waitForTimeout(200);
  for (let i = 0; i < 4; i++) {
    const closed = await g.p.$('button:has-text("▸ Items")');
    if (!closed) return;
    await closed.click(); await g.p.waitForTimeout(400);
  }
}
async function selectItem(g, name) {
  await dismiss(g); await openInv(g);
  await g.p.click(`button[title^="${name} —"]`);
  await g.p.waitForTimeout(250);
  // selecting shows the description as a message — dismiss without deselecting
  const t = await msg(g); g.log.push(`[select ${name}] ${t}`);
}
async function useOn(g, name, x, y, label) {
  await selectItem(g, name);
  await dismiss(g);
  await refreshVp(g);
  const pt = sp(g, x, y);
  await g.p.mouse.click(pt.x, pt.y);
  const t = await msg(g); g.log.push(`[use ${name} on ${label}] ${t}`); return t;
}
async function combine(g, a, b) {
  await selectItem(g, a);
  await dismiss(g); await openInv(g);
  await g.p.click(`button[title^="${b} —"]`);
  const t = await msg(g); g.log.push(`[combine ${a}+${b}] ${t}`); return t;
}
async function go(g, viewId) {
  await dismiss(g);
  await g.p.click(`text=${viewId}`);
  await g.p.waitForTimeout(900);
}
async function shot(g, name) { await g.p.screenshot({ path: name + '.png', clip: { x: g.vp.x, y: g.vp.y, width: 960, height: 540 } }); }
async function shotFull(g, name) { await g.p.screenshot({ path: name + '.png' }); }
/** Wait until the game has come to rest (tools/playthrough/common.cjs idle(): nothing scheduled in the engine, nothing
 *  animating in the player) instead of a fixed sleep. `lines: false` doesn't wait for the words to be said. */
const { idle: idlePage } = require('../../../../tools/playthrough/common.cjs');
async function idle(g, maxMs = 15000, opts = {}) { return idlePage(g.p, { maxMs, ...opts }); }
module.exports = { BASE, start, refreshVp, settle, idle, act, useOn, combine, go, shot, shotFull, dismiss, openInv, setVerb, msg, sp };
module.exports.hint = async (g, label) => {
  await module.exports.dismiss(g);
  await g.p.click('button:text-is("?")');
  const t = await module.exports.msg(g); g.log.push(`[HINT ${label}] ${t}`); return t;
};
let SC = JSON.parse(require("fs").readFileSync(require('path').join(__dirname, '..', '..', 'scenario.json'), "utf8"));
const OBJ = Object.fromEntries(SC.objects.map(o => [o.id, o]));
function pt(id) {
  const o = OBJ[id]; if (!o) throw new Error('no object ' + id);
  if (o.sprite) { const rh = o.sprite.frame_height * o.sprite.scale; return [o.position.x, (o.position.y * 0.75 - rh / 2) / 0.75]; }
  return [o.position.x + o.size.width / 2, o.position.y + o.size.height / 2];
}
// One-time cutaways (the Curator glimpse) take over the screen after a move: step back out like a player would.
module.exports.clearCutaways = async (g) => {
  let cleared = false;
  // waking the Security Hub console plays the Curator glimpse cutscene: skip it
  for (let i = 0; i < 3 && !(await g.p.$('[data-intro-cinematic]')); i++) await g.p.waitForTimeout(100);
  if (await g.p.$('[data-intro-cinematic] [data-skip-intro]')) {
    await g.p.click('[data-intro-cinematic] [data-skip-intro]'); await g.p.waitForTimeout(600); return true;
  }
  for (let i = 0; i < 3; i++) {
    const back = await g.p.$('[data-object-id="curator_glimpse_return"]');
    if (!back) return cleared;
    cleared = true;
    await module.exports.dismiss(g); const b = await back.boundingBox(); await g.p.mouse.click(b.x + 20, b.y + 20); await g.p.waitForTimeout(600); await module.exports.dismiss(g);
  }
  return cleared;
};
module.exports.A = (g, verb, id) => { const [x, y] = pt(id); return module.exports.act(g, verb, x, y, id); };
module.exports.U = (g, item, id) => { const [x, y] = pt(id); return module.exports.useOn(g, item, x, y, id); };
// Click a rendered hotspot by object ID (needs data-object-id in GameView/SpriteObject).
async function clickId(g, id) {
  const el = await g.p.$(`[data-object-id="${id}"]`);
  if (!el) return false;
  const b = await el.boundingBox(); if (!b) return false;
  await g.p.mouse.click(b.x + b.width / 2, b.y + b.height / 2); return true;
}
module.exports.A = async (g, verb, id) => {
  await setVerb(g, verb);
  if (!(await clickId(g, id))) { g.log.push(`[${verb} ${id}] NOT RENDERED`); return null; }
  const t = await msg(g); g.log.push(`[${verb} ${id}] ${t}`); return t;
};
module.exports.U = async (g, item, id) => {
  await selectItem(g, item); await dismiss(g);
  if (!(await clickId(g, id))) { g.log.push(`[use ${item} on ${id}] NOT RENDERED`); return null; }
  const t = await msg(g); g.log.push(`[use ${item} on ${id}] ${t}`); return t;
};

// ── the vent maze v6 (vents.cjs, full.cjs): drive the real UI through the v6 grid ─────────────────────
const V6GRID = () => JSON.parse(require('fs').readFileSync(require('path').join(__dirname, '..', 'vent_maze_v6_grid.json'), 'utf8'));
async function viewOf(g, c) {
  return g.p.evaluate(([x, y]) => window.__engine.getScenario().views.find((v) => v.map_xy && v.map_xy[0] === x && v.map_xy[1] === 14 - y)?.id, c);
}
async function closeups(g) {
  // Escape first skips any line still being said over the close-up (SCENARIO_SCHEMA → Skipping talk), then closes it
  for (let i = 0; i < 6 && (await g.p.evaluate(() => !!window.__engine.getCloseupImage())); i++) {
    await g.p.keyboard.press('Escape');
    await g.p.waitForTimeout(300);
  }
}
async function cur(g) { return g.p.evaluate(() => window.__engine.currentViewId); }
async function flag(g, f) { return g.p.evaluate((f) => window.__engine.getFlags()[f], f); }

/** Click the exit in this view that leads to `view`. An exit whose way through hangs on a cycle (a breathing duct's
 *  in-breath, the gas pipe's lull) is clicked early in the phase that lets him through, so he gets there before it
 *  turns. It waits until the first of the exit's Move answers that holds is one that leads to `view` (first match wins),
 *  so a cycle that is off (the gas pipe once he wears the helmet) or another way past is never waited for. */
async function goTo(g, view) {
  const ready = (view) => {
    const e = window.__engine;
    const targets = (effs, out = []) => { for (const x of effs || []) { if (x.type === 'set_view' && x.view) out.push(x.view); targets(x.then, out); targets(x.else, out); targets(x.effects, out); } return out; };
    const o = e.getVisibleObjects().find((o) => o.interactions.some((x) => x.verb === 'move' && targets(x.then).includes(view)));
    if (!o) return null;
    const first = o.interactions.find((x) => x.verb === 'move' && e.conditionsHold(x.when));
    let go = !!first && targets(first.then).includes(view);
    // early in the phase: less than 40% of it gone
    for (const c of (go ? first.when || [] : []).filter((c) => c.type === 'cycle_is')) {
      const def = e.getScenario().cycles.find((x) => x.id === c.cycle);
      const period = def.phases.reduce((a, ph) => a + ph.seconds, 0);
      let u = e.getCycleProgress(c.cycle) * period;
      for (const ph of def.phases) { if (ph.id === c.phase) { go = go && u < ph.seconds * 0.4; break; } u -= ph.seconds; }
    }
    return { id: o.id, go };
  };
  await closeups(g);
  const info = await g.p.evaluate(ready, view);
  if (!info) { g.log.push(`[no exit from ${await cur(g)} to ${view}]`); return false; }
  for (let t0 = Date.now(), r = info; !r?.go && Date.now() - t0 < 30000; r = await g.p.evaluate(ready, view)) await g.p.waitForTimeout(100);
  await module.exports.A(g, 'move', info.id);
  // he walks to the exit first: across a Warren ledge at its slow pace that can take longer than any settle, so wait
  // for the room to change (or the game to end), not for a time
  await g.p.waitForFunction((view) => window.__engine.currentViewId === view || window.__engine.isGameOver(), view, { timeout: 60000 }).catch(() => {});
  await module.exports.settle(g);
  await g.p.waitForTimeout(150);
  return (await cur(g)) === view;
}

/** Answer the Queen: real mouse presses in time with her phrases. */
async function answerQueen(g) {
  const setup = await g.p.evaluate(() => window.__engine.getRhythmSetup());
  const panel = await g.p.$('[data-rhythm-widget] > div');
  const b = await panel.boundingBox();
  await g.p.click('[data-rhythm-start]');
  // A press off the beat (a busy machine can delay one) makes her breathe the phrase again, as it does for a player:
  // answer that phrase again rather than moving on to the next and falling out of step
  for (let k = 0, tries = 0; k < setup.phrases.length && tries < 8; tries++) {
    const pattern = setup.phrases[k];
    await g.p.waitForSelector('[data-rhythm-stage="answer"]', { timeout: 20000 });
    const t0 = Date.now();
    let due = 0;
    for (const beat of pattern) {
      const wait = due - (Date.now() - t0);
      if (wait > 0) await g.p.waitForTimeout(wait);
      await g.p.mouse.move(b.x + b.width / 2, b.y + b.height - 30);
      await g.p.mouse.down();
      await g.p.waitForTimeout(beat === 'L' ? 480 : 110);
      await g.p.mouse.up();
      due += setup.beatMs * (beat === 'L' ? 2 : 1);
      if (/wanted a|Off the beat/.test((await g.p.textContent('[data-rhythm-stage]').catch(() => '')) || '')) break;
    }
    await g.p.waitForTimeout(400);
    const note = (await g.p.textContent('[data-rhythm-stage]').catch(() => '')) || '';
    if (!/wanted a|Off the beat/.test(note)) k++;
  }
  await g.p.waitForSelector('[data-rhythm-widget]', { state: 'detached', timeout: 8000 });
}

async function choose(g, text) {
  await g.p.click(`text=${text}`);
  await g.p.waitForTimeout(400);
}


/** Shortest walk on the v6 grid between two cells (avoiding purge ducts and the Mimic). */
function v6path(from, to) {
  const G = V6GRID();
  const D = { N: [0, 1], S: [0, -1], E: [1, 0], W: [-1, 0] }, OPP = { N: 'S', S: 'N', E: 'W', W: 'E' };
  const bad = new Set([...G.purge.map(String), String(G.npcs.mimic)]);
  const k = (c) => c.join(',');
  const prev = { [k(from)]: null }, q = [from];
  while (q.length) {
    const c = q.shift(); if (k(c) === k(to)) break;
    for (const d of G.cells[k(c)] || '') { const n = [c[0] + D[d][0], c[1] + D[d][1]]; if (!G.cells[k(n)] || !G.cells[k(n)].includes(OPP[d]) || bad.has(String(n)) || k(n) in prev) continue; prev[k(n)] = c; q.push(n); }
  }
  const out = []; for (let c = to; c && k(c) !== k(from); c = prev[k(c)]) out.unshift(c); return out;
}
async function v6walk(g, from, to) { for (const c of v6path(from, to)) { if (!(await goTo(g, await viewOf(g, c)))) return false; } return true; }
module.exports.v6 = { grid: V6GRID, viewOf, cur, flag, closeups, goTo, answerQueen, choose, path: v6path, walk: v6walk };
// Talk to someone and pick a choice: a conversation's beats wait for each other's lines (and a second Talk while it is
// still talking gets "not yet"), so keep dismissing and re-asking until the choice box shows the option.
module.exports.talkChoose = async (g, id, text, tries = 30) => {
  for (let i = 0; i < tries; i++) {
    const b = await g.p.$(`button:has-text(${JSON.stringify(text)})`);
    if (b) { await b.click(); await g.p.waitForTimeout(400); return module.exports.msg(g); }
    await module.exports.dismiss(g); await g.p.waitForTimeout(600);
    if (i % 5 === 4 && !(await g.p.$('button:has-text("I have to go")'))) await module.exports.A(g, 'talk', id);
  }
  throw new Error(`no choice "${text}" talking to ${id}`);
};
// Wait for a line that may be queued behind the one being said (timed and sequence lines wait their turn): read the
// message, and if it isn't the one, wait and look again (dismissing moves the queue on). Returns every line seen.
module.exports.waitLine = async (g, re, tries = 16, maxMs = 30000) => {
  // at least `tries` looks, and on a busy machine (a line's reading time, a walk) keep looking until `maxMs` has passed
  const seen = []; const t0 = Date.now();
  for (let i = 0; i < tries || Date.now() - t0 < maxMs; i++) {
    const t = await module.exports.msg(g);
    if (t && !seen.includes(t)) seen.push(t);
    if (re.test(t || '')) return seen.join('\n');
    if (i % 2) await module.exports.dismiss(g);
    await g.p.waitForTimeout(500);
  }
  return seen.join('\n');
};
/** Past the menu's splash: its first click (or key) finishes the title reveal, the next one begins (ScenarioLoader's
 *  Splash), and the splash steps out over 0.3 s, so click until it is gone. URLs with ?play= or ?dev skip the menu. */
module.exports.passSplash = async (p, tries = 4) => {
  for (let i = 0; i < tries && (await p.$('[data-splash]')); i++) {
    await p.click('[data-splash]', { force: true }).catch(() => {});
    await p.waitForTimeout(500);
  }
  await p.waitForSelector('[data-splash]', { state: 'detached', timeout: 3000 }).catch(() => {});
  return !(await p.$('[data-splash]'));
};
