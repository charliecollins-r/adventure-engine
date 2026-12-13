/**
 * Desktop smoke test: launches the real Electron app (xvfb-run on a headless Linux box) and checks that
 *  1. the splash and menu load from app://game with no failed requests,
 *  2. a showcase plays (?play=tilly-and-the-attic-door: the room painting draws),
 *  3. a local adventure folder dropped into the adventures folder is in the menu's manifest and plays.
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
  const src = path.join(repo, '.claude/skills/scenario-builder/examples', LOCAL_ID, 'scenario.json');
  fs.mkdirSync(path.join(dir, LOCAL_ID));
  fs.copyFileSync(src, path.join(dir, LOCAL_ID, 'scenario.json'));
  fs.mkdirSync(path.join(dir, 'not-an-adventure')); // no scenario.json: must stay out of the menu
  return dir;
}

// One profile folder for this run's launches: a restart must keep localStorage, and no other run may share it.
const userData = fs.mkdtempSync(path.join(os.tmpdir(), 'adventure-profile-'));

async function launch(dir, query) {
  const app = await electron.launch({
    executablePath: require('electron'),
    args: [path.join(__dirname, '..'), '--no-sandbox'],
    env: { ...process.env, ADVENTURE_DIR: dir, ADVENTURE_QUERY: query || '', ADVENTURE_USER_DATA: userData },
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

(async () => {
  const dir = adventuresDir();

  {
    const { app, page, settle } = await launch(dir, '');
    await page.waitForLoadState('load');
    const manifest = await page.evaluate(() => fetch('/scenarios/manifest.json').then((r) => r.json()));
    const showcases = JSON.parse(fs.readFileSync(path.join(repo, 'scenarios/manifest.json'), 'utf8'));
    check(showcases.every((id) => manifest.includes(id)), `manifest has the showcases (${manifest.join(', ')})`);
    check(manifest.includes(LOCAL_ID), 'manifest has the local adventure folder');
    check(!manifest.includes('not-an-adventure'), 'a folder without scenario.json is left out');
    const escape = await page.evaluate(() => fetch('/scenarios/..%2F..%2Fpackage.json').then((r) => r.status));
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
    const title = JSON.parse(fs.readFileSync(path.join(dir, LOCAL_ID, 'scenario.json'), 'utf8')).metadata.title;
    const started = await page.waitForFunction((t) => document.body.innerText.includes(t) || !!document.querySelector('[data-game-root], canvas'), title, { timeout: 15000 }).then(() => true, () => false);
    check(started, `the local adventure starts (${title})`);
    await page.screenshot({ path: path.join(os.tmpdir(), 'desktop-local.png') });
    await app.close();
  }

  fs.rmSync(dir, { recursive: true, force: true });
  fs.rmSync(userData, { recursive: true, force: true });
  console.log(failed ? `${failed} failed` : 'all good');
  process.exit(failed ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
