#!/usr/bin/env node
// The item tray never covers a room's clickable things, at the window sizes players use (a playtester, Dec 27 2026:
// at 1016x900 Follow the Water's right-hand ways out lay under the items). For each adventure, window size and item
// count, every room is shown with that many items held and checked with common.cjs itemsCover(): an open tray's
// button over a hotspot, sprite or hit pad, or the closed tab over a way out, is an error (screenshot in --out); the
// tab over another thing is a note. Exit 1 on any error. Needs the dev server.
//
//   node tools/playthrough/items-cover.cjs [<adventure-id>... | all] [--sizes 1016x900,1280x720] [--items 3,9] [--out dir]
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');
const { ROOT, itemsCover, harnessTag } = require('./common.cjs');

const USAGE = 'usage: node tools/playthrough/items-cover.cjs [<adventure-id>... | all] [--sizes WxH,...] [--items n,...] [--out dir] [--base url]';
const SIZES = ['1016x900', '1280x720', '1366x768', '1920x1080', '844x390', '900x1000'];

async function main(argv) {
  const ids = [], opt = { sizes: SIZES, items: [3, 9], out: path.join(ROOT, 'playthrough-out', 'items-cover'), base: process.env.PLAYTHROUGH_BASE || 'http://localhost:5173' };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--sizes') opt.sizes = argv[++i].split(',');
    else if (a === '--items') opt.items = argv[++i].split(',').map(Number);
    else if (a === '--out') opt.out = argv[++i];
    else if (a === '--base') opt.base = argv[++i].replace(/\/$/, '');
    else if (a === '-h' || a === '--help') { console.log(USAGE); return 0; }
    else ids.push(a);
  }
  const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, 'adventures', 'manifest.json'), 'utf8'));
  const list = (Array.isArray(manifest) ? manifest : manifest.adventures).map((x) => (typeof x === 'string' ? x : x.id));
  const games = !ids.length || ids.includes('all') ? list : ids;
  fs.mkdirSync(opt.out, { recursive: true });
  const browser = harnessTag(await chromium.launch(), 'items-cover');
  let errors = 0, notes = 0;
  for (const id of games) {
    for (const size of opt.sizes) {
      const [w, h] = size.split('x').map(Number);
      for (const n of opt.items) {
        const page = await browser.newPage({ viewport: { width: w, height: h } });
        await page.goto(`${opt.base}/?play=${encodeURIComponent(id)}&skipIntro&noPatrols`);
        await page.waitForFunction(() => window.__engine, null, { timeout: 20000 });
        await page.waitForTimeout(1500);
        await page.addStyleTag({ content: '[data-nudge-calls]{display:none!important}' });
        const views = await page.evaluate((n) => {
          const e = window.__engine;
          const items = e.getAdventure().items.slice(0, n).map((it) => it.id);
          e.runEffects(items.map((item) => ({ type: 'add_item', item })));
          return e.getAdventure().views.map((v) => v.id);
        }, n);
        await page.mouse.move(2, Math.round(h / 2));   // off the tray: no peek
        for (const view of views) {
          await page.evaluate((view) => { const e = window.__engine; e.dismissDialogue(); e.runEffects([{ type: 'set_view', view, walk_in: false }]); e.dismissMessages(); }, view);
          await page.waitForTimeout(450);
          let r = await itemsCover(page);
          // a room still fading in, or a walk-in still under way: look again once it has settled
          for (let k = 0; k < 3 && r.errors.length; k++) { await page.waitForTimeout(700); r = await itemsCover(page); }
          notes += r.notes.length;
          if (r.errors.length) {
            errors += r.errors.length;
            const shot = path.join(opt.out, `${id}_${view}_${size}_${n}.png`);
            await page.screenshot({ path: shot });
            for (const line of r.errors) console.log(`ERROR ${id} ${view} ${size} ${n} items: ${line}  (${path.relative(ROOT, shot)})`);
          }
          for (const line of r.notes) console.log(`note  ${id} ${view} ${size} ${n} items: ${line}`);
        }
        await page.close();
      }
    }
    console.log(`${id}: checked`);
  }
  await browser.close();
  console.log(`${errors} error(s), ${notes} note(s)`);
  return errors ? 1 : 0;
}

main(process.argv.slice(2)).then((c) => process.exit(c), (e) => { console.error(e); process.exit(2); });
