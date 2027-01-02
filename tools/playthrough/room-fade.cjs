#!/usr/bin/env node
// Does a room change ever flicker? Films room changes frame by frame (every frame the compositor draws, through the
// DevTools screencast) and fails on the two flickers Follow the Water showed (Dec 27 2026: "sometimes transitions
// between rooms flicker in a weird way"):
//   old room after dark  a frame after the screen went dark that looks like the room he LEFT (the fade came back up
//                        onto the last room, then the new one cut in: an img still showing its old picture, or a
//                        visual_cue fade_to_black lifting on the compositor while the main thread drew the new room)
//   dark again           once the new room has come up past half its brightness, a frame that drops back by more
//                        than a third (the black coming back)
// Each frame is compared, scaled to its own brightness, with the first frame (the room he leaves) and the last (the
// room he arrives in, at rest). Under CPU load the bugs show more often, so run it on a busy machine too.
//
//   node tools/playthrough/room-fade.cjs <adventure-id> <view>:<exit>[:<verb>][,...] [out-dir] [--base url]
//        [--settle ms] [--after ms] [--keep]
//
// <view>:<exit>: start in <view> (?view=, a fresh load: so the next room's picture may not be loaded yet, the
// "sometimes") and click <exit> with Move (or <verb>: Blackmarsh's doors answer Hand) through the player's own click path (window.__playerClick). --after: ms
// filmed after the room changed (default 3000). --keep: write every frame to <out-dir>/<n>_<exit>/ (default out-dir
// playthrough-out/<id>/room-fade). Needs the dev server. Exit 1 on a flicker or a room change that never happened.
const fs = require('fs');
const path = require('path');
const { ROOT, load, harnessTag } = require('./common.cjs');

const USAGE = 'usage: node tools/playthrough/room-fade.cjs <adventure-id> <view>:<exit>[:<verb>][,...] [out-dir] [--base url] [--settle ms] [--after ms] [--keep]';

function args(argv) {
  const o = { pos: [], settle: 3500, after: 3000, keep: false, base: (process.env.PLAYTHROUGH_BASE || 'http://localhost:5173').replace(/\/$/, '') };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--base') o.base = argv[++i].replace(/\/$/, '');
    else if (a === '--settle') o.settle = Number(argv[++i]);
    else if (a === '--after') o.after = Number(argv[++i]);
    else if (a === '--keep') o.keep = true;
    else if (a === '-h' || a === '--help') { console.log(USAGE); process.exit(0); }
    else o.pos.push(a);
  }
  if (o.pos.length < 2) { console.error(USAGE); process.exit(1); }
  return o;
}

/** A frame as a small grey picture (64x36 means), for comparing whole rooms. */
async function grey(loadImage, createCanvas, b64) {
  const img = await loadImage(Buffer.from(b64, 'base64'));
  const W = 64, H = 36;
  const c = createCanvas(W, H); const g = c.getContext('2d');
  g.drawImage(img, 0, 0, W, H);
  const d = g.getImageData(0, 0, W, H).data;
  const out = new Float32Array(W * H);
  for (let i = 0; i < out.length; i++) out[i] = 0.299 * d[i * 4] + 0.587 * d[i * 4 + 1] + 0.114 * d[i * 4 + 2];
  return out;
}
const mean = (a) => a.reduce((s, v) => s + v, 0) / a.length;
/** How unlike `ref` the frame is once `ref` is dimmed to the frame's brightness (mean absolute difference, 0-255). */
function unlike(f, ref) {
  const k = Math.min(1, mean(f) / Math.max(1, mean(ref)));
  let s = 0; for (let i = 0; i < f.length; i++) s += Math.abs(f[i] - k * ref[i]);
  return s / f.length;
}

/** The verdict on one filmed room change (frames: grey pictures in order). Pure, for the test. */
function judge(frames) {
  const problems = [];
  if (frames.length < 3) return { problems: ['too few frames filmed'], curve: [] };
  const O = frames[0], N = frames[frames.length - 1];
  const bO = mean(O), bN = mean(N);
  const curve = frames.map(mean);
  const roomsDiffer = unlike(N, O) > 10;   // two rooms alike enough (a dark cave to a dark cave) can't be told apart
  let dark = -1;
  for (let i = 1; i < frames.length; i++) if (curve[i] < 0.25 * Math.min(bO, bN)) { dark = i; break; }
  if (dark < 0) return { problems, curve, dark };   // a cut with no dark between (enter_fade 0, a seamless cut)
  let peak = 0;
  for (let i = dark; i < frames.length; i++) {
    const f = frames[i], b = curve[i];
    if (roomsDiffer && b > 0.15 * bO) {
      const dOld = unlike(f, O), dNew = unlike(f, N);
      if (dOld + 4 < dNew) { problems.push(`frame ${i}: old room after dark (brightness ${b.toFixed(0)}, unlike old ${dOld.toFixed(1)}, unlike new ${dNew.toFixed(1)})`); continue; }
    }
    if (peak > 0.5 * bN && b < peak * (2 / 3)) problems.push(`frame ${i}: dark again (${peak.toFixed(0)} → ${b.toFixed(0)})`);
    peak = Math.max(peak, b);
  }
  return { problems, curve, dark };
}

async function main() {
  const o = args(process.argv.slice(2));
  const [id, hopsArg, outArg] = o.pos;
  const out = outArg || path.join(ROOT, 'playthrough-out', id, 'room-fade');
  const { chromium } = require('playwright');
  const { loadImage, createCanvas } = require('canvas');
  const browser = harnessTag(await chromium.launch(), 'room-fade');
  let failed = 0;
  const hops = hopsArg.split(',').map((h) => h.split(':'));
  for (let n = 0; n < hops.length; n++) {
    const [view, exit, verb = 'move'] = hops[n];
    const page = await browser.newPage({ viewport: { width: 960, height: 540 } });
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await load(page, o.base, id, false, o.settle, `skipIntro&view=${encodeURIComponent(view)}`);
    const cdp = await page.context().newCDPSession(page);
    const shots = [];
    cdp.on('Page.screencastFrame', (f) => { shots.push(f.data); cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {}); });
    await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 60, maxWidth: 480, maxHeight: 270, everyNthFrame: 1 });
    await page.waitForTimeout(300);
    const ok = await page.evaluate((x) => window.__playerClick?.(x[0], x[1]), [exit, verb]);
    const changed = ok && await page.waitForFunction((v) => window.__engine.getCurrentView().id !== v, view, { timeout: 30000 }).then(() => true, () => false);
    const to = await page.evaluate(() => window.__engine.getCurrentView().id);
    if (changed) await page.waitForTimeout(o.after);
    await cdp.send('Page.stopScreencast');
    await page.close();
    const label = `${view} → ${exit}${changed ? ` → ${to}` : ''}`;
    if (!changed) { console.log(`FAIL ${label}: the room never changed${ok ? '' : ' (the click was refused)'}`); failed++; continue; }
    const frames = [];
    for (const s of shots) frames.push(await grey(loadImage, createCanvas, s));
    const v = judge(frames);
    if (o.keep) {
      const dir = path.join(out, `${String(n).padStart(2, '0')}_${exit}`);
      fs.mkdirSync(dir, { recursive: true });
      shots.forEach((s, i) => fs.writeFileSync(path.join(dir, `${String(i).padStart(4, '0')}.jpg`), Buffer.from(s, 'base64')));
    }
    const bad = v.problems.length + errors.length;
    console.log(`${bad ? 'FAIL' : 'ok  '} ${label}: ${frames.length} frames, dark at ${v.dark}${bad ? '' : ', no flicker'}`);
    for (const p of [...v.problems.slice(0, 6), ...errors.map((e) => `page error: ${e}`)]) console.log(`       ${p}`);
    if (v.problems.length > 6) console.log(`       … ${v.problems.length - 6} more`);
    if (bad) failed++;
  }
  await browser.close();
  console.log(failed ? `${failed} of ${hops.length} room changes flickered` : `all ${hops.length} room changes clean`);
  process.exit(failed ? 1 : 0);
}

if (require.main === module) main().catch((e) => { console.error(e); process.exit(1); });
module.exports = { judge, unlike };
