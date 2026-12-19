// Browser test: the intro cinematic (setting.intro_scenes) and the hand-off into the game. Flores at dawn: the Cub
// takes off by the mail cart; a dissolve to the valley, where it crosses, the engine coughs and dies, and it dives into
// the trees with a crash, birds and a shake; its smoke dissolves into the smoke off the cowling in the crash room; then
// the wake-up in the same room and her first voiced line. The narrator's five lines are on screen in turn. Also:
// nothing of the game (her lines, the room's music) plays under the intro, it lasts about 20 s (the platform's 15-20 s
// opening), and Escape skips straight into the game.
// Usage: node intro.cjs [screenshot-dir] [--base http://localhost:5173]   (dev server running)
const { chromium } = require('playwright');
const args = process.argv.slice(2);
const bi = args.indexOf('--base');
const BASE = bi >= 0 ? args.splice(bi, 2)[1] : 'http://localhost:5173';
const OUT = args[0];
if (OUT) require('fs').mkdirSync(OUT, { recursive: true });
const PLAY = `${BASE}/?play=follow-the-water`;
let failures = 0;
const check = (c, m) => { if (c) console.log('ok   ' + m); else { failures++; console.log('  FAIL ' + m); } };
const waitFor = (p, fn, ms, arg) => p.waitForFunction(fn, arg, { timeout: ms }).then(() => true).catch(() => false);
const intro = (p) => p.evaluate(() => !!document.querySelector('[data-intro-cinematic]'));
const text = (p) => p.evaluate(() => document.body.innerText);

async function page(b) {
  const p = await b.newPage({ viewport: { width: 1280, height: 800 } });
  p.on('pageerror', (e) => check(false, 'page error: ' + e.message));
  await p.addInitScript(() => {
    window.__plays = []; const op = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () { window.__plays.push({ src: this.src.split('/').pop(), t: performance.now() }); return op.call(this); };
  });
  return p;
}
const plays = (p) => p.evaluate(() => window.__plays.map((x) => x.src));

(async () => {
  const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  {
    const p = await page(b);
    const t0 = Date.now();
    await p.goto(PLAY);
    check(await waitFor(p, () => !!document.querySelector('[data-intro-cinematic]'), 8000), 'the game opens on the intro cinematic');
    // the timings by the scenes' (captions until the narrator's takes): Flores 0-8.5 s, the valley 8.5-16 s (the
    // crash at about 14 s), the crash room 16-20 s; the dissolves overlap the scenes, so nothing goes to black
    const shots = [[2.5, 'intro_1_flores'], [5.6, 'intro_2_takeoff'], [8.9, 'intro_3_dissolve'], [11.4, 'intro_4_plane'],
      [13.0, 'intro_5_dive'], [14.8, 'intro_6_crash'], [16.5, 'intro_7_dissolve'], [18.4, 'intro_8_crash_room']];
    const s0 = Date.now();
    for (const [at, name] of shots) {
      const wait = at * 1000 - (Date.now() - s0);
      if (wait > 0) await p.waitForTimeout(wait);
      if (OUT) await p.screenshot({ path: `${OUT}/${name}.png` });
      if (name === 'intro_1_flores') check(/Flores, in the Petén\. March, 1953/.test(await text(p)), 'the place and year are on screen');
      if (name === 'intro_2_takeoff') check(/Nell Ferris flew the mail/.test(await text(p)), 'the narrator says who she is and why she flies');
      if (name === 'intro_4_plane') check(/Two hundred miles of trees/.test(await text(p)), 'the valley line is on screen over the flight');
      if (name === 'intro_6_crash') check(/poor place to quit/.test(await text(p)), 'the engine line is on screen at the crash');
      if (name === 'intro_8_crash_room') check(/walked away from it/.test(await text(p)), 'the crash room scene hands the story to the player');
    }
    const during = await plays(p);
    for (const f of ['intro_takeoff.mp3', 'intro_flight.mp3', 'intro_crash.mp3', 'intro_birds.mp3', 'intro_tick.mp3']) check(during.includes(f), `the intro plays ${f}`);
    check(!during.some((f) => /^intro_\d\.mp3$|^music_/.test(f)), `nothing of the game plays under the intro (${during.join(', ')})`);
    check(await waitFor(p, () => !document.querySelector('[data-intro-cinematic]'), 8000), 'the intro ends by itself');
    const secs = (Date.now() - s0) / 1000;
    check(secs > 15 && secs < 24, `the intro lasts ${secs.toFixed(1)} s (about 20 s by its timings; 15-24 with page and screenshot overhead)`);
    check(await p.evaluate(() => window.__engine.currentViewId) === 'crash', 'the game starts in the crash room');
    check(await waitFor(p, () => /Still here/.test(document.body.innerText), 9000), 'her first line follows the wake-up');
    if (OUT) await p.screenshot({ path: `${OUT}/intro_9_game.png` });
    const hero = () => p.evaluate(() => { const c = window.__engine.getCharacterPlacement(); return `${c.sprite_set}:${c.facing}`; });
    check(await hero() === 'sit:right', 'she opens sitting against the Cub, as the intro left her (no pop at the cut)');
    check(await waitFor(p, () => { const c = window.__engine.getCharacterPlacement(); return c.sprite_set === 'idle' && c.facing === 'down'; }, 40000),
      'after her lines she gets up, walks out to the middle and faces us');
    if (OUT) await p.screenshot({ path: `${OUT}/intro_10_up.png` });
    const after = await plays(p);
    check(after.includes('intro_1.mp3'), 'her first line is voiced after the intro');
    void t0;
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
