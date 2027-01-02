#!/usr/bin/env node
// The opening check for any adventure: plays its intro cinematic (setting.intro_scenes) in the browser and checks it
// against the scenes as written, so it never goes stale when an opening is re-cut. Every narrator line comes on
// screen once, in the scenes' order (the time each first shows is printed); every sound a scene names (its `sound`,
// `loop`, `music` and `sounds`) plays, and a sound named by scenes in a row plays once (a sound replayed on a scene
// change is a bug); every narrator take plays once; nothing of the game plays under it (the room's music, the
// opening's own voiced lines; the game's theme named by a scene as its `music` is the opening's own, handed to the
// room, and must not start a second time as play begins); it lasts 20-30 s, or up to the `max_seconds` an owner granted
// (metadata.lint.opening; metadata.lint.opening_legacy allows 40), plus 2 s of page overhead; it lands in
// setting.initial_view. A second load presses Escape: the intro goes at once and lands in the same room.
//
//   node tools/playthrough/intro.cjs <adventure-id> [out-dir] [--every s] [--viewport WxH] [--base http://localhost:5173]
//
// out-dir (default playthrough-out/<id>/intro) gets a screenshot as each caption first shows (intro_line_NN.png),
// one every `--every` seconds (intro_film_NN.png, default 2; 0 for none) and the first moment of play
// (intro_game.png), and index.md with the captions' times. Exits 1 on a failure. The dev server must be running.
const fs = require('fs');
const path = require('path');
const { parseArgs, adventureInfo, harnessTag } = require('./common.cjs');

const USAGE = 'usage: node tools/playthrough/intro.cjs <adventure-id> [out-dir] [--every s] [--viewport WxH] [--base http://localhost:5173]';
const base = (f) => (f ? String(f).split('/').pop() : null);
const norm = (t) => String(t || '').replace(/\s+/g, ' ').trim();

/** What the opening promises, read from the adventure: its lines, sounds, takes, the game's own sounds, the cap. */
function expectations(adv) {
  const scenes = adv.setting?.intro_scenes || [];
  const lines = scenes.flatMap((s, i) => (s.lines || []).map((l) => ({ scene: i, text: norm(l.text), voice: base(l.voice) })));
  // a scene's one-shot `sound` and `sounds` play each time; a `loop` or `music` the scene before had too carries on
  // across the cut, so it plays once for the run of scenes that name it
  const runs = new Map();
  const add = (f) => runs.set(base(f), (runs.get(base(f)) || 0) + 1);
  scenes.forEach((s, i) => {
    if (s.sound) add(s.sound);
    for (const x of s.sounds || []) if (x?.file) add(x.file);
    for (const k of ['loop', 'music']) if (s[k] && !(i && base(scenes[i - 1][k]) === base(s[k]))) add(s[k]);
  });
  const gameSounds = new Set([adv.setting?.music, ...(adv.setting?.music_variants || []).map((m) => m.music || m.file)]
    .filter(Boolean).map(base));
  for (const m of JSON.stringify(adv.phases?.[0]?.on_enter || []).matchAll(/"voice":"([^"]+)"/g)) gameSounds.add(base(m[1]));
  // music a scene names is the opening's own, also when it is the game's theme (setting.music played from the first
  // scene and handed to the room: one piece from the opening into play). It is not "the game under the intro"; it
  // must only not start a second time as the room takes it over.
  const handed = new Set(scenes.map((s) => base(s.music)).filter((f) => f && gameSounds.has(f)));
  for (const f of handed) gameSounds.delete(f);
  const lint = adv.metadata?.lint || {};
  const max = Number(lint.opening?.max_seconds) || (lint.opening_legacy ? 40 : 30);
  return { scenes, lines, runs, gameSounds, handed, max, landing: adv.setting?.initial_view || null };
}

async function main(argv) {
  // --viewport WxH: the window (default 1280x720); a landscape phone, 844x390, reads its captions' size there
  let vp = { width: 1280, height: 720 };
  const vi = argv.indexOf('--viewport');
  if (vi >= 0) {
    const m = /^(\d+)x(\d+)$/.exec(argv[vi + 1] || '');
    if (!m) { console.error(USAGE); return 2; }
    vp = { width: +m[1], height: +m[2] };
    argv = argv.slice(0, vi).concat(argv.slice(vi + 2));
  }
  const { pos, opts, base: BASE } = parseArgs(argv, USAGE, { every: 2 });
  const id = pos[0];
  const out = pos[1] || path.join('playthrough-out', id, 'intro');
  const { dir, title } = adventureInfo(id);
  const adv = JSON.parse(fs.readFileSync(path.join(dir, 'adventure.json'), 'utf8'));
  const want = expectations(adv);
  fs.mkdirSync(out, { recursive: true });
  let failures = 0;
  const log = [];
  const check = (c, m) => { const l = (c ? 'ok   ' : '  FAIL ') + m; log.push(l); console.log(l); if (!c) failures++; };
  if (!want.scenes.length) { check(false, `${id} has no setting.intro_scenes`); return 1; }
  const PLAY = `${BASE}/?play=${encodeURIComponent(id)}`;
  const waitFor = (p, fn, ms, arg) => p.waitForFunction(fn, arg, { timeout: ms }).then(() => true).catch(() => false);
  const { chromium } = require('playwright');
  const browser = harnessTag(await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] }), 'intro');
  const page = async () => {
    const p = await browser.newPage({ viewport: vp });
    p.on('pageerror', (e) => check(false, 'page error: ' + e.message));
    await p.addInitScript(() => {
      window.__plays = []; const op = HTMLMediaElement.prototype.play;
      HTMLMediaElement.prototype.play = function () { window.__plays.push({ src: this.src.split('/').pop(), t: performance.now() }); return op.call(this); };
    });
    return p;
  };
  const seen = [];
  {
    const p = await page();
    await p.goto(PLAY);
    check(await waitFor(p, () => !!document.querySelector('[data-intro-cinematic]'), 10000), 'the game opens on the intro cinematic');
    await p.evaluate(() => { const iv = setInterval(() => { if (!document.querySelector('[data-intro-cinematic]')) { window.__introEnd = performance.now(); clearInterval(iv); } }, 20); });
    const s0 = Date.now();
    let shot = 0, film = 0, nextFilm = 0;
    while (await p.evaluate(() => !!document.querySelector('[data-intro-cinematic]'))) {
      const t = (Date.now() - s0) / 1000;
      const line = norm(await p.evaluate(() => document.querySelector('[data-intro-line]')?.innerText || ''));
      if (line && (!seen.length || seen[seen.length - 1].text !== line)) {
        seen.push({ text: line, t });
        await p.screenshot({ path: path.join(out, `intro_line_${String(++shot).padStart(2, '0')}.png`) });
      }
      if (opts.every > 0 && t >= nextFilm) {
        await p.screenshot({ path: path.join(out, `intro_film_${String(++film).padStart(2, '0')}.png`) });
        nextFilm += opts.every;
      }
      if (t > want.max + 30) break;
      await p.waitForTimeout(100);
    }
    const secs = (Date.now() - s0) / 1000;
    await waitFor(p, () => window.__introEnd != null, 3000);
    // the game begins as the last scene cuts (a moment before the intro unmounts): that is the landing, not "under"
    const during = await p.evaluate(() => window.__plays.filter((x) => x.t < (window.__introEnd ?? performance.now()) - 400).map((x) => x.src));
    const order = want.lines.map((w) => seen.findIndex((s) => s.text === w.text));
    want.lines.forEach((w, k) => check(order[k] >= 0, `scene ${w.scene + 1}: "${w.text.slice(0, 50)}" is on screen` +
      (order[k] >= 0 ? ` at ${seen[order[k]].t.toFixed(1)} s` : '')));
    check(order.every((o, k) => k === 0 || o > order[k - 1]), "the narrator lines come in the scenes' order");
    check(seen.length === want.lines.length, `each line is shown once (${seen.length} captions for ${want.lines.length} lines)`);
    const count = (f) => during.filter((x) => x === f).length;
    for (const [f, n] of want.runs) check(count(f) === n, `the intro plays ${f} ${n === 1 ? 'once' : `${n} times`} (${count(f)})`);
    for (const f of want.lines.map((l) => l.voice).filter(Boolean)) check(count(f) === 1, `the narrator's ${f} plays once (${count(f)})`);
    const under = during.filter((f) => want.gameSounds.has(f));
    check(!under.length, `nothing of the game plays under the intro${under.length ? ` (${under.join(', ')})` : ''}`);
    check(secs >= 19 && secs <= want.max + 2, `the intro lasts ${secs.toFixed(1)} s (20-${want.max}, plus page overhead)`);
    const view = await p.evaluate(() => window.__engine && window.__engine.currentViewId);
    if (want.landing) check(view === want.landing, `it lands in ${want.landing} (${view})`);
    if (want.handed.size) {
      await p.waitForTimeout(1500);
      const all = await p.evaluate(() => window.__plays.map((x) => x.src));
      for (const f of want.handed) {
        const n = all.filter((x) => x === f).length;
        check(n === want.runs.get(f), `the theme ${f} is handed from the opening to the room, not started again (${n} start${n === 1 ? '' : 's'})`);
      }
    }
    await p.waitForTimeout(600);
    await p.screenshot({ path: path.join(out, 'intro_game.png') });
    await p.close();
  }
  {
    const p = await page();
    await p.goto(PLAY);
    await waitFor(p, () => !!document.querySelector('[data-intro-cinematic]'), 10000);
    await p.waitForTimeout(1500);
    await p.keyboard.press('Escape');
    check(await waitFor(p, () => !document.querySelector('[data-intro-cinematic]'), 3000), 'Escape skips the intro');
    const view = await p.evaluate(() => window.__engine && window.__engine.currentViewId);
    if (want.landing) check(view === want.landing, `skipping lands in ${want.landing} too (${view})`);
    await p.close();
  }
  await browser.close();
  fs.writeFileSync(path.join(out, 'index.md'), [`# ${title}: the opening`, '',
    ...seen.map((s) => `- ${s.t.toFixed(1)} s: "${s.text}"`), '', ...log.map((l) => `    ${l}`), ''].join('\n'));
  console.log(failures ? `\n${failures} failure(s)` : '\nall passed');
  return failures ? 1 : 0;
}

module.exports = { main, expectations };
if (require.main === module) main(process.argv.slice(2)).then((c) => { process.exitCode = c; }).catch((e) => { console.error(e); process.exit(1); });
