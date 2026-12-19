#!/usr/bin/env node
// Every frame of Gus getting in and out of his bunk, as the browser draws it at real speed (not frozen poses).
//
//   node adventures/blackmarsh/scripts/playthrough/bunk_frames.cjs [out-dir] [sequence ...] [--self-test]
//
// Each sequence is played in the real game (dev server on :5173, 1280x720 at deviceScaleFactor 2) while Chrome's
// screencast records every frame the compositor paints (about 60 a second, handed over at 1280x720) together with a
// log, every animation frame, of which Gus is drawn (the pose object or his standing sprite), where, and which part
// of its sheet it shows.
// Writes <out-dir>/<sequence>/frame_NNNN.png and <sequence>/log.json for bunk_frames.py, which checks every frame's
// head and draws the contact sheets.
// Sequences: opening, night_down, night_up_click, wake_night, sleep_through, day_down_interrupt.
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const BASE = process.env.PLAYTHROUGH_BASE || 'http://localhost:5173';
const OUT = path.resolve(process.argv[2] || 'playthrough-out/gus_perfect/raw');
// --self-test: cut the top fifth off every bunk pose as it is drawn (CSS clip-path), so bunk_frames.py must flag them
const SELF_TEST = process.argv.includes('--self-test');
const ONLY = process.argv.slice(3).filter((a) => !a.startsWith('--'));
const VW = 1280, VH = 720;

// the log the page keeps every animation frame: which Gus is drawn, where (screen px), and what part of which sheet
const LOGGER = () => {
  const log = [];
  const tick = () => {
    const t = performance.timeOrigin + performance.now();
    const gus = [];
    for (const el of document.querySelectorAll('[data-object-id^="gus_"][data-frame], [data-sprite-object^="gus_"], [data-character]')) {
      const r = el.getBoundingClientRect();
      const cs = getComputedStyle(el);
      const m = /url\("?([^")]+)"?\)/.exec(cs.backgroundImage || '');
      const url = m ? m[1] : (el.querySelector('img') || {}).src;
      gus.push({ id: el.getAttribute('data-object-id') || el.getAttribute('data-sprite-object') || 'hero',
        x: r.x, y: r.y, w: r.width, h: r.height, op: Number(cs.opacity), vis: cs.visibility, url,
        z: cs.zIndex, frame: el.getAttribute('data-frame'), pos: cs.backgroundPosition, cw: parseFloat(cs.width), ch: parseFloat(cs.height), left: parseFloat(cs.left), top: parseFloat(cs.top), size: cs.backgroundSize, tf: cs.transform, filter: cs.filter });
    }
    const e = window.__engine;
    log.push({ t, gus, hiding: e && e.isHiding ? (e.getHidingObject ? e.getHidingObject() : e.isHiding()) : null,
      view: e && e.getCurrentView ? e.getCurrentView().id : null, bg: e && e.getBackgroundFile ? e.getBackgroundFile() : null,
      dlg: !!document.querySelector('[data-dialogue]') });
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
  window.__bunkLog = log;
};

async function stage(page) {
  // the game's picture (the 960x540 viewport), so frames can be cropped to the bunk
  return page.evaluate(() => {
    const el = document.querySelector('[data-object-id="bunk"]');
    let n = el; while (n && !(getComputedStyle(n).overflow === 'hidden' && n.getBoundingClientRect().width > 300)) n = n.parentElement;
    const r = n.getBoundingClientRect();
    return { x: r.x, y: r.y, w: r.width, h: r.height };
  });
}

async function run(browser, name, plan) {
  const dir = path.join(OUT, name);
  fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(dir, { recursive: true });
  const ctx = await browser.newContext({ viewport: { width: VW, height: VH }, deviceScaleFactor: 2 });
  const page = await ctx.newPage();
  await page.goto(`${BASE}/?play=blackmarsh&noPatrols${plan.query || ''}`);
  await page.waitForFunction(() => window.__engine, null, { timeout: 20000 });
  await page.addStyleTag({ content: '[data-nudge-calls]{display:none!important}' });
  await page.evaluate(LOGGER);
  if (SELF_TEST) await page.addStyleTag({ content: '[data-sprite-object^="gus_bunk_"],[data-sprite-object="gus_sit_edge"]{clip-path:inset(20% 0 0 0)}' });
  const cdp = await ctx.newCDPSession(page);
  // every frame the compositor paints, as it paints it (about 60 a second). The screencast hands frames over at the
  // viewport's CSS size (1280x720), scaled down from the deviceScaleFactor-2 picture.
  const frames = [];
  let recording = false;
  cdp.on('Page.screencastFrame', (f) => {
    cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {});
    if (recording) frames.push({ t: f.metadata.timestamp * 1000, data: Buffer.from(f.data, 'base64') });
  });
  await cdp.send('Page.startScreencast', { format: 'png', everyNthFrame: 1 });
  const api = {
    page,
    eff: (effects) => page.evaluate((effects) => { const e = window.__engine; e.dismissMessages(); e.cancelDelays(); e.runEffects(effects); window.__playPending && window.__playPending(); window.__bump && window.__bump(); }, effects),
    act: (obj, verb) => page.evaluate(({ obj, verb }) => { const e = window.__engine; e.dismissMessages(); e.interact(obj, verb); window.__bump && window.__bump(); }, { obj, verb }),
    choose: (label) => page.evaluate((label) => { const e = window.__engine; const d = e.getDialogue(); const i = d.choices.findIndex((c) => c.label.toLowerCase().includes(label.toLowerCase())); if (i < 0) throw new Error('no choice ' + label + ' in ' + d.choices.map((c) => c.label)); e.selectDialogueChoice(i); window.__playPending && window.__playPending(); window.__bump && window.__bump(); }, label),
    wait: (ms) => page.waitForTimeout(ms),
  };
  await plan.setup(api);
  const t0 = await page.evaluate(() => performance.timeOrigin + performance.now());
  recording = true;
  await plan.play(api);
  recording = false;
  await cdp.send('Page.stopScreencast').catch(() => {});
  const log = await page.evaluate((t0) => window.__bunkLog.filter((l) => l.t >= t0 - 200), t0);
  frames.forEach((f, i) => fs.writeFileSync(path.join(dir, `frame_${String(i).padStart(4, '0')}.png`), f.data));
  fs.writeFileSync(path.join(dir, 'log.json'), JSON.stringify({ name, clip: { x: 0, y: 0, width: VW, height: VH }, dpr: 1, frames: frames.map((f) => f.t), log }, null, 0));
  const gaps = frames.slice(1).map((f, i) => f.t - frames[i].t);
  console.log(`${name}: ${frames.length} frames over ${((frames.at(-1)?.t - frames[0]?.t) / 1000).toFixed(1)} s (longest gap ${Math.round(Math.max(...gaps))} ms), ${log.length} log entries`);
  await ctx.close();
}

const DAY_EVENING = [{ type: 'stop_hiding' }, { type: 'set_flag', flag: 'time', value: 'evening' }, { type: 'set_flag', flag: 'went_out', value: 'true' },
  { type: 'hide_object', object: 'tray' }, { type: 'hide_object', object: 'shoes_face' }, { type: 'set_character', x: 520, y: 640, facing: 'down' }];
const NIGHT = [{ type: 'stop_hiding' }, { type: 'set_flag', flag: 'time', value: 'night' }, { type: 'hide_object', object: 'tray' },
  { type: 'hide_object', object: 'shoes_face' }, { type: 'set_view', view: 'cell_night' }, { type: 'set_character', x: 520, y: 640, facing: 'down' }];

const PLANS = {
  // the game's first seconds: lying there, the lines, he gets up during the second one and stands
  opening: { setup: async () => {}, play: async (a) => { await a.wait(22000); } },
  // night (cell_night): Hand on the bunk, "lie down and keep my ears open": he lies down
  night_down: { setup: async (a) => { await a.wait(2500); await a.eff(NIGHT); await a.wait(1200); },
    play: async (a) => { await a.act('bunk', 'hand'); await a.wait(300); await a.choose('ears open'); await a.wait(6000); } },
  // night, lying: a click on the floor gets him up (exit_steps) and walks him there
  night_up_click: { setup: async (a) => { await a.wait(2500); await a.eff([...NIGHT, { type: 'start_hiding', object: 'gus_lie_back', at: { x: 350, y: 660, facing: 'down' } }]); await a.wait(1500); },
    play: async (a) => { const b = await stage(a.page); await a.page.mouse.click(b.x + b.w * 0.62, b.y + b.h * 0.88); await a.wait(6000); } },
  // day: "Sleep, and wake up in the night": lies down, sleeps, the night comes up with him lying; then a click gets him up
  wake_night: { setup: async (a) => { await a.wait(2500); await a.eff(DAY_EVENING); await a.wait(1200); },
    play: async (a) => { await a.act('bunk', 'hand'); await a.wait(300); await a.choose('wake up in the night'); await a.wait(12000);
      const b = await stage(a.page); await a.page.mouse.click(b.x + b.w * 0.62, b.y + b.h * 0.88); await a.wait(6000); } },
  // day: "Sleep right through to morning": lies down, the night passes, he wakes and gets up
  sleep_through: { setup: async (a) => { await a.wait(2500); await a.eff(DAY_EVENING); await a.wait(1200); },
    play: async (a) => { await a.act('bunk', 'hand'); await a.wait(300); await a.choose('right through'); await a.wait(26000); } },
  // day: lying down, interrupted half-way by a click on the floor (he gets up from wherever he is)
  day_down_interrupt: { setup: async (a) => { await a.wait(2500); await a.eff(DAY_EVENING); await a.wait(1200); },
    play: async (a) => { await a.act('bunk', 'hand'); await a.wait(300); await a.choose('wake up in the night'); await a.wait(1300);
      const b = await stage(a.page); await a.page.mouse.click(b.x + b.w * 0.62, b.y + b.h * 0.88); await a.wait(5000); } },
};

(async () => {
  const browser = await chromium.launch();
  for (const [name, plan] of Object.entries(PLANS)) {
    if (ONLY.length && !ONLY.includes(name)) continue;
    try { await run(browser, name, plan); } catch (err) { console.error(`${name}: ${err.stack || err}`); process.exitCode = 1; }
  }
  await browser.close();
})();
