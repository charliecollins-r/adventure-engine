#!/usr/bin/env node
// Does every footstep land with a foot? Walks the hero across a room at full screen, logs each footstep sound against
// the walk frame on screen when it plays, and fails if a step lands off a plant frame (0 and columns/2: the agent
// guide's "Walking: the standard method"). Also reports the footfall distance (game units between steps) against the
// hero's drawn height, and saves a picture of the hero on each plant frame.
//
//   node tools/playthrough/footsteps.cjs <adventure-id> [view] [out-dir] [--from x,y] [--to x,y] [--crossings N]
//        [--settle ms] [--viewport WxH] [--base http://localhost:5173]
//
// view: the room to walk in (default: the start view). --from/--to: the two ends of the walk in game units (960x720);
// by default, the clear floor points furthest left and furthest right (40 units in from the floor's edge, where no
// object's hotspot is in the way). --crossings: how many times to cross (default 3, there and back and there again).
// Writes <out-dir>/footsteps.md (the log) and <out-dir>/plant-<frame>-<n>.png (default out-dir: playthrough-out/<id>/footsteps).
// A step counts on the frame painted right after its sound starts (the engine plays the step as it changes frames, and
// the new frame is drawn on the same animation tick). Exit 1 on a step off a plant frame, no steps at all, or a page error.
const fs = require('fs');
const path = require('path');
const { ROOT, adventureInfo, load, idle, harnessTag } = require('./common.cjs');

const USAGE = 'usage: node tools/playthrough/footsteps.cjs <adventure-id> [view] [out-dir] [--from x,y] [--to x,y] [--crossings N] [--settle ms] [--viewport WxH] [--base url]';

function args(argv) {
  const o = { pos: [], crossings: 3, settle: 2500, viewport: { width: 1920, height: 1080 },
    base: (process.env.PLAYTHROUGH_BASE || 'http://localhost:5173').replace(/\/$/, '') };
  const pt = (s) => { const [x, y] = s.split(',').map(Number); return { x, y }; };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--from') o.from = pt(argv[++i]);
    else if (a === '--to') o.to = pt(argv[++i]);
    else if (a === '--crossings') o.crossings = Number(argv[++i]);
    else if (a === '--settle') o.settle = Number(argv[++i]);
    else if (a === '--base') o.base = argv[++i].replace(/\/$/, '');
    else if (a === '--viewport') { const [w, h] = argv[++i].split('x').map(Number); o.viewport = { width: w, height: h }; }
    else if (a === '-h' || a === '--help') { console.log(USAGE); process.exit(0); }
    else o.pos.push(a);
  }
  if (!o.pos[0]) { console.error(USAGE); process.exit(1); }
  return o;
}

const inside = (poly, x, y) => {
  let c = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
  }
  return c;
};

/** Every run of floor on each row, near edge first: [{y, x0, x1}]. */
function floorRows(area) {
  const poly = area.floor || area.polygon || area.points;
  if (!poly) return [];
  const ys = poly.map((p) => p[1]), lo = Math.min(...ys), hi = Math.max(...ys);
  const rows = [];
  for (let y = hi - 20; y > lo + 10; y -= 8) {
    let start = null;
    for (let x = 0; x <= 961; x += 4) {
      const ok = x <= 960 && inside(poly, x, y) && !(area.blocked || []).some((b) => inside(b, x, y));
      if (ok && start === null) start = x;
      if (!ok && start !== null) { if (x - 4 - start > 100) rows.push({ y, x0: start, x1: x - 4 }); start = null; }
    }
  }
  return rows;
}

(async () => {
  const o = args(process.argv.slice(2));
  const id = o.pos[0];
  const { dir, title } = adventureInfo(id);
  const adventure = JSON.parse(fs.readFileSync(path.join(dir, 'adventure.json'), 'utf8'));
  // [view] [out-dir]: a second argument that names no view is the out-dir
  if (o.pos[1] && !o.pos[2] && !adventure.views.some((v) => v.id === o.pos[1])) o.pos.splice(1, 0, undefined);
  const viewId = o.pos[1] || adventure.setting?.initial_view || adventure.views[0].id;
  const out = path.resolve(o.pos[2] || path.join(ROOT, 'playthrough-out', id, 'footsteps'));
  fs.mkdirSync(out, { recursive: true });
  const view = adventure.views.find((v) => v.id === viewId);
  if (!view || !view.walk_area) { console.error(`no walking view "${viewId}" in ${id}`); process.exit(1); }
  const ch = adventure.character || {};
  const steps = view.walk_area.footsteps === false ? null : (view.walk_area.footsteps || ch.footsteps);
  if (!steps || !steps.sounds?.length) { console.error(`no footsteps in ${viewId} (character.footsteps or walk_area.footsteps)`); process.exit(1); }
  const stepFiles = steps.sounds.map((s) => path.basename(s));

  const { chromium } = require('playwright');
  const browser = harnessTag(await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] }), 'footsteps');
  const page = await browser.newPage({ viewport: o.viewport });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  // Every sound that starts, with the hero's frame then and on the next painted frame; and every frame change.
  await page.addInitScript((stepFiles) => {
    const read = () => {
      const el = document.querySelector('[data-character]');
      if (!el) return null;
      const st = el.style, w = parseFloat(st.width) || 1;
      const file = (/url\("?([^")]+)"?\)/.exec(st.backgroundImage) || [])[1] || '';
      const view = document.querySelector('[data-game-view]').getBoundingClientRect();
      // h: the drawn frame's height in screen px of the 960x540 picture (the same units as x and walk_speed)
      return { frame: Math.round(-parseFloat(st.backgroundPosition) / w), file: file.split('/').pop(),
        feet: el.dataset.feet, h: (el.getBoundingClientRect().height / view.width) * 960 };
    };
    window.__fsRead = read;
    // hold the page's animation frames while a plant frame is photographed (the walk and the sprite both run on them)
    const raf = window.requestAnimationFrame.bind(window), held = [];
    window.requestAnimationFrame = (cb) => (window.__fsFrozen ? (held.push(cb), 0) : raf(cb));
    window.__fsThaw = () => { window.__fsFrozen = false; held.splice(0).forEach((cb) => raf(cb)); };
    window.__fsSteps = []; window.__fsFrames = [];
    const play = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function (...a) {
      const name = decodeURIComponent((this.currentSrc || this.src || '').split('/').pop().split('?')[0]);
      if (stepFiles.includes(name)) {
        const rec = { t: performance.now(), sound: name, before: read() };
        window.__fsSteps.push(rec);
        // the frame the engine just changed to: the first painted frame that differs from the one at the sound
        // (React draws it a tick or two later), or, if none within 6 ticks, the one on screen by then
        const key = (r) => (r ? `${r.file}:${r.frame}` : '');
        let n = 0;
        const look = () => {
          const r = read();
          if (key(r) !== key(rec.before) || ++n >= 6) { rec.after = r; rec.tAfter = performance.now(); } else requestAnimationFrame(look);
        };
        requestAnimationFrame(look);
      }
      return play.apply(this, a);
    };
    let last = '';
    const tick = () => {
      const r = window.__fsWalking ? read() : null;
      if (r && `${r.file}:${r.frame}` !== last) { last = `${r.file}:${r.frame}`; window.__fsFrames.push({ t: performance.now(), ...r }); }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }, stepFiles);

  // tips off (they cover the picture), then load at full screen and skip the opening's timed lines
  await page.goto(o.base);
  await page.evaluate((k) => { try { localStorage.setItem(k, '1'); } catch { /* */ } }, `kq-tips-off:${id}`);
  await load(page, o.base, id, false, o.settle, 'skipIntro');
  await page.evaluate((viewId) => {
    const e = window.__engine;
    e.cancelDelays(); e.dismissMessages();
    if (e.getCurrentView().id !== viewId) e.runEffects([{ type: 'set_view', view: viewId }]);
    window.__bump && window.__bump();
  }, viewId);
  await idle(page, { maxMs: 20000 });

  const box = await page.locator('[data-game-view]').boundingBox();
  const toPage = (p) => ({ x: box.x + (p.x / 960) * box.width, y: box.y + (p.y / 720) * box.height });
  /** A point is clear if the topmost thing there is the room itself, not an object's hotspot. */
  const clear = (p) => page.evaluate(({ x, y }) => {
    const el = document.elementFromPoint(x, y);
    return !!el && !(el.closest('[data-object-hotspot]') && !el.closest('[data-character]'));
  }, toPage(p));
  let from = o.from, to = o.to;
  if (!from || !to) {
    // the clear floor point furthest left and the one furthest right (the path between them may bend round things)
    let a = null, b = null;
    for (const r of floorRows(view.walk_area)) {
      const l = { x: r.x0 + 40, y: r.y }, rt = { x: r.x1 - 40, y: r.y };
      if ((!a || l.x < a.x) && await clear(l)) a = l;
      if ((!b || rt.x > b.x) && await clear(rt)) b = rt;
    }
    from = from || a; to = to || b;
  }
  if (!from || !to) { console.error('no clear stretch of floor to walk; give --from x,y --to x,y'); await browser.close(); process.exit(1); }

  // walking needs the Move verb: the default without setting.simple_verbs is Look (a right-click goes Look -> Move)
  if (!adventure.setting?.simple_verbs) {
    const c = toPage({ x: 480, y: 360 });
    await page.mouse.click(c.x, c.y, { button: 'right' });
  }
  const walkTo = async (p) => {
    const q = toPage(p);
    await page.mouse.click(q.x, q.y);
    await page.waitForTimeout(150);
    await idle(page, { maxMs: 20000, lines: false });
  };
  await walkTo(from);   // to the start, unlogged
  await page.evaluate(() => { window.__fsSteps = []; window.__fsFrames = []; window.__fsWalking = true; });

  // a picture of the hero on each plant frame (at most 2 per plant frame)
  const sets = ch.sprite_sets || {};
  const shots = [];
  const shoot = async (until) => {
    const seen = {};
    const walkSet = Object.values(sets).find((s) => s.columns > 1 && /walk/.test(s.file)) || sets.walk;
    if (!walkSet) return;
    const plants = [0, Math.round(walkSet.columns / 2)];
    while (Date.now() < until && shots.length < 4) {
      // wait in the page for the walk to change onto a plant frame, then shoot at once (a frame lasts 1/frame_rate s)
      const r = await page.evaluate(({ files, plants, ms }) => new Promise((done) => {
        const t0 = performance.now(); let last = window.__fsRead();
        const look = () => {
          const r = window.__fsRead();
          if (r && files.includes(r.file) && plants.includes(r.frame) && (!last || last.frame !== r.frame || last.file !== r.file)) { window.__fsFrozen = true; return done(r); }
          last = r;
          if (performance.now() - t0 > ms) return done(null);
          requestAnimationFrame(look);
        };
        requestAnimationFrame(look);
      }), { files: [walkSet.file, ...(walkSet.sizes || []).map((z) => z.file)].filter(Boolean).map((f) => path.basename(f)), plants, ms: Math.max(0, until - Date.now()) });
      if (!r) break;
      if ((seen[r.frame] || 0) >= 2) { await page.evaluate(() => window.__fsThaw()); continue; }   // held on a frame already shot: let it go
      const b = await page.locator('[data-character]').boundingBox();
      const file = path.join(out, `plant-${r.frame}-${shots.length + 1}.png`);
      await page.screenshot({ path: file, clip: { x: b.x - 40, y: b.y - 20, width: b.width + 80, height: b.height + 40 } });
      const r2 = await page.evaluate(() => { const r = window.__fsRead(); window.__fsThaw(); return r; });
      // the walk was held, so the same frame is still up; checked all the same
      if (r2 && r2.frame === r.frame && r2.file === r.file) { shots.push({ file: path.basename(file), frame: r.frame }); seen[r.frame] = (seen[r.frame] || 0) + 1; }
      else fs.rmSync(file);
    }
  };
  for (let i = 0; i < o.crossings; i++) {
    const q = toPage(i % 2 ? from : to);
    await page.mouse.click(q.x, q.y);
    await page.waitForTimeout(150);
    await idle(page, { maxMs: 30000, lines: false });
  }
  await page.waitForTimeout(100);
  const { log } = await page.evaluate(() => { window.__fsWalking = false; return { log: window.__fsSteps }; });
  // one more crossing, unlogged, for the pictures (holding frames would upset the step times)
  const q = toPage(o.crossings % 2 ? from : to);
  await page.mouse.click(q.x, q.y);
  await shoot(Date.now() + 8000);
  await page.evaluate(() => window.__fsThaw());
  await browser.close();

  // judge each step on the frame painted right after it (the frame the engine just changed to)
  const rows = [];
  let bad = 0, prev = null;
  for (const s of log) {
    const f = s.after || s.before;
    // a set's drawn sizes (`sizes`: the same frames drawn at another size, in their own files) are the set too
    const set = f && Object.values(sets).find((x) => [x.file, ...(x.sizes || []).map((z) => z.file)]
      .some((file) => file && path.basename(file) === f.file));
    const plants = set ? [0, Math.round(set.columns / 2)] : [];
    const ok = !!set && plants.includes(f.frame);
    if (!ok) bad++;
    const [x, y] = (f?.feet || '0,0').split(',').map(Number);
    const dist = prev ? Math.hypot(x - prev.x, y - prev.y) : null;
    const dt = prev ? (s.t - prev.t) / 1000 : null;
    rows.push({ t: s.t, sound: s.sound, frame: f ? f.frame : '?', set: f?.file, plants: plants.join(' and '), ok, dist, dt, h: f?.h });
    prev = { x, y, t: s.t };
  }
  const t0 = rows.length ? rows[0].t : 0;
  // footfall: the middle half of the steps (no start or stop), against the drawn frame's height there
  const mid = rows.filter((r) => r.dist !== null && r.dt < 1).slice(1, -1);
  const avg = (a) => (a.length ? a.reduce((s, v) => s + v, 0) / a.length : NaN);
  const fd = avg(mid.map((r) => r.dist)), fh = avg(mid.map((r) => r.h)), fdt = avg(mid.map((r) => r.dt));
  const md = [`# ${title}: footsteps in ${viewId}`, '',
    `Walked ${o.crossings} times between (${Math.round(from.x)}, ${Math.round(from.y)}) and (${Math.round(to.x)}, ${Math.round(to.y)}) at ${o.viewport.width}x${o.viewport.height}, full screen.`, '',
    `**${rows.length} steps, ${rows.length - bad} on a plant frame, ${bad} off.** Footfall about ${fd.toFixed(1)} game units every ${fdt.toFixed(2)} s;`
    + ` the drawn frame is ${fh.toFixed(0)} units tall there, so a step is ${(fd / fh).toFixed(2)} of it (the method: about a quarter of the hero's height, and whatever her art's own stride is, so the planted foot holds still).`, '',
    '| # | time (s) | sound | frame shown | plant frames | units since last | ok |', '|---|---|---|---|---|---|---|',
    ...rows.map((r, i) => `| ${i + 1} | ${((r.t - t0) / 1000).toFixed(2)} | ${r.sound} | ${r.frame} (${r.set}) | ${r.plants} | ${r.dist === null ? '' : r.dist.toFixed(1)} | ${r.ok ? 'yes' : '**NO**'} |`),
    '', 'Plant frames on screen:', '', ...shots.map((s) => `- frame ${s.frame}: ![](${s.file})`), ''];
  if (errors.length) md.push('Page errors:', '', ...errors.map((e) => `- ${e}`), '');
  fs.writeFileSync(path.join(out, 'footsteps.md'), md.join('\n'));
  console.log(md.slice(2, 5).join('\n'));
  console.log(`log: ${path.relative(ROOT, path.join(out, 'footsteps.md'))}`);
  if (errors.length) console.error(`${errors.length} page error(s)`);
  if (!rows.length) console.error('no footsteps at all: the hero never walked (input locked, a hiding pose, or the clicks hit an object; try --from x,y --to x,y)');
  process.exit(bad || !rows.length || errors.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
