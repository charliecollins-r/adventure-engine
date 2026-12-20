// Browser test: the intro cinematic (setting.intro_scenes) and the hand-off into the game. The tower lit in the gale
// and the narrator's back story, a dissolve onto the same shot dark (the light going out), the schooner coming on
// toward the ledge sounding her horn, thunder and a flash; then the keeper's room, cut straight into play, and his
// first voiced line. Also: none of his lines plays under the intro, it lasts 20-30 s (the platform's narrated intro,
// owner, Dec 19 2026), and Escape skips straight into the game. The music (the recorded sea-song, Dec 20 2026): it
// starts with the intro's first scene and is handed to the room still playing: one element from start to finish,
// never started twice, never paused, eased to the room's level (setting.music_volume). After a skip the room still
// has it.
// Usage: node intro.cjs [screenshot-dir] [--base http://localhost:5173]   (dev server running)
const { chromium } = require('playwright');
const args = process.argv.slice(2);
const bi = args.indexOf('--base');
const BASE = bi >= 0 ? args.splice(bi, 2)[1] : (process.env.PLAYTHROUGH_BASE || 'http://localhost:5173');
const OUT = args[0];
if (OUT) require('fs').mkdirSync(OUT, { recursive: true });
const PLAY = `${BASE}/?play=halfmoon-ledge`;
let failures = 0;
const check = (c, m) => { if (c) console.log('ok   ' + m); else { failures++; console.log('  FAIL ' + m); } };
const waitFor = (p, fn, ms, arg) => p.waitForFunction(fn, arg, { timeout: ms }).then(() => true).catch(() => false);
const intro = (p) => p.evaluate(() => !!document.querySelector('[data-intro-cinematic]'));
const text = (p) => p.evaluate(() => document.body.innerText);

async function page(b) {
  const p = await b.newPage({ viewport: { width: 1280, height: 720 } });
  p.on('pageerror', (e) => check(false, 'page error: ' + e.message));
  await p.addInitScript(() => {
    window.__plays = []; const op = HTMLMediaElement.prototype.play;
    window.__els = [];
    HTMLMediaElement.prototype.play = function () { window.__plays.push({ src: this.src.split('/').pop(), t: performance.now() }); if (!window.__els.includes(this)) window.__els.push(this); return op.call(this); };
  });
  return p;
}
const plays = (p) => p.evaluate(() => window.__plays.map((x) => x.src));
const THEME = 'keeper_song.mp3';
// every element that was ever played with the theme: [{ i (which element), playing, volume }]
const theme = (p) => p.evaluate((f) => window.__els.map((a, i) => ({ i, src: a.src.split('/').pop(), playing: !a.paused && !a.ended, volume: +a.volume.toFixed(3) }))
  .filter((a) => a.src === f), THEME);

(async () => {
  const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  {
    const p = await page(b);
    const t0 = Date.now();
    await p.goto(PLAY);
    check(await waitFor(p, () => !!document.querySelector('[data-intro-cinematic]'), 8000), 'the game opens on the intro cinematic');
    const shots = [[3.4, 'intro_1_lit'], [8.5, 'intro_2_keeper'], [15.6, 'intro_3_dark'], [19.4, 'intro_4_schooner'], [22.8, 'intro_5_room']];
    const s0 = Date.now();
    for (const [at, name] of shots) {
      const wait = at * 1000 - (Date.now() - s0);
      if (wait > 0) await p.waitForTimeout(wait);
      if (OUT) await p.screenshot({ path: `${OUT}/${name}.png` });
      if (name === 'intro_1_lit') check(/coast of Maine, November 1891/.test(await text(p)), 'the place and year are on screen');
      if (name === 'intro_2_keeper') check(/Amos Pell has kept the light/.test(await text(p)), 'the keeper is named');
      // a caption shows when the line before it has been said (its voice's own length), so wait for it rather than
      // look at one moment (round 10: a fixed 19.4 s missed the fourth on a slower voice start; round 12: 15.6 s the third)
      if (name === 'intro_3_dark') check(await waitFor(p, () => /dozed off halfway/.test(document.body.innerText), 3500), 'what went wrong is said');
      if (name === 'intro_4_schooner') check(await waitFor(p, () => /did not wait up for him/.test(document.body.innerText), 6000), 'the light out is said');
    }
    // the game begins as the last scene cuts (about 0.2 s before the intro unmounts): that is the landing, not "under"
    await p.evaluate(() => { const iv = setInterval(() => { if (!document.querySelector('[data-intro-cinematic]')) { window.__introEnd = performance.now(); clearInterval(iv); } }, 20); });
    await waitFor(p, () => window.__introEnd != null, 8000);
    const during = await p.evaluate(() => window.__plays.filter((x) => x.t < window.__introEnd - 400).map((x) => x.src));
    for (const f of ['intro_foghorn.mp3', 'intro_thunder.mp3', 'ambient_room.mp3', THEME]) check(during.includes(f), `the intro plays ${f}`);
    check(!during.some((f) => /^intro_\d\.mp3$|^amos_/.test(f)), `none of his lines plays under the intro (${during.join(', ')})`);
    const under = (await theme(p)).filter((a) => a.playing);
    check(under.length === 1, `one theme is playing as the intro ends (${JSON.stringify(under)})`);
    check(await waitFor(p, () => !document.querySelector('[data-intro-cinematic]'), 8000), 'the intro ends by itself');
    const secs = (Date.now() - s0) / 1000;
    check(secs >= 19 && secs < 31, `the intro lasts ${secs.toFixed(1)} s (20-30)`);
    check(await p.evaluate(() => window.__engine.currentViewId) === 'room', 'the game starts in the room');
    check(await waitFor(p, () => /Dozed off/.test(document.body.innerText), 9000), 'his first line follows the landing');
    if (OUT) await p.screenshot({ path: `${OUT}/intro_6_game.png` });
    const after = await plays(p);
    check(after.includes('intro_1.mp3'), 'his first line is voiced after the intro');
    // the hand-off: the room's music is the intro's own element, still playing, never a second copy and never a hole
    const level = await p.evaluate(() => window.__engine.getAdventure().setting.music_volume);
    let held = true;
    for (let i = 0; i < 12; i++) {                       // 6 s: the 4 s ease to the room's level, and a margin
      const now = (await theme(p)).filter((a) => a.playing);
      if (now.length !== 1 || now[0].i !== under[0]?.i) held = false;
      await p.waitForTimeout(500);
    }
    check(held, 'the theme carries on into the room on the same element, without a gap or a second copy');
    check(after.filter((f) => f === THEME).length === 1, 'the theme was started once (no restart at the landing)');
    const end = (await theme(p)).filter((a) => a.playing)[0];
    check(!!end && Math.abs(end.volume - level) < 0.03, `it has eased to the room's level (${end?.volume} for ${level})`);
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
    check(await p.evaluate(() => window.__engine.currentViewId) === 'room', 'skipping lands in the room');
    check(await waitFor(p, () => /Dozed off/.test(document.body.innerText), 9000), 'and the opening still plays after a skip');
    await p.waitForTimeout(5000);
    const skipped = (await theme(p)).filter((a) => a.playing);
    check(skipped.length === 1, `after a skip the room has its theme, once (${JSON.stringify(skipped)})`);
    await p.close();
  }
  await b.close();
  console.log(failures ? `\n${failures} failure(s)` : '\nall passed');
  process.exit(failures ? 1 : 0);
})();
