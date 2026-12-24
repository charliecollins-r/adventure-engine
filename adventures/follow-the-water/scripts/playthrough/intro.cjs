// Browser test: the intro cinematic (setting.intro_scenes) and the hand-off into the game. It reads the scenes from
// the adventure itself, so it never goes stale when the opening is re-cut: every narrator line comes on screen once,
// in the scenes' order; every sound a scene names (its `sound`, `loop`, `sounds` and `music`) plays, and plays once
// (a sound replayed on a scene change is a bug); every narrator take plays once; nothing of the game plays under it;
// the whole opening lasts 20 s to the bar the validator uses (metadata.lint.opening's max_seconds, the owner's 42 s for
// Pruitt's rule said in full, Dec 20 2026; else the platform's 30), plus 2 s of page overhead, as tools/playthrough/
// intro.cjs reads it (round 16: one bar in one place); it ends in the crash room with her sitting against the Cub, her
// first line follows, and she gets up. Escape skips straight into the game. The shared tool checks the same opening
// without this game's landing staging.
// Usage: node intro.cjs [screenshot-dir] [--base http://localhost:5173]   (dev server running)
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');
const args = process.argv.slice(2);
const bi = args.indexOf('--base');
const BASE = bi >= 0 ? args.splice(bi, 2)[1] : 'http://localhost:5173';
const OUT = args[0];
if (OUT) fs.mkdirSync(OUT, { recursive: true });
const PLAY = `${BASE}/?play=follow-the-water`;
const ADV = JSON.parse(fs.readFileSync(path.join(__dirname, '..', '..', 'adventure.json'), 'utf8'));
const SCENES = ADV.setting.intro_scenes;
const LINT = ADV.metadata?.lint || {};
const MAX = Number(LINT.opening?.max_seconds) || (LINT.opening_legacy ? 40 : 30);   // as tools/playthrough/intro.cjs
const base = (f) => (f ? f.split('/').pop() : null);
// her first line's take, read from the opening (the first voiced message the start phase says)
const FIRST = base((JSON.stringify(ADV.phases?.[0]?.on_enter || []).match(/"voice":"([^"]+)"/) || [])[1]);
let failures = 0;
const check = (c, m) => { if (c) console.log('ok   ' + m); else { failures++; console.log('  FAIL ' + m); } };
const waitFor = (p, fn, ms, arg) => p.waitForFunction(fn, arg, { timeout: ms }).then(() => true).catch(() => false);

async function page(b) {
  const p = await b.newPage({ viewport: { width: 1280, height: 800 } });
  p.on('pageerror', (e) => check(false, 'page error: ' + e.message));
  await p.addInitScript(() => {
    window.__plays = []; const op = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () { window.__plays.push({ src: this.src.split('/').pop(), t: performance.now() }); return op.call(this); };
  });
  return p;
}

(async () => {
  const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  {
    const p = await page(b);
    await p.goto(PLAY);
    check(await waitFor(p, () => !!document.querySelector('[data-intro-cinematic]'), 8000), 'the game opens on the intro cinematic');
    const s0 = Date.now();
    // watch the captions as they come: the time each line is first on screen
    const seen = [];
    let shot = 0;
    let during = [];   // what has played while the intro is still up (the last look before it goes)
    while (await p.evaluate(() => !!document.querySelector('[data-intro-cinematic]'))) {
      during = await p.evaluate(() => window.__plays.map((x) => x.src));
      const line = await p.evaluate(() => document.querySelector('[data-intro-line]')?.innerText?.trim() || '');
      if (line && (!seen.length || seen[seen.length - 1].text !== line)) {
        seen.push({ text: line, t: (Date.now() - s0) / 1000 });
        if (OUT) await p.screenshot({ path: `${OUT}/intro_line_${String(++shot).padStart(2, '0')}.png` });
      }
      if ((Date.now() - s0) > 60000) break;
      await p.waitForTimeout(100);
    }
    const secs = (Date.now() - s0) / 1000;
    const want = SCENES.flatMap((s, i) => (s.lines || []).map((l) => ({ scene: i, text: l.text })));
    const norm = (t) => t.replace(/\s+/g, ' ').trim();
    const order = want.map((w) => seen.findIndex((s) => norm(s.text) === norm(w.text)));
    want.forEach((w, k) => check(order[k] >= 0, `scene ${w.scene + 1}: "${w.text.slice(0, 50)}" is on screen` +
      (order[k] >= 0 ? ` at ${seen[order[k]].t.toFixed(1)} s` : '')));
    check(order.every((o, k) => k === 0 || o > order[k - 1]), 'the narrator lines come in the scenes\' order');
    check(seen.length === want.length, `each line is shown once (${seen.length} captions for ${want.length} lines)`);
    const count = (f) => during.filter((x) => x === f).length;
    const sounds = [...new Set(SCENES.flatMap((s) => [s.sound, s.loop, s.music, ...(s.sounds || []).map((x) => x.file)]).filter(Boolean).map(base))];
    for (const f of sounds) check(count(f) === 1, `the intro plays ${f} once (${count(f)})`);
    const takes = SCENES.flatMap((s) => (s.lines || []).map((l) => base(l.voice))).filter(Boolean);
    for (const f of takes) check(count(f) === 1, `the narrator's ${f} plays once (${count(f)})`);
    check(!during.some((f) => f === FIRST || /^area_|^music_|^item_/.test(f)), `nothing of the game plays under the intro (${during.join(', ')})`);
    check(secs >= 19 && secs <= MAX + 2, `the intro lasts ${secs.toFixed(1)} s (20-${MAX}: metadata.lint.opening, plus page overhead)`);
    console.log('     captions: ' + seen.map((s) => `${s.t.toFixed(1)} s "${s.text.slice(0, 32)}"`).join(' | '));
    check(await p.evaluate(() => window.__engine.currentViewId) === 'crash', 'the game starts in the crash room');
    check(await waitFor(p, () => /Still here/.test(document.body.innerText), 9000), 'her first line follows the wake-up');
    if (OUT) await p.screenshot({ path: `${OUT}/intro_game.png` });
    const hero = () => p.evaluate(() => { const c = window.__engine.getCharacterPlacement(); return `${c.sprite_set}:${c.facing}`; });
    check(await hero() === 'sit:right', 'she opens sitting against the Cub, as the intro left her (no pop at the cut)');
    check(await waitFor(p, () => { const c = window.__engine.getCharacterPlacement(); return c.sprite_set === 'idle' && c.facing === 'down'; }, 40000),
      'after her lines she gets up, walks out to the middle and faces us');
    if (OUT) await p.screenshot({ path: `${OUT}/intro_up.png` });
    const after = await p.evaluate(() => window.__plays.map((x) => x.src));
    check(!!FIRST && after.includes(FIRST), `her first line is voiced after the intro (${FIRST})`);
    await p.close();
  }
  {
    const p = await page(b);
    await p.goto(PLAY);
    await waitFor(p, () => !!document.querySelector('[data-intro-cinematic]'), 8000);
    await p.waitForTimeout(1500);
    await p.keyboard.press('Escape');
    check(await waitFor(p, () => !document.querySelector('[data-intro-cinematic]'), 3000), 'Escape skips the intro');
    check(await p.evaluate(() => window.__engine.currentViewId) === 'crash', 'skipping lands in the crash room');
    check(await waitFor(p, () => /Still here/.test(document.body.innerText), 9000), 'and the opening still plays after a skip');
    await p.close();
  }
  await b.close();
  console.log(failures ? `\n${failures} failure(s)` : '\nall passed');
  process.exit(failures ? 1 : 0);
})();
