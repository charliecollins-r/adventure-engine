#!/usr/bin/env node
// Round-3 picture check: plays each new pose in the real game (1440x900) and screenshots it, for the review.
//   node scenarios/tilly-and-the-attic-door/scripts/playthrough/check_r3.cjs <out-dir> [--base http://localhost:5173]
// Needs the dev server and Playwright. Checks: the opening's unvoiced locked lines hold the picture, the "tie my
// magnet" idea appears, the ride, the raisin, the walk-out with Biscuit, the cocoa win card with no HUD over it,
// the colour lock's buttons.
const fs = require('fs');
const path = require('path');
const out = process.argv[2] || 'playthrough-out/tilly-r3';
const bi = process.argv.indexOf('--base');
const base = bi > 0 ? process.argv[bi + 1] : 'http://localhost:5173';
fs.mkdirSync(out, { recursive: true });
const ID = 'tilly-and-the-attic-door';
(async () => {
  const { chromium } = require('playwright');
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  const shot = (n) => page.screenshot({ path: path.join(out, `${n}.png`) });
  const fx = (effects) => page.evaluate((ef) => { window.__engine.runEffects(ef); window.__bump && window.__bump(); }, effects);
  const act = (obj, verb, item) => page.evaluate(([o, v, i]) => { const e = window.__engine; e.dismissMessages(); e.interact(o, v, i); window.__bump && window.__bump(); }, [obj, verb, item]);
  const facts = [];
  await page.goto(`${base}/?play=${ID}`);
  await page.waitForFunction(() => window.__engine, null, { timeout: 15000 });
  // the opening: is the picture locked while each line is up?
  const t0 = Date.now();
  const timeline = [];
  while (Date.now() - t0 < 20000) {
    const s = await page.evaluate(() => ({ lock: !!document.querySelector('[data-input-locked]'), msg: window.__engine.getMessages().map((m) => m.slice(0, 18)).join(" | ") }));
    timeline.push(`${((Date.now() - t0) / 1000).toFixed(1)}s ${s.lock ? 'LOCKED' : 'open  '} ${s.msg}`);
    await page.waitForTimeout(500);
  }
  facts.push('## Opening lock timeline', ...timeline);
  await shot('01-opening-end');
  // the idea line: magnet and yo-yo in hand
  await act('toy_shelf', 'hand');
  await page.waitForTimeout(1500);
  await act('rocking_horse', 'hand');
  const idea = await page.waitForFunction(() => window.__engine.getMessages().some((m) => m.includes('tie my magnet')), null, { timeout: 12000 }).then(() => true, () => false);
  facts.push(`## Idea line appeared: ${idea}`);
  await shot('02-idea-line');
  await page.waitForTimeout(3000);
  // the ride
  await act('rocking_horse', 'hand');
  for (const ms of [900, 1600, 2300]) { await page.waitForTimeout(ms === 900 ? 900 : 700); await shot(`03-ride-${ms}`); }
  await page.waitForTimeout(5000);
  // the raisin (the key already fished out)
  await fx([{ type: 'set_state', object: 'floor_crack', state: 'empty' }, { type: 'hide_object', object: 'key_glint' }]);
  await act('floor_crack', 'hand');
  for (const ms of [700, 2200, 4200]) { await page.waitForTimeout(ms === 700 ? 700 : (ms === 2200 ? 1500 : 2000)); await shot(`04-raisin-${ms}`); }
  await page.waitForTimeout(4500);
  // the colour lock
  await fx([{ type: 'open_widget', widget: 'color_lock' }]);
  await page.waitForTimeout(800);
  await shot('05-lock');
  await page.keyboard.press('Escape');
  await page.waitForTimeout(500);
  // the walk-out
  await fx([{ type: 'set_state', object: 'round_door', state: 'unlocked' }, { type: 'show_object', object: 'door_open' }]);
  await page.waitForTimeout(1500);
  await page.evaluate(() => window.__engine.setCharacterPosition({ x: 400, y: 532, facing: 'down' }));
  await page.waitForFunction(() => !document.querySelector('[data-input-locked]'), null, { timeout: 30000 });
  await page.evaluate(() => window.__engine.dismissMessages());
  await page.locator('[data-object-id="round_door"]').first().click({ force: true });   // a player's click (smart verb: through the exit)
  const t1 = Date.now();
  for (const ms of [200, 600, 1000, 1400, 1800, 2200, 2600, 3000, 3400]) {
    await page.waitForTimeout(Math.max(0, ms - (Date.now() - t1)));
    await shot(`06-walkout-${String(ms).padStart(4, '0')}`);
  }
  await page.waitForFunction(() => !!document.querySelector('[data-end-image]'), null, { timeout: 20000 }).catch(() => {});
  await page.waitForTimeout(2500);
  const hud = await page.evaluate(() => ({
    items: !!document.querySelector('[data-items-tray]'), room: !!document.querySelector('[data-room-name]') && getComputedStyle(document.querySelector('[data-bottom-hud]')).display !== 'none',
    image: document.querySelector('[data-end-image]')?.getAttribute('data-end-image') ?? document.querySelector('[data-end-image]')?.outerHTML.slice(0, 160),
  }));
  facts.push(`## Win card: ${JSON.stringify(hud)}`);
  await shot('07-win');
  facts.push(`## Page errors: ${errors.length ? errors.join(' | ') : 'none'}`);
  fs.writeFileSync(path.join(out, 'facts.md'), facts.join('\n') + '\n');
  console.log(facts.join('\n'));
  await browser.close();
})();
