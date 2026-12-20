#!/usr/bin/env node
/**
 * Hotspot preview: renders a view's background at the game's 960x540 viewport with every
 * hotspot box, sprite anchor and the character's footprint drawn on top. Use it to review a
 * newly generated background against the existing hotspots BEFORE wiring it in, and again
 * after refitting.
 *
 * Usage:
 *   node tools/preview-hotspots.mjs <adventure.json> <view_id> [--image path] [--out file.png]
 *
 *   --image   Render this image instead of the view's background_file (e.g. a fresh
 *             Gemini output you haven't installed yet).
 *   --out     Output PNG (default: ./preview_<view_id>.png)
 *
 * Legend: gold = interactive object, blue = navigation, green dot + box = sprite
 * (bottom-center anchor and rendered size), red = character footprint (frame size × scale),
 * cyan = walk_area floor and walk_to stand points, red fill = blocked areas.
 * Options: --grid (label 960x720 coordinates), --floor '[[x,y],...]' (preview a candidate floor),
 *   --ghosts (draw the player's idle sprite at sample spots across the floor, to check he never
 *   seems to stand on or in front of painted furniture), --ghost-set <set> (draw the ghosts in another of his sprite
 *   sets: idle when the view starts him sitting), --clean (no hotspot boxes).
 *
 * --walks: ghosts along the engine's own shortest paths (walkable.ts findPath) between every pair of spots he walks
 *   between in this view (his start, each arrival `at`, each object's walk_to), one every 36 units: the walk lines,
 *   not only the stops, must keep his drawn figure off anything painted in the foreground (CLAUDE.md rule 16).
 *
 * --pose <id>[,<id>...]: draw each pose sprite (a hidden pass_through object a play_pose shows) as the game would,
 *   its first frame at its anchor, with a half-see-through ghost of the hero standing at the walk_to of every object
 *   whose interaction plays it: one picture to judge whether the pose is his size and nothing jumps.
 *
 * --stands: draw a ghost of the hero at every Hand/use stand spot (walk_to, or the engine's default: the floor point
 *   nearest the thing's anchor), facing the way he will, with a line to the thing; red when the stand-spot lint flags it
 *   (on a sprite, reaching from afar, his back to us as he speaks), and a STAND line per spot.
 *
 * --floors <floors.json>: draw (and --check) the walk_area this sidecar holds for the view ({"<view>": {"floor": [...],
 *   "blocked": [...]}}, what advkit.floors writes) instead of the one in adventure.json: a new floor before it is wired in.
 * --mask <png>: tint the painted floor of a floor mask (magenta on the painting, or white-on-black) on the picture.
 *
 * --check: prove the floor by numbers (exit 1 on a problem, before you look at the --ghosts picture). Every failing
 *   spot is listed (FLOOR lines) and marked red on the picture:
 *   - with --mask <png> (the room painted with its open floor in pure magenta, or white-on-black; advkit.floors):
 *     every floor edge point and inside point is at least --inset units (default 10) inside the painted floor;
 *   - always: the view's start spot, every walk_to of its objects and every set_view "at" into it are on the floor
 *     (a floor traced from a mask that is too strict loses a stand point the game needs);
 *   - always (a LOOK note): an arrival (the start spot, a set_view "at") on the floor's front edge (under 8 units of
 *     floor in front of her) with no way out in front of it: big foreground leaves painted green like ground cover put
 *     her standing on one (Follow the Water's grove, round 7);
 *   - always (a LOOK note, not a failure: a hotspot box is not the thing's footprint): the floor reaching under the
 *     base of a large object that is not a way out (a table, a bunk, a pod). Things that lie flat on the floor (the
 *     top of their box is floor too: a drain, a grate) and layer "floor" are skipped. Check each note on --ghosts.
 */
import { readFileSync, writeFileSync } from 'fs';
import { execFileSync } from 'child_process';
import { dirname, join } from 'path';
import { createCanvas, loadImage } from 'canvas';

const args = process.argv.slice(2);
const [file, viewId] = args;
if (!file || !viewId) { console.log('Usage: node tools/preview-hotspots.mjs <adventure.json> <view_id> [--image path] [--out file.png]'); process.exit(1); }
const opt = (n) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : undefined; };
const s = JSON.parse(readFileSync(file, 'utf8'));
const view = s.views.find((v) => v.id === viewId);
if (!view) { console.error(`No view "${viewId}"`); process.exit(1); }
const objs = Object.fromEntries(s.objects.map((o) => [o.id, o]));
const imgPath = opt('--image') || (view.background_file && join(dirname(file), view.background_file));
const out = opt('--out') || `preview_${viewId}.png`;

async function load(p) {
  try { return await loadImage(p); }
  catch { return loadImage(execFileSync('convert', [p, 'png:-'], { maxBuffer: 64 * 1024 * 1024 })); } // WebP etc.
}

const W = 960, H = 540, SY = 0.75;
const c = createCanvas(W, H); const g = c.getContext('2d');
g.fillStyle = '#0a1520'; g.fillRect(0, 0, W, H);
if (imgPath) {
  const im = await load(imgPath);
  const sc = Math.max(W / im.width, H / im.height); // object-fit: cover
  g.drawImage(im, (W - im.width * sc) / 2, (H - im.height * sc) / 2, im.width * sc, im.height * sc);
}
g.font = '11px sans-serif'; g.lineWidth = 2;
const label = (t, x, y, col) => { g.fillStyle = 'rgba(0,0,0,0.6)'; g.fillRect(x, y, g.measureText(t).width + 6, 14); g.fillStyle = col; g.fillText(t, x + 3, y + 11); };
// --grid: label 960x720 coordinates every 40 px (for picking floor points)
if (process.argv.includes('--grid')) {
  g.save(); g.lineWidth = 1; g.font = '9px sans-serif';
  for (let x = 0; x <= 960; x += 40) { g.strokeStyle = x % 200 ? 'rgba(255,255,255,0.12)' : 'rgba(255,255,255,0.35)'; g.beginPath(); g.moveTo(x, 0); g.lineTo(x, H); g.stroke(); if (x % 80 === 0) { g.fillStyle = '#fff'; g.fillText(String(x), x + 2, 10); } }
  for (let y = 0; y <= 720; y += 40) { const sy = y * SY; g.strokeStyle = y % 200 ? 'rgba(255,255,255,0.12)' : 'rgba(255,255,255,0.35)'; g.beginPath(); g.moveTo(0, sy); g.lineTo(W, sy); g.stroke(); if (y % 80 === 0) { g.fillStyle = '#fff'; g.fillText(String(y), 2, sy - 2); } }
  g.restore();
}
// Walk area: floor (cyan), blocked areas (red). --floor '<json>' previews a candidate floor.
let wa = view.walk_area;
if (opt('--floors')) {
  const side = JSON.parse(readFileSync(opt('--floors'), 'utf8'))[viewId];
  if (!side?.floor) { console.error(`--floors: no floor for "${viewId}" in ${opt('--floors')}`); process.exit(1); }
  wa = { ...(view.walk_area || {}), floor: side.floor, blocked: side.blocked };
}
if (opt('--floor')) wa = { ...(wa || {}), floor: JSON.parse(opt('--floor')) };
// --mask: the floor mask, read at 960x720 with hard edges (a pixel-art mask may be stored at game size)
let maskPx = null, maskMagenta = false;
if (opt('--mask')) {
  const mk = await load(opt('--mask'));
  const mc = createCanvas(960, 720); const mg = mc.getContext('2d');
  mg.imageSmoothingEnabled = false;
  mg.drawImage(mk, 0, 0, 960, 720);
  maskPx = mg.getImageData(0, 0, 960, 720).data;
  let n = 0; for (let i = 0; i < maskPx.length; i += 16) if (maskPx[i] > 195 && maskPx[i + 2] > 195 && maskPx[i + 1] < 100) n++;
  maskMagenta = n / (maskPx.length / 16) > 0.005;
}
const isMaskFloor = (x, y) => { const i = (Math.min(719, Math.max(0, Math.round(y))) * 960 + Math.min(959, Math.max(0, Math.round(x)))) * 4; return maskMagenta ? maskPx[i] > 195 && maskPx[i + 2] > 195 && maskPx[i + 1] < 100 : maskPx[i] > 200 && maskPx[i + 1] > 200 && maskPx[i + 2] > 200; };
if (maskPx) {
  g.save(); g.fillStyle = 'rgba(255,0,255,0.28)';
  for (let y = 0; y < 720; y += 4) for (let x = 0; x < 960; x += 2) if (isMaskFloor(x, y)) g.fillRect(x, y * SY, 2, 3);
  g.restore();
}
const poly = (pts, fill, stroke) => { if (!pts || pts.length < 2) return; g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y * SY) : g.moveTo(x, y * SY))); g.closePath(); g.fillStyle = fill; g.fill(); g.strokeStyle = stroke; g.stroke(); pts.forEach(([x, y]) => { g.fillStyle = stroke; g.fillRect(x - 3, y * SY - 3, 6, 6); }); };
if (wa?.floor) {
  poly(wa.floor, 'rgba(34,211,238,0.16)', '#22d3ee');
  for (const b of wa.blocked || []) poly(b, 'rgba(248,113,113,0.25)', '#f87171');
  label('floor', wa.floor[0][0], wa.floor[0][1] * SY, '#22d3ee');
}
const clean = process.argv.includes('--clean');
for (const id of clean ? [] : view.objects) {
  const o = objs[id]; if (!o) continue;
  const hidden = o.initially_visible === false;
  if (o.sprite) {
    const w = o.sprite.frame_width * o.sprite.scale, h = o.sprite.frame_height * o.sprite.scale;
    const ax = o.position.x, ay = o.position.y * SY;
    g.strokeStyle = '#4ade80'; g.setLineDash(hidden ? [4, 4] : []); g.strokeRect(ax - w / 2, ay - h, w, h);
    g.fillStyle = '#4ade80'; g.beginPath(); g.arc(ax, ay, 4, 0, Math.PI * 2); g.fill();
    label(id + (hidden ? ' (hidden)' : ''), ax - w / 2, ay - h, '#4ade80');
  } else {
    const nav = o.visual?.nav || id.startsWith('nav_');
    const col = nav ? '#60a5fa' : '#facc15';
    g.strokeStyle = col; g.setLineDash(hidden ? [4, 4] : []);
    g.strokeRect(o.position.x, o.position.y * SY, o.size.width, o.size.height * SY);
    label(id + (hidden ? ' (hidden)' : ''), o.position.x, o.position.y * SY, col);
  }
}
g.setLineDash([]);
// explicit stand points (walk_to) as small cyan crosses
for (const id of view.objects) { const o = objs[id]; const w = o?.walk_to; if (!w) continue; g.strokeStyle = '#22d3ee'; g.beginPath(); g.moveTo(w.x - 6, w.y * SY); g.lineTo(w.x + 6, w.y * SY); g.moveTo(w.x, w.y * SY - 6); g.lineTo(w.x, w.y * SY + 6); g.stroke(); }
// --ghosts: the player's idle sprite at sample floor points (outline vertices pulled inward + an interior grid).
if (process.argv.includes('--ghosts') && wa?.floor && s.character) {
  // the view's own sprite set (a spacesuit in orbit), else idle; a set can have its own frame size and scale
  const ch0 = s.character, set = ch0.sprite_sets[opt('--ghost-set') || view.character?.sprite_set] || ch0.sprite_sets.idle || Object.values(ch0.sprite_sets)[0];
  const sheet = await load(join(dirname(file), set.file));
  const dirs = set.directions || ['down']; const row = Math.max(0, dirs.indexOf('down'));
  const sc = (set.scale ?? ch0.scale ?? 1) * (wa.scale ?? 1), fw = set.frame_width ?? ch0.frame_width, fh = set.frame_height ?? ch0.frame_height;
  const inside = (x, y, pts) => { let a = false; for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) { const [xi, yi] = pts[i], [xj, yj] = pts[j]; if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) a = !a; } return a; };
  const ok = (x, y) => inside(x, y, wa.floor) && !(wa.blocked || []).some((b) => inside(x, y, b));
  const cx = wa.floor.reduce((a, p) => a + p[0], 0) / wa.floor.length, cy = wa.floor.reduce((a, p) => a + p[1], 0) / wa.floor.length;
  const pts = [];
  for (const [x, y] of wa.floor) { for (const f of [0.06, 0.15, 0.3]) { const px = x + (cx - x) * f, py = y + (cy - y) * f; if (ok(px, py)) { pts.push([px, py]); break; } } }
  const step = Number(opt('--ghost-step') || 110);
  for (let y = 0; y <= 720; y += step * 0.75) for (let x = step / 2; x < 960; x += step) if (ok(x, y) && !pts.some(([px, py]) => Math.hypot(px - x, (py - y) * 0.75) < step * 0.5)) pts.push([x, y]);
  pts.sort((a, b) => a[1] - b[1]);
  const ds = wa.depth_scale;
  const depth = (y, x = 0) => {
    if (!ds) return 1;
    let t;
    if (ds.far_at && ds.near_at) { const dx = ds.near_at[0] - ds.far_at[0], dy = ds.near_at[1] - ds.far_at[1]; t = ((x - ds.far_at[0]) * dx + (y - ds.far_at[1]) * dy) / ((dx * dx + dy * dy) || 1); }
    else t = (y - ds.far_y) / ((ds.near_y - ds.far_y) || 1);
    return ds.far + (ds.near - ds.far) * Math.max(0, Math.min(1, t));
  };
  for (const [x, y] of pts) {
    const k = sc * depth(y, x);
    g.drawImage(sheet, 0, row * fh, fw, fh, x - (fw * k) / 2, y * SY - fh * k, fw * k, fh * k);
    g.fillStyle = '#22d3ee'; g.beginPath(); g.arc(x, y * SY, 3, 0, Math.PI * 2); g.fill();
  }
  console.log(`ghosts at ${pts.length} spots`);
}
// --walks: ghosts along the shortest paths between the spots he walks between (see the header)
if (process.argv.includes('--walks') && wa?.floor && s.character) {
  const { walkGeometry } = await import('./lint/stand-spot.mjs');
  const geo = walkGeometry();
  if (!geo) console.log('--walks: esbuild or the client sources are missing; no paths drawn');
  else {
    const ch0 = s.character, set = ch0.sprite_sets[opt('--ghost-set') || 'idle'] || Object.values(ch0.sprite_sets)[0];
    const sheet = await load(join(dirname(file), set.file));
    const dirs = set.directions || ['down']; const row = Math.max(0, dirs.indexOf('down'));
    const sc = set.scale ?? ch0.scale ?? 1, fw = set.frame_width ?? ch0.frame_width, fh = set.frame_height ?? ch0.frame_height;
    const area = { ...wa };
    const spots = [];
    if (view.character && 'x' in view.character) spots.push([view.character.x, view.character.y]);
    const walk = (n) => { if (Array.isArray(n)) n.forEach(walk); else if (n && typeof n === 'object') {
      if (n.type === 'set_view' && n.view === viewId && n.at) spots.push(Array.isArray(n.at) ? n.at : [n.at.x, n.at.y]);
      Object.values(n).forEach(walk); } };
    walk(s.objects); walk(s.meters || []);
    for (const id of view.objects || []) { const o = objs[id]; if (o?.walk_to && typeof o.walk_to === 'object') spots.push([o.walk_to.x, o.walk_to.y]); }
    const uniq = [...new Map(spots.map((p) => [p.join(','), geo.nearestFloorPoint(area, { x: p[0], y: p[1] })])).values()];
    const drawn = [];
    for (let i = 0; i < uniq.length; i++) for (let j = i + 1; j < uniq.length; j++) {
      const path = geo.findPath(area, uniq[i], uniq[j]);
      const len = geo.pathLength(path);
      for (let d = 0; d <= len; d += 36) {
        const { pt } = geo.pointAlong(path, d);
        if (drawn.some((q) => Math.hypot(q.x - pt.x, q.y - pt.y) < 18)) continue;
        drawn.push(pt);
      }
      g.strokeStyle = '#facc15'; g.lineWidth = 1.5; g.beginPath();
      path.forEach((p, k) => (k ? g.lineTo(p.x, p.y * SY) : g.moveTo(p.x, p.y * SY))); g.stroke();
    }
    drawn.sort((a, b) => a.y - b.y);
    g.save(); g.globalAlpha = 0.6;
    for (const p of drawn) { const k = sc * geo.depthScaleAt(area, p.y, p.x); g.drawImage(sheet, 0, row * fh, fw, fh, p.x - (fw * k) / 2, p.y * SY - fh * k, fw * k, fh * k); }
    g.restore();
    console.log(`walks: ${uniq.length} spots, ${drawn.length} ghosts along their paths`);
  }
}
// --pose: pose sprites over a ghost of the hero where he stands to play them
if (opt('--pose') && s.character) {
  const ids = opt('--pose').split(',');
  const ch0 = s.character, set = ch0.sprite_sets.idle || Object.values(ch0.sprite_sets)[0];
  const heroSheet = await load(join(dirname(file), set.file));
  const hfw = set.frame_width ?? ch0.frame_width, hfh = set.frame_height ?? ch0.frame_height, hsc = (set.scale ?? ch0.scale ?? 1) * (wa?.scale ?? 1);
  const dsa = wa?.depth_scale;
  const depthAt = (x, y) => { if (!dsa) return 1; let t; if (dsa.far_at && dsa.near_at) { const dx = dsa.near_at[0] - dsa.far_at[0], dy = dsa.near_at[1] - dsa.far_at[1]; t = ((x - dsa.far_at[0]) * dx + (y - dsa.far_at[1]) * dy) / ((dx * dx + dy * dy) || 1); } else t = (y - dsa.far_y) / ((dsa.near_y - dsa.far_y) || 1); return dsa.far + (dsa.near - dsa.far) * Math.max(0, Math.min(1, t)); };
  const plays = (es, id) => (es || []).some((e) => ((e.type === 'play_pose' || e.type === 'start_hiding') && (e.object === id || (e.steps || []).some((st) => st.object === id))) || plays(e.then, id) || plays(e.else, id) || plays(e.effects, id) || (e.beats || []).some((b) => plays(b.effects, id)) || (e.choices || []).some((c) => plays(c.then, id)));
  for (const id of ids) {
    const o = objs[id]; if (!o?.sprite) { console.log(`--pose: no sprite object "${id}"`); continue; }
    const sp = o.sprite, sh = await load(join(dirname(file), sp.file)), k = sp.scale ?? 1;
    g.globalAlpha = 1;
    g.drawImage(sh, 0, 0, sp.frame_width, sp.frame_height, o.position.x - (sp.frame_width * k) / 2, o.position.y * SY - sp.frame_height * k, sp.frame_width * k, sp.frame_height * k);
    label(`${id} (pose)`, o.position.x - (sp.frame_width * k) / 2, o.position.y * SY - sp.frame_height * k, '#f472b6');
    for (const owner of s.objects.filter((x) => (x.interactions || []).some((it) => plays(it.then, id)))) {
      const w = owner.walk_to; if (!w) continue;
      const hk = hsc * depthAt(w.x, w.y);
      g.globalAlpha = 0.45;
      g.drawImage(heroSheet, 0, 0, hfw, hfh, w.x - (hfw * hk) / 2, w.y * SY - hfh * hk, hfw * hk, hfh * hk);
      g.globalAlpha = 1;
      g.strokeStyle = '#f472b6'; g.beginPath(); g.moveTo(w.x, w.y * SY); g.lineTo(o.position.x, o.position.y * SY); g.stroke();
      console.log(`pose ${id}: anchor (${o.position.x}, ${o.position.y}), ${Math.round(sp.frame_height * k)} px tall; the hero at ${owner.id}'s walk_to (${w.x}, ${w.y}) is ${Math.round(hfh * hk)} px tall`);
    }
  }
}
// --stands: where he ends up for every Hand/use (the engine's getApproach, tools/lint/stand-spot.mjs): a ghost of him
// facing the way he will, a line to the thing, and the stand-spot lint's verdict (red = on a sprite, far, or his back)
if (process.argv.includes('--stands') && s.character && wa?.floor) {
  const { viewStands, heroSet, figureShare } = await import('./lint/stand-spot.mjs');
  const v2 = { ...view, walk_area: wa };
  const hero = heroSet(s, v2), ch0 = s.character, set = ch0.sprite_sets[hero.name] || ch0.sprite_sets.idle || Object.values(ch0.sprite_sets)[0];
  const sheet = await load(join(dirname(file), set.file));
  const dirs = set.directions || ['down', 'left', 'right', 'up'];
  const rows = viewStands(s, v2, file);
  for (const r of rows) {
    const { x, y, facing, heroH } = r.spot, k = heroH * SY / hero.fh;
    const fw = hero.fw * k, fh = hero.fh * k;
    const mirror = facing === 'left' && !dirs.includes('left');
    const row = Math.max(0, dirs.indexOf(mirror ? 'right' : facing));
    g.save(); g.globalAlpha = 0.55;
    if (mirror) { g.translate(x, 0); g.scale(-1, 1); g.translate(-x, 0); }
    g.drawImage(sheet, 0, row * hero.fh, hero.fw, hero.fh, x - fw / 2, y * SY - fh, fw, fh);
    g.restore();
    const bad = r.on.length || r.reach || r.back;
    const o = objs[r.id], f = o.sprite ? { x: o.position.x, y: o.position.y - (o.sprite.frame_height * (o.sprite.scale ?? 1)) / SY / 2 } : { x: o.position.x + o.size.width / 2, y: o.position.y + o.size.height / 2 };
    const col = bad ? '#ff2d55' : '#a3e635';
    g.strokeStyle = col; g.lineWidth = 2; g.beginPath(); g.moveTo(x, y * SY); g.lineTo(f.x, f.y * SY); g.stroke();
    g.fillStyle = col; g.beginPath(); g.arc(x, y * SY, 4, 0, Math.PI * 2); g.fill();
    label(`${r.id} ${facing}`, x - fw / 2, y * SY + 4, col);
    const why = [r.on.length && `on ${r.on.join('+')}`, r.reach && `${r.reach.toFixed(1)} widths away`, r.back && 'his back to us as he speaks'].filter(Boolean);
    console.log(`STAND  ${r.id}: (${Math.round(x)}, ${Math.round(y)}) facing ${facing}${o.walk_to ? '' : ' (no walk_to: the floor point nearest its anchor)'}${why.length ? ' -- ' + why.join('; ') : ''}`);
  }
  console.log(`${rows.length} stand spot(s), ${rows.filter((r) => r.on.length || r.reach || r.back).length} flagged (figure ${Math.round(figureShare(s, file) * 100)}% of his frame wide)`);
}
// --check: the floor by numbers (see the header)
let checkProblems = null; const checkNotes = [];
if (process.argv.includes('--check')) {
  checkProblems = [];
  const fl = wa?.floor;
  if (!fl) checkProblems.push('no walk_area floor');
  else {
    const inside = (x, y, pts) => { let a = false; for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) { const [xi, yi] = pts[i], [xj, yj] = pts[j]; if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) a = !a; } return a; };
    const onFloor = (x, y) => inside(x, y, fl) && !(wa.blocked || []).some((b) => inside(x, y, b));
    if (maskPx) {
      const isFloor = isMaskFloor;
      const inset = Number(opt('--inset') || 10);
      const deep = (x, y) => { for (let a = 0; a < 16; a++) { const dx = Math.cos(a * Math.PI / 8) * inset, dy = Math.sin(a * Math.PI / 8) * inset; const qx = Math.min(959, Math.max(0, x + dx)), qy = Math.min(719, Math.max(0, y + dy)); if (!isFloor(qx, qy)) return false; } return isFloor(Math.min(959, x), Math.min(719, y)); };
      const off = [];
      for (let i = 0; i < fl.length; i++) {
        const [x0, y0] = fl[i], [x1, y1] = fl[(i + 1) % fl.length]; const n = Math.max(1, Math.round(Math.hypot(x1 - x0, y1 - y0) / 6));
        for (let t = 0; t < n; t++) { const x = x0 + (x1 - x0) * t / n, y = y0 + (y1 - y0) * t / n; if (!deep(x, y)) off.push([Math.round(x), Math.round(y)]); }
      }
      for (let y = 0; y < 720; y += 18) for (let x = 0; x < 960; x += 18) if (onFloor(x, y) && !isFloor(x, y)) off.push([x, y]);
      if (off.length) {
        // one line per run of neighbouring spots, so a long bad edge reads as one place
        const runs = [];
        for (const p of off) { const r = runs.find((q) => Math.hypot(q.at(-1)[0] - p[0], q.at(-1)[1] - p[1]) <= 26); if (r) r.push(p); else runs.push([p]); }
        checkProblems.push(`${off.length} floor spot(s) not ${inset} units inside the painted floor, in ${runs.length} place(s):`);
        for (const r of runs) {
          const xs = r.map((p) => p[0]), ys = r.map((p) => p[1]);
          checkProblems.push(`  ${r.length} spot(s) from (${Math.min(...xs)}, ${Math.min(...ys)}) to (${Math.max(...xs)}, ${Math.max(...ys)}): ${r.slice(0, 8).map((p) => `(${p})`).join(' ')}${r.length > 8 ? ' ...' : ''}`);
        }
      }
      for (const [x, y] of off) { g.fillStyle = '#ff2d55'; g.fillRect(x - 3, y * SY - 3, 6, 6); }
    }
    // the stand points the game needs: start spot, walk_to, set_view "at" into this view
    const need = [];
    if (view.character && Number.isFinite(view.character.x)) need.push(['the start spot', view.character.x, view.character.y]);
    for (const id of view.objects) { const w = objs[id]?.walk_to; if (w && Number.isFinite(w.x)) need.push([`${id}'s walk_to`, w.x, w.y]); }
    const ats = (es, where) => { for (const e of es || []) { if (!e || typeof e !== 'object') continue; if (e.type === 'set_view' && e.view === viewId && e.at) need.push([`set_view "at" (${where})`, e.at.x, e.at.y]); for (const k of ['then', 'else', 'effects', 'chain', 'on_enter']) if (Array.isArray(e[k])) ats(e[k], where); for (const b of e.beats || []) ats(b.effects, where); for (const c of e.choices || []) ats(c.then, where); } };
    for (const o of s.objects) for (const it of o.interactions || []) ats(it.then, o.id);
    for (const v of s.views) { ats(v.on_enter, v.id); for (const ev of v.events || []) ats(ev.then, v.id); }
    for (const ev of s.events || []) ats(ev.then || ev.effects, ev.id || 'event');
    // as the engine's isOnFloor (walkable.ts): a spot on the floor's outline counts (arrival-spots.mjs puts a door's
    // arrival there: the nearest floor point to the door), a spot on a blocked outline does not
    const segDist = (x, y, [x0, y0], [x1, y1]) => { const dx = x1 - x0, dy = y1 - y0, t = Math.max(0, Math.min(1, ((x - x0) * dx + (y - y0) * dy) / ((dx * dx + dy * dy) || 1))); return Math.hypot(x - x0 - t * dx, y - y0 - t * dy); };
    const onEdge = (x, y) => fl.some((p, i) => segDist(x, y, p, fl[(i + 1) % fl.length]) <= 1) && !(wa.blocked || []).some((b) => inside(x, y, b));
    for (const [what, x, y] of need) if (!onFloor(x, y) && !onEdge(x, y)) { checkProblems.push(`${what} (${x}, ${y}) is off the floor`); g.strokeStyle = '#ff2d55'; g.strokeRect(x - 6, y * SY - 6, 12, 12); }
    // an arrival (the start spot, a set_view "at") on the floor's FRONT edge: big foreground leaves are green
    // like ground cover, so a mask drawn round them puts her standing on one (Follow the Water's grove, round 7). A
    // LOOK note: check it on --ghosts, and exclude the foliage by box if she stands on it
    const goesOut = (es) => (es || []).some((e) => e.type === 'set_view' || goesOut(e.then) || goesOut(e.else) || goesOut(e.effects) || (e.beats || []).some((bt) => goesOut(bt.effects)));
    const exitBoxes = view.objects.map((id) => objs[id]).filter((o) => o && !o.sprite && (o.interactions || []).some((it) => goesOut(it.then)))
      .map((o) => [o.position.x, o.position.y, o.size?.width ?? 0, o.size?.height ?? 0]);
    // a way out in FRONT of the spot (its box starting at or below her feet): she came in from the front, fine
    const nearExit = (x, y) => exitBoxes.some(([bx, by, bw, bh]) => by >= y - 10 && Math.hypot(Math.max(bx - x, 0, x - bx - bw), Math.max(by - y, 0, y - by - bh)) < 80);
    const seenArrival = new Set();
    for (const [what, x, y] of need) {
      if (!/start spot|set_view/.test(what) || seenArrival.has(`${x},${y}`) || nearExit(x, y)) continue;   // a way in from the front is fine
      seenArrival.add(`${x},${y}`);
      // how much floor is in front of (below) her: none, or a sliver, means she stands at the floor's front edge
      if (x < 0 || x > 960) continue;                                               // a walk-in from off screen
      let d = 0; while (d < 8 && onFloor(x, y + d + 2)) d += 2;
      if (d < 8) checkNotes.push(`${what} (${x}, ${y}) is on the floor's front edge (${d} units of floor in front of her): if foliage is painted in front of her there, she stands on it (exclude it from the mask by box and move the spot back)`);
    }
    const leads = (es) => (es || []).some((e) => e.type === 'set_view' || leads(e.then) || leads(e.else) || leads(e.effects) || (e.beats || []).some((b) => leads(b.effects)));
    for (const id of view.objects) {
      const o = objs[id]; if (!o || o.pass_through || o.initially_visible === false || o.layer === 'floor') continue;
      if ((o.interactions || []).some((it) => leads(it.then))) continue;            // a way out may sit on the floor
      let x0, y0, w, h;
      if (o.sprite) { w = o.sprite.frame_width * (o.sprite.scale ?? 1); h = o.sprite.frame_height * (o.sprite.scale ?? 1) / SY; x0 = o.position.x - w / 2; y0 = o.position.y - h; }
      else { x0 = o.position.x; y0 = o.position.y; w = o.size?.width ?? 0; h = o.size?.height ?? 0; }
      if (w < 60 || h < 50) continue;                                               // small things lie on floors
      const share = (f0, f1) => { let n = 0, hit = 0; for (let y = y0 + h * f0; y <= y0 + h * f1; y += Math.max(2, h * 0.05)) for (let x = x0 + w * 0.1; x <= x0 + w * 0.9; x += Math.max(3, w / 12)) { n++; if (onFloor(x, y)) hit++; } return [n, hit]; };
      const [n, hit] = share(0.8, 0.98);
      const [nt, ht] = share(0.02, 0.2);
      if (nt && ht / nt > 0.5) continue;                                            // lies flat on the floor (a drain, a grate)
      if (n && hit / n > 0.34) checkNotes.push(`the floor reaches under ${id}'s box (${Math.round(100 * hit / n)}% of its base): if that is a solid thing, he will look like he stands on it; pull the floor back or block it (a box drawn over open floor is fine)`);
    }
  }
}
const ch = view.character;
if (ch && s.character && !clean) {
  const set = s.character.sprite_sets[ch.sprite_set] || {};
  const sc = set.scale ?? s.character.scale ?? 1, w = (set.frame_width ?? s.character.frame_width) * sc, h = (set.frame_height ?? s.character.frame_height) * sc;
  g.strokeStyle = '#f87171'; g.strokeRect(ch.x - w / 2, ch.y * SY - h, w, h);
  label('character', ch.x - w / 2, ch.y * SY - h, '#f87171');
}
writeFileSync(out, c.toBuffer('image/png'));
console.log(`Wrote ${out}`);
if (checkProblems) {
  for (const p of checkProblems) console.log(`FLOOR  ${viewId}: ${p}`);
  for (const p of checkNotes) console.log(`LOOK   ${viewId}: ${p}`);
  const nProb = checkProblems.filter((p) => !p.startsWith('  ')).length;
  console.log(nProb ? `${nProb} floor problem(s) in ${viewId}` : `floor of ${viewId}: ok`);
  process.exit(checkProblems.length ? 1 : 0);
}
