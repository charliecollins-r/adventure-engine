/**
 * Desktop smoke test: launches the real Electron app (xvfb-run on a headless Linux box) and checks that
 *  1. the splash and menu load from app://game with no failed requests,
 *  2. a showcase plays (?play=tilly-and-the-attic-door: the room painting draws),
 *  3. a local adventure folder dropped into the adventures folder is in the menu's manifest and plays,
 *  4. the Workshop (a stand-in folder, ADVENTURE_WORKSHOP_FAKE): browsing it through the bridge and the panel (previews
 *     as data: URLs, subscribing only to a listed item); a good item is listed as ws-<item>, served with its
 *     id pinned and a sandboxing CSP, shows a card with a Workshop badge, and plays; an item holding a script is
 *     refused; files of other types are never served,
 *  5. the store (store.cjs, ADVENTURE_STEAM_FAKE_DLC standing in for Steam): no Supporter Pack banner on the Play page
 *     (SUPPORTER_BANNER_ON is off for early demos), the Cursors panel before and after buying, and the set worn in a game; with no stand-in and no Steam nothing is owned.
 * Run: npm run smoke   (exit 1 on a failure)
 */
const { _electron: electron } = require('playwright');
const path = require('node:path');
const fs = require('node:fs');
const os = require('node:os');

const repo = path.resolve(__dirname, '..', '..');
const LOCAL_ID = 'snowbound-observatory';
let failed = 0;
const check = (ok, what) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${what}`); if (!ok) failed++; };

function adventuresDir() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'adventures-'));
  const src = path.join(repo, '.claude/skills/adventure-builder/examples', LOCAL_ID, 'adventure.json');
  fs.mkdirSync(path.join(dir, LOCAL_ID));
  fs.copyFileSync(src, path.join(dir, LOCAL_ID, 'adventure.json'));
  fs.mkdirSync(path.join(dir, 'not-an-adventure')); // no adventure.json: must stay out of the menu
  fs.mkdirSync(path.join(dir, 'older-observatory')); // made before the rename: scenario.json, still played
  fs.copyFileSync(src, path.join(dir, 'older-observatory', 'scenario.json'));
  fs.writeFileSync(path.join(dir, LOCAL_ID, 'page.html'), '<script>alert(1)</script>'); // never served
  return dir;
}

/** A stand-in Steam Workshop: item 4242 a good adventure, item 6666 one that holds a script, 5555 not subscribed. */
function workshopDir() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'workshop-'));
  const src = path.join(repo, '.claude/skills/adventure-builder/examples', LOCAL_ID, 'adventure.json');
  for (const id of ['4242', '6666']) {
    fs.mkdirSync(path.join(dir, id));
    const s = JSON.parse(fs.readFileSync(src, 'utf8'));
    s.metadata.title = id === '4242' ? 'Workshop Observatory' : 'Bad Item';
    s.metadata.id = 'tilly-and-the-attic-door';
    s.metadata.showcase = true;
    if (id === '4242') {
      s.metadata.tagline = '\u202Eevil\u200B <img src=x onerror="alert(1)">'; // a builder's words are hostile: cleaned, then shown as text
      // a cover, which the stand-in Workshop also offers as the item's preview in the browse panel
      s.metadata.cover = 'covers/c.png';
      fs.mkdirSync(path.join(dir, id, 'covers'));
      fs.writeFileSync(path.join(dir, id, 'covers', 'c.png'), Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==', 'base64'));
    }
    fs.writeFileSync(path.join(dir, id, 'adventure.json'), JSON.stringify(s));
  }
  fs.writeFileSync(path.join(dir, '6666', 'evil.js'), 'alert(1)');
  // 5555 is on the stand-in Workshop, not subscribed: only a lobby's host may name it (milestone 8)
  fs.mkdirSync(path.join(dir, 'available', '5555'), { recursive: true });
  fs.copyFileSync(src, path.join(dir, 'available', '5555', 'adventure.json'));
  return dir;
}
const WORKSHOP = workshopDir();

// One profile folder for this run's launches: a restart must keep localStorage, and no other run may share it.
const userData = fs.mkdtempSync(path.join(os.tmpdir(), 'adventure-profile-'));

async function launch(dir, query, extraEnv = {}) {
  const app = await electron.launch({
    executablePath: require('electron'),
    args: [path.join(__dirname, '..'), '--no-sandbox'],
    env: { ...process.env, ADVENTURE_DIR: dir, ADVENTURE_QUERY: query || '', ADVENTURE_USER_DATA: userData, ADVENTURE_WORKSHOP_FAKE: WORKSHOP, ADVENTURE_STEAM: '0', ADVENTURE_STEAM_FAKE_DLC: '', ...extraEnv },
  });
  const page = await app.firstWindow();
  const bad = [];
  const aborted = new Set();
  page.on('response', (r) => { if (r.status() >= 400 && !r.url().includes('..%2F')) bad.push(`${r.status()} ${r.url()}`); });
  page.on('requestfailed', (r) => { const why = r.failure()?.errorText || ''; if (/ERR_ABORTED/.test(why)) aborted.add(r.url()); else bad.push(`failed ${r.url()} ${why}`); });
  page.on('pageerror', (e) => bad.push(`error ${e.message}`));
  // the Content-Security-Policy (main.cjs) must not block anything the game loads
  page.on('console', (m) => { if (/Content Security Policy/i.test(m.text())) bad.push(`csp ${m.text()}`); });
  // Media elements cancel their own requests (ERR_ABORTED), even for a file that isn't there: fetch each again.
  const settle = async () => {
    for (const url of aborted) {
      const status = await page.evaluate((u) => fetch(u).then((r) => r.status, () => 0), url);
      if (status !== 200) bad.push(`${status} ${url}`);
    }
    return bad;
  };
  return { app, page, bad, settle };
}

/** Past the splash to the Play page (a click that lands on the Play door after the splash has gone counts too). */
async function toPlayPage(page) {
  await page.waitForTimeout(1500);
  for (let i = 0; i < 8; i++) {
    if (await page.$('[data-menu-page="community"]')) return;
    if (await page.$('[data-door="community"]:not([inert] *)')) await page.click('[data-door="community"]').catch(() => {});
    else await page.mouse.click(400, 300);
    await page.waitForTimeout(900);
  }
}

(async () => {
  const dir = adventuresDir();

  {
    const { app, page, settle } = await launch(dir, '');
    await page.waitForLoadState('load');
    const manifest = await page.evaluate(() => fetch('/adventures/manifest.json').then((r) => r.json()));
    const showcases = JSON.parse(fs.readFileSync(path.join(repo, 'adventures/manifest.json'), 'utf8'));
    check(showcases.every((id) => manifest.includes(id)), `manifest has the showcases (${manifest.join(', ')})`);
    check(manifest.includes(LOCAL_ID), 'manifest has the local adventure folder');
    check(!manifest.includes('not-an-adventure'), 'a folder without adventure.json is left out');
    check(manifest.includes('older-observatory'), 'a folder with scenario.json (before the rename) is listed');
    const older = await page.evaluate(() => fetch('/adventures/older-observatory/adventure.json').then((r) => (r.ok ? r.json() : null), () => null));
    check(!!(older && older.metadata && Array.isArray(older.views)), 'its scenario.json answers for adventure.json');
    const escape = await page.evaluate(() => fetch('/adventures/..%2F..%2Fpackage.json').then((r) => r.status));
    check(escape === 404, `a path climbing out of the folders is refused (${escape})`);
    check(await page.evaluate(() => location.origin === 'app://game'), 'served from app://game');
    await page.waitForTimeout(2500);
    check(await page.evaluate(() => document.body.innerText.length > 0), 'the splash renders');
    await page.evaluate(() => { localStorage.setItem('desktop-smoke', 'kept'); });
    // Wait for the write to reach disk (it is lazy), then quit the app cleanly rather than kill it.
    await app.evaluate(({ session }) => session.defaultSession.flushStorageData());
    await page.screenshot({ path: path.join(os.tmpdir(), 'desktop-splash.png') });
    const bad = await settle();
    check(bad.length === 0, `no failed requests on the menu${bad.length ? ': ' + bad.slice(0, 5).join('; ') : ''}`);
    await app.close();
  }

  {
    const { app, page, settle } = await launch(dir, 'play=tilly-and-the-attic-door&skipIntro');
    await page.waitForLoadState('load');
    const painted = await page.waitForFunction(() => [...document.images].some((i) => i.complete && i.naturalWidth > 0 && /backgrounds\//.test(i.src)), null, { timeout: 20000 }).then(() => true, () => false);
    check(painted, 'Tilly plays: the room painting draws');
    check(await page.evaluate(() => localStorage.getItem('desktop-smoke') === 'kept'), 'localStorage survives a restart (saves, codes)');
    await page.screenshot({ path: path.join(os.tmpdir(), 'desktop-tilly.png') });
    const bad = await settle();
    check(bad.length === 0, `no failed requests in Tilly${bad.length ? ': ' + bad.slice(0, 5).join('; ') : ''}`);
    await app.close();
  }

  {
    const { app, page } = await launch(dir, `play=${LOCAL_ID}&skipIntro`);
    await page.waitForLoadState('load');
    const title = JSON.parse(fs.readFileSync(path.join(dir, LOCAL_ID, 'adventure.json'), 'utf8')).metadata.title;
    const started = await page.waitForFunction((t) => document.body.innerText.includes(t) || !!document.querySelector('[data-game-root], canvas'), title, { timeout: 15000 }).then(() => true, () => false);
    check(started, `the local adventure starts (${title})`);
    await page.screenshot({ path: path.join(os.tmpdir(), 'desktop-local.png') });
    await app.close();
  }

  {
    const { app, page, bad: seen, settle } = await launch(dir, '');
    let dialogs = 0;
    page.on('dialog', (d) => { dialogs++; d.dismiss().catch(() => {}); });
    await page.waitForLoadState('load');
    const manifest = await page.evaluate(() => fetch('/adventures/manifest.json').then((r) => r.json()));
    check(manifest.includes('ws-4242') && !manifest.includes('ws-6666'), `the Workshop: the good item is listed, the one with a script is not (${manifest.filter((x) => x.startsWith('ws-')).join(', ')})`);
    const sj = await page.evaluate(() => fetch('/adventures/ws-4242/adventure.json').then(async (r) => ({ csp: r.headers.get('content-security-policy'), s: await r.json() })));
    check(sj.s.metadata.id === 'ws-4242' && !sj.s.metadata.showcase, 'its adventure.json is served with its own id and no showcase flag');
    check(sj.s.metadata.tagline === 'evil <img src=x onerror="alert(1)">', `its words are cleaned (no bidi override or zero-width), markup left as plain text (${JSON.stringify(sj.s.metadata.tagline)})`);
    check(/sandbox/.test(sj.csp || ''), `under a sandboxing CSP (${sj.csp})`);
    const statuses = await page.evaluate(() => Promise.all(['/adventures/ws-6666/adventure.json', '/adventures/ws-6666/evil.js', '/adventures/snowbound-observatory/page.html', '/adventures/ws-4242/..%2F6666%2Fadventure.json']
      .map((u) => fetch(u).then((r) => r.status))));
    check(statuses.every((x) => x === 404), `a refused item, a script, a local page and a climb out are never served (${statuses.join(', ')})`);
    seen.length = 0; // those 404s were asked for
    const list = await page.evaluate(() => window.adventureSteam.workshopList());
    check(list.ok && list.items.some((x) => x.id === 'ws-4242' && x.state === 'installed') && list.items.some((x) => x.id === 'ws-6666' && x.state === 'invalid'), `workshopList through the bridge (${JSON.stringify(list.items)})`);
    // with no lobby naming it, the page can't make the app subscribe to anything
    const fetched = await page.evaluate(() => Promise.all([window.adventureSteam.workshopFetch('5555'), window.adventureSteam.workshopFetch('4242'), window.adventureSteam.workshopList()]));
    check(fetched[0].ok === false && fetched[0].reason === 'not-named' && fetched[1].reason === 'not-named' && !fetched[2].items.some((x) => x.item === '5555'),
      `no lobby: workshopFetch refuses (not-named) and subscribes to nothing (${JSON.stringify(fetched.slice(0, 2))})`);
    // browsing: this app's items through the bridge, a preview as a data: URL, subscribing only to a listed item
    const br = await page.evaluate(() => window.adventureSteam.workshopBrowse({ sort: 'popular' }));
    check(br.ok && ['4242', '5555'].every((x) => br.items.some((y) => y.item === x)) && br.items.every((x) => !('previewUrl' in x)), `workshopBrowse lists the stand-in's items, no URLs (${JSON.stringify(br.ok ? br.items.map((x) => x.item) : br)})`);
    const pv = await page.evaluate(() => Promise.all([window.adventureSteam.workshopPreview('4242'), window.adventureSteam.workshopPreview('987654')]));
    check(typeof pv[0] === 'string' && pv[0].startsWith('data:image/png;base64,') && pv[1] === null, 'a listed item’s preview is a data: URL; an unknown item’s is null');
    const sb = await page.evaluate(() => Promise.all([window.adventureSteam.workshopSubscribe('987654'), window.adventureSteam.workshopSubscribe('5555')]));
    check(sb[0].ok === false && sb[0].reason === 'not-listed' && sb[1].ok === true, `workshopSubscribe: an item never listed is refused, a listed one subscribed (${JSON.stringify(sb)})`);
    const got = await page.waitForFunction(() => window.adventureSteam.workshopList().then((r) => r.ok && r.items.some((x) => x.item === '5555')), null, { timeout: 8000, polling: 300 }).then(() => true, () => false);
    check(got, 'the subscribed item joins the list (and downloads)');
    // the Play page: the item's card has the Workshop badge
    await page.mouse.click(400, 300); await page.waitForTimeout(800); await page.mouse.click(400, 300);
    const door = await page.waitForSelector('[data-door="community"]', { timeout: 10000 }).then(() => true, () => false);
    if (door) {
      await page.click('[data-door="community"]');
      const badge = await page.waitForSelector('[data-adventure-card="ws-4242"] [data-card-workshop]', { timeout: 10000 }).then(() => true, () => false);
      check(badge, 'the Workshop adventure has a card with a Workshop badge');
      const refused = await page.$('[data-adventure-card="ws-6666"] [data-card-download="invalid"]');
      check(!!refused, 'the refused item shows a card saying it can’t be played');
      check(await page.$eval('[data-workshop-card]', (e) => e.getAttribute('data-workshop-card')).catch(() => '') === 'ready', 'the Workshop tile is live');
      // turn the row to its end, where the Workshop cards are, for the screenshot
      for (let i = 0; i < 12 && !(await page.$eval('[data-adventure-card="ws-6666"]', (e) => { const r = e.getBoundingClientRect(); return r.right <= innerWidth && r.left >= 0; }).catch(() => true)); i++) {
        await page.click('[data-carousel-next]').catch(() => {});
        await page.waitForTimeout(700);
      }
      await page.screenshot({ path: path.join(os.tmpdir(), 'desktop-workshop.png') });
      await page.click('[data-adventure-card="ws-4242"] [data-made-toggle]').catch(() => {});
      await page.waitForTimeout(300);
      check(!!(await page.$('[data-adventure-card="ws-4242"] [data-workshop-unsubscribe]')), 'About on a Workshop card offers Unsubscribe');
      await page.screenshot({ path: path.join(os.tmpdir(), 'desktop-workshop-about.png') });
      await page.keyboard.press('Escape');
      // the tile opens the browse panel: the same cards, with previews
      await page.click('[data-workshop-browse]');
      const panel = await page.waitForSelector('[data-workshop-browser] [data-browse-item="4242"]', { timeout: 10000 }).then(() => true, () => false);
      check(panel, 'the Workshop tile opens the browse panel with the stand-in’s items');
      const pic = await page.waitForFunction(() => (document.querySelector('[data-workshop-browser] [data-browse-item="4242"] [data-card-art]')?.style.backgroundImage || '').startsWith('url("data:image/png'), null, { timeout: 8000 }).then(() => true, () => false);
      check(pic, 'its card shows the preview');
      await page.screenshot({ path: path.join(os.tmpdir(), 'desktop-workshop-browse.png') });
      await page.keyboard.press('Escape');
      check(await page.waitForSelector('[data-workshop-browser]', { state: 'detached', timeout: 3000 }).then(() => true, () => false), 'Esc closes the panel');
    } else check(false, 'the Play door shows');
    check(dialogs === 0 && !(await page.$('img[src="x"]')), 'the hostile tagline ran nothing (no dialog, no element made from it)');
    const bad = await settle();
    check(bad.length === 0, `no failed requests on the Play page${bad.length ? ': ' + bad.slice(0, 5).join('; ') : ''}`);
    await app.close();
  }

  {
    const { app, page } = await launch(dir, 'play=ws-4242&skipIntro');
    await page.waitForLoadState('load');
    const started = await page.waitForFunction(() => document.body.innerText.includes('Workshop Observatory') || !!document.querySelector('[data-game-root], canvas'), null, { timeout: 15000 }).then(() => true, () => false);
    check(started, 'the Workshop adventure plays');
    await app.close();
  }

  // the store: no Steam and no stand-in, nothing owned; the stand-in not owned, then owned
  {
    const { app, page } = await launch(dir, '');
    await page.waitForLoadState('load');
    const r = await page.evaluate(() => window.adventureSteam.storeOwned());
    check(r.ok === false && typeof r.reason === 'string', `no Steam: storeOwned answers not ok, with a reason (${r.reason})`);
    check(await page.evaluate(() => window.adventureSteam.storeBuy('supporter-pack', 'overlay')) === false, 'no Steam: Buy opens nothing');
    await app.close();
  }
  {
    const { app, page } = await launch(dir, '', { ADVENTURE_STEAM_FAKE_DLC: 'none' });
    await page.waitForLoadState('load');
    const r = await page.evaluate(() => window.adventureSteam.storeOwned());
    check(r.ok && r.owned.length === 0 && r.forSale.includes('supporter-pack'), `the stand-in, not owned: on sale (${JSON.stringify(r)})`);
    await toPlayPage(page);
    check(!(await page.$('[data-supporter-banner]')), 'no Supporter Pack banner on the Play page (off for early demos)');
    await page.click('[data-menu-back]', { timeout: 5000 }).catch(() => {});
    await page.waitForTimeout(600);
    await page.click('[data-menu-cursors]', { timeout: 5000 }).catch(() => {});
    const offer = await page.waitForSelector('[data-cursor-set="moonsilver"]', { timeout: 10000 }).then((e) => e.textContent(), () => '');
    check(/Get the Supporter Pack/.test(offer), 'the Cursors panel offers Get the Supporter Pack');
    await page.screenshot({ path: path.join(os.tmpdir(), 'desktop-supporter-for-sale.png') });
    check(await page.evaluate(() => window.adventureSteam.storeBuy('supporter-pack', 'overlay')) === true, 'Buy answers (the stand-in opens nothing)');
    await app.close();
  }
  {
    const { app, page } = await launch(dir, '', { ADVENTURE_STEAM_FAKE_DLC: 'supporter-pack' });
    await page.waitForLoadState('load');
    await toPlayPage(page);
    check(!(await page.$('[data-supporter-banner]')), 'owned: still no banner on the Play page');
    await page.click('[data-menu-back]', { timeout: 5000 }).catch(() => {});
    await page.waitForTimeout(600);
    await page.click('[data-menu-cursors]', { timeout: 5000 }).catch(() => {});
    const owned = await page.waitForSelector('[data-cursor-set="moonsilver"][data-owned]', { timeout: 10000 }).then(() => true, () => false);
    check(owned, 'owned: the Cursors panel shows Moonsilver as yours');
    if (!owned) await page.screenshot({ path: path.join(os.tmpdir(), 'desktop-supporter-owned-FAIL.png') });
    await page.click('[data-cursor-wear="moonsilver"]', { timeout: 5000 }).catch(() => {});
    check(await page.$eval('[data-cursor-set="moonsilver"]', (e) => e.hasAttribute('data-wearing')).catch(() => false), 'the Cursors panel puts Moonsilver on');
    await page.screenshot({ path: path.join(os.tmpdir(), 'desktop-cursors-panel.png') });
    await app.evaluate(({ session }) => session.defaultSession.flushStorageData());
    await app.close();
    const g = await launch(dir, 'play=tilly-and-the-attic-door&skipIntro', { ADVENTURE_STEAM_FAKE_DLC: 'supporter-pack' });
    await g.page.waitForLoadState('load');
    await g.page.waitForTimeout(4000);
    const cur = await g.page.evaluate(() => decodeURIComponent([...document.querySelectorAll('*')].map((e) => getComputedStyle(e).cursor).find((c) => /svg/.test(c)) || ''));
    check(/0d1018/i.test(cur), 'after a restart the game wears Moonsilver (the choice kept, ownership asked again)');
    await g.app.close();
    const n = await launch(dir, 'play=tilly-and-the-attic-door&skipIntro', { ADVENTURE_STEAM_FAKE_DLC: 'none' });
    await n.page.waitForLoadState('load');
    await n.page.waitForTimeout(4000);
    const cur2 = await n.page.evaluate(() => decodeURIComponent([...document.querySelectorAll('*')].map((e) => getComputedStyle(e).cursor).find((c) => /svg/.test(c)) || ''));
    check(!/0d1018/i.test(cur2) && /e0b440/i.test(cur2), 'not owned any more (a refund): the next launch wears the default');
    await n.app.close();
  }

  fs.rmSync(WORKSHOP, { recursive: true, force: true });
  fs.rmSync(dir, { recursive: true, force: true });
  fs.rmSync(userData, { recursive: true, force: true });
  console.log(failed ? `${failed} failed` : 'all good');
  process.exit(failed ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
