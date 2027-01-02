#!/usr/bin/env node
// The menu and splash, checked in a real browser: splash → menu → each door → back, the Build tabs, the agent prompt
// (copy and the full view), the guide reader (desktop and phone), the keyboard (focus stays on the page you can see),
// the title theme, the lobby (seats, the Workshop tile split with Load an adventure file, ?lobbyDemo's host and guest),
// the Supporter Pack (no banner on the Play page; the Cursors panel) (?cursorDemo stands in for Steam), no console errors and no sideways
// scroll at phone width.
//
//   node tools/playthrough/menu.cjs [out-dir] [--base url] [--built]     (dev server running; exits 1 on any failure;
//   --built for a production build such as the Pages site under vite preview: the dev-only ?lobbyDemo and ?cursorDemo sections are skipped)
//
// With an out-dir it also saves a screenshot of each step there.
const path = require('path');
const fs = require('fs');
const { chromium } = require('playwright');
const { harnessTag } = require('./common.cjs');

const args = process.argv.slice(2);
let base = process.env.PLAYTHROUGH_BASE || 'http://localhost:5173';
let out = null;
let built = false;   // --built: a production build (vite preview, the Pages site): the dev-only ?lobbyDemo and ?cursorDemo sections are skipped
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--base') base = args[++i];
  else if (args[i] === '--built') built = true;
  else if (args[i] === '-h' || args[i] === '--help') { console.log('node tools/playthrough/menu.cjs [out-dir] [--base url] [--built]'); process.exit(0); }
  else out = args[i];
}
base = base.replace(/\/$/, '');
if (out) fs.mkdirSync(out, { recursive: true });

const fails = [];
let passes = 0;
const check = (ok, what, detail = '') => {
  if (ok) { passes++; console.log(`  ok    ${what}`); } else { fails.push(what); console.log(`  FAIL  ${what}${detail ? `: ${detail}` : ''}`); }
};
const shot = async (page, name) => { if (out) await page.screenshot({ path: path.join(out, `${name}.png`) }); };

// records every sound the page starts (src), so the theme can be checked without listening
const RECORD_PLAYS = () => {
  window.__plays = [];
  window.__media = new Set();
  const play = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () { window.__plays.push(this.currentSrc || this.src); window.__media.add(this); return play.call(this); };
};

async function newPage(browser, w, h, opts = {}) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, ...opts });
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.addInitScript(RECORD_PLAYS);
  return { ctx, page, errors };
}

const active = (page) => page.evaluate(() => {
  const a = document.activeElement;
  if (!a || a === document.body) return { tag: 'BODY', attrs: '', inDoors: false };
  return {
    tag: a.tagName,
    attrs: a.getAttributeNames().filter((n) => n.startsWith('data-') || n === 'role' || n === 'aria-selected').map((n) => `${n}=${a.getAttribute(n)}`).join(' '),
    inDoors: !!a.closest('[data-doors], [data-menu-foot]'),
  };
});
// the splash's title, its ornaments and the prompt sit on the title box's centre (2 px), and the title is never
// wider than the box's inner width (it once ran past it at 1920, off to the right only, ornaments and all)
async function splashCentred(page, label) {
  const m = await page.evaluate(() => {
    const box = document.querySelector('[data-splash-box]'); const cs = getComputedStyle(box); const b = box.getBoundingClientRect();
    const x0 = b.left + parseFloat(cs.paddingLeft), x1 = b.right - parseFloat(cs.paddingRight);
    const cx = (e) => { const r = e.getBoundingClientRect(); return r.left + r.width / 2; };
    const h1 = document.querySelector('[data-title-name]');
    return { mid: (b.left + b.right) / 2, inner: x1 - x0, h1w: Math.max(h1.getBoundingClientRect().width, h1.scrollWidth),
      parts: [['title', h1], ...[...document.querySelectorAll('[data-splash-hair]')].map((e, i) => [`ornament ${i + 1}`, e]),
        ['prompt', document.querySelector('[data-splash-go]')]].map(([n, e]) => [n, cx(e)]) };
  });
  const off = m.parts.filter(([, c]) => Math.abs(c - m.mid) > 2).map(([n, c]) => `${n} at ${c.toFixed(1)}`);
  check(off.length === 0, `${label}: the splash title, ornaments and prompt are centred on their box (${m.mid.toFixed(1)})`, off.join(', '));
  check(m.h1w <= m.inner + 0.5, `${label}: the splash title fits its box (${m.h1w.toFixed(1)} of ${m.inner.toFixed(1)} px)`);
}

const pageOpen = (page) => page.evaluate(() => document.querySelector('[data-menu-page]')?.getAttribute('data-menu-page') ?? null);
const overflow = (page) => page.evaluate(() => {
  const w = window.innerWidth;
  return Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - w;
});
// every title clipped by its own box (ellipsis or cut)
const clippedTitles = (page, sel) => page.$$eval(sel, (els) => els.filter((e) => e.getClientRects().length && e.scrollWidth > e.clientWidth + 1).map((e) => `${e.textContent} (${e.clientWidth}/${e.scrollWidth}px)`));

/** The "See it in action" gallery (tools/make-build-clips.mjs): small tiles in four categories (every puzzle pattern,
 *  working condition and working effect, then More), a filter and a search, a clip that plays while hovered, a tile opened
 *  in a modal with its JSON and its schema link, Esc back to the tile; it scrolls in its tab. */
async function gallery(page) {
  const index = await page.evaluate((u) => fetch(u).then((r) => r.json()), `${base}/menu/clips/index.json`);   // under the base path too (--base …/adventure-engine)
  const tiles = await page.$$eval('[data-clip-tile]', (els) => els.map((e) => ({ key: e.getAttribute('data-clip-tile'), kind: e.getAttribute('data-tile-kind'), family: e.getAttribute('data-family'), name: e.querySelector('[data-tile-name]')?.textContent, example: e.hasAttribute('data-example'), text: e.textContent, w: e.getBoundingClientRect().width })));
  check(tiles.length >= 100 && tiles.length === index.tiles.length, 'See it in action shows the whole gallery (100 or more tiles)', `${tiles.length} of ${index.tiles.length}`);
  const kinds = new Set(tiles.map((t) => t.kind));
  check(['clip', 'still', 'demo'].every((k) => kinds.has(k)), 'the gallery has filmed clips, stills and diagrams', [...kinds].join(', '));
  check(tiles.every((t) => t.name && t.text.includes(t.name) && (t.example ? /Example/.test(t.text) : t.text.length > t.name.length)), 'every tile shows its short name and its game (or "Example")');
  const cols = await page.$eval('[data-clip-grid]', (e) => getComputedStyle(e).gridTemplateColumns.split(' ').length);
  check(cols >= 6, 'the tiles are small: six or more to a row on a desktop', `${cols} columns`);
  // four categories, in order, each with its count; the counts match the header's numbers
  const sections = await page.$$eval('[data-gallery-family]', (els) => els.map((e) => ({ id: e.getAttribute('data-gallery-family'), n: Number(e.querySelector('[data-family-count]')?.textContent), tiles: e.querySelectorAll('[data-clip-tile]').length })));
  check(sections.map((x) => x.id).join(',') === 'patterns,conditions,effects,more', 'four categories in order: Puzzle patterns, Conditions, Effects, More', sections.map((x) => x.id).join(', '));
  check(sections.every((x) => x.n === x.tiles), 'each category shows its count', JSON.stringify(sections));
  const nums = await page.$$eval('[data-build-numbers] > *', (els) => els.map((e) => e.textContent));
  const head = (label) => Number((nums.find((t) => t.toLowerCase().includes(label)) ?? '').match(/\d+/)?.[0]);
  const by = Object.fromEntries(sections.map((x) => [x.id, x.n]));
  check(by.patterns === head('pattern') && by.conditions === head('condition') && by.effects === head('effect'), 'a tile for every pattern, condition and effect the header counts', `patterns ${by.patterns}/${head('pattern')}, conditions ${by.conditions}/${head('condition')}, effects ${by.effects}/${head('effect')}`);
  check(index.tiles.every((t) => t.snippet && t.snippet.text.length > 4 && t.what && (t.doc === null || /^[a-z0-9-]+$/.test(t.doc))), 'every tile has its one line, its JSON and a schema heading');
  check(new Set(index.tiles.filter((t) => !t.example).map((t) => t.adventure)).size >= 5, 'the real uses come from five or more of our games', [...new Set(index.tiles.map((t) => t.showcase))].join(', '));
  check(await page.$$eval('[data-clip-tile] video', (vs) => vs.filter((v) => !v.paused).length) === 0, 'no clip plays until it is hovered or focused');
  const vtile = await page.$('[data-clip-tile][data-tile-kind="clip"]');
  await vtile.hover();
  await page.waitForTimeout(700);
  check(await vtile.$eval('video', (v) => !v.paused).catch(() => false), 'a hovered clip plays (muted, looped)');
  await page.mouse.move(2, 2);
  check(await page.$$eval('[data-clip-tile] video', (vs) => vs.every((v) => !!v.getAttribute('poster') && v.muted && v.loop && v.preload === 'none')), 'every clip is muted, looped, lazy and shows its poster first');
  // it scrolls in its tab, not the page
  const sc = await page.$eval('[data-gallery-scroll]', (e) => ({ sh: e.scrollHeight, ch: e.clientHeight, oy: getComputedStyle(e).overflowY }));
  check(sc.sh > sc.ch && sc.oy === 'auto', 'the gallery scrolls inside its tab', JSON.stringify(sc));
  check(await overflow(page) <= 0, 'no sideways scroll on the gallery', `${await overflow(page)} px`);
  // the category filter and the search
  const fams = await page.$$eval('[data-family-filter]', (els) => els.map((e) => e.getAttribute('data-family-filter')));
  check(fams.join(',') === 'all,patterns,conditions,effects,more', 'a filter: All and the four categories', fams.join(', '));
  await page.click('[data-family-filter="conditions"]');
  await page.waitForTimeout(250);
  const inFam = await page.$$eval('[data-clip-tile]', (els) => els.map((e) => e.getAttribute('data-family')));
  check(inFam.length === by.conditions && inFam.every((f) => f === 'conditions'), 'the Conditions filter shows only its tiles', `${inFam.length} tiles`);
  await shot(page, '05_build_see_family');
  await page.click('[data-family-filter="all"]');
  await page.fill('[data-gallery-search]', 'patrol');
  await page.waitForTimeout(250);
  const found = await page.$$eval('[data-clip-tile]', (els) => els.map((e) => e.getAttribute('data-clip-tile')));
  check(found.length > 0 && found.length < tiles.length && found.includes('c_patrol_near'), 'the search finds the patrol tiles', found.join(', '));
  await page.fill('[data-gallery-search]', 'zzzqqq');
  await page.waitForTimeout(200);
  check(!!(await page.$('[data-gallery-empty]')) && !(await page.$('[data-clip-tile]')), 'a search with no match says so');
  await page.fill('[data-gallery-search]', '');
  await page.waitForTimeout(250);
  // a tile opened large, by keyboard: its media, the whole JSON, the schema link; arrows step, Esc closes
  const first = await page.$('[data-clip-tile][data-tile-kind="clip"]');
  const firstKey = await first.getAttribute('data-clip-tile');
  await first.focus();
  await page.keyboard.press('Enter');
  await page.waitForSelector('[data-tile-open]');
  await page.waitForTimeout(600);
  const opened = await page.evaluate(() => ({ key: document.querySelector('[data-tile-open]').getAttribute('data-tile-open'),
    video: !!document.querySelector('[data-tile-open] video, [data-tile-open] img'), snippet: document.querySelector('[data-open-snippet]')?.textContent ?? '',
    doc: document.querySelector('[data-open-doc]')?.getAttribute('href') ?? '', focus: document.activeElement?.hasAttribute('data-open-close') }));
  check(opened.key === firstKey && opened.video, 'Enter on a tile opens it large with its clip', opened.key);
  check(opened.snippet.length > 10 && /^\/\?docs=(schema#[a-z0-9-]+|builder)$/.test(opened.doc), 'the opened tile shows its JSON and links its schema section', opened.doc);
  check(opened.focus, 'the opened tile takes the keyboard (its close button has focus)');
  await shot(page, '05_build_see_open');
  await page.keyboard.press('ArrowRight');
  await page.waitForTimeout(250);
  const next = await page.$eval('[data-tile-open]', (e) => e.getAttribute('data-tile-open'));
  check(next !== firstKey, '→ steps to the next tile', next);
  await page.keyboard.press('Escape');
  await page.waitForTimeout(250);
  const back = await page.evaluate(() => ({ open: !!document.querySelector('[data-tile-open]'), tile: document.activeElement?.getAttribute('data-clip-tile') }));
  check(!back.open && back.tile === firstKey, 'Esc closes it and the keyboard goes back to the tile', JSON.stringify(back));
  check(await pageOpen(page) === 'build', 'Esc on an opened tile leaves the Build page open');
  // a diagram, opened
  // a diagram reads at tile size: its thumbnail (a picture and a few big words) on the tile, the whole diagram opened
  const thumbs = await page.$$eval('[data-clip-tile][data-tile-kind="demo"]', (els) => els.map((e) => ({ key: e.getAttribute('data-clip-tile'), demo: e.querySelector('[data-demo]')?.getAttribute('data-demo'), thumb: !!e.querySelector('[data-demo-thumb]') })));
  const bare = thumbs.filter((x) => !x.thumb && !['cues', 'coop'].includes(x.demo)).map((x) => x.key);
  check(thumbs.length > 0 && bare.length === 0, 'every diagram tile shows its thumbnail, not the full diagram', bare.join(', '));
  await page.click('[data-clip-tile][data-tile-kind="demo"]');
  await page.waitForSelector('[data-tile-open] [data-demo]');
  await page.waitForTimeout(800);
  check(!(await page.$('[data-tile-open] [data-demo-thumb]')), 'an opened diagram shows the whole diagram');
  await shot(page, '05_build_see_demo');
  await page.click('[data-open-close]');
  await page.waitForTimeout(200);
  // an example tile (no game uses it yet) says so in its modal
  await page.click('[data-clip-tile][data-example]');
  await page.waitForSelector('[data-tile-open]');
  await page.waitForTimeout(400);
  const ex = await page.$eval('[data-tile-open]', (e) => e.textContent);
  check(/no game uses it yet/.test(ex), 'an example tile\'s modal says no game uses it yet');
  await page.click('[data-open-close]');
  await page.waitForTimeout(200);
  // the puzzle patterns are shown really working: footage filmed in a game on the tile, and the diagram that says how
  // it works a switch away in the modal
  const pats = index.tiles.filter((t) => t.family === 'patterns');
  const filmed = pats.filter((t) => t.kind === 'clip' || t.kind === 'still');
  check(filmed.length >= 20 && filmed.every((t) => t.demo === 'pattern' && t.data), 'twenty or more puzzle patterns are filmed in our games, each keeping its diagram', `${filmed.length} of ${pats.length}`);
  await page.click(`[data-clip-tile="${filmed[0].key}"]`);
  await page.waitForSelector('[data-tile-open] [data-open-show]');
  const sw = await page.evaluate(() => ({ video: !!document.querySelector('[data-tile-open] video, [data-tile-open] [data-clip-still]'), game: document.querySelector('[data-open-show-game]')?.getAttribute('aria-pressed') }));
  check(sw.video && sw.game === 'true', 'an opened pattern shows its footage first, with "In the game" pressed', JSON.stringify(sw));
  await page.click('[data-open-show-how]');
  await page.waitForSelector('[data-tile-open] [data-open-diagram] [data-demo="pattern"]');
  await page.waitForTimeout(600);
  check(!(await page.$('[data-tile-open] [data-open-diagram] [data-demo-thumb]')) && !(await page.$('[data-tile-open] video')), '"How it works" swaps the footage for the whole diagram');
  await shot(page, '05_build_see_pattern_how');
  await page.keyboard.press('ArrowRight');
  await page.waitForTimeout(200);
  check(await page.$eval('[data-tile-open]', (e) => !e.querySelector('[data-open-diagram]')), 'the next tile opens on its own footage or picture again');
  await page.click('[data-open-close]');
  await page.waitForTimeout(200);
}

async function desktop(browser) {
  console.log('\n1920x1080: splash, doors, keyboard, Build page');
  const { ctx, page, errors } = await newPage(browser, 1920, 1080, { permissions: ['clipboard-read', 'clipboard-write'] });
  await page.goto(`${base}/?framed`);
  await page.waitForSelector('[data-splash]');
  // strictly in order: no line under the title (owner, Dec 27 2026); the prompt stays fully transparent until the title
  // box is up and the name's wipe has had its second, then fades in
  const seq = await page.evaluate(() => new Promise((resolve) => {
    // times run from the splash's first painted frame: on a loaded machine the first frame alone can come 0.3-0.9 s
    // late, which is the browser's wait, not the reveal's (Dec 17 2026)
    let t0 = null; const bad = [];
    let goAt = null, titleAt = null;
    if (document.querySelector('[data-menu-question]')) bad.push('a line under the title is back');
    const tick = (now) => {
      if (t0 === null) t0 = now;
      const t = Math.round(now - t0);
      const go = Number(getComputedStyle(document.querySelector('[data-splash-go]')).opacity);
      const box = Number(getComputedStyle(document.querySelector('[data-splash-box]')).opacity);
      if (titleAt === null && box > 0.9) titleAt = t;
      if (go > 0.01 && goAt === null) goAt = t;
      if (go > 0.01 && (titleAt === null || t < titleAt + 600)) bad.push(`${t} ms: prompt at ${go.toFixed(2)} before the title has settled`);
      const done = document.querySelector('[data-splash]')?.getAttribute('data-reveal') === 'done';
      if ((done && go > 0.99) || t > 8000) resolve({ bad, goAt, titleAt, end: t }); else requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }));
  check(seq.goAt !== null && !seq.bad.length,
    `the reveal is in order: title box (${seq.titleAt} ms), then the prompt fades in (${seq.goAt} ms, full by ${seq.end} ms)`, seq.bad.slice(0, 3).join('; '));
  check(seq.titleAt !== null && seq.titleAt <= 1000, 'the title is up within a second', `${seq.titleAt} ms`);
  await shot(page, '01_splash_done');
  await splashCentred(page, '1920');
  // the cheap path (a headless browser's software renderer takes it: lowFx) shows the painting as one sharp layer
  const one = await page.evaluate(() => { const e = document.querySelector('[data-splash-art]'); const cs = getComputedStyle(e);
    return { low: !!document.querySelector('[data-splash][data-lowfx]'), img: cs.backgroundImage, filter: cs.filter, front: !!document.querySelector('[data-splash-front]') }; });
  check(one.low ? /\/menu\/splash\.webp/.test(one.img) && !one.front : /\/menu\/splash_plate\.webp/.test(one.img),
    `the splash shows its own 16:9 painting (${one.low ? 'the cheap path: whole, one layer' : 'the plate layer'})`, one.img.slice(0, 80));
  check(!/blur/.test(one.filter), 'the splash painting is sharp (no blur)', one.filter);
  // Lantern Glass (?fullfx): the painting in two layers, the plate behind (the gallery without the telescope and books)
  // and the telescope and books in front, both sharp and framed the same way (so the layer edge can't show at rest),
  // drifting with the mouse, the front more
  const fx = await newPage(browser, 1920, 1080);
  await fx.page.goto(`${base}/?framed&fullfx`);
  await fx.page.waitForSelector('[data-splash-front]');
  const layers = await fx.page.evaluate(() => ['[data-splash-art]', '[data-splash-front]'].map((q) => {
    const e = document.querySelector(q); const cs = e && getComputedStyle(e);
    return cs ? { img: cs.backgroundImage, pos: cs.backgroundPosition, filter: cs.filter } : null;
  }));
  check(/\/menu\/splash_plate\.webp/.test(layers[0]?.img || ''), 'the full look: the plate layer behind', (layers[0]?.img || '').slice(0, 80));
  check(/\/menu\/splash_front\.webp/.test(layers[1]?.img || ''), 'the full look: the front layer (telescope and books) over the plate', (layers[1]?.img || '').slice(0, 80));
  const firstPos = (l) => (l?.pos || '').split(',')[0].trim();
  check(layers[0] && layers[1] && firstPos(layers[0]) === firstPos(layers[1]), 'both layers are framed the same way', `${layers[0]?.pos} / ${layers[1]?.pos}`);
  check(layers.every((l) => l && !/blur/.test(l.filter)), 'both layers are sharp (no blur)', layers.map((l) => l?.filter).join(', '));
  await fx.page.mouse.move(960, 540); await fx.page.waitForTimeout(300);
  await fx.page.mouse.move(1800, 900); await fx.page.waitForTimeout(2500);
  const par = await fx.page.evaluate(() => ({ px: Number(getComputedStyle(document.querySelector('[data-splash]')).getPropertyValue('--px')),
    front: getComputedStyle(document.querySelector('[data-splash-front]')).transform, back: getComputedStyle(document.querySelector('[data-splash-art]')).transform }));
  const tx = (m) => { const v = /matrix\(([^)]+)\)/.exec(m || ''); return v ? Number(v[1].split(',')[4]) : 0; };
  check(par.px > 0.05 && tx(par.front) < tx(par.back) && tx(par.back) < -0.2,
    'the splash drifts with the mouse, the front layer more than the back', JSON.stringify({ px: par.px, front: tx(par.front), back: tx(par.back) }));
  check(!fx.errors.length, 'no console errors (the full look)', fx.errors.slice(0, 3).join(' | '));
  await fx.ctx.close();
  check((await page.$$('[data-doors][inert]')).length === 1, 'the doors are inert under the splash');
  // a key during a fresh reveal finishes it at once, the prompt included
  await page.reload();
  await page.waitForSelector('[data-splash]');
  await page.waitForTimeout(700);
  await page.keyboard.press('Space');
  // the prompt's quick fade is 0.3 s; a loaded headless browser can start it a few frames late, so wait for it (1.5 s cap)
  await page.waitForFunction(() => Number(getComputedStyle(document.querySelector('[data-splash-go]')).opacity) > 0.95, null, { timeout: 1500 }).catch(() => {});
  const skip = await page.evaluate(() => ({ reveal: document.querySelector('[data-splash]').getAttribute('data-reveal'),
    go: Number(getComputedStyle(document.querySelector('[data-splash-go]')).opacity) }));
  check(skip.reveal === 'done' && skip.go > 0.95, 'a key during the reveal finishes it at once (prompt shown)', JSON.stringify(skip));
  await shot(page, '02_splash_skipped');
  await page.keyboard.press('Space');            // begins
  // the splash leaves in 0.3 s; a loaded machine can take a second more to run the timer and paint (3 s cap)
  await page.waitForFunction(() => !document.querySelector('[data-splash]'), null, { timeout: 3000 }).catch(() => {});
  await page.waitForTimeout(300);
  check(!(await page.$('[data-splash]')), 'the next key goes on to the menu');
  check((await page.$$('[data-doors][inert]')).length === 0, 'the doors are live once the splash is gone');
  let a = await active(page);
  check(/data-door=community/.test(a.attrs), 'after the splash, focus is on the Play door', a.attrs);
  const plays = await page.evaluate(() => window.__plays);
  check(plays.some((s) => /\/menu\/music\/invitation_to_adventure\.mp3$/.test(s)), 'the title theme plays (Invitation to Adventure)', plays.join(', '));
  check(!plays.some((s) => /menu_stargazer/.test(s)), "The Harvest's menu bed is not the menu's music");
  await shot(page, '03_menu');

  // door words: the kicker sits on its backing, the motes are masked off the text
  const doorBg = await page.$eval('[data-door="community"] [data-door-text]', (e) => getComputedStyle(e).backgroundImage);
  check(/gradient/.test(doorBg), 'the door words sit on a dark backing');
  const moteMask = await page.$eval('[data-door="community"] [data-door-motes]', (e) => getComputedStyle(e).maskImage || getComputedStyle(e).webkitMaskImage);
  check(/gradient/.test(moteMask || ''), 'the hover motes are masked off the door words');

  // Play an adventure, by keyboard
  await page.keyboard.press('Enter');
  await page.waitForTimeout(900);
  check(await pageOpen(page) === 'community', 'Enter on the Play door opens the adventures');
  a = await active(page);
  check(/data-play-community/.test(a.attrs) || /data-menu-back/.test(a.attrs), "the page's first control has focus", a.attrs);
  let leaked = [];
  for (let i = 0; i < 12; i++) { await page.keyboard.press('Tab'); const x = await active(page); if (x.inDoors) leaked.push(`${x.tag} ${x.attrs}`); }
  check(!leaked.length, 'Tab stays on the open page (never on the doors behind it; past the last control it leaves the page, as browsers do)', leaked.join('; '));
  const cards = await page.$$('[data-adventure-card]');
  check(cards.length >= 3, `the adventure grid shows every adventure (${cards.length})`);
  check((await clippedTitles(page, '[data-adventure-card] h2')).length === 0, 'no card title is cut off', (await clippedTitles(page, '[data-adventure-card] h2')).join(', '));
  // the Steam Workshop is the row's last tile (the owner's approved lobby mockups, Dec 2026; round 7 had no Workshop
  // tile): it says it is coming, and its button answers with a notice, never a dead click
  check(!!(await page.$('[data-adventure-grid] > [data-workshop-card]:last-child, [data-adventure-grid] > [data-workshop-tile]:last-child > [data-workshop-card]')), 'the Steam Workshop tile ends the row of cards');
  // more than three adventures turn in one row (owner, Dec 16 2026): three in view, the next faded at the right edge
  if (cards.length > 3) {
    const inView = () => page.$$eval('[data-carousel-slot]', (els) => els.filter((e) => !e.inert)
      .sort((a, b) => Number(a.dataset.carouselSlot) - Number(b.dataset.carouselSlot))
      .map((e) => e.querySelector('[data-adventure-card]')?.getAttribute('data-adventure-card')));
    const before = await inView();
    check(before.length === 3, `three adventures in view, the next one faded (${before.length})`);
    check(!(await page.$('[data-carousel-prev]')), 'no ‹ arrow on the first page (first-room panel, Dec 27 2026)');
    // the › arrow sits over the faded fourth card, never on a card in view (Tilly's independent panel, round 7: at
    // 1920 it sat at the third card's edge)
    const onCard = await page.evaluate(() => {
      const a = document.querySelector('[data-carousel-next]')?.getBoundingClientRect();
      if (!a) return 'no arrow';
      return [...document.querySelectorAll('[data-carousel-slot]')].filter((e) => !e.inert).map((e) => {
        const c = (e.querySelector('[data-adventure-card]') || e).getBoundingClientRect();
        return c.right > a.left + 1 && c.left < a.right - 1 && c.bottom > a.top && c.top < a.bottom ? e.querySelector('[data-adventure-card]')?.getAttribute('data-adventure-card') : null;
      }).filter(Boolean).join(', ');
    });
    check(!onCard, 'the › arrow is clear of the three cards in view', onCard);
    await page.click('[data-carousel-next]');
    await page.waitForTimeout(1500);
    const after = await inView();
    check(after.length === 3 && after[0] === before[1], 'the next arrow turns the row one card on', `${before} → ${after}`);
    await page.click('[data-carousel-prev]');
    await page.waitForTimeout(1500);
    // fast clicks are never dropped (owner, Dec 19 2026): four quick clicks are four turns, queued while one slides
    const start = await inView();
    for (let i = 0; i < 4; i++) { await page.click('[data-carousel-next]'); await page.waitForTimeout(70); }
    await page.waitForTimeout(2600);
    const fast = await inView();
    const order = await page.$$eval('[data-carousel-slot] [data-adventure-card]', (els) => els.map((e) => e.getAttribute('data-adventure-card')));
    const want = order[(order.indexOf(start[0]) + 4) % order.length];
    check(fast[0] === want, 'four quick clicks on the next arrow turn the row four cards on', `${start} → ${fast} (want ${want} first)`);
    for (let i = 0; i < 4; i++) { await page.click('[data-carousel-prev]'); await page.waitForTimeout(70); }
    await page.waitForTimeout(2600);
    check((await inView())[0] === start[0], 'four quick clicks back return to where it was', `${await inView()}`);
  }
  // the Workshop tile: the Workshop preview on the dev server and the Pages site (client/src/workshopPreview.ts: the
  // catalog's covers on the tile, the browse panel with the Tinker first and nine coming soon), or in a build without it (the Pages site) a toast that the Workshop is in the desktop app
  await page.waitForTimeout(600);
  const wsMode = await page.$eval('[data-workshop-card]', (e) => e.getAttribute('data-workshop-card')).catch(() => '');
  if (wsMode === 'preview') {
    const thumbs = await page.waitForFunction(() => [...document.querySelectorAll('[data-workshop-card] [data-workshop-thumb]')]
      .filter((e) => e.style.backgroundImage.startsWith('url("data:image/')).length >= 1, null, { timeout: 8000 }).then(() => page.$$eval('[data-workshop-card] [data-workshop-thumb]', (els) => els.length), () => 0);
    // only items with a picture of their own: today the Tinker (the coming-soon ones wait for their openings, owner, Dec 29 2026)
    check(thumbs === 1, 'the Workshop tile shows the Workshop adventures that have a picture (the Tinker)', `${thumbs}`);
  }
  await page.click('[data-workshop-browse]');
  if (wsMode === 'preview') {
    const listed = await page.waitForSelector('[data-workshop-browser] [data-browse-item="9000000001"]', { timeout: 8000 }).then(() => true, () => false);
    check(listed, 'Browse the Workshop opens the preview panel with the Tinker (no dead click)');
    await page.keyboard.press('Escape');
    await page.waitForTimeout(300);
  } else {
    await page.waitForTimeout(300);
    const toast = await page.$eval('[data-lobby-toast]', (e) => e.textContent).catch(() => '');
    check(/desktop app/i.test(toast), 'Browse the Workshop says where the Workshop is (no dead click)', toast);
    await page.click('[data-lobby-toast] button').catch(() => {});
  }
  // the seat bar: you, and three empty seats that say co-op needs the desktop app (a browser has no Steam)
  const seats = await page.$$eval('[data-lobby-seats] [role="listitem"], [data-lobby-seats] button', (els) => els.map((e) => e.getAttribute('data-seat-empty') ?? (e.hasAttribute('data-seat-you') ? 'you' : 'seat')));
  check(seats.length === 4 && seats[0] === 'you' && seats.slice(1).every((x) => x === 'desktop'), 'the seat bar shows you and three "Desktop app" seats in a browser', seats.join(', '));
  check(!!(await page.$('[data-workshop-tile] [data-load-file]')) && !(await page.$('[data-community-more]')), 'Load an adventure file is the Workshop tile\'s lower third (no bar under the row)');
  {
    const split = await page.evaluate(() => {
      const r = (s) => document.querySelector(s)?.getBoundingClientRect();
      const tile = r('[data-workshop-tile]'), ws = r('[data-workshop-card]'), load = r('[data-workshop-tile] [data-load-file]'), card = r('[data-adventure-card]');
      return tile && ws && load && card ? { tileH: Math.round(tile.height), cardH: Math.round(card.height), share: +(ws.height / (ws.height + load.height)).toFixed(2), tileW: Math.round(tile.width), cardW: Math.round(card.width) } : null;
    });
    check(!!split && Math.abs(split.tileH - split.cardH) <= 2 && Math.abs(split.share - 0.667) < 0.06, 'the split tile is as tall as a card, the Workshop two thirds of it', JSON.stringify(split));
  }
  // every card's tag row: the chips that fit, then a visible "+N" for the rest (round 2: the count was clipped away)
  const tagRows = await page.$$eval('[data-card-tags]', (rows) => rows.map((r) => {
    const box = r.getBoundingClientRect(), more = r.querySelector('[data-card-tags-more]');
    const chips = [...r.querySelectorAll('[data-card-tag]')];
    const shown = chips.filter((c) => c.getBoundingClientRect().right <= box.right + 1).length;
    const m = more ? more.getBoundingClientRect() : null;
    return { shown, total: r.querySelector('[data-tag-ruler]')?.children.length ?? chips.length, more: more ? Number(more.textContent.replace('+', '')) : 0, moreIn: !m || (m.right <= box.right + 1 && m.width > 0) };
  }));
  check(tagRows.every((t) => t.shown + t.more === t.total && t.moreIn), 'every tag row adds up: chips shown + "+N" = all tags, "+N" in sight', JSON.stringify(tagRows));
  // who made them is said once, under the title; each shipped card shows its own spoiler-free tagline (owner, Dec 18 2026)
  check(!(await page.$('[data-lobby-made]')), 'the Play page has no maker line under its title (owner, Dec 20 2026: the Build page tells how they were made)');
  const blurbs = await page.$$eval('[data-adventure-card][data-showcase-card] [data-card-maker]', (els) => els.map((e) => ({ t: e.textContent, blurb: e.hasAttribute('data-card-blurb'), made: /^Made by/.test(e.textContent) })));
  check(blurbs.length > 0 && blurbs.every((b) => b.blurb && !b.made), 'the shipped cards show a tagline, no maker line', JSON.stringify(blurbs.map((b) => b.t)));
  // the Play page follows adventures/manifest.json, the owner's curated order (Dec 16 2026), not a sort of its own
  const manifest = JSON.parse(require('fs').readFileSync(require('path').join(__dirname, '../../adventures/manifest.json'), 'utf8'));
  const order = await page.$$eval('[data-adventure-card]', (els) => els.map((c) => c.getAttribute('data-adventure-card')));
  const known = order.filter((id) => manifest.includes(id));
  check(known.every((id, k) => k === 0 || manifest.indexOf(id) > manifest.indexOf(known[k - 1])), 'the adventures are in the manifest order', JSON.stringify(order));
  const ucText = await page.$$eval('[data-card-construction]', (els) => els.map((e) => e.textContent.trim()));
  check(ucText.every((t) => t === 'Still being built'), 'a card still being built says only "Still being built", no detail (owner, Dec 21 2026)', JSON.stringify(ucText));
  const ribbons = await page.$$eval('[data-under-construction] [data-card-cover]', (els) => els.map((c) => {
    const r = c.querySelectorAll('[data-card-construction]'), band = r[0]?.querySelector('.ae-uc-band');
    return { n: r.length, label: r[0]?.getAttribute('aria-label'), wide: band ? band.scrollWidth <= band.clientWidth + 1 : false };
  }));
  // none of the five shipped adventures is under construction since Dec 27 2026 (the two that were left the menu):
  // the ribbon is checked whenever a card on the page carries one
  const ucCards = await page.$$eval('[data-under-construction]', (els) => els.length);
  check(ucCards === 0 || (ribbons.length > 0 && ribbons.every((x) => x.n === 1 && x.label === 'Still being built' && x.wide)),
    ucCards ? 'an under-construction cover carries one corner ribbon, labelled, its words uncut (owner, Dec 22 2026: much more pronounced)' : 'no card is under construction (none to give a ribbon)', JSON.stringify(ribbons));
  // the Play page shows exactly the manifest's adventures (owner, Dec 27 2026: five ship; the rest are Workshop candidates)
  check(order.length === manifest.length && manifest.every((id) => order.includes(id)), `the Play page shows the manifest's ${manifest.length} adventures and no others`, JSON.stringify(order));
  check(!/New here/.test(await page.$eval('[data-menu-page="community"]', (e) => e.textContent).catch(() => '')), '"New here?" is said on the door only, not again over the grid (round 8)');
  // the About panel hides the card under it (round 2: the card ghosted through)
  await page.click('[data-adventure-card] [data-made-toggle]');
  await page.waitForTimeout(400);
  const panelBg = await page.$eval('[data-made-panel]', (e) => getComputedStyle(e).backgroundColor);
  check(/rgb\(/.test(panelBg) && !/rgba/.test(panelBg), 'the About panel is opaque', panelBg);
  // first-room panel (Dec 27 2026): at 1920 the carousel's ‹ sat over the open About's difficulty
  const arrowsShown = await page.$$eval('.ae-carousel-arrow', (els) => els.filter((e) => getComputedStyle(e).visibility !== 'hidden').length);
  check(arrowsShown === 0, "the carousel's arrows hide while a card's About is open", `${arrowsShown} shown`);
  await page.keyboard.press('Escape');
  await page.waitForTimeout(300);
  await shot(page, '04_adventures');
  await page.keyboard.press('Escape');
  await page.waitForTimeout(700);
  check(await pageOpen(page) === null, 'Escape goes back to the doors');
  a = await active(page);
  check(/data-door=community/.test(a.attrs), 'back on the doors, focus returns to the Play door', a.attrs);

  // Build your own, by mouse
  await page.click('[data-door="build"]');
  await page.waitForTimeout(900);
  check(await pageOpen(page) === 'build', 'the Build door opens the Build page');
  a = await active(page);
  check(/role=tab/.test(a.attrs) && /aria-selected=true/.test(a.attrs), 'the open Build tab has focus', a.attrs);
  check(!!(await page.$('[data-build-tab="ways"] [data-start-here]')), 'START HERE is on the tab that opens first');
  const nums = await page.$$eval('[data-build-numbers] > div', (els) => els.map((e) => e.textContent));
  for (const tab of ['ways', 'see', 'make', 'guides']) {
    await page.click(`[data-build-tab="${tab}"]`);
    await page.waitForTimeout(tab === 'see' ? 1500 : 600);
    check(await page.$eval(`[data-build-tab="${tab}"]`, (e) => e.getAttribute('aria-selected')) === 'true', `the "${tab}" tab opens`);
    await shot(page, `05_build_${tab}`);
    if (tab === 'make') {
      const heads = await page.$$eval('[data-build-matrix] *', (els) => els.filter((e) => /working (effects|conditions)/.test(e.textContent || '') && e.children.length <= 3).map((e) => e.textContent));
      const eff = nums.find((n) => /effects/.test(n))?.match(/\d+/)?.[0], cond = nums.find((n) => /conditions/.test(n))?.match(/\d+/)?.[0];
      check(heads.some((h) => h.includes(`${eff} working effects`)) && heads.some((h) => h.includes(`${cond} working conditions`)), `the capability map says the header's numbers (${eff} effects, ${cond} conditions)`, heads.slice(0, 4).join(' | '));
      check(!(await page.$('[data-door-numbers]')), 'the counts are on the Build page only, not on the player\'s door (round 7)');
      check(/Like Tilly/.test(await page.$eval('[data-genre-example]', (e) => e.textContent).catch(() => '')), 'the map opens on a kind of game we ship, naming it (round 8)');
      const plannedLit = await page.$$eval('[data-chip="trigger_event"], [data-chip="killer_is"]', (els) => els.map((e) => getComputedStyle(e).borderStyle));
      check(plannedLit.every((b) => b === 'dashed'), 'planned chips are dashed in every state (round 8)', JSON.stringify(plannedLit));
    }
    if (tab === 'see') await gallery(page);
    if (tab === 'make') {
      // a chip with a clip shows it on hover, naming the game and room (the owner, Dec 12 2026)
      const chip = await page.$('[data-chip][data-has-clip]');
      check(!!chip, 'at least one lit chip in the capability map has a filmed example');
      if (chip) {
        await chip.hover();
        await page.waitForTimeout(500);
        check(!!(await page.$('[data-tip] [data-tip-clip] video, [data-tip] [data-tip-clip] img')), 'hovering a chip with a clip shows the clip in its card');
        await shot(page, '05_build_make_clip');
        await page.mouse.move(2, 2);
      }
      check(!!(await page.$('[data-block-clip]')), 'the block panel plays the example block\'s clip');
    }
    if (tab === 'guides') {
      const tools = await page.$$eval('[data-build-guides] [data-tool]', (els) => els.map((e) => e.getAttribute('data-tool')));
      check(['pack', 'preview', 'graph', 'new'].every((t) => tools.includes(t)), 'Guides and tools lists the command-line tools, packing included (round 8)', tools.join(', '));
    }
  }
  await page.click('[data-build-tab="ways"]');
  await page.waitForTimeout(500);
  check(/Share it/.test(await page.$eval('[data-route="hand"]', (e) => e.textContent)), 'Build it by hand ends with how to share it (round 8)');
  check(!!(await page.$('[data-build-bring]')), 'the agent route says what the builder brings (round 8)');
  check(!(await page.$('[data-new-adventure]')), 'Write it yourself has no generator form: the steps, the tools and the builder\'s guide (owner, Dec 21 2026)');
  await page.click('[data-copy-prompt]');
  await page.waitForTimeout(300);
  const clip = await page.evaluate(() => navigator.clipboard.readText().catch(() => ''));
  check(/Adventure Engine/.test(clip) && clip.length > 2000, 'Copy prompt puts the whole agent prompt on the clipboard', `${clip.length} chars`);
  check(/Copied/.test(await page.$eval('[data-copy-prompt]', (e) => e.textContent)), 'Copy prompt says it copied');
  await page.click('[data-show-prompt]');
  await page.waitForTimeout(500);
  check(!!(await page.$('[data-prompt-dialog]')), 'Show full prompt opens the whole prompt');
  check(/data-prompt-copy/.test((await active(page)).attrs), "the dialog's Copy has focus");
  await shot(page, '06_prompt_dialog');
  await page.keyboard.press('Escape');
  await page.waitForTimeout(400);
  check(!(await page.$('[data-prompt-dialog]')) && await pageOpen(page) === 'build', 'Escape closes the prompt, the Build page stays');
  check(/data-show-prompt/.test((await active(page)).attrs), 'focus goes back to Show full prompt');
  await page.keyboard.press('Escape');
  await page.waitForTimeout(700);
  a = await active(page);
  check(await pageOpen(page) === null && /data-door=build/.test(a.attrs), 'Escape on the Build page goes back, focus on the Build door', a.attrs);

  // the agent guide opens in the reader from the Build page
  await page.click('[data-door="build"]');
  await page.waitForTimeout(800);
  await page.click('[data-build-tab="guides"]');
  await page.waitForTimeout(500);
  const [reader] = await Promise.all([ctx.waitForEvent('page'), page.click('[data-read-here="agent"]')]);
  await reader.waitForSelector('[data-docs] h1', { timeout: 10000 });
  check(/Adventure Builder/i.test(await reader.$eval('[data-docs] h1', (e) => e.textContent)), "the agent guide's Read it here opens it in the reader");
  await reader.close();
  check(!errors.length, 'no console errors (desktop)', errors.slice(0, 3).join(' | '));
  await ctx.close();
}

async function footExtras(browser) {
  const { ctx, page } = await newPage(browser, 1366, 768);
  await page.goto(`${base}/?menu&framed`); await page.waitForTimeout(1500);
  const before = await page.$eval('[data-menu-sound]', (e) => e.textContent);
  await page.click('[data-menu-sound]'); await page.waitForTimeout(200);
  const after = await page.$eval('[data-menu-sound]', (e) => e.textContent);
  check(before !== after && /off/i.test(after), '♪ Sound on the menu foot switches the menu sound off', `${before} → ${after}`);
  const stored = await page.evaluate(() => localStorage.getItem('ae.menu.sound'));
  check(stored === 'off', 'the sound choice is remembered', String(stored));
  await page.click('[data-menu-sound]');
  await page.click('[data-menu-credits]'); await page.waitForTimeout(400);
  const txt = await page.$eval('[data-menu-credits-panel]', (e) => e.innerText).catch(() => '');
  check(/title theme/i.test(txt) && /About/.test(txt), 'Credits opens the menu credits (and points to each card\'s About)', txt.slice(0, 80));
  await page.keyboard.press('Escape'); await page.waitForTimeout(300);
  const back = await page.evaluate(() => document.activeElement?.hasAttribute('data-menu-credits'));
  check(!(await page.$('[data-menu-credits-panel]')) && back, 'Esc closes the credits and focus returns to the Credits button');
  await ctx.close();
}

async function phone(browser, w) {
  console.log(`\n${w}x844 (phone): doors, cards, Build page, overflow`);
  const { ctx, page, errors } = await newPage(browser, w, 844, { isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
  await page.goto(`${base}/?framed`);
  await page.waitForSelector('[data-splash]');
  await splashCentred(page, `${w}`);
  await page.mouse.click(w / 2, 400); await page.waitForTimeout(150);
  await page.mouse.click(w / 2, 400); await page.waitForTimeout(1100);
  check(!(await page.$('[data-splash]')), 'two taps go past the splash');
  const clipped = await clippedTitles(page, '[data-door-name]');
  check(clipped.length === 0, 'the doors\' names are whole', clipped.join(', '));
  const widths = await page.$$eval('[data-door-name]', (els) => els.map((e) => `${e.textContent}: ${e.clientWidth}px`));
  check(await overflow(page) <= 0, 'no sideways scroll on the menu', `${await overflow(page)} px`);
  await shot(page, `p${w}_01_menu`);
  await page.click('[data-door="community"]');
  await page.waitForTimeout(900);
  check(await overflow(page) <= 0, 'no sideways scroll on the adventures', `${await overflow(page)} px`);
  check((await clippedTitles(page, '[data-adventure-card] h2')).length === 0, 'no card title is cut off');
  await shot(page, `p${w}_02_adventures`);
  await page.click('[data-menu-back]');
  await page.waitForTimeout(700);
  await page.click('[data-door="build"]');
  await page.waitForTimeout(900);
  for (const tab of ['ways', 'see', 'make', 'guides']) {
    await page.click(`[data-build-tab="${tab}"]`);
    await page.waitForTimeout(500);
    check(await overflow(page) <= 0, `no sideways scroll on the Build "${tab}" tab`, `${await overflow(page)} px`);
    await shot(page, `p${w}_03_build_${tab}`);
    if (tab === 'see') {
      const cols = await page.$eval('[data-clip-grid]', (e) => getComputedStyle(e).gridTemplateColumns.split(' ').length);
      check(cols >= 2 && cols <= 3, 'the gallery is two or three small tiles to a row on a phone', `${cols} columns`);
      await page.click('[data-clip-tile]');
      await page.waitForSelector('[data-tile-open]');
      await page.waitForTimeout(500);
      const fit = await page.$eval('[data-tile-open] [role="dialog"]', (e) => { const r = e.getBoundingClientRect(); return { l: r.left, r: r.right, w: window.innerWidth }; });
      check(fit.l >= 0 && fit.r <= fit.w, 'an opened tile fits the phone\'s width', JSON.stringify(fit));
      check(await overflow(page) <= 0, 'no sideways scroll with a tile open (phone)', `${await overflow(page)} px`);
      await shot(page, `p${w}_03_build_see_open`);
      await page.click('[data-open-close]');
      await page.waitForTimeout(200);
    }
  }
  check(!errors.length, 'no console errors (phone)', errors.slice(0, 3).join(' | '));
  console.log(`        (names: ${widths.join(', ')})`);
  await ctx.close();
}

/** The lobby with friends (?lobbyDemo, the dev server's sample lobby: no Steam needed). */
async function lobbyDemo(browser) {
  console.log('\nThe lobby with friends (?lobbyDemo): host chooses and begins, a guest suggests and waits');
  for (const [w, h] of [[1440, 900], [390, 844], [844, 390]]) {
    const { ctx, page, errors } = await newPage(browser, w, h);
    await page.goto(`${base}/?menu&framed&lobbyDemo=host`);
    await page.click('[data-door="community"]');
    await page.waitForSelector('[data-menu-page="community"]');
    await page.waitForTimeout(700);
    check(/Leave/.test(await page.$eval('[data-menu-back]', (e) => e.getAttribute('aria-label'))), `${w}: with a friend in, the way out says Leave`);
    check(await page.$$eval('[data-lobby-seats] [data-seat]', (els) => els.length) === 2 && !!(await page.$('[data-seat-invited]')) && !!(await page.$('[data-seat-empty="invite"]')),
      `${w}: the host's seats: two players, one invited, an Invite seat`);
    check(!!(await page.$('[data-adventure-card][data-selected] [data-card-player-tag]')), `${w}: the chosen card is lifted and carries Sam's suggestion`);
    // a card a page past the pick is reached by turning the row (it used to snap back to the pick, so it never came)
    if (await page.$('[data-adventure-carousel]:not([data-adventure-carousel="row"])')) {
      const blackmarshInView = () => page.$eval('[data-adventure-card="blackmarsh"]', (e) => !e.closest('[inert]'));
      for (let i = 0; i < 9 && !(await blackmarshInView()); i++) { await page.click('[data-carousel-next]'); await page.waitForTimeout(900); }
      check(await blackmarshInView(), `${w}: the arrows turn the row past the pick to any card`);
    }
    await page.click('[data-adventure-card="blackmarsh"] [data-play-community]');
    await page.waitForTimeout(300);
    check(await page.$eval('[data-adventure-card="blackmarsh"]', (e) => e.hasAttribute('data-selected')), `${w}: Choose moves the pick`);
    check(/Blackmarsh/.test(await page.$eval('[data-lobby-dock]', (e) => e.textContent)) && !!(await page.$('[data-lobby-begin]:not(:disabled)')), `${w}: the dock names the pick, with Begin for everyone`);
    check(await overflow(page) <= 0, `${w}: no sideways scroll in the host's lobby`, `${await overflow(page)} px`);
    await shot(page, `lobby_${w}_host`);
    await page.goto(`${base}/?menu&framed&lobbyDemo=guest`);
    await page.click('[data-door="community"]');
    await page.waitForSelector('[data-menu-page="community"]');
    await page.waitForTimeout(700);
    check(/Charlie's lobby/.test(await page.$eval('[data-lobby-title]', (e) => e.textContent)), `${w}: a guest sees the host's lobby`);
    check(/Waiting for Charlie/.test(await page.$eval('[data-lobby-dock]', (e) => e.textContent)), `${w}: a guest waits for the host to begin`);
    check(!!(await page.$('[data-adventure-card][data-selected] [data-card-have]')), `${w}: the host's pick says "You have it"`);
    check(await overflow(page) <= 0, `${w}: no sideways scroll in a guest's lobby`, `${await overflow(page)} px`);
    await shot(page, `lobby_${w}_guest`);
    check(!errors.length, `no console errors (lobby, ${w})`, errors.slice(0, 3).join(' | '));
    await ctx.close();
  }
}

/**
 * The Supporter Pack (CursorPanel.tsx, cursorChoice.ts). Its banner on the Play page is off for early demos
 * (SUPPORTER_BANNER_ON, owner, Dec 29 2026), so the Play page must not show it; the set is found in the Cursors panel
 * (the menu's Cursors pill): every set, the Supporter Pack's locked with where to get it, as the desktop app sees it
 * before and after buying (?cursorDemo=locked|owned, the dev server's stand-in for Steam's answer), Wear, the set
 * remembered and worn in a game.
 */
async function supporter(browser) {
  console.log('\nThe Supporter Pack: no banner on the Play page, the Cursors panel, a set worn in a game');
  const openPlay = async (page, q) => {
    await page.goto(`${base}/?menu&framed${q}`);
    await page.click('[data-door="community"]');
    await page.waitForSelector('[data-menu-page="community"]');
    await page.waitForTimeout(700);
  };
  const fits = (page) => page.evaluate(() => {
    const f = document.querySelector('.ae-lobby-frame');
    const cards = document.querySelector('[data-adventure-grid]')?.getBoundingClientRect();
    return { scroll: f ? f.scrollHeight - f.clientHeight : -1, cardsBottom: cards ? Math.round(cards.bottom) : -1, h: innerHeight };
  });
  const svgCursor = (page) => page.evaluate(() => decodeURIComponent([...document.querySelectorAll('*')].map((e) => getComputedStyle(e).cursor).find((c) => /svg/.test(c)) || ''));
  for (const [w, h] of [[1440, 900], [1280, 720], [1024, 600], [390, 844]]) {
    const { ctx, page, errors } = await newPage(browser, w, h);
    await openPlay(page, '');
    check(!(await page.$('[data-supporter-banner]')), `${w}: the Play page shows no Supporter Pack banner (off for early demos)`);
    const f = await fits(page);
    if (w > 760) check(f.scroll <= 0 && f.cardsBottom <= f.h, `${w}x${h}: the Play page is one screen`, JSON.stringify(f));
    const row = await page.evaluate(() => {
      const t = document.querySelector('[data-lobby-title]')?.getBoundingClientRect(), s = document.querySelector('[data-lobby-seats]')?.getBoundingClientRect();
      const b = document.querySelector('[data-menu-back]');
      return { oneRow: !!(t && s) && Math.abs((t.top + t.bottom) / 2 - (s.top + s.bottom) / 2) < t.height / 2, back: b?.getAttribute('aria-label'), inTitle: !!b?.closest('[data-lobby-title]'), apart: !!(t && s) && (s.left >= t.right || s.top >= t.bottom) };
    });
    check(row.back === 'Back to menu' && row.inTitle, `${w}: the heading is the way back (‹ Choose an adventure)`, JSON.stringify(row));
    check(row.apart, `${w}: the seats never overlap the heading`, JSON.stringify(row));
    if (w >= 1024) check(row.oneRow, `${w}: the heading and the seats share one row`, JSON.stringify(row));
    check(await overflow(page) <= 0, `${w}: no sideways scroll on the Play page`, `${await overflow(page)} px`);
    // the menu's Cursors pill opens the Cursors panel: every set, the paid one locked
    await page.click('[data-menu-back]');
    await page.waitForTimeout(500);
    await page.click('[data-menu-cursors]');
    await page.waitForSelector('[data-cursor-panel]');
    const sets = await page.$$eval('[data-cursor-set]', (els) => els.map((e) => `${e.getAttribute('data-cursor-set')}${e.hasAttribute('data-owned') ? '' : ' (locked)'}${e.hasAttribute('data-wearing') ? ' (wearing)' : ''}`));
    check(sets.join() === 'classic (wearing),moonsilver (locked)', `${w}: the Cursors panel lists every set, the Supporter Pack's locked`, sets.join(', '));
    check(await page.$$eval('[data-cursor-set="moonsilver"] [data-cursor-preview]', (els) => els.length) === 10, `${w}: each set previews its five cursors on a dark and a light strip`);
    check(!(await page.$('[data-cursor-wear="moonsilver"]')), `${w}: a set not owned can't be worn`);
    check(/desktop app/i.test(await page.$eval('[data-cursor-set="moonsilver"]', (e) => e.textContent)), `${w}: and the panel says where to get it`);
    await shot(page, `supporter_${w}_panel`);
    await page.keyboard.press('Escape');
    await page.waitForTimeout(200);
    check(!(await page.$('[data-cursor-panel]')), `${w}: Esc closes the panel`);
    check(!errors.length, `no console errors (supporter, ${w})`, errors.slice(0, 3).join(' | '));
    await ctx.close();
  }
  // the desktop app before buying, then after (the dev server's stand-in for Steam's answer)
  {
    const { ctx, page, errors } = await newPage(browser, 1440, 900);
    await openPlay(page, '&cursorDemo=locked');
    check(!(await page.$('[data-supporter-banner]')), 'in the desktop app, not owned: still no banner on the Play page');
    await page.click('[data-menu-back]');
    await page.waitForTimeout(500);
    await page.click('[data-menu-cursors]');
    await page.waitForSelector('[data-cursor-panel]');
    check(/Get the Supporter Pack/.test(await page.$eval('[data-cursor-set="moonsilver"]', (e) => e.textContent)), 'in the desktop app, not owned: the Cursors panel offers Get the Supporter Pack');
    await shot(page, 'supporter_locked');
    await page.keyboard.press('Escape');
    await openPlay(page, '&cursorDemo=owned');
    check(!(await page.$('[data-supporter-banner]')), 'owned: no banner on the Play page either');
    // the foot's Cursors pill opens the same panel; Wear puts the set on, and it is remembered
    await page.click('[data-menu-back]');
    await page.waitForTimeout(500);
    await page.click('[data-menu-cursors]');
    await page.waitForSelector('[data-cursor-panel]');
    await page.click('[data-cursor-wear="moonsilver"]');
    await page.waitForTimeout(200);
    check(await page.$eval('[data-cursor-set="moonsilver"]', (e) => e.hasAttribute('data-wearing')), 'owned: Wear puts Moonsilver on');
    check(await page.evaluate(() => localStorage.getItem('ae.cursorSet')) === 'moonsilver', 'the choice is remembered (localStorage)');
    await shot(page, 'supporter_panel_owned');
    await page.click('[data-cursor-panel-close]');
    // in a game: the room's cursor is Moonsilver's (its cool outline), and ☰ → Cursors opens the same panel
    await page.goto(`${base}/?play=tilly-and-the-attic-door&skipIntro&framed&cursorDemo=owned`);
    await page.waitForTimeout(3500);
    check(/0d1018/i.test(await svgCursor(page)), 'in a game the pointer is the worn set (Moonsilver’s cool outline)', (await svgCursor(page)).slice(0, 60));
    await shot(page, 'supporter_in_game');
    const open = await page.$('[data-cursors-open]');
    if (open) {
      await open.click();
      await page.waitForSelector('[data-cursor-panel]');
      check(await page.$eval('[data-cursor-set="moonsilver"]', (e) => e.hasAttribute('data-wearing')), 'the game’s Cursors opens the same panel');
      await page.keyboard.press('Escape');
    } else check(false, 'the game has a Cursors button');
    // not owned any more (a refund): the default is worn again, the choice kept
    await page.goto(`${base}/?play=tilly-and-the-attic-door&skipIntro&framed&cursorDemo=locked`);
    await page.waitForTimeout(3500);
    const after = await svgCursor(page);
    check(!/0d1018/i.test(after) && /e0b440/i.test(after), 'not owned (refunded): the default set is worn again');
    check(!errors.length, 'no console errors (supporter, desktop stand-in)', errors.slice(0, 3).join(' | '));
    await ctx.close();
  }
}

async function reducedMotion(browser) {
  console.log('\nReduced motion: the splash all at once');
  const { ctx, page, errors } = await newPage(browser, 1280, 800, { reducedMotion: 'reduce' });
  await page.goto(`${base}/?framed`);
  await page.waitForSelector('[data-splash]');
  await page.waitForTimeout(150);
  const st = await page.evaluate(() => ({ reveal: document.querySelector('[data-splash]').getAttribute('data-reveal'),
    go: Number(getComputedStyle(document.querySelector('[data-splash-go]')).opacity) }));
  check(st.reveal === 'done' && st.go > 0.99, 'with reduced motion, title and prompt show at once', JSON.stringify(st));
  await page.mouse.move(1200, 700); await page.waitForTimeout(600);
  const still = await page.evaluate(() => ({ px: getComputedStyle(document.querySelector('[data-splash]')).getPropertyValue('--px'),
    title: getComputedStyle(document.querySelector('[data-title-name]')).animationName }));
  check(!still.px.trim() && /^(none|)$/.test(still.title), 'with reduced motion, no parallax and no light sweep on the title', JSON.stringify(still));
  await page.mouse.click(640, 400); await page.waitForTimeout(150);
  await page.mouse.click(640, 400); await page.waitForTimeout(600);
  await page.click('[data-door="build"]');
  await page.waitForTimeout(600);
  await page.click('[data-build-tab="see"]');
  await page.waitForSelector('[data-clip-tile]');
  await page.waitForTimeout(400);
  const rm = await page.evaluate(() => ({ videos: document.querySelectorAll('[data-clip-tile] video').length, posters: document.querySelectorAll('[data-clip-tile] img[data-clip-poster]').length }));
  check(rm.videos === 0 && rm.posters > 0, 'with reduced motion, the gallery shows posters, no video', JSON.stringify(rm));
  check(!errors.length, 'no console errors (reduced motion)', errors.slice(0, 3).join(' | '));
  await ctx.close();
}

// what is sounding now: the title theme (playing, at volume) and anything else still playing
const sounding = (page) => page.evaluate(() => {
  const all = [...(window.__media || [])].filter((a) => !a.paused);
  const theme = all.find((a) => /invitation_to_adventure\.mp3$/.test(a.currentSrc || a.src));
  return { theme: !!theme, volume: theme ? Math.round(theme.volume * 100) / 100 : 0,
    others: all.filter((a) => a !== theme && a.dataset.menuAudio !== '1').map((a) => (a.currentSrc || a.src).split('/').pop()) };
});

/** Back from a game, the title theme plays again (it used to stay silent: the game's exit cut stopped it). */
async function backFromGame(browser) {
  console.log('\nBack from a game: the title theme plays again');
  const b = harnessTag(await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] }), 'menu');
  try {
    const { ctx, page, errors } = await newPage(b, 1280, 800);
    const id = 'tilly-and-the-attic-door';
    // ?skipIntro: Tilly's narrated opening (about 22 s) hides the HUD while it plays, so on a busy machine the ☰ was
    // still hidden when the test reached for it (a 30 s timeout); the room's music and bed start the same way after it
    const playTilly = async () => {
      await page.waitForFunction(() => window.__engine, null, { timeout: 20000 });
      await page.waitForTimeout(2500);
      await page.mouse.click(640, 300);   // a gesture in the game (its music and room bed start)
      await page.waitForTimeout(1500);
      await page.mouse.move(1200, 60);    // the HUD fades at rest: bring it up and wait for the ☰
      await page.locator('[data-hud-menu]').waitFor({ state: 'visible', timeout: 30000 });
    };
    // 1. the ☰ menu's Menu button
    await page.goto(`${base}/?play=${id}&skipIntro`);
    await playTilly();
    await page.click('[data-hud-menu]');
    await page.waitForTimeout(300);
    await page.locator('[data-hud-menu-panel] button', { hasText: /^Menu$/ }).click();
    await page.waitForSelector('[data-doors]', { timeout: 10000 });
    // the theme fades in over about 1 s; under load the fade's timers run late, so wait for it (up to 6 s) instead of
    // reading it at a fixed moment (a fixed 1.8 s read 0.19-0.20 on a busy machine)
    const fadedIn = async () => {
      let last;
      for (let t = 0; t < 30; t++) { last = await sounding(page); if (last.theme && last.volume > 0.2) break; await page.waitForTimeout(200); }
      return last;
    };
    await page.waitForTimeout(800);
    let s = await fadedIn();
    check(s.theme && s.volume > 0.2, 'after ☰ → Menu, the title theme plays (faded in)', JSON.stringify(s));
    check(!s.others.length, "after ☰ → Menu, none of the game's sounds play on", s.others.join(', '));
    // 2. an ending: the end screen's Main menu
    await page.goto(`${base}/?play=${id}&skipIntro`);
    await playTilly();
    await page.evaluate(() => { window.__engine.runEffects([{ type: 'game_over', result: 'win', reason: 'Test ending.' }]); window.__bump && window.__bump(); });
    const btn = page.locator('button', { hasText: /^Main menu$/ });
    await btn.waitFor({ timeout: 15000 });
    await page.waitForTimeout(1200);
    await btn.click();
    await page.waitForSelector('[data-doors]', { timeout: 10000 });
    await page.waitForTimeout(800);
    s = await fadedIn();
    check(s.theme && s.volume > 0.2, 'after an ending → Main menu, the title theme plays (faded in)', JSON.stringify(s));
    check(!s.others.length, "after an ending → Main menu, none of the game's sounds play on", s.others.join(', '));
    check(!errors.length, 'no console errors (back from a game)', errors.slice(0, 3).join(' | '));
    await ctx.close();
  } finally { await b.close(); }
}

/**
 * The dither wipe (DitherWipe.tsx): a game started from the menu, played alone, is covered by the wipe before it
 * opens, and the wipe clears off it; the way back to the menu is wiped too. Never under reduced motion (a cut).
 */
async function ditherWipe(browser) {
  console.log('\nThe dither wipe: a game started alone from the menu, and back');
  // the first card (always in view, the carousel never turned)
  const watch = () => { window.__wipes = []; new MutationObserver(() => { const w = document.querySelector('[data-dither-wipe]');
    const v = w ? w.getAttribute('data-dither-wipe') : null; if (window.__wipes[window.__wipes.length - 1] !== v) window.__wipes.push(v); })
    .observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['data-dither-wipe'] }); };
  for (const reduced of [false, true]) {
    const { ctx, page, errors } = await newPage(browser, 1280, 720, reduced ? { reducedMotion: 'reduce' } : {});
    await page.goto(`${base}/?menu`);   // the full-screen player (its ☰ menu)
    await page.click('[data-door="community"]');
    await page.waitForSelector('[data-adventure-card="follow-the-water"]');
    await page.waitForTimeout(500);
    await page.evaluate(watch);
    await page.click('[data-adventure-card="follow-the-water"] [data-play-community]');
    await page.waitForFunction(() => window.__engine, null, { timeout: 20000 });
    await page.waitForTimeout(1200);
    const opened = await page.evaluate(() => ({ wipes: window.__wipes, left: !!document.querySelector('[data-dither-wipe]') }));
    if (!reduced) check(opened.wipes.includes('cover') && opened.wipes.includes('reveal') && !opened.left, 'a game started alone opens through the dither wipe (cover, then reveal, then gone)', JSON.stringify(opened));
    else check(!opened.wipes.some(Boolean) && !opened.left, 'with reduced motion, the game opens with a cut (no wipe)', JSON.stringify(opened));
    // past the opening (Skip intro), to the ☰ menu's Menu button
    for (let k = 0; k < 60 && !(await page.isVisible('[data-hud-menu]').catch(() => false)); k++) {
      const skip = await page.$('[data-skip-intro]'); if (skip) await skip.click({ timeout: 1000 }).catch(() => {});
      await page.mouse.move(600 + (k % 2) * 40, 300);
      await page.waitForTimeout(500);
    }
    await page.evaluate(watch);
    await page.click('[data-hud-menu]');
    await page.waitForTimeout(300);
    await page.locator('[data-hud-menu-panel] button', { hasText: /^Menu$/ }).click();
    await page.waitForSelector('[data-doors]', { timeout: 10000 });
    await page.waitForTimeout(1000);
    const back = await page.evaluate(() => ({ wipes: window.__wipes, left: !!document.querySelector('[data-dither-wipe]') }));
    if (!reduced) check(back.wipes.includes('cover') && back.wipes.includes('reveal') && !back.left, 'the way back to the menu is wiped too, and the wipe clears', JSON.stringify(back));
    else check(!back.wipes.some(Boolean) && !back.left, 'with reduced motion, the way back is a cut', JSON.stringify(back));
    check(!errors.length, `no console errors (dither wipe${reduced ? ', reduced motion' : ''})`, errors.slice(0, 3).join(' | '));
    await ctx.close();
  }
}

async function reader(browser) {
  console.log('\nThe guide reader: desktop list, phone top bar, the way back');
  for (const [w, h] of [[1440, 900], [390, 844]]) {
    const { ctx, page, errors } = await newPage(browser, w, h);
    await page.goto(`${base}/?docs=agent`);
    await page.waitForSelector('[data-docs] h1', { timeout: 10000 });
    const nav = await page.$eval('[data-docs-nav]', (e) => getComputedStyle(e).display !== 'none');
    const bar = await page.$eval('[data-docs-bar]', (e) => getComputedStyle(e).display !== 'none');
    if (w > 760) check(nav && !bar, `${w} wide: the guide list sits at the side`);
    else {
      check(!nav && bar, `${w} wide: a top bar (‹ Menu and a guide picker) replaces the side list`);
      await page.selectOption('[data-docs-select]', 'schema');
      await page.waitForFunction(() => /docs=schema/.test(location.search));
      await page.waitForTimeout(600);
      check(/Schema|Reference/i.test(await page.$eval('[data-docs] h1', (e) => e.textContent)), 'the picker opens another guide');
      check(await overflow(page) <= 0, 'no sideways scroll in the reader', `${await overflow(page)} px`);
      await shot(page, 'p390_04_reader');
      await page.click('[data-docs-menu]');
      await page.waitForSelector('[data-doors]');
      await page.waitForTimeout(500);
      check(!(await page.$('[data-splash]')), '‹ Menu goes to the menu without the splash');
    }
    check(!errors.length, `no console errors (reader, ${w})`, errors.slice(0, 3).join(' | '));
    await ctx.close();
  }
  // every gallery tile's schema link lands on a heading in the reader
  {
    const { ctx, page } = await newPage(browser, 1440, 900);
    const index = await fetch(`${base}/menu/clips/index.json`).then((r) => r.json()).catch(() => ({ tiles: [] }));
    await page.goto(`${base}/?docs=schema`);
    await page.waitForSelector('[data-docs] h1', { timeout: 10000 });
    const ids = new Set(await page.$$eval('[data-docs] [id]', (els) => els.map((e) => e.id)));
    const missing = [...new Set(index.tiles.map((t) => t.doc).filter(Boolean))].filter((d) => !ids.has(d));
    check(index.tiles.length > 0 && missing.length === 0, 'every gallery tile\'s schema link lands on a heading in the reader', missing.join(', '));
    await ctx.close();
  }
  const raw = await fetch(`${base}/guide/AGENT_GUIDE.md`).then((r) => r.text()).catch(() => '');
  check(/Adventure Builder/.test(raw), 'an agent can fetch the agent guide raw (/guide/AGENT_GUIDE.md)');
}

(async () => {
  const browser = harnessTag(await chromium.launch(), 'menu');
  try {
    await desktop(browser);
    await footExtras(browser);
    for (const w of [390, 360]) await phone(browser, w);
    if (built) console.log('\n(?lobbyDemo is dev-server only: skipped with --built)'); else await lobbyDemo(browser);
    if (built) console.log('\n(?cursorDemo, the Supporter Pack section, is dev-server only: skipped with --built)'); else await supporter(browser);
    await reducedMotion(browser);
    await reader(browser);
    await ditherWipe(browser);
    await backFromGame(browser);
  } finally { await browser.close(); }
  console.log(`\n${passes} passed, ${fails.length} failed`);
  if (fails.length) { console.log(fails.map((f) => `  - ${f}`).join('\n')); process.exit(1); }
})().catch((e) => { console.error(e); process.exit(1); });
