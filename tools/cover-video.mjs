#!/usr/bin/env node
// The Community card's hover loop: each slice of an adventure's cover filmed live in the running game (sprites
// animating, lights flickering), cut on the same slant as the still and looped seamlessly. The card plays it while
// the pointer is over it (AdventureCard.tsx, metadata.cover_video).
//
//   node tools/cover-video.mjs adventures/<id> [--seconds 6] [--fps 25] [--fade 0.8] [--width <px>] [--keep <dir>]
//                              [--base http://localhost:5173]
//
// Reads the panels from the adventure's scripts/build_cover.py (`--spec`: the same views, slice centres, hero spots
// and game state the still is drawn with by tools/advkit/cover.py room_as_played), so the loop lines up with the
// still. For each panel it opens ?play=<id>&view=<view>&skipIntro&noPatrols in Chromium with a fake clock, puts the
// game in the panel's state (object visibility and states, flags, the hero on his spot or out of the picture), hides
// the HUD and any camera move, then steps the clock one frame at a time and screenshots the 960x540 picture at 2x.
// A painting panel (`image`: an opening shot that is no view) is filmed in its cinematic scene instead: the page is
// handed an adventure.json whose opening is that one scene alone (advkit.cover film_scene: its rain, spray and
// lights, no words, sound or camera move, held for the whole take), played without ?skipIntro.
// advkit's compose_loop() cuts the slices, cross-fades the end into the start (--fade seconds) and writes
// <video>.mp4 (H.264) and <video>.webm (VP9), muted, --width px wide (default: 960, a card cover its own width). Needs the dev server (cd client && npm run
// dev), Playwright, Python 3 with Pillow and NumPy, and ffmpeg. Prints each file's size; aim for under 1.5 MB.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { harnessTag } = require('./playthrough/common.cjs');
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const USAGE = 'usage: node tools/cover-video.mjs adventures/<id> [--seconds 6] [--fps 25] [--fade 0.8] [--width <px>] [--keep <dir>] [--base http://localhost:5173]';

const args = process.argv.slice(2);
const opt = { seconds: 6, fps: 25, fade: 0.8, width: 0, base: process.env.PLAYTHROUGH_BASE || 'http://localhost:5173', keep: null };
const pos = [];
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '-h' || a === '--help') { console.log(USAGE); process.exit(0); }
  if (a.startsWith('--')) {
    const k = a.slice(2);
    if (!(k in opt)) { console.error(`unknown option ${a}\n${USAGE}`); process.exit(1); }
    opt[k] = typeof opt[k] === 'number' ? Number(args[++i]) : args[++i];
  } else pos.push(a);
}
if (!pos[0]) { console.error(USAGE); process.exit(1); }
const dir = path.resolve(pos[0]);
const adventure = JSON.parse(fs.readFileSync(path.join(dir, 'adventure.json'), 'utf8'));
const id = adventure.metadata?.id || path.basename(dir);
const pixel = !!adventure.setting?.pixel_art;
const spec = JSON.parse(execFileSync('python3', ['scripts/build_cover.py', '--spec'], { cwd: dir, encoding: 'utf8' }));
const work = opt.keep ? path.resolve(opt.keep) : fs.mkdtempSync(path.join(os.tmpdir(), `cover-video-${id}-`));
fs.mkdirSync(work, { recursive: true });

// Everything over the picture goes: the verb word, hover labels, subtitles, the frame's border; camera moves stop.
// The loop is silent, so nobody talks in it: a talking mouth (talk_overlay patches, drawn mouths) is hidden and the
// base frame's closed mouth shows (Tilly's independent panel, round 8: her opening line caught the card mid-word).
const HIDE_HUD = `
  body * { visibility: hidden !important; }
  [data-game-view], [data-game-view] * { visibility: visible !important; }
  [data-game-view] [data-verb-label], [data-game-view] [data-hotspot-reveal] { visibility: hidden !important; }
  [data-game-view] [data-talk-overlay], [data-game-view] [data-mouth] { visibility: hidden !important; }
  [data-game-view] { border: none !important; border-radius: 0 !important; box-shadow: none !important; }
  [data-enter-camera], [data-camera-drift], [data-camera-zoom] { transform: none !important; animation: none !important; transition: none !important; }
  [data-intro-cinematic], [data-intro-cinematic] * { visibility: visible !important; }
  [data-intro-cinematic] [data-skip-intro], [data-intro-cinematic] [data-intro-line] { visibility: hidden !important; }
  [data-object-hotspot]:not([data-frame]):not([data-character]) { background: none !important; border: none !important; box-shadow: none !important; outline: none !important; }
`;

// A room panel: the view as the player sees it, put in the still's state (objects, flags, the hero on his spot).
async function setRoom(page, panel) {
  await page.goto(`${opt.base}/?play=${encodeURIComponent(id)}&view=${encodeURIComponent(panel.view)}&skipIntro&noPatrols&framed`);
  await page.waitForFunction(() => window.__engine, null, { timeout: 30000 });
  await page.waitForTimeout(3000);                       // the room settles (walk-in, opening lines)
  await page.evaluate(({ r, hero }) => {
    const e = window.__engine;
    e.dismissMessages?.(); e.cancelDelays?.();
    Object.assign(e.objectVisibility, r.visible);
    for (const [k, v] of Object.entries(r.states)) if (v != null) e.objectStates[k] = v;
    Object.assign(e.flags, r.flags);
    const place = e.getCurrentView().character || {};
    if (hero) {
      // a game that starts with him in a hiding pose (Blackmarsh's bunk) would keep him out of the picture
      if (e.isHiding?.()) e.runEffects([{ type: 'stop_hiding' }]);
      const [x, y] = hero.at || [place.x, place.y];
      e._characterPos = { x, y, facing: hero.facing || place.facing };
      e._characterOverride = { ...(e._characterOverride || {}), x, y, facing: hero.facing || place.facing,
        ...(hero.sprite_set ? { sprite_set: hero.sprite_set } : {}), ...(hero.scale ? { scale: hero.scale } : {}) };
    } else {
      e._characterPos = { x: -4000, y: place.y ?? 600 };
      e._characterOverride = { ...(e._characterOverride || {}), x: -4000, tether: undefined };   // and no tether to him
    }
    window.__bump?.();
  }, { r: panel.resolved, hero: panel.hero });
}

// A painting panel: the opening is its one scene, held past the take (no title card, no words), so the shot's life
// plays in the picture box a room does (the cinematic sits over the game view, the same 960x540).
async function filmScene(page, scene) {
  const held = { ...scene, hold: opt.seconds + opt.fade + 60 };
  const json = { ...adventure, setting: { ...adventure.setting, intro_scenes: [held], intro_title: false } };
  await page.route(`**/adventures/${encodeURIComponent(id)}/adventure.json*`,
    (route) => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(json) }));
  await page.goto(`${opt.base}/?play=${encodeURIComponent(id)}&noPatrols&framed`);
  await page.waitForSelector('[data-intro-cinematic] canvas', { timeout: 30000 });
  await page.waitForTimeout(3000);                       // past the fade in; the particles fill the frame
}

async function film(browser, panel, i) {
  const out = path.join(work, `panel${i}`);
  fs.rmSync(out, { recursive: true, force: true });
  fs.mkdirSync(out, { recursive: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 2 });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.clock.install();
  if (panel.scene) await filmScene(page, panel.scene);
  else await setRoom(page, panel);
  await page.addStyleTag({ content: HIDE_HUD });
  await page.mouse.move(2, 2);
  await page.waitForTimeout(800);
  await page.clock.pauseAt(Date.now() + 1000);
  const el = await page.$(panel.scene ? '[data-intro-cinematic]' : '[data-game-view]');   // the same picture box
  const box = await el.boundingBox();
  const clip = { x: box.x, y: box.y, width: 960, height: 540 };
  const frames = Math.round((opt.seconds + opt.fade) * opt.fps);
  const step = 1000 / opt.fps;
  const t0 = await page.evaluate(() => document.timeline.currentTime);
  for (let f = 0; f < frames; f++) {
    await page.clock.runFor(step);
    // CSS animations (a glint, a bob) follow the same clock
    await page.evaluate((ms) => { for (const a of document.getAnimations()) { a.pause(); a.currentTime = ms; } }, t0 + (f + 1) * step);
    await page.screenshot({ path: path.join(out, `f${String(f).padStart(5, '0')}.jpg`), type: 'jpeg', quality: 94, clip });
  }
  await page.close();
  if (errors.length) throw new Error(`${panel.view || panel.image}: page errors\n${errors.join('\n')}`);
  console.log(`  ${panel.view || panel.image}: ${frames} frames`);
  return out;
}

const { chromium } = require('playwright');
const browser = harnessTag(await chromium.launch(), 'cover-video');
const dirs = [];
try {
  for (const [i, p] of spec.panels.entries()) dirs.push(await film(browser, p, i));
} finally {
  await browser.close();
}
const outBase = path.join(dir, spec.video);
const py = `import json, sys; sys.path.insert(0, ${JSON.stringify(path.join(ROOT, 'tools'))})
from advkit.cover import compose_loop
spec = json.loads(sys.argv[1])
print('\\n'.join(compose_loop(spec, json.loads(sys.argv[2]), sys.argv[3], fps=${opt.fps}, fade=${opt.fade}, width=${opt.width || 'None'}, pixel=${pixel ? 'True' : 'False'})))`;
const files = execFileSync('python3', ['-c', py, JSON.stringify(spec), JSON.stringify(dirs), outBase], { encoding: 'utf8' }).trim().split('\n');
for (const f of files) console.log(`wrote ${path.relative(ROOT, f)} (${(fs.statSync(f).size / 1048576).toFixed(2)} MB)`);
if (!opt.keep) fs.rmSync(work, { recursive: true, force: true });
