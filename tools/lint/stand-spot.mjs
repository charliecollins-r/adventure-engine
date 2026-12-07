// Stand spots: where the hero ends up for a Hand or an item use in a walking view, and whether that spot reads
// right. The spot is the engine's own (ScenarioEngine.getApproach): the object's walk_to pulled onto the floor, or,
// with none, the floor point nearest its anchor (a sprite's bottom-centre, a hotspot's bottom middle); he faces
// walk_to.facing, or turns toward the thing's middle (facingFromDelta), drawn as his idle set can draw it
// (resolveFacing). Look and Talk never walk him (he turns where he is), Move on an exit is a way out, and
// walk_to: false runs from where he is, so none of those has a stand spot. Warns, summarised per view:
//   (a) on top of something: his figure covers more than a quarter of a visible sprite object (the thing itself
//       included) whose feet are at his depth (he stands on the cat);
//   (b) reaching from afar: his figure is more than REACH hero widths from the hotspot's nearest edge;
//   (c) back to us: he arrives facing up and the interaction speaks a line, with no set_character facing in it
//       (nor a view change, a pose that hides him, or another speaker), unless character.talk_facing turns him.
// A spot that is right as it is goes in metadata.lint.stand_spot: object id -> why. See every spot drawn with:
//   node tools/preview-hotspots.mjs <scenario.json> <view> --stands
// The floor geometry is ported line for line from client/src/engine/walkable.ts (nearestFloorPoint, facingFromDelta,
// resolveFacing); tools/test/lint.test.mjs holds it to the engine's.
import { readFileSync } from 'fs';
import { createRequire } from 'module';
import { dirname, join } from 'path';
import { deep, list } from './util.mjs';
import { depthScaleAt } from './pose-fit.mjs';

/** How much of his idle frame's width his figure fills: the opaque columns of the sheet's first frame (read with
 *  node-canvas, synchronously), or FIGURE when there is no file or no canvas. Frames differ: 0.29 for The Harvest's
 *  pilot, 0.95 for Tilly, 0.7 for Gus. */
const shareCache = new Map();
export function figureShare(s, file) {
  const ch = s.character || {}, set = ch.sprite_sets?.idle || {};
  const sheet = set.file ?? ch.file ?? ch.sprite_file, fw = set.frame_width ?? ch.frame_width, fh = set.frame_height ?? ch.frame_height;
  if (!file || !sheet || !fw || !fh) return FIGURE;
  const path = join(dirname(file), sheet);
  if (shareCache.has(path)) return shareCache.get(path);
  let share = FIGURE;
  try {
    const { Image, createCanvas } = createRequire(import.meta.url)('canvas');
    const img = new Image(); img.src = readFileSync(path);
    const c = createCanvas(fw, fh), g = c.getContext('2d');
    g.drawImage(img, 0, 0, fw, fh, 0, 0, fw, fh);
    const a = g.getImageData(0, 0, fw, fh).data;
    let lo = fw, hi = -1;
    for (let x = 0; x < fw; x++) {
      let n = 0;
      for (let y = 0; y < fh; y++) if (a[(y * fw + x) * 4 + 3] > 40) n++;
      if (n > fh * 0.03) { lo = Math.min(lo, x); hi = Math.max(hi, x); }
    }
    if (hi >= lo) share = (hi - lo + 1) / fw;
  } catch { /* no canvas or no picture: the default */ }
  shareCache.set(path, share);
  return share;
}

export const REACH = 2.0;       // his figure's widths between him and the hotspot (body widths, read from his sheet)
export const COVER = 0.25;      // share of a sprite's box his figure may cover
export const DEPTH = 24;        // units between his feet and a sprite's feet that count as "the same depth"
export const FIGURE = 0.6;      // share of his frame width the figure fills when his sheet can't be read (frames carry air)

// ── walkable.ts, ported ────────────────────────────────────────────────────────
const EPS = 1e-6;
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
function toRing(poly) {
  const out = [];
  for (const [x, y] of poly || []) { const p = { x, y }; const l = out[out.length - 1]; if (!l || dist(l, p) > EPS) out.push(p); }
  if (out.length > 1 && dist(out[0], out[out.length - 1]) <= EPS) out.pop();
  return out;
}
function closestOnSegment(p, a, b) {
  const dx = b.x - a.x, dy = b.y - a.y, len2 = dx * dx + dy * dy;
  if (len2 === 0) return { x: a.x, y: a.y };
  const t = Math.max(0, Math.min(1, ((p.x - a.x) * dx + (p.y - a.y) * dy) / len2));
  return { x: a.x + t * dx, y: a.y + t * dy };
}
const onBoundary = (p, ring) => ring.some((a, i) => dist(p, closestOnSegment(p, a, ring[(i + 1) % ring.length])) <= EPS);
function rayInside(p, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const a = ring[i], b = ring[j];
    if ((a.y > p.y) !== (b.y > p.y)) { const x = a.x + ((p.y - a.y) * (b.x - a.x)) / (b.y - a.y); if (p.x < x) inside = !inside; }
  }
  return inside;
}
const rings = (area) => [toRing(area.floor), ...(area.blocked || []).map(toRing).filter((r) => r.length >= 3)];
export function isOnFloor(area, p) {
  const [floor, ...holes] = rings(area);
  if (floor.length < 3 || !(onBoundary(p, floor) || rayInside(p, floor))) return false;
  return holes.every((h) => onBoundary(p, h) || !rayInside(p, h));
}
export function nearestFloorPoint(area, p) {
  if (isOnFloor(area, p)) return { x: p.x, y: p.y };
  const rs = rings(area), cands = [];
  for (const ring of rs) for (let i = 0; i < ring.length; i++) { const pt = closestOnSegment(p, ring[i], ring[(i + 1) % ring.length]); cands.push({ pt, d: dist(p, pt) }); }
  cands.sort((a, b) => a.d - b.d);
  for (const c of cands) if (isOnFloor(area, c.pt)) return c.pt;
  return rs[0].length ? { ...rs[0][0] } : { x: p.x, y: p.y };
}
export function facingFromDelta(dx, dy) {
  const sy = dy * 0.75;
  if (Math.abs(dx) >= Math.abs(sy)) return dx >= 0 ? 'right' : 'left';
  return sy > 0 ? 'down' : 'up';
}
export function resolveFacing(want, directions, dx = 0) {
  const dirs = directions ?? ['down', 'left', 'right', 'up'];
  const can = (f) => dirs.includes(f) || (f === 'left' && dirs.includes('right'));
  if (can(want)) return want;
  const side = dx < 0 ? 'left' : 'right';
  return can(side) ? side : dirs[0];
}

// ── the spot ───────────────────────────────────────────────────────────────────
const walking = (s, v) => !!(s.character && v.character && Array.isArray(v.walk_area?.floor) && v.walk_area.floor.length >= 3);
const isExit = (o) => (o.interactions || []).some((i) => i.verb === 'move' && deep(i.then).some((e) => e.type === 'set_view' || e.type === 'game_over'));
const WALK_VERBS = new Set(['hand', 'take', 'use_item']);

/** The box the player sees for an object, in 960x720 units: a sprite's drawn frame (bottom-centre), else the hotspot. */
export function objectBox(o) {
  const sp = o.sprite;
  if (sp?.frame_width && sp?.frame_height) {
    const k = sp.scale ?? 1, w = sp.frame_width * k, h = (sp.frame_height * k) / 0.75;
    return { x: o.position.x - w / 2, y: o.position.y - h, w, h };
  }
  return { x: o.position?.x ?? 0, y: o.position?.y ?? 0, w: o.size?.width ?? 0, h: o.size?.height ?? 0 };
}

/** The engine's getObjectFocus: a sprite's middle, a hotspot's centre. */
function focusOf(o) {
  if (o.sprite) return { x: o.position.x, y: o.position.y - (o.sprite.frame_height * (o.sprite.scale ?? 1)) / 0.75 / 2 };
  return { x: o.position.x + o.size.width / 2, y: o.position.y + o.size.height / 2 };
}

/** His idle set in a view: its name, frame size, scale and the facings it draws. */
export function heroSet(s, v) {
  const ch = s.character || {};
  const name = v.character?.sprite_set ?? 'idle';
  const set = ch.sprite_sets?.[name] || ch.sprite_sets?.idle || {};
  return { name, fw: set.frame_width ?? ch.frame_width ?? 0, fh: set.frame_height ?? ch.frame_height ?? 0,
    scale: (set.scale ?? ch.scale ?? 1) * (v.character?.scale ?? 1), directions: set.directions };
}

/** Where he ends up for a Hand/use on this object in this view (the engine's getApproach), or null when he doesn't walk. */
export function standSpot(s, v, o, share = FIGURE) {
  if (!walking(s, v) || !o || o.walk_to === false) return null;
  const area = v.walk_area;
  let stand, want;
  if (o.walk_to) { stand = nearestFloorPoint(area, o.walk_to); want = o.walk_to.facing; }
  else stand = nearestFloorPoint(area, o.sprite ? { x: o.position.x, y: o.position.y } : { x: o.position.x + o.size.width / 2, y: o.position.y + o.size.height });
  const f = focusOf(o);
  if (!want) want = facingFromDelta(f.x - stand.x, f.y - stand.y);
  const hero = heroSet(s, v);
  const facing = resolveFacing(want, hero.directions, f.x - stand.x);
  const d = depthScaleAt(area, stand.y, stand.x);
  const fig = hero.fw * hero.scale * d * share, h = (hero.fh * hero.scale * d) / 0.75;
  return { x: stand.x, y: stand.y, facing, want, heroW: fig, heroH: h, figure: { x: stand.x - fig / 2, y: stand.y - h, w: fig, h } };
}

const area = (b) => Math.max(0, b.w) * Math.max(0, b.h);
function overlap(a, b) {
  const w = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x), h = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
  return w > 0 && h > 0 ? w * h : 0;
}
/** How far his figure is from a hotspot, on screen (vertical drawn at 0.75): sideways, and down to a thing on the floor
 *  in front of his feet. A thing above his head (a wall screen, a ceiling vent) is as close as the floor lets him get. */
function reachGap(fig, b) {
  const gx = Math.max(0, fig.x - (b.x + b.w), b.x - (fig.x + fig.w)), gy = Math.max(0, b.y - (fig.y + fig.h)) * 0.75;
  return Math.hypot(gx, gy);
}
const backdrop = (b) => b.w >= 480 || b.h >= 360;   // half the picture: a wall, the ceiling, the whole sky
const speaks = (e, heroName) => (e.type === 'message' && e.text) || (e.type === 'random_message' && e.messages?.length) ? (!e.speaker || e.speaker === heroName) : false;
const turns = (e) => (e.type === 'set_character' && e.facing && e.facing !== 'up') || e.type === 'set_view' || e.type === 'game_over' || (e.type === 'play_pose' && e.hide_player !== false) || e.type === 'traverse';
/** Does his first line come before anything that turns him round (or takes him off the screen)? In effect order. */
function backToUs(es, heroName) {
  for (const e of deep(es)) { if (turns(e)) return false; if (speaks(e, heroName)) return true; }
  return false;
}

/** Every stand spot in a view, with what is wrong with it: [{ id, spot, on: [ids], reach, back }]. */
export function viewStands(s, v, file) {
  const share = figureShare(s, file);
  if (!walking(s, v)) return [];
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const here = (v.objects || []).map((id) => objs.get(id)).filter(Boolean);
  // sprites that can be on screen with him: shown from the start, or by a show_object (a hidden pass_through prop that
  // only flashes up for a moment, like a pose or a run, is not)
  const shown = new Set();
  for (const o of s.objects || []) for (const i of o.interactions || []) for (const e of deep(i.then)) if (e.type === 'show_object') shown.add(e.object);
  for (const ev of s.events || []) for (const e of deep(ev.then || ev.effects)) if (e.type === 'show_object') shown.add(e.object);
  const sprites = here.filter((o) => o.sprite?.frame_width && (o.initially_visible !== false || (shown.has(o.id) && !o.sprite.pass_through)));
  const heroName = s.character?.name;
  const out = [];
  for (const o of here) {
    const its = (o.interactions || []).filter((i) => WALK_VERBS.has(i.verb));
    if (!its.length || isExit(o) || o.walk_to === false) continue;
    const spot = standSpot(s, v, o, share);
    if (!spot) continue;
    const on = sprites.filter((p) => Math.abs(p.position.y - spot.y) <= DEPTH && overlap(spot.figure, objectBox(p)) > COVER * area(objectBox(p))).map((p) => p.id);
    const g = backdrop(objectBox(o)) ? 0 : reachGap(spot.figure, objectBox(o));
    const reach = spot.heroW > 0 && g > REACH * spot.heroW ? g / spot.heroW : 0;
    // character.talk_facing "side"/"camera": the engine turns him round for his own lines, so his back is never to us
    const turnsToTalk = ['side', 'camera'].includes(s.character?.talk_facing);
    const back = !turnsToTalk && spot.facing === 'up' && o.walk_to?.facing !== 'up' && its.some((i) => backToUs(i.then, heroName));
    out.push({ id: o.id, spot, on, reach, back });
  }
  return out;
}

export function check(s, ctx = {}) {
  if (!s.character) return [];
  const prefix = ctx.prefix || '';
  const ok = s.metadata?.lint?.stand_spot || {};
  const on = [], far = [], back = [];
  for (const v of s.views || []) {
    if (prefix && !v.id.startsWith(prefix)) continue;
    for (const r of viewStands(s, v, ctx.file)) {
      if (ok[r.id]) continue;
      const at = `${r.id} (${Math.round(r.spot.x)},${Math.round(r.spot.y)})`;
      if (r.on.length) on.push({ v: v.id, t: `${at} on ${r.on.join('+')}` });
      if (r.reach) far.push({ v: v.id, t: `${at} ${r.reach.toFixed(1)} widths` });
      if (r.back) back.push({ v: v.id, t: at });
    }
  }
  const byView = (xs) => {
    const m = new Map();
    for (const x of xs) { if (!m.has(x.v)) m.set(x.v, []); m.get(x.v).push(x.t); }
    return list([...m].map(([v, ts]) => `${v} ${ts.length > 1 ? `x${ts.length} ` : ''}(${list(ts, 3)})`), 6);
  };
  const out = [];
  const fix = 'give it a walk_to on open floor beside the thing, facing it, or list it in metadata.lint.stand_spot with why; see them with preview-hotspots.mjs <view> --stands';
  if (on.length) out.push(`stand spot: ${on.length} Hand/use spot(s) put him on top of a sprite (his figure covers over ${COVER * 100}% of it, feet at the same depth): ${byView(on)}. ${fix[0].toUpperCase() + fix.slice(1)}`);
  if (far.length) out.push(`stand spot: ${far.length} Hand/use spot(s) leave him reaching from afar (more than ${REACH} of his figure's widths between him and the hotspot): ${byView(far)}. ${fix[0].toUpperCase() + fix.slice(1)}`);
  if (back.length) out.push(`stand spot: ${back.length} Hand/use spot(s) end with his back to us while he speaks (he faces up, no set_character facing): ${byView(back)}. Give walk_to a side facing, or add {"type": "set_character", "facing": "down"} before the line`);
  return out;
}
