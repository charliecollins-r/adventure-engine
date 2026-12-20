// Browser test: the intro cinematic (setting.intro_scenes, scripts/build_intro.py) and the hand-off into the game. The
// yard at dusk, Oda's three grown dragons flying off to the high meadow; a dissolve into the den that night, the hearth
// burning by warm Cinder until the fire dies on the narrator's fourth line; a dissolve (night into morning) onto the den
// as the game opens it, Wren by the doors; then the game in the same room and her first line. The narrator's five lines
// are on screen in turn; it lasts about 25 s; nothing of the game plays under it; Escape skips straight into the den.
// Usage: node intro.cjs [screenshot-dir] [--base http://localhost:5173]   (dev server running)
const { chromium } = require('playwright');
const args = process.argv.slice(2);
const bi = args.indexOf('--base');
const BASE = bi >= 0 ? args.splice(bi, 2)[1] : 'http://localhost:5173';
const OUT = args[0];
if (OUT) require('fs').mkdirSync(OUT, { recursive: true });
const PLAY = `${BASE}/?play=wren-and-the-frozen-flame`;
let failures = 0;
const check = (c, m) => { if (c) console.log('ok   ' + m); else { failures++; console.log('  FAIL ' + m); } };
const waitFor = (p, fn, ms, arg) => p.waitForFunction(fn, arg, { timeout: ms }).then(() => true).catch(() => false);
const text = (p) => p.evaluate(() => document.body.innerText);

async function page(b) {
  const p = await b.newPage({ viewport: { width: 1280, height: 800 } });
  p.on('pageerror', (e) => check(false, 'page error: ' + e.message));
  await p.addInitScript(() => {
    window.__plays = []; const op = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () { window.__plays.push(this.src.split('/').pop()); return op.call(this); };
  });
  return p;
}

(async () => {
  const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  {
    const p = await page(b);
    await p.goto(PLAY);
    check(await waitFor(p, () => !!document.querySelector('[data-intro-cinematic]'), 8000), 'the game opens on the intro cinematic');
    const seen = [];
    const shots = [[2.5, 'w1_yard'], [5.0, 'w2_farm_line'], [7.5, 'w3_dragons'], [10.0, 'w4_dragons_far'], [11.4, 'w5_dissolve'],
      [13.5, 'w6_den_fire'], [16.0, 'w7_fire'], [18.0, 'w8_fire_out'], [19.5, 'w9_cold'], [21.0, 'w10_dawn'], [23.0, 'w11_morning']];
    const s0 = Date.now();
    for (const [at, name] of shots) {
      const wait = at * 1000 - (Date.now() - s0);
      if (wait > 0) await p.waitForTimeout(wait);
      if (OUT) await p.screenshot({ path: `${OUT}/${name}.png` });
      seen.push(await text(p));
    }
    const all = seen.join('\n');
    for (const [re, m] of [[/Master Oda's dragon farm/, 'the place'], [/left her apprentice, Wren, in charge/, 'who Wren is and why she is alone'],
      [/Cinder, the baby/, 'Cinder'], [/the fire went out/, 'the inciting line'], [/The rest is up to you/, 'the hand-off']])
      check(re.test(all), `the narrator's line is on screen: ${m}`);
    const during = await p.evaluate(() => window.__plays.slice());
    for (const f of ['intro_night.mp3', 'intro_wings.mp3', 'intro_crackle.mp3', 'intro_fire_out.mp3']) check(during.includes(f), `the intro plays ${f}`);
    check(!during.some((f) => /^music_/.test(f)), `nothing of the game plays under the intro (${during.join(', ')})`);
    check(await waitFor(p, () => !document.querySelector('[data-intro-cinematic]'), 12000), 'the intro ends by itself');
    const secs = (Date.now() - s0) / 1000;
    check(secs > 20 && secs < 32, `the intro lasts ${secs.toFixed(1)} s (about 25 s by its timings)`);
    if (OUT) await p.screenshot({ path: `${OUT}/w12_game.png` });
    check(await p.evaluate(() => window.__engine.currentViewId) === 'den', 'the game starts in the den');
    check(await waitFor(p, () => /Burnt oats/.test(document.body.innerText), 9000), 'her first line follows');
    if (OUT) await p.screenshot({ path: `${OUT}/w13_first_line.png` });
    await p.close();
  }
  {
    const p = await page(b);
    await p.goto(PLAY);
    await waitFor(p, () => !!document.querySelector('[data-intro-cinematic]'), 8000);
    await p.waitForTimeout(1500);
    await p.keyboard.press('Escape');
    check(await waitFor(p, () => !document.querySelector('[data-intro-cinematic]'), 3000), 'Escape skips the intro');
    check(await p.evaluate(() => window.__engine.currentViewId) === 'den', 'skipping lands in the den');
    await p.close();
  }
  await b.close();
  console.log(failures ? `\n${failures} failure(s)` : '\nall intro checks passed');
  process.exit(failures ? 1 : 0);
})();
