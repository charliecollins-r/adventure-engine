#!/usr/bin/env node
// The Steam Workshop browse panel (docs/STEAM.md → "The browse panel") in the browser, with a stand-in for the desktop
// app's bridge (window.adventureSteam's Workshop functions, as desktop/preload.cjs exposes them). The stand-in has a
// catalog of 56 items (the shipped adventures' covers as their previews, sent as data: URLs as the app sends them, and
// one item whose words are hostile markup), pages of 50, a tag filter, and a subscription that "downloads" over about
// two seconds. The steps:
//   1. the Play page's Workshop tile opens the panel: Most popular first, cards with the Workshop badge and previews;
//   2. a stranger's markup shows as text, never as HTML;
//   3. Newest, then a tag chip narrows the list; Next goes to page 2;
//   4. Subscribe → Subscribed / Downloading n% → Play, and the item joins the Play page's row; Play opens the game;
//   5. Esc closes the panel and gives focus back to the tile; the Subscribed tab lists the item;
//   6. at 844x390 (a landscape phone) the panel fits: controls on one line, cards scroll;
//   7. with no bridge (a plain browser on the dev server), the Workshop preview stands in: the Tinker in the panel,
//      Subscribe → Downloading → ▶ Play into its first room from its real folder; with --built (the public site's
//      build, no preview) the tile says the Workshop is in the desktop app.
// Builders' words are hostile (docs/STEAM.md → Untrusted builders): one catalog item carries every hostile fixture in
// its title, description and tags, and the subscribed item's adventure.json carries them in its title, tagline,
// credits, every thing's name and the lines it says. They must show as text on the panel's card, the Play page's card,
// About, the hover name, a subtitle, a dialogue and the end card, and nothing may run: any dialog, window.__pwned, an
// element the markup would make (img[src=x], svg, an iframe, a script) or a page error fails the check.
// SHOTS=<dir> saves screenshots of the panel (desktop and phone).
//
//   node tools/playthrough/workshop-browse.cjs [--base http://localhost:5173] [--built]
//
// Needs the dev server (cd client && npm run dev). Exits 1 on the first step that doesn't happen.
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const { harnessTag } = require('./common.cjs');

const argv = process.argv.slice(2);
if (argv.includes('-h') || argv.includes('--help')) { console.log('usage: node tools/playthrough/workshop-browse.cjs [--base url]'); process.exit(0); }
const at = argv.indexOf('--base');
const base = (at >= 0 ? argv[at + 1] : process.env.PLAYTHROUGH_BASE || 'http://localhost:5173').replace(/\/$/, '');
const shots = process.env.SHOTS || null;
const built = argv.includes('--built'); // the public site's build: the preview too, since Dec 28 2026 (kept for the old flag)
if (shots) fs.mkdirSync(shots, { recursive: true });
const repo = path.resolve(__dirname, '..', '..');
const HOSTILE = ['<img src=x onerror="window.__pwned=1;alert(1)">', '<script>window.__pwned=1;alert(1)</script>', 'javascript:alert(1)',
  '"><svg onload="window.__pwned=1;alert(1)">', "{{constructor.constructor('window.__pwned=1;alert(1)')()}}", '\u202Eevil\u200B', '<iframe src="javascript:alert(1)">'];
const H = HOSTILE.join(' ');

/** Nothing a builder's markup could make, and nothing ran. */
const inert = (p) => p.evaluate(() => {
  const bad = [...document.querySelectorAll('img[src="x"], iframe, svg[onload], [onerror], [onload], script:not([type="module"]):not([src])')]
    .filter((e) => !(e.tagName === 'SCRIPT' && !e.textContent.includes('__pwned')));
  return { pwned: !!window.__pwned, bad: bad.map((e) => e.outerHTML.slice(0, 80)) };
});
const assertInert = async (p, where) => { const r = await inert(p); if (r.pwned || r.bad.length) throw new Error(`${where}: ${JSON.stringify(r)}`); };

async function until(what, fn, ms = 15000) {
  const end = Date.now() + ms;
  for (;;) {
    let v; try { v = await fn(); } catch { v = null; }
    if (v) return v;
    if (Date.now() > end) throw new Error(`timed out: ${what}`);
    await new Promise((r) => setTimeout(r, 150));
  }
}

/** The shipped adventures' covers as data: URLs (what the app hands the page for a preview). */
function covers() {
  const ids = JSON.parse(fs.readFileSync(path.join(repo, 'adventures/manifest.json'), 'utf8'));
  const out = [];
  for (const id of ids) {
    try {
      const s = JSON.parse(fs.readFileSync(path.join(repo, 'adventures', id, 'adventure.json'), 'utf8'));
      const c = s.metadata && s.metadata.cover;
      if (typeof c !== 'string' || !c.endsWith('.webp')) continue;
      const buf = fs.readFileSync(path.join(repo, 'adventures', id, c));
      out.push({ id, title: s.metadata.title, tagline: s.metadata.tagline || '', url: `data:image/webp;base64,${buf.toString('base64')}` });
    } catch { /* skip */ }
  }
  return out;
}

/** A copy of a shipped adventure as a hostile builder might make it: every fixture in its words and names. */
function hostileCopy(original, id) {
  const s = JSON.parse(JSON.stringify(original));
  s.metadata = { ...s.metadata, id, title: `${HOSTILE[0]} Title`, tagline: H, credits: HOSTILE.map((x) => ({ role: x, name: x })), showcase: undefined, highlight: undefined };
  const things = [...(Array.isArray(s.objects) ? s.objects : Object.values(s.objects || {})), ...s.views.flatMap((v) => v.objects || [])];
  for (const o of things) if (o && typeof o === 'object') o.name = `${HOSTILE[3]} ${o.id}`;
  return s;
}

/** The stand-in bridge, installed before the page loads. */
function fakeBridge({ pics, hostile, subscribed = [] }) {
  const TAGS = ['Pixel art', 'Painterly', 'Cozy', 'Fairy tale', 'Mystery', 'Sci-fi horror', 'Survival', 'Prison break', 'One-room escape', 'Fair deaths', 'No deaths', 'Fully voiced'];
  const catalog = [];
  for (let i = 0; i < 56; i++) {
    const p = pics[i % pics.length];
    catalog.push({
      item: String(70000 + i), title: i < pics.length ? p.title : `${p.title} (fan remix ${i})`, description: p.tagline,
      tags: [TAGS[i % 3 === 0 ? 0 : 1], TAGS[2 + (i % 5)]], preview: true, subscribers: 5000 - i * 37, upvotes: 50 + i, downvotes: i % 9, updated: 1766000000 + i * 86400,
      pic: p.url,
    });
  }
  catalog[3].title = `${hostile[0]}Hostile`;
  catalog[3].description = hostile.join(' ');
  catalog[3].tags = [hostile[3].slice(0, 24), hostile[5]];
  const subs = new Map(subscribed.map((x) => [x, 0])); // item → when subscribed
  window.__browseCalls = [];
  const strip = ({ pic, ...rest }) => rest;
  const state = (item) => {
    const t = subs.get(item);
    if (t === undefined) return null;
    const p = (Date.now() - t) / 2000;
    return p >= 1 ? { item, id: `ws-${item}`, state: 'installed', title: catalog.find((x) => x.item === item).title }
      : p > 0.2 ? { item, id: `ws-${item}`, state: 'downloading', progress: Math.round(p * 100) / 100 } : { item, id: `ws-${item}`, state: 'queued' };
  };
  window.adventureSteam = {
    available: async () => ({ ok: false, reason: 'a stand-in bridge (no Steam)' }),
    onJoinRequest: () => () => {}, onMessage: () => () => {}, onMembers: () => () => {},
    workshopList: async () => ({ ok: true, items: [...subs.keys()].map(state) }),
    workshopUnsubscribe: async () => false,
    workshopOpen: async (item, how) => { window.__opened = [item, how]; return true; },
    workshopBrowse: async (q) => {
      window.__browseCalls.push(q);
      await new Promise((r) => setTimeout(r, 120));
      let list = q.sort === 'subscribed' ? catalog.filter((x) => subs.has(x.item)) : catalog.slice();
      if (q.sort === 'newest') list.sort((a, b) => b.updated - a.updated);
      if (q.sort === 'trending') list.sort((a, b) => b.upvotes - a.upvotes);
      for (const t of q.tags || []) list = list.filter((x) => x.tags.includes(t));
      const page = q.page || 1;
      return { ok: true, sort: q.sort, tags: q.tags || [], page, pages: Math.max(1, Math.ceil(list.length / 50)), total: list.length,
        items: list.slice((page - 1) * 50, page * 50).map(strip), tagList: TAGS };
    },
    workshopSubscribe: async (item) => { if (!catalog.some((x) => x.item === item)) return { ok: false, reason: 'not-listed' }; if (!subs.has(item)) subs.set(item, Date.now()); return { ok: true }; },
    workshopPreview: async (item) => { await new Promise((r) => setTimeout(r, 30)); const x = catalog.find((y) => y.item === item); return x ? x.pic : null; },
  };
}

(async () => {
  const pics = covers();
  if (!pics.length) throw new Error('no covers found');
  const browser = harnessTag(await chromium.launch(), 'workshop-browse');
  let ok = true;
  const errors = [];
  const step = async (name, fn) => {
    try { await fn(); console.log(`  ok  ${name}`); } catch (e) { ok = false; console.log(`  FAIL ${name}: ${e.message}`); throw e; }
  };
  try {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    // the subscribed item is served as the app serves a checked folder: a copy of a shipped adventure as ws-<item>
    const original = JSON.parse(fs.readFileSync(path.join(repo, 'adventures', pics[0].id, 'adventure.json'), 'utf8'));
    await ctx.route(/\/adventures\/ws-(\d+)\/(.*)$/, async (route) => {
      const m = /\/adventures\/ws-(\d+)\/([^?#]*)/.exec(route.request().url());
      if (m[2] === 'adventure.json') return route.fulfill({ contentType: 'application/json', body: JSON.stringify(hostileCopy(original, `ws-${m[1]}`)) });
      return route.continue({ url: `${base}/adventures/${pics[0].id}/${m[2]}` });
    });
    const page = await ctx.newPage();
    page.on('pageerror', (e) => errors.push(e.message));
    page.on('dialog', (d) => { errors.push(`a dialog opened: ${d.message()}`); d.dismiss().catch(() => {}); });
    await page.addInitScript(fakeBridge, { pics, hostile: HOSTILE });
    await page.goto(`${base}/?framed&menu`);
    const panel = '[data-workshop-browser]';

    await step('the Workshop tile opens the browse panel, Most popular first', async () => {
      await page.click('[data-door="community"]');
      await until('the tile is live', () => page.$eval('[data-workshop-card]', (e) => e.getAttribute('data-workshop-card') === 'ready'));
      // Steam answering: the tile's thumbnails are the first Most popular items' previews, as the app hands them over
      await until('the tile\'s thumbnails', () => page.$$eval('[data-workshop-card] [data-workshop-thumb]', (els) => els.length === 9
        && els.every((e) => e.style.backgroundImage.startsWith('url("data:image/'))));
      await page.click('[data-workshop-browse]');
      await until('the panel', () => page.$(panel));
      await until('cards', () => page.$$eval(`${panel} [data-browse-item]`, (els) => els.length === 50));
      const sel = await page.$eval(`${panel} [role="tab"][aria-selected="true"]`, (e) => e.getAttribute('data-browse-sort'));
      if (sel !== 'popular') throw new Error(`selected tab ${sel}`);
      const badges = await page.$$eval(`${panel} [data-card-workshop]`, (els) => els.length);
      if (badges !== 50) throw new Error(`${badges} Workshop badges`);
      const focused = await page.evaluate(() => document.activeElement?.getAttribute('data-browse-sort'));
      if (focused !== 'popular') throw new Error(`focus on ${focused}`);
    });
    await step('previews come in as the cards are shown', () => until('a preview', () => page.$eval(`${panel} [data-browse-item="70000"] [data-card-art]`, (e) => e.style.backgroundImage.startsWith('url("data:image/webp;base64,'))));
    if (shots) { await page.waitForTimeout(400); await page.screenshot({ path: path.join(shots, 'workshop-browse-desktop.png') }); }

    await step('a stranger’s markup shows as text, never as HTML (panel card and About)', async () => {
      const card = `${panel} [data-browse-item="70003"]`;
      const t = await page.$eval(`${card} .ae-card-name`, (e) => e.textContent);
      if (!t.includes('<img src=x')) throw new Error(`title "${t}"`);
      await page.click(`${card} [data-made-toggle]`);
      const about = await page.$eval(card, (e) => e.textContent);
      if (!about.includes('<script>window.__pwned') || !about.includes('{{constructor.constructor')) throw new Error(`About: ${about.slice(0, 200)}`);
      await assertInert(page, 'the browse panel');
      await page.keyboard.press('Escape');
    });

    await step('Newest, a tag chip and Next page', async () => {
      await page.click(`${panel} [data-browse-sort="newest"]`);
      await until('newest asked', () => page.evaluate(() => window.__browseCalls.some((q) => q.sort === 'newest')));
      await until('newest first', () => page.$eval(`${panel} [data-browse-item]`, (e) => e.getAttribute('data-browse-item') === '70055'));
      if (!(await page.$(`${panel} [data-browse-pager]`))) throw new Error('no pager for 56 items');
      await page.click(`${panel} [data-browse-next]`);
      await until('page 2', () => page.$eval(`${panel} [data-browse-page]`, (e) => e.textContent === 'Page 2 of 2'));
      await until('six on page 2', () => page.$$eval(`${panel} [data-browse-item]`, (els) => els.length === 6));
      await page.click(`${panel} [data-browse-tag="Cozy"]`);
      await until('cozy only', async () => {
        const q = await page.evaluate(() => window.__browseCalls[window.__browseCalls.length - 1]);
        return q.page === 1 && JSON.stringify(q.tags) === '["Cozy"]' && (await page.$eval(`${panel} [data-browse-tag="Cozy"]`, (e) => e.getAttribute('aria-pressed'))) === 'true';
      });
      await until('the pager is gone', async () => !(await page.$(`${panel} [data-browse-pager]`)) && (await page.$$eval(`${panel} [data-browse-item]`, (els) => els.length)) > 0);
      await page.click(`${panel} [data-browse-clear]`);
      await page.click(`${panel} [data-browse-sort="popular"]`);
      await until('popular again', () => page.$eval(`${panel} [data-browse-item]`, (e) => e.getAttribute('data-browse-item') === '70000'));
    });

    await step('Subscribe → downloading → Play, and the item joins the row', async () => {
      const card = `${panel} [data-browse-item="70001"]`;
      await page.click(`${card} [data-play-community]`);
      await until('downloading', () => page.$eval(card, (e) => ['queued', 'downloading'].includes(e.getAttribute('data-browse-state'))), 5000);
      await until('a download bar', () => page.$(`${card} [data-card-download]`), 5000);
      await until('installed', () => page.$eval(card, (e) => e.getAttribute('data-browse-state') === 'installed'), 8000);
      const label = await page.$eval(`${card} [data-play-community]`, (e) => e.textContent);
      if (!label.includes('Play')) throw new Error(`button says ${label}`);
      await until('it joins the row', () => page.$('[data-adventure-grid] [data-adventure-card="ws-70001"]'), 8000);
    });

    await step('About offers Open in Steam, which opens the item in the overlay', async () => {
      await page.click(`${panel} [data-browse-item="70002"] [data-made-toggle]`);
      await page.click(`${panel} [data-browse-item="70002"] [data-workshop-page]`);
      await until('opened', () => page.evaluate(() => JSON.stringify(window.__opened) === '["70002","overlay"]'), 3000);
      const stats = await page.$eval(`${panel} [data-browse-item="70002"] [data-workshop-stats]`, (e) => e.textContent);
      if (!/subscribers · \d+% liked · updated/.test(stats)) throw new Error(`stats "${stats}"`);
      if (await page.$(`${panel} [data-browse-item="70002"] [data-workshop-unsubscribe]`)) throw new Error('Unsubscribe on an item not subscribed');
      await page.keyboard.press('Escape'); // closes the About first
      if (!(await page.$(panel))) throw new Error('Esc in About closed the whole panel');
    });

    await step('the Subscribed tab lists it; Esc closes the panel and focus goes back to the tile', async () => {
      await page.click(`${panel} [data-browse-sort="subscribed"]`);
      await until('only it', () => page.$$eval(`${panel} [data-browse-item]`, (els) => els.map((e) => e.getAttribute('data-browse-item')).join() === '70001'));
      if (await page.$(`${panel} [data-browse-tag]`)) throw new Error('tags shown on the Subscribed tab');
      await page.keyboard.press('Escape');
      await until('closed', async () => !(await page.$(panel)), 3000);
      const f = await page.evaluate(() => document.activeElement?.hasAttribute('data-workshop-browse'));
      if (!f) throw new Error('focus did not come back to the tile');
    });

    await step('the Play page’s card and About show the package’s hostile words as text', async () => {
      const row = '[data-adventure-grid] [data-adventure-card="ws-70001"]';
      await until('its title from the package', () => page.$eval(row, (e) => e.textContent.includes('<img src=x onerror=')), 10000);
      await page.$eval(`${row} [data-made-toggle]`, (e) => e.click()); // the row may have turned it out of view
      await until('About with the credits', () => page.evaluate(() => document.body.textContent.includes('<iframe src="javascript:alert(1)">')), 5000);
      await assertInert(page, 'the Play page');
      await page.$eval(`${row} [data-made-toggle]`, (e) => e.click()); // About closed again
    });

    await step('Play from the panel opens the game', async () => {
      await page.click('[data-workshop-browse]');
      await until('cards', () => page.$(`${panel} [data-browse-item="70001"][data-browse-state="installed"]`));
      await page.click(`${panel} [data-browse-item="70001"] [data-play-community]`);
      await until('the game', async () => !(await page.$(panel)) && !(await page.$('[data-menu-page="community"]')), 15000);
    });

    // the same item opened straight into its first room (?play=…&skipIntro), on a fresh page
    const game = await ctx.newPage();
    game.on('pageerror', (e) => errors.push(e.message));
    game.on('dialog', (d) => { errors.push(`a dialog opened: ${d.message()}`); d.dismiss().catch(() => {}); });
    await game.addInitScript(fakeBridge, { pics, hostile: HOSTILE, subscribed: ['70001'] });
    await game.goto(`${base}/?play=ws-70001&skipIntro&framed&noPatrols`);
    await step('in the game, hostile names and lines show as text: hover name, subtitle, dialogue, end card', async () => {
      const page = game;
      await until('the engine', () => page.evaluate(() => !!(window.__engine && window.__engine.getCurrentView())), 20000);
      await page.waitForTimeout(2500);
      const hovered = await until('a hover name', async () => {
        const ids = await page.$$eval('[data-object-id]', (els) => els.filter((e) => { const r = e.getBoundingClientRect(); return r.width > 4 && r.height > 4; }).map((e) => e.getAttribute('data-object-id')));
        for (const id of ids.slice(0, 6)) {
          await page.hover(`[data-object-id="${id}"]`, { force: true, timeout: 2000 }).catch(() => {});
          await page.waitForTimeout(350);
          const t = await page.$eval('[data-hover-name]', (e) => e.textContent).catch(() => '');
          if (t && t.includes('<svg onload')) return t;
        }
        return null;
      }, 20000);
      if (!hovered.includes('"><svg onload=')) throw new Error(`hover "${hovered}"`);
      await page.evaluate((h) => { window.__engine.runEffects([{ type: 'message', text: h }]); window.__bump && window.__bump(); }, H);
      await until('the subtitle', () => page.evaluate(() => document.body.textContent.includes('<iframe src="javascript:alert(1)">')), 8000);
      await assertInert(page, 'a subtitle');
      await page.evaluate((h) => { window.__engine.runEffects([{ type: 'show_dialogue', speaker: h[0], prompt: h[1], choices: h.map((x) => ({ label: x, then: [{ type: 'message', text: x }] })) }]); window.__bump && window.__bump(); }, HOSTILE);
      await until('the dialogue', () => page.evaluate(() => document.body.textContent.includes("{{constructor.constructor('window.__pwned=1;alert(1)')()}}")), 8000);
      await assertInert(page, 'a dialogue');
      await page.evaluate((h) => { window.__engine.runEffects([{ type: 'game_over', result: 'win', title: h[3], reason: h.join(' ') }]); window.__bump && window.__bump(); }, HOSTILE);
      await until('the end card', () => page.evaluate(() => document.body.textContent.includes('"><svg onload="window.__pwned=1;alert(1)">')), 15000);
      await page.waitForTimeout(800);
      await assertInert(page, 'the end card');
      if (shots) await page.screenshot({ path: path.join(shots, 'workshop-hostile-endcard.png') });
    });

    // a landscape phone
    const phone = await browser.newContext({ viewport: { width: 844, height: 390 }, hasTouch: true });
    const pp = await phone.newPage();
    pp.on('pageerror', (e) => errors.push(e.message));
    await pp.addInitScript(fakeBridge, { pics, hostile: HOSTILE });
    await pp.goto(`${base}/?framed&menu`);
    await step('at 844x390 the panel fits: one line of controls, cards scroll', async () => {
      await pp.click('[data-door="community"]');
      await until('the tile is live', () => pp.$eval('[data-workshop-card]', (e) => e.getAttribute('data-workshop-card') === 'ready'));
      await pp.click('[data-workshop-browse]');
      await until('cards', () => pp.$$eval(`${panel} [data-browse-item]`, (els) => els.length === 50));
      await until('a preview', () => pp.$eval(`${panel} [data-browse-item="70000"] [data-card-art]`, (e) => e.style.backgroundImage.startsWith('url("data:')));
      const m = await pp.evaluate(() => {
        const box = document.querySelector('.ae-wsb-box').getBoundingClientRect();
        const ctr = document.querySelector('.ae-wsb-controls').getBoundingClientRect();
        const body = document.querySelector('.ae-wsb-body');
        const card = document.querySelector('[data-browse-item]').getBoundingClientRect();
        return { boxH: box.height, ctrH: ctr.height, scrolls: body.scrollHeight > body.clientHeight, bodyH: body.clientHeight, cardH: card.height, docW: document.documentElement.scrollWidth };
      });
      if (m.boxH > 390 || m.ctrH > 50 || !m.scrolls || m.bodyH < 150 || m.docW > 844) throw new Error(JSON.stringify(m));
      if (shots) { await pp.waitForTimeout(400); await pp.screenshot({ path: path.join(shots, 'workshop-browse-phone.png') }); }
    });

    // a plain browser: no bridge. On the dev server the Workshop preview stands in (client/src/workshopPreview.ts): its
    // catalog of ten, the Tinker played from its real folder and nine coming soon; the public site (--built) shows it too since Dec 28 2026.
    const plain = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const bp = await plain.newPage();
    bp.on('pageerror', (e) => errors.push(e.message));
    bp.on('dialog', (d) => { errors.push(`a dialog opened: ${d.message()}`); d.dismiss().catch(() => {}); });
    await bp.goto(`${base}/?framed&menu`);
    {
      const TINKER = '9000000001';
      const card = `${panel} [data-browse-item="${TINKER}"]`;
      // the coming-soon items have no pictures until each has its opening (owner, Dec 29 2026): the tile shows the Tinker's alone
      await step('with no bridge, the Workshop tile shows the covers the catalog has: the Tinker\'s alone', async () => {
        await bp.click('[data-door="community"]');
        await until('preview tile', () => bp.$eval('[data-workshop-card]', (e) => e.getAttribute('data-workshop-card') === 'preview'));
        await until('one thumbnail', () => bp.$$eval('[data-workshop-card] [data-workshop-thumb]', (els) => els.length === 1
          && els.every((e) => e.style.backgroundImage.startsWith('url("data:image/webp;base64,'))));
        const marks = await bp.$$eval('[data-workshop-card] [data-workshop-thumb]', (els) => els.map((e) => e.getAttribute('data-workshop-thumb')));
        if (marks.join() !== '') throw new Error(`thumbnail marks ${marks}`);
        if (!(await bp.$('[data-workshop-tile] [data-load-file]'))) throw new Error('no Load an adventure file under the Workshop tile');
        if (await bp.$('[data-adventure-grid] [data-adventure-card^="ws-900000000"]:not([data-adventure-card="ws-${TINKER}"])')) throw new Error('a coming-soon item on the Play row');
        if (shots) await bp.screenshot({ path: path.join(shots, 'workshop-preview-tile.png') });
      });
      await step('with no bridge, the Workshop preview lists the Tinker, then nine coming soon that can\'t be pressed', async () => {
        if (await bp.$('[data-adventure-grid] [data-adventure-card^="ws-"]')) throw new Error('a Workshop card on the row before subscribing');
        await bp.click('[data-workshop-browse]');
        await until('the panel', () => bp.$(panel));
        await until('the Tinker', () => bp.$(card));
        const order = await bp.$$eval(`${panel} [data-browse-item]`, (els) => els.map((e) => e.getAttribute('data-browse-item')));
        if (order.length !== 10 || order[0] !== TINKER) throw new Error(`items ${order}`);
        const soon = await bp.$$eval(`${panel} [data-browse-item]`, (els) => els.map((e) => {
          const btn = e.querySelector('[data-play-community]');
          return { ribbon: e.querySelector('[data-card-construction] .ae-uc-band')?.textContent ?? '', btn: btn?.textContent, off: !!btn?.disabled };
        }));
        if (soon[0].ribbon || soon[0].off) throw new Error(`the Tinker marked ${JSON.stringify(soon[0])}`);
        for (const x of soon.slice(1)) if (x.ribbon !== 'Coming soon' || x.btn !== 'Coming soon' || !x.off) throw new Error(`a coming-soon card ${JSON.stringify(x)}`);
        const names = await bp.$$eval(`${panel} [data-browse-item] .ae-card-name`, (els) => els.map((e) => e.textContent));
        if (names.some((x) => /Big as It|Millpond|Wren/.test(x))) throw new Error(`names ${names}`);
        await bp.click(`${panel} [data-browse-item="9000000002"] [data-play-community]`, { force: true }).catch(() => {});
        await bp.waitForTimeout(400);
        if ((await bp.$eval(`${panel} [data-browse-item="9000000002"]`, (e) => e.getAttribute('data-browse-state'))) !== 'soon') throw new Error('a coming-soon card changed on a click');
        const title = await bp.$eval(`${card} .ae-card-name`, (e) => e.textContent);
        if (!/Tinker/.test(title)) throw new Error(`title "${title}"`);
        if (!(await bp.$(`${panel} [data-browse-preview]`))) throw new Error('the header does not say it is a preview');
        if (await bp.$(`${panel} [data-browse-steam]`)) throw new Error('Open in Steam in the preview');
        if (!(await bp.$(`${card} [data-card-workshop]`))) throw new Error('no Workshop badge');
        await until('its cover', () => bp.$eval(`${card} [data-card-art]`, (e) => e.style.backgroundImage.startsWith('url("data:image/webp;base64,')));
        await bp.click(`${card} [data-made-toggle]`);
        if (await bp.$(`${card} [data-workshop-stats]`)) throw new Error('numbers shown for the preview item');
        await bp.keyboard.press('Escape');
        await bp.click(`${panel} [data-browse-tag="Fairy tale"]`);
        await until('the Fairy tale chip narrows to the Tinker and the Cartographer', async () => (await bp.$$eval(`${panel} [data-browse-item]`, (els) => els.map((e) => e.getAttribute('data-browse-item')))).join(',') === `${TINKER},9000000006`);
        await bp.click(`${panel} [data-browse-clear]`);
        await assertInert(bp, 'the preview panel');
        if (shots) { await bp.waitForTimeout(400); await bp.screenshot({ path: path.join(shots, 'workshop-preview-tinker.png') }); }
      });
      await step('Subscribe → Downloading → ▶ Play; it joins the row with the Workshop badge', async () => {
        await bp.click(`${card} [data-play-community]`);
        await until('downloading', () => bp.$eval(card, (e) => e.getAttribute('data-browse-state') === 'downloading'), 5000);
        await until('installed', () => bp.$eval(card, (e) => e.getAttribute('data-browse-state') === 'installed'), 10000);
        const label = await bp.$eval(`${card} [data-play-community]`, (e) => e.textContent);
        if (!label.includes('Play')) throw new Error(`button says ${label}`);
        await until('it joins the row', () => bp.$(`[data-adventure-grid] [data-adventure-card="ws-${TINKER}"] [data-card-workshop]`), 10000);
        if (shots) await bp.screenshot({ path: path.join(shots, 'workshop-preview-subscribed.png') });
      });
      await step('▶ Play opens the real adventure as the Workshop item, to its first room', async () => {
        await bp.click(`${card} [data-play-community]`);
        await until('the game', async () => !(await bp.$(panel)) && !(await bp.$('[data-menu-page="community"]')), 15000);
        const got = await until('the first room', () => bp.evaluate(() => {
          const e = window.__engine; const v = e && e.getCurrentView();
          return v && e.adventure && e.adventure.metadata ? { view: v.id, id: e.adventure.metadata.id } : null;
        }), 30000);
        if (got.id !== `ws-${TINKER}`) throw new Error(`playing as ${got.id}`);
        await until('its own pictures', () => bp.evaluate(() => performance.getEntriesByType('resource').some((r) => r.name.includes('/adventures/the-tinker-and-the-stolen-tick/backgrounds/'))), 30000);
        // past the opening, into the first room
        await until('the opening', () => bp.$('[data-intro-cinematic] [data-skip-intro]'), 15000);
        await bp.click('[data-intro-cinematic] [data-skip-intro]');
        await until('the opening gone', async () => !(await bp.$('[data-intro-cinematic]')), 15000);
        await until('the room drawn', () => bp.evaluate(() => [...document.querySelectorAll('img, [style*="background-image"]')]
          .some((e) => (e.currentSrc || e.src || e.style.backgroundImage || '').includes('/adventures/the-tinker-and-the-stolen-tick/backgrounds/'))), 20000);
        await bp.waitForTimeout(4000);
        if (shots) await bp.screenshot({ path: path.join(shots, 'workshop-preview-playing.png') });
        await assertInert(bp, 'the preview game');
      });
    }
    await assertInert(page, 'the end').catch((e) => { errors.push(e.message); });
    await assertInert(game, 'the game').catch((e) => { errors.push(e.message); });
    const real = errors.filter((e) => !/fontsource|woff2|Failed to fetch dynamically/i.test(e));
    if (real.length) { ok = false; console.log(`  FAIL page errors: ${real.slice(0, 3).join(' | ')}`); }
  } catch { ok = false; } finally {
    await browser.close();
  }
  console.log(ok ? 'workshop-browse: all good' : 'workshop-browse: FAILED');
  process.exit(ok ? 0 : 1);
})();
