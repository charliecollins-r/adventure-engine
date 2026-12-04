#!/usr/bin/env node
// A screenshot of every room in every state it can be in, every person and pose, every death and the win,
// for the review panel's Art and Sound Director (and everyone else). Each stop starts from a fresh load.
//
//   node tools/playthrough/tour.cjs <scenario-id> <out-dir> [tour.json] [--settle ms] [--viewport WxH] [--base http://localhost:5173]
//
// --viewport: the browser window (default 1920x1080; e.g. 1440x900 or 1280x720 to see how a laptop sees it).
// --settle: how long to let the game run after loading, before setting a stop's state (default 2500 ms; a spoken
// opening on timers needs longer, or its lines land on every picture). A stop's own "settle" overrides it.
// tour.json defaults to scenarios/<id>/scripts/playthrough/tour.json; its format is in tools/playthrough/README.md.
// In short, a list of stops: { "name": "cell-night", "effects": [ ...engine effects that set the state... ],
//   "steps": [ ...play.cjs-style interact/combine/choose/examine steps run after ... ], "wait": ms before the shot,
//   "until": ["camera_sweep", "watching"] (advance the game clock until that cycle is in that phase),
//   "settle": ms after load before the state is set (0 catches the opening itself),
//   "patrols": true (load with patrols on), "tips": true (keep the first-play tips on; off by default, since every
//   stop is a fresh game that is handed its items at once), "advance": seconds to run the game clock first,
//   "until_end_card": true (wait, up to 30 s, for the end card ([data-game-over]) before the shot: full screen holds
//   it back until the last line has been read),
//   "expect": { "line": "substring", "pose": "object id", "visible": [ids], "hidden": [ids] } (checked at the moment
//   of the shot: the line on screen in the subtitles, the objects shown or not; a miss is a step error, so a stop
//   can't claim a moment its picture doesn't show), "capture": "on_expect" (shoot as soon as `expect` holds,
//   polling every 100 ms up to `wait`, instead of after the whole `wait`) }
// Writes <out-dir>/<name>.png and <out-dir>/index.md. Exits 1 on page errors or a step that failed.
const fs = require('fs');
const path = require('path');
const { parseArgs, scenarioInfo, defaultFile, load } = require('./common.cjs');

const USAGE = 'usage: node tools/playthrough/tour.cjs <scenario-id> <out-dir> [tour.json] [--settle ms] [--viewport WxH] [--base http://localhost:5173]';

async function main(argv) {
  let viewport = { width: 1920, height: 1080 };
  const vi = argv.indexOf('--viewport');
  if (vi >= 0) {
    const m = /^(\d+)x(\d+)$/.exec(argv[vi + 1] || '');
    if (!m) { console.error(`--viewport takes WxH, e.g. 1440x900\n${USAGE}`); process.exit(1); }
    viewport = { width: Number(m[1]), height: Number(m[2]) };
    argv = argv.slice(0, vi).concat(argv.slice(vi + 2));
  }
  const { pos, opts, base } = parseArgs(argv, USAGE, { settle: 2500 });
  const id = pos[0];
  const out = pos[1] || path.join('playthrough-out', id, 'tour');
  const tour = JSON.parse(fs.readFileSync(pos[2] || defaultFile(id, 'tour.json'), 'utf8'));
  const { title } = scenarioInfo(id);
  fs.mkdirSync(out, { recursive: true });

  const { chromium } = require('playwright');
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport });
  const errors = [];
  const stepErrors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  const index = [`# ${title} tour`, ''];
  for (const stop of tour) {
    // a stop's state hands items over at once, so the one-time items tip would show on every stop: tips are off
    // unless the stop asks for them ("tips": true)
    if (!page.url().startsWith(base)) await page.goto(base);   // localStorage needs the game's origin
    await page.evaluate(([k, off]) => { try { off ? localStorage.setItem(k, '1') : localStorage.removeItem(k); } catch { /* */ } },
      [`kq-tips-off:${id}`, !stop.tips]).catch(() => {});
    await load(page, base, id, stop.patrols, stop.settle ?? opts.settle);
    const r = await page.evaluate(async ({ effects, steps, until, advance }) => {
      const e = window.__engine;
      const said = [];
      const bad = [];
      e.dismissMessages();
      if (effects) { e.cancelDelays(); e.runEffects(effects); }   // a jump in state drops the opening's (or any) timed lines still waiting
      for (let n = 0; until && n < 60 && e.getCyclePhase(until[0]) !== until[1]; n++) e.advanceClock(0.5);
      for (let n = 0; advance && n < advance * 2; n++) e.advanceClock(0.5);
      for (const s of steps || []) {
        try {
          if (s.do === 'interact') e.interact(s.obj, s.verb, s.item);
          else if (s.do === 'combine') e.combineItems(s.a, s.b);
          else if (s.do === 'examine') e.examineItem(s.item, s.verb || 'look');
          else if (s.do === 'back') e.navigateBack();
          else if (s.do === 'choose') {
            const d = e.getDialogue();
            const i = d ? d.choices.findIndex((c) => c.label.toLowerCase().includes(s.label.toLowerCase())) : -1;
            if (i >= 0) e.selectDialogueChoice(i); else bad.push(`no choice containing "${s.label}"`);
          } else bad.push(`unknown step "do": ${JSON.stringify(s.do)}`);
        } catch (err) { bad.push(String(err)); }
      }
      window.__bump && window.__bump();
      said.push(...e.getMessages());
      const over = e.isGameOver() ? e.getGameOverResult() : null;
      if (over) said.push(`GAME OVER (${over.won ? 'win' : 'lose'}): ${over.title || ''} ${over.text || ''}`);
      return { said, bad };
    }, stop);
    if (stop.until_end_card) {
      await page.waitForSelector('[data-game-over]', { timeout: 30000 })
        .catch(() => r.bad.push('until_end_card: no end card within 30 s'));
    }
    const ex = stop.expect;
    const check = () => page.evaluate((x) => {
      const e = window.__engine;
      const shown = new Set(e.getVisibleObjects().map((o) => o.id));
      const subs = [...document.querySelectorAll('[data-subtitle-style]')].map((n) => n.innerText).join(' ').replace(/\s+/g, ' ');
      const miss = [];
      if (x.line && !subs.includes(x.line)) miss.push(`line "${x.line}" not on screen${subs ? ` (showing "${subs.slice(0, 60)}")` : ''}`);
      for (const id of [x.pose, ...(x.visible || [])].filter(Boolean)) if (!shown.has(id)) miss.push(`${id} not shown`);
      for (const id of x.hidden || []) if (shown.has(id)) miss.push(`${id} still shown`);
      return miss;
    }, ex);
    if (ex && stop.capture === 'on_expect') {
      const until = Date.now() + (stop.wait ?? 1500);
      while (Date.now() < until && (await check()).length) await page.waitForTimeout(100);
    } else await page.waitForTimeout(stop.wait ?? 1500);
    const file = `${stop.name}.png`;
    await page.screenshot({ path: path.join(out, file) });
    if (ex) for (const m of await check()) r.bad.push(`expect: ${m}`);
    for (const b of r.bad) stepErrors.push(`${stop.name}: ${b}`);
    index.push(`- **${stop.name}** (${file})${r.said.length ? `: ${r.said.join(' / ')}` : ''}${r.bad.length ? ` STEP ERROR: ${r.bad.join('; ')}` : ''}`);
  }
  index.push('', `Page errors: ${errors.length ? errors.join(' | ') : 'none'}. Step errors: ${stepErrors.length}.`);
  fs.writeFileSync(path.join(out, 'index.md'), index.join('\n') + '\n');
  console.log(`${id} tour: ${tour.length} stops, page errors ${errors.length}, step errors ${stepErrors.length}`);
  await browser.close();
  return { pageErrors: errors.length, stepErrors: stepErrors.length };
}

module.exports = { main };
if (require.main === module) {
  main(process.argv.slice(2)).then((r) => { process.exitCode = r.pageErrors || r.stepErrors ? 1 : 0; })
    .catch((e) => { console.error(e); process.exit(1); });
}
