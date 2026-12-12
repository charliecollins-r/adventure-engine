#!/usr/bin/env node
// The Build page's "See it in action" clips: each building block filmed live in one of the showcase adventures, so a
// builder sees what an effect does before reading its JSON. Writes client/public/menu/clips/<key>.webm and .mp4
// (muted, 480x270, a few seconds), <key>.webp (the poster, shown first and under reduced motion) and index.json, which
// the capability map (BuildMatrix.tsx) and the Build page's "See it in action" tab read.
//
//   node tools/make-build-clips.mjs [--only key[,key]] [--fps 15] [--width 480] [--base http://localhost:5173] [--keep <dir>]
//
// Each moment below opens ?play=<id>&view=<view>&skipIntro&noPatrols&framed in Chromium with a fake clock, puts the
// game in the moment's state through the engine's own effects (`setup`: set_flag, set_state, add_item...), then clicks
// the way a player does (window.__playerClick: he walks there, the interaction runs) and steps the clock frame by
// frame, screenshotting the 960x540 picture. ffmpeg fades the ends and writes the files. Needs the dev server
// (cd client && npm run dev), Playwright and ffmpeg. A moment whose click is refused or whose page errors fails the run.
// The index keeps the clips it didn't refilm (--only), so one moment can be redone on its own.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT = path.join(ROOT, 'client/public/menu/clips');
const USAGE = 'usage: node tools/make-build-clips.mjs [--only key[,key]] [--fps 15] [--width 480] [--base http://localhost:5173] [--keep <dir>]';

/** The moments, in the order the "See it in action" grid shows them. `keys` are the effect, condition and JSON names
 *  the capability map lights (a chip or a block shows the first clip that lists one of its keys). `lead` is how long the
 *  room plays before the click, `seconds` the clip's length, `poster` the second the still is taken at; `at` puts the
 *  hero near the moment first ({x, y, facing}); `crop` [x, y, width] films part of the picture close; `full` films
 *  the full-screen layout; `pixel` scales a pixel-art game by area; `settle` waits that many seconds for the room to
 *  settle first; `steps` [{at, choose} | {at, click} | {at, press}] are later beats (press: a CSS selector clicked); `patrols` keeps
 *  the patrols running (off by default, so a guard never walks into a clip). */
const MOMENTS = [
  { key: 'move_object', keys: ['move_object'], title: 'A cat runs off', what: 'move_object sends a sprite along a path: pet the corridor cat and it bolts through the door.',
    scenario: 'the-harvest', view: 'act1_containment_corridor', setup: [{ type: 'show_object', object: 'black_cat' }], at: { x: 560, y: 590, facing: 'right' },
    crop: [420, 260, 480], click: ['black_cat', 'hand'], lead: 0.4, seconds: 6, poster: 3.5 },
  { key: 'open_widget', keys: ['open_widget', 'widget_solved', 'puzzle_widgets'], title: 'A colour lock', what: 'open_widget opens a keypad over the room: Grandpa\'s round door wants four colours in order.',
    scenario: 'tilly-and-the-attic-door', view: 'attic', full: true, click: ['round_door', 'hand'], lead: 0.4, seconds: 5, poster: 4.2 },
  { key: 'game_over', keys: ['game_over', 'add_score', 'win_conditions'], title: 'Walking out to the win', what: 'traverse walks her out through the door, then game_over shows the win card with its epilogue.',
    scenario: 'tilly-and-the-attic-door', view: 'attic', setup: [{ type: 'set_state', object: 'round_door', state: 'unlocked' }, { type: 'show_object', object: 'door_open' }],
    click: ['round_door', 'hand'], lead: 0.4, seconds: 9, poster: 8 },
  { key: 'camera_zoom', keys: ['camera_zoom', 'visual_cue'], title: 'The camera leans in', what: 'camera_zoom pushes the picture in on the override button; visual_cue pulses the room red as the alarm starts.',
    scenario: 'the-harvest', view: 'act1_security_hub', setup: [{ type: 'set_flag', flag: 'terminal_unlocked', value: 'true' }],
    click: ['hub_override_button', 'hand'], lead: 0.4, seconds: 7, poster: 4 },
  { key: 'pet', keys: ['play_pose'], title: 'A pose for one moment', what: 'play_pose stands a pose in for the hero: she kneels by the cushion and scratches Biscuit\'s ear, then stands up again.',
    scenario: 'tilly-and-the-attic-door', view: 'attic', at: { x: 700, y: 640, facing: 'right' }, crop: [460, 220, 500], click: ['biscuit_cat', 'hand'], lead: 0.4, seconds: 8, poster: 4 },
  { key: 'rope', keys: ['traverse', 'line', 'along', 'passwords'], title: 'Hand over hand', what: 'traverse carries the hero along a path; with along he climbs an object.line, the grappling line over the pit. Across, the game hands him a password.',
    scenario: 'the-harvest', view: 'act1_stasis_hold', full: true, at: { x: 500, y: 717, facing: 'right' },
    setup: [{ type: 'set_flag', flag: 'gap_crossed', value: 'true' }, { type: 'show_object', object: 'gap_grappling_line' }],
    click: ['gap_grappling_line', 'hand'], lead: 0.4, seconds: 8, poster: 4.5 },
  { key: 'play_pose', keys: ['foreground', 'play_pose'], title: 'A climb, drawn in front', what: 'play_pose plays his climb up the drawer wall; view.foreground keeps the rail in front of him.',
    scenario: 'the-harvest', view: 'act1_morgue', click: ['morgue_carcass_hook', 'hand'], lead: 0.4, seconds: 8, poster: 4 },
  { key: 'show_dialogue', keys: ['show_dialogue', 'portrait', 'speakers'], title: 'A conversation with choices', what: 'show_dialogue opens the choices; each speaker\'s portrait comes from setting.speakers.',
    scenario: 'blackmarsh', view: 'cell', pixel: true, settle: 9, click: ['shoes_face', 'talk'], lead: 0.4, seconds: 6, poster: 5 },
  { key: 'start_hiding', keys: ['start_hiding', 'stop_hiding', 'is_hiding', 'not_hiding'], title: 'Lying low', what: 'start_hiding plays him getting into the bunk; the game answers differently while he is hidden.',
    scenario: 'blackmarsh', view: 'cell', pixel: true, settle: 9, crop: [0, 180, 640], click: ['bunk', 'hand'], steps: [{ at: 2.6, choose: 0 }], lead: 0.4, seconds: 8, poster: 5 },
  { key: 'cctv', keys: ['cctv', 'screen_feed', 'patrol_near', 'patrols'], title: 'Live camera feeds', what: 'view.cctv shows other rooms live, one camera at a time: flick through the feeds and learn the ship.',
    scenario: 'the-harvest', view: 'act1_security_cctv', patrols: true, steps: [{ at: 1.8, press: '[data-cctv-next]' }, { at: 3.6, press: '[data-cctv-next]' }], lead: 0.2, seconds: 5.6, poster: 1 },
  { key: 'glow', keys: ['glow', 'set_animation'], title: 'A glow that breathes', what: 'sprite.glow lights an object from inside, pulsing: the override glyph on the lab terminal.',
    scenario: 'the-harvest', view: 'act1_lab_terminal_closeup', setup: [{ type: 'set_flag', flag: 'terminal_unlocked', value: 'true' }], crop: [340, 200, 320], lead: 0.2, seconds: 4, poster: 1.5 },
  { key: 'particles', keys: ['particles', 'ambient_lighting'], title: 'Dust in the lamplight', what: 'view.particles drifts motes and twinkles over the painting, and ambient_lighting breathes the lamps.',
    scenario: 'tilly-and-the-attic-door', view: 'attic', lead: 0.2, seconds: 5, poster: 2 },
  { key: 'message', keys: ['message', 'talk_overlay', 'voice', 'spoken'], title: 'Voiced, with moving lips', what: 'message plays the line\'s recording; a talk_overlay moves her mouth while she speaks.',
    scenario: 'tilly-and-the-attic-door', view: 'attic', crop: [305, 282, 360], click: ['round_door', 'look'], lead: 0.4, seconds: 6, poster: 4 },
];

const args = process.argv.slice(2);
const opt = { only: '', fps: 15, width: 480, base: process.env.PLAYTHROUGH_BASE || 'http://localhost:5173', keep: null };
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '-h' || a === '--help') { console.log(USAGE); process.exit(0); }
  const k = a.replace(/^--/, '');
  if (!a.startsWith('--') || !(k in opt)) { console.error(`unknown argument ${a}\n${USAGE}`); process.exit(1); }
  opt[k] = typeof opt[k] === 'number' ? Number(args[++i]) : args[++i];
}
const only = opt.only ? new Set(opt.only.split(',')) : null;
const todo = MOMENTS.filter((m) => !only || only.has(m.key));
if (only && todo.length !== only.size) { console.error(`unknown key in --only: ${opt.only}`); process.exit(1); }

// Everything over the picture goes but the subtitles inside it: hover labels, the frame's border, the verb word.
const HIDE_HUD = `
  [data-verb-label], [data-hotspot-reveal], [data-room-name], [data-hint-button], [data-hud-menu], [data-items-tab] { visibility: hidden !important; }
  [data-object-hotspot]:not([data-frame]):not([data-character]) { background: none !important; border: none !important; box-shadow: none !important; outline: none !important; }
`;

const work = opt.keep ? path.resolve(opt.keep) : fs.mkdtempSync(path.join(os.tmpdir(), 'build-clips-'));
fs.mkdirSync(OUT, { recursive: true });

async function film(browser, m) {
  const frames = path.join(work, m.key);
  fs.rmSync(frames, { recursive: true, force: true });
  fs.mkdirSync(frames, { recursive: true });
  // `full`: the full-screen layout (no frame), for an overlay taller than the framed picture (the keypad)
  const page = await browser.newPage({ viewport: m.full ? { width: 960, height: 540 } : { width: 1280, height: 860 }, deviceScaleFactor: 2 });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.clock.install();
  await page.goto(`${opt.base}/?play=${encodeURIComponent(m.scenario)}&view=${encodeURIComponent(m.view)}&skipIntro${m.patrols ? '' : '&noPatrols'}${m.full ? '' : '&framed'}`);
  await page.waitForFunction(() => window.__engine && window.__playerClick, null, { timeout: 30000 });
  await page.waitForTimeout((m.settle ?? 3) * 1000);      // the room settles (walk-in, a wake-up, opening lines)
  await page.evaluate(({ setup, at }) => {
    const e = window.__engine;
    e.dismissMessages?.(); e.cancelDelays?.();
    if (setup?.length) e.runEffects(setup);
    if (at) e.setCharacterPosition(at);                   // start him near the moment, so the clip isn't a long walk
    window.__bump?.();
  }, { setup: m.setup || [], at: m.at || null });
  await page.addStyleTag({ content: HIDE_HUD });
  await page.mouse.move(2, 2);
  await page.waitForTimeout(600);
  await page.clock.pauseAt(Date.now() + 1000);
  const box = m.full ? { x: 0, y: 0, width: 960 } : await (await page.$('[data-game-view]')).boundingBox();
  // `crop` [x, y, width] in the game's 960-wide picture: a small moment filmed close (the height follows 16:9)
  const k = box.width / 960, [cx, cy, cw] = m.crop || [0, 0, 960];
  const clip = { x: box.x + cx * k, y: box.y + cy * k, width: cw * k, height: cw * k * 9 / 16 };
  const step = 1000 / opt.fps;
  const total = Math.round(m.seconds * opt.fps);
  const at = Math.round((m.lead ?? 0.4) * opt.fps);
  const t0 = await page.evaluate(() => document.timeline.currentTime);
  for (let f = 0; f < total; f++) {
    if (f === at && m.click) {
      const ok = await page.evaluate(([o, v, it]) => window.__playerClick(o, v, it), m.click);
      if (!ok) throw new Error(`${m.key}: the click on ${m.click.join(' ')} was refused`);
    }
    for (const st of m.steps || []) {                    // later beats: a dialogue choice, another click
      if (f !== Math.round(st.at * opt.fps)) continue;
      if (st.press) { await page.evaluate((sel) => document.querySelector(sel)?.click(), st.press); continue; }   // the player's own control (a camera's ▶)
      const ok = await page.evaluate((x) => (x.choose != null ? (window.__playerChoose(x.choose), true) : window.__playerClick(...x.click)), st);
      if (!ok) throw new Error(`${m.key}: the step at ${st.at} s was refused`);
    }
    await page.clock.runFor(step);
    await page.evaluate((ms) => { for (const a of document.getAnimations()) { a.pause(); a.currentTime = ms; } }, t0 + (f + 1) * step);
    await page.screenshot({ path: path.join(frames, `f${String(f).padStart(5, '0')}.png`), clip });
  }
  await page.close();
  if (errors.length) throw new Error(`${m.key}: page errors\n${errors.join('\n')}`);
  return frames;
}

function encode(m, frames) {
  const w = opt.width, h = Math.round(w * 9 / 32) * 2;
  const fade = 0.35, len = m.seconds;
  const vf = `scale=${w}:${h}:flags=${m.pixel ? 'area' : 'lanczos'},fade=t=in:st=0:d=${fade},fade=t=out:st=${(len - fade).toFixed(2)}:d=${fade}`;
  const common = ['-y', '-loglevel', 'error', '-framerate', String(opt.fps), '-i', path.join(frames, 'f%05d.png'), '-an', '-vf', vf];
  execFileSync('ffmpeg', [...common, '-c:v', 'libvpx-vp9', '-b:v', '0', '-crf', '38', '-row-mt', '1', '-pix_fmt', 'yuv420p', path.join(OUT, `${m.key}.webm`)]);
  execFileSync('ffmpeg', [...common, '-c:v', 'libx264', '-preset', 'slow', '-crf', '28', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path.join(OUT, `${m.key}.mp4`)]);
  const still = path.join(frames, `f${String(Math.min(Math.round(m.poster * opt.fps), Math.round(len * opt.fps) - 1)).padStart(5, '0')}.png`);
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', still, '-vf', `scale=${w}:${h}:flags=${m.pixel ? 'area' : 'lanczos'}`, '-quality', '78', path.join(OUT, `${m.key}.webp`)]);
}

const { chromium } = require('playwright');
const browser = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
try {
  for (const m of todo) {
    const frames = await film(browser, m);
    encode(m, frames);
    const kb = ['webm', 'mp4', 'webp'].map((x) => `${x} ${(fs.statSync(path.join(OUT, `${m.key}.${x}`)).size / 1024).toFixed(0)} KB`).join(', ');
    console.log(`  ${m.key}: ${m.scenario} / ${m.view}: ${kb}`);
  }
} finally {
  await browser.close();
}

const titles = {};
for (const id of new Set(MOMENTS.map((m) => m.scenario))) {
  titles[id] = JSON.parse(fs.readFileSync(path.join(ROOT, 'scenarios', id, 'scenario.json'), 'utf8')).metadata?.title || id;
}
const roomName = (id, view) => {
  const sc = JSON.parse(fs.readFileSync(path.join(ROOT, 'scenarios', id, 'scenario.json'), 'utf8'));
  return sc.views.find((v) => v.id === view)?.name || view;
};
const index = MOMENTS.filter((m) => fs.existsSync(path.join(OUT, `${m.key}.webm`))).map((m) => ({
  key: m.key, keys: m.keys, title: m.title, what: m.what, scenario: m.scenario, showcase: titles[m.scenario], room: roomName(m.scenario, m.view),
  webm: `/menu/clips/${m.key}.webm`, mp4: `/menu/clips/${m.key}.mp4`, poster: `/menu/clips/${m.key}.webp`,
}));
fs.writeFileSync(path.join(OUT, 'index.json'), JSON.stringify(index, null, 2) + '\n');
const total = fs.readdirSync(OUT).reduce((a, f) => a + fs.statSync(path.join(OUT, f)).size, 0);
console.log(`wrote client/public/menu/clips/index.json: ${index.length} clips, ${(total / 1048576).toFixed(2)} MB in all`);
if (!opt.keep) fs.rmSync(work, { recursive: true, force: true });
