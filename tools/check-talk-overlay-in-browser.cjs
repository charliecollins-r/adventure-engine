#!/usr/bin/env node
/**
 * Browser check for `talk_overlay` (mouth-only talking patches): open an adventure package whose player sprite set
 * (or a sprite object on screen) has a talk_overlay, wait for a voiced line, and check that
 *   - a mouth patch ([data-talk-overlay]) appears over the sprite while the voice plays, from a picture that decodes;
 *   - its shape changes with the voice (more than one row is shown), and it is inside the sprite's box;
 *   - it disappears again once the line is over;
 *   - no request to /__package-missing/ (e.g. a talk sheet the JSON still names), no page errors.
 * Saves a close crop of the talking sprite. Needs the dev server (cd client && npm run dev) and Playwright.
 *
 * Usage: node tools/check-talk-overlay-in-browser.cjs <package.zip> [--shot out.png] [--url http://localhost:5173/]
 */
const { chromium } = require('playwright');
const { harnessTag } = require('./playthrough/common.cjs');
const path = require('path');

const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const zip = args.find((a, i) => !a.startsWith('--') && !['--shot', '--url'].includes(args[i - 1]));
if (!zip) { console.log('Usage: node tools/check-talk-overlay-in-browser.cjs <package.zip> [--shot out.png] [--url …]'); process.exit(1); }
const url = opt('--url', 'http://localhost:5173/');
const shot = opt('--shot', path.join(require('os').tmpdir(), `${path.basename(zip, '.zip')}-talk-overlay.png`));

(async () => {
  const b = harnessTag(await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] }), 'check-talk-overlay');
  const p = await b.newPage({ viewport: { width: 1400, height: 900 } });
  const problems = [];
  const fail = (m) => { problems.push(m); console.log('FAIL', m); };
  const ok = (m) => console.log('ok  ', m);
  p.on('pageerror', (e) => fail(`page error: ${e.message}`));
  p.on('request', (r) => { if (r.url().includes('/__package-missing/')) fail(`missing from the package: ${r.url()}`); });

  await p.goto(url);
  await p.waitForSelector('[data-splash], [data-door="community"]');
  // the splash's first click finishes its title reveal, the next begins: click until it has stepped out
  for (let i = 0; i < 4 && (await p.$('[data-splash]')); i++) { await p.click('[data-splash]', { force: true }).catch(() => {}); await p.waitForTimeout(500); }
  await p.waitForSelector('[data-splash]', { state: 'detached' });
  await p.click('[data-door="community"]');
  await p.waitForSelector('[data-menu-page="community"]');
  await p.setInputFiles('[data-adventure-file]', zip);
  await p.waitForFunction(() => !document.querySelector('[data-title-screen]'), null, { timeout: 30000 });

  // sample the overlay every animation frame for up to 25 s
  const r = await p.evaluate(() => new Promise((done) => {
    const shapes = new Set(); let seen = 0, gone = false, inside = true, src = '', rect = null; const t0 = performance.now();
    const tick = () => {
      const el = document.querySelector('[data-talk-overlay]');
      if (el) {
        seen++; shapes.add(el.getAttribute('data-talk-overlay'));
        src = getComputedStyle(el).backgroundImage;
        const box = el.getBoundingClientRect(), host = el.parentElement.getBoundingClientRect();
        if (box.left < host.left - 1 || box.right > host.right + 1 || box.top < host.top - 1 || box.bottom > host.bottom + 1) inside = false;
        rect = { x: host.left, y: host.top, w: host.width, h: host.height };
      } else if (seen > 20) gone = true;
      if ((gone && shapes.size > 1) || performance.now() - t0 > 25000) return done({ seen, shapes: [...shapes], gone, inside, src, rect });
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }));
  if (r.seen) ok(`mouth patch drawn over the sprite for ${r.seen} frames`); else fail('no mouth patch ever appeared while a line played');
  if (r.shapes.length > 1) ok(`it followed the voice: shapes ${r.shapes.sort().join(', ')}`); else if (r.seen) fail(`only one mouth shape shown (${r.shapes})`);
  if (r.seen && !r.inside) fail('the patch was drawn outside its sprite box');
  if (r.gone) ok('and went away when the line ended'); else if (r.seen) fail('the patch stayed after the line');
  const decoded = r.src ? await p.evaluate((s) => new Promise((res) => { const m = s.match(/url\("?([^")]+)"?\)/); const im = new Image(); im.onload = () => res(im.naturalWidth); im.onerror = () => res(0); im.src = m ? m[1] : ''; }), r.src) : 0;
  if (r.seen) { if (decoded) ok(`overlay sheet decodes (${decoded}px wide)`); else fail('overlay sheet did not decode'); }
  if (r.rect) await p.screenshot({ path: shot, clip: { x: Math.max(0, r.rect.x - 20), y: Math.max(0, r.rect.y - 20), width: r.rect.w + 40, height: r.rect.h + 40 } });
  else await p.screenshot({ path: shot });
  console.log(`     screenshot: ${shot}`);
  await b.close();
  console.log(problems.length ? `\n${problems.length} problem(s)` : '\nall good');
  process.exit(problems.length ? 1 : 0);
})();
