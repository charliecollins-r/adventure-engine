#!/usr/bin/env node
/**
 * Open an adventure package (.zip from tools/pack-adventure.mjs) in the running app, the way a player does
 * (Community page → Load an adventure file), and check that it plays from the package:
 *   - the first room's background, the sprites and the room sound come from blob: URLs and actually load/play;
 *   - nothing is fetched from /adventures/<id>/ or /__package-missing/ after the package is opened;
 *   - no failed requests, no HTTP errors, no page errors.
 * Writes a screenshot. Needs the dev server (cd client && npm run dev) and Playwright.
 *
 * Usage: node tools/check-package-in-browser.cjs packages/<id>.zip [--shot out.png] [--url http://localhost:5173/] [--drop]
 *   --drop drops the file on the Community page instead of using the file picker.
 */
const { chromium } = require('playwright');
const { harnessTag } = require('./playthrough/common.cjs');
const fs = require('fs');
const path = require('path');
const { unzipSync } = require(path.join(__dirname, '../client/node_modules/fflate'));

const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const zip = args.find((a, i) => !a.startsWith('--') && !['--shot', '--url'].includes(args[i - 1]));
if (!zip) { console.log('Usage: node tools/check-package-in-browser.cjs <package.zip> [--shot out.png] [--url …] [--drop]'); process.exit(1); }
const url = opt('--url', 'http://localhost:5173/');
const shot = opt('--shot', path.join(require('os').tmpdir(), `${path.basename(zip, '.zip')}-package.png`));

(async () => {
  const b = harnessTag(await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] }), 'check-package');
  const p = await b.newPage({ viewport: { width: 1400, height: 900 } });
  const problems = [];
  const fail = (m) => { problems.push(m); console.log('FAIL', m); };
  const ok = (m) => console.log('ok  ', m);
  // record every sound the game plays, and whether it really started
  await p.addInitScript(() => {
    window.__played = [];
    const play = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () {
      const r = play.call(this);
      const rec = { src: this.currentSrc || this.src, ok: null, el: this };
      window.__played.push(rec);
      Promise.resolve(r).then(() => { rec.ok = true; }, (e) => { rec.ok = String(e && e.name); });
      return r;
    };
  });
  let opened = false;
  const after = [];
  p.on('pageerror', (e) => fail(`page error: ${e.message}`));
  p.on('console', (m) => { if (m.type() === 'error' || /\[package\]/.test(m.text())) console.log('console', m.type(), m.text()); });
  // a media element that is paused or swapped mid-load aborts its blob: request (net::ERR_ABORTED): only a problem
  // if that URL never loaded at all, which is checked at the end
  const aborted = new Set();
  p.on('requestfailed', (r) => {
    const why = r.failure()?.errorText || '';
    if (r.url().startsWith('blob:') && /ERR_ABORTED/.test(why)) { aborted.add(r.url()); return; }
    if (!r.url().startsWith('blob:') || opened) fail(`request failed: ${r.url()} (${why})`);
  });
  p.on('response', (r) => {
    if (r.status() >= 400) fail(`HTTP ${r.status()}: ${r.url()}`);
    if (opened) after.push(r.url());
  });

  await p.goto(url);
  await p.waitForSelector('[data-splash], [data-door="community"]');
  // the splash's first click finishes its title reveal, the next begins: click until it has stepped out
  for (let i = 0; i < 4 && (await p.$('[data-splash]')); i++) { await p.click('[data-splash]', { force: true }).catch(() => {}); await p.waitForTimeout(500); }
  await p.waitForSelector('[data-splash]', { state: 'detached' });
  await p.click('[data-door="community"]');
  await p.waitForSelector('[data-menu-page="community"]');
  await p.waitForTimeout(500);
  opened = true;
  await p.evaluate(() => { window.__mark = window.__played.length; });
  if (args.includes('--drop')) {
    const data = fs.readFileSync(zip).toString('base64');
    const dt = await p.evaluateHandle(({ data, name }) => {
      const bytes = Uint8Array.from(atob(data), (c) => c.charCodeAt(0));
      const t = new DataTransfer(); t.items.add(new File([bytes], name, { type: 'application/zip' })); return t;
    }, { data, name: path.basename(zip) });
    for (const type of ['dragenter', 'dragover', 'drop']) await p.dispatchEvent('[data-menu-page="community"]', type, { dataTransfer: dt });
  } else {
    await p.setInputFiles('[data-adventure-file]', zip);
  }
  // the game is up once the menu has gone and a room picture is drawn
  await p.waitForFunction(() => !document.querySelector('[data-title-screen]'), null, { timeout: 30000 }).catch(() => fail('the game never started (menu still showing)'));
  const err = await p.$('[data-package-error]');
  if (err) fail(`package error shown: ${await err.innerText()}`);
  await p.waitForTimeout(7000);

  const seen = await p.evaluate(async () => {
    const imgs = [...document.querySelectorAll('img')].map((i) => ({ src: i.src, w: i.naturalWidth, complete: i.complete }));
    const bgs = [...document.querySelectorAll('*')].map((e) => getComputedStyle(e).backgroundImage).filter((s) => s && s.includes('url('))
      .flatMap((s) => [...s.matchAll(/url\("?([^")]+)"?\)/g)].map((m) => m[1]));
    const decode = async (src) => new Promise((res) => { const im = new Image(); im.onload = () => res(im.naturalWidth); im.onerror = () => res(0); im.src = src; });
    const bgLoaded = [];
    for (const s of [...new Set(bgs)]) bgLoaded.push({ src: s, w: await decode(s) });
    const played = window.__played.slice(window.__mark);
    for (const s of played) { s.playing = !s.el.paused; delete s.el; }
    for (const s of played) if (s.src.startsWith('blob:')) s.size = (await (await fetch(s.src)).arrayBuffer()).byteLength;
    return { imgs, bgs: bgLoaded, played };
  });
  const blobImgs = seen.imgs.filter((i) => i.src.startsWith('blob:'));
  const bgImg = blobImgs.find((i) => i.w > 0);
  if (bgImg) ok(`room picture from a blob: URL (${bgImg.w}px wide); ${blobImgs.length} blob images on screen`); else fail('no room picture loaded from the package');
  const brokenImgs = seen.imgs.filter((i) => i.complete && i.w === 0 && i.src);
  if (brokenImgs.length) fail(`images that did not load: ${brokenImgs.map((i) => i.src).join(', ')}`);
  const blobBgs = seen.bgs.filter((x) => x.src.startsWith('blob:'));
  const goodSprites = blobBgs.filter((x) => x.w > 0);
  if (goodSprites.length) ok(`${goodSprites.length} sprite sheets / backdrops from blob: URLs decode`); else fail('no sprite loaded from the package');
  for (const x of seen.bgs.filter((x) => !x.src.startsWith('blob:') && !x.src.startsWith('data:'))) fail(`a picture not from the package: ${x.src}`);
  for (const x of blobBgs.filter((x) => x.w === 0)) fail(`sprite did not decode: ${x.src}`);
  // name the package's sounds by matching sizes against the zip's files
  const entries = unzipSync(new Uint8Array(fs.readFileSync(zip)));
  // the package's root is where adventure.json sits: the top of the zip, or inside one top folder (packageLoader.ts)
  const [adventurePath, adventureBytes] = Object.entries(entries).find(([n]) => /^([^/]+\/)?adventure\.json$/.test(n));
  const root = adventurePath.slice(0, -'adventure.json'.length);
  const bySize = {};
  for (const [n, d] of Object.entries(entries)) if (n.startsWith(root)) (bySize[d.length] ||= []).push(n.slice(root.length));
  const adventure = JSON.parse(Buffer.from(adventureBytes).toString('utf8'));
  const sounds = seen.played.filter((s) => s.src);
  for (const s of sounds) if (s.size !== undefined) s.name = (bySize[s.size] || ['?']).join(' | ');
  // a playable prologue (setting.prologue) starts in its own view and holds the start view's sound back until it ends
  const firstId = adventure.setting?.prologue?.view ?? adventure.setting?.initial_view ?? adventure.views[0].id;
  const startView = adventure.views.find((v) => v.id === firstId) || adventure.views[0];
  const roomSound = [startView.ambient_audio ?? (adventure.setting?.prologue ? [] : adventure.setting?.ambient_audio)].flat().filter(Boolean);
  const loadedUrls = new Set([...seen.played.filter((x) => x.ok === true).map((x) => x.src), ...blobBgs.filter((x) => x.w > 0).map((x) => x.src), ...after]);
  for (const u of aborted) if (!loadedUrls.has(u)) fail(`request failed and never loaded: ${u} (net::ERR_ABORTED)`);
  if (aborted.size) console.log(`     ${aborted.size} blob: request(s) aborted mid-load (a media element paused or swapped); ${[...aborted].filter((u) => loadedUrls.has(u)).length} of them loaded too`);
  if (roomSound.length) {
    if (sounds.some((s) => s.ok === true && roomSound.some((r) => (s.name || '').split(' | ').includes(r)))) ok(`room sound ${roomSound.join(', ')} plays from the package`);
    else fail(`the room sound (${roomSound.join(', ')}) did not play from the package`);
  }
  console.log('     sounds played:', sounds.map((s) => `${s.name || s.src} (${s.ok === true ? 'played' : s.ok}${s.playing ? ', playing now' : ''})`).join('; '));
  const blobSounds = sounds.filter((s) => s.src.startsWith('blob:') && s.ok === true);
  if (blobSounds.length) ok(`${blobSounds.length} sounds played from blob: URLs (room sound, music, voices)`); else fail(`no sound played from the package (${JSON.stringify(sounds)})`);
  for (const s of sounds.filter((s) => !s.src.startsWith('blob:'))) fail(`a sound not from the package: ${s.src}`);
  for (const s of sounds.filter((s) => s.ok !== true && s.ok !== null && s.ok !== 'AbortError')) fail(`a sound failed to play: ${s.src} (${s.ok})`);
  const fromServer = after.filter((u) => /\/adventures\/|\/__package-missing\//.test(u));
  if (fromServer.length) fail(`fetched from the server instead of the package: ${fromServer.slice(0, 8).join(', ')}`); else ok('nothing fetched from /adventures/ after opening the package');

  await p.screenshot({ path: shot });
  console.log(`screenshot: ${shot}`);
  await b.close();
  console.log(problems.length ? `\n${problems.length} problem(s)` : '\nall good');
  process.exit(problems.length ? 1 : 0);
})();
