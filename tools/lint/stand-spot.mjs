// Stand spots: where the hero ends up in a walking view, and whether that spot reads right. Three kinds of spot:
//   - Hand/use: the engine's own (AdventureEngine.getApproach): the object's walk_to pulled onto the floor, or, with
//     none, the floor point nearest its anchor (a sprite's bottom-centre, a hotspot's bottom middle); he faces
//     walk_to.facing, or turns toward the thing's middle (facingFromDelta), drawn as his idle set can draw it
//     (resolveFacing). Move on an exit is a way out, and walk_to: false runs from where he is: no stand spot.
//   - arrival: a set_view into a walking view (from a Move, a dialogue choice, a traverse's or pose's then, a
//     delay_then, an event, a view's on_enter: anywhere): its "at", where he is put or walked in to (a walk-out's far
//     end), or with no "at" the view's own character spot.
//   - range approach: a Look or Talk with a look_range/talk_range he is out of walks him until he is in range
//     (AdventureEngine.getLookApproach: lookStop on findPath toward the Hand/use spot); checked from the view's start
//     spot and every arrival spot into it. Without a range Look and Talk never walk him (he turns where he is).
// Warns, summarised per view:
//   (a) on top of something: his figure covers more than a quarter of any visible sprite object in the view (the
//       thing itself included; shown from the start, by show_object or by visible_when/visible_with, and where a
//       move_object leaves it) whose feet are at his depth (he stands on the cat, he walks in on top of a guard);
//   (b) reaching from afar (Hand/use): his figure is more than REACH hero widths from the hotspot's nearest edge;
//   (d) in front (Hand/use; opt-in, metadata.lint.stand_spot_hides: true): his figure covers more than a quarter of a sprite drawn behind him (feet more than DEPTH
//       farther back) that the player watches: a person (answers Talk) or a sprite that shows a change (appears later,
//       visible_when/visible_with, where a move_object left it): the far ship in the window, the person across the
//       counter. Never the thing clicked itself or what the click hides (a pickup);
//   (e) at the foot of a cut (arrivals; opt-in, metadata.lint.stand_spot_cut: true): his feet are within a fifth of
//       his drawn height there (CUT_SHARE; CUT units when his sheet's size is unknown) below the foot of something cut
//       out of the floor, whatever it was cut for (a plant, a prop, a fire) (the floor stops just above him, and beside it the floor
//       reaches higher, so it is a thing in the floor, not its back edge): a fire ring, a fern clump, a stump. The
//       exclusion probably stops short of the thing's front edge, and his boots stand on it (Follow the Water round 11:
//       she arrived with her boots on Don Tito's fire stones). Extend the floor mask's exclude box past the thing's
//       front plus his boots' depth, or move the "at" (round 12: a fixed 24 units let her arrive in the chicle
//       grove's cooking fire, its cut too short for her 230-unit figure);
//   (f) in a death zone (arrivals; always on): the spot is inside a walk_area.zones region whose flag an event reads
//       with a game_over in its effects (the reservoir's croc bank: walking in onto it would kill on arrival);
//   (g) over what she uses (opt-in, metadata.lint.stand_spot_over: true; the Marguerite, round 12): a Hand/use spot
//       whose figure covers more than a quarter of a sprite the click itself plays on (a play_animation, set_animation
//       or move_object of another object: the scorpionfish flaring on the crate's lid), drawn behind him, so the
//       reaction plays behind his back; and an arrival "at" off every floor the view can have (its walk_area and each
//       walk_area_variants floor, more than OFF_FLOOR units outside): a spot over furniture or a wall (she came back
//       into the music salon lying across the gramophone's table);
//   (c) back to us (Hand/use): he arrives facing up and the interaction speaks a line, with no set_character facing in
//       it (nor a view change, a pose that hides him, or another speaker), unless character.talk_facing turns him.
// A spot that is right as it is goes in metadata.lint.stand_spot, with why: an object id (every spot for it), or
// "look:<id>" / "talk:<id>" (its range approach only), "hide:<id>" (check (d) only), or "arrive:<view>:<x>,<y>" (one arrival spot). See the Hand/use
// spots drawn with:
//   node tools/preview-hotspots.mjs <adventure.json> <view> --stands
// The Hand/use geometry is ported line for line from client/src/engine/walkable.ts (nearestFloorPoint,
// facingFromDelta, resolveFacing); tools/test/lint.test.mjs holds it to the engine's. The range approaches use the
// engine's own findPath and lookStop (walkable.ts bundled with esbuild; skipped when it can't be).
import { readFileSync, mkdtempSync } from 'fs';
import { createRequire } from 'module';
import { dirname, join } from 'path';
import { tmpdir } from 'os';
import { fileURLToPath } from 'url';
import { children, deep, list } from './util.mjs';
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
export const CUT = 24;         // units below the foot of a cut that count as "standing on its edge" when his height is unknown (check e)
export const CUT_SHARE = 0.2;  // ... else this share of his drawn height at that depth

/** Check (e): p is on the floor, the floor stops within CUT units straight above it, and within 80 units either side the
 *  floor goes on higher than that cut's foot (a notch or hole in the floor: a thing cut out of it, not its back edge). */
export function atFootOfCut(area, p, cut = CUT) {
  if (!area?.floor || !isOnFloor(area, p)) return false;
  let gap = null;
  for (let d = 4; d <= cut; d += 2) if (!isOnFloor(area, { x: p.x, y: p.y - d })) { gap = d; break; }
  if (gap == null) return false;
  const foot = p.y - gap;
  for (let dx = -80; dx <= 80; dx += 8) for (let d = 24; d <= 200; d += 8) if (isOnFloor(area, { x: p.x + dx, y: foot - d })) return true;
  return false;
}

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
    scale: (set.scale ?? ch.scale ?? 1) * (v.character?.scale ?? 1), directions: set.directions, hitbox: set.hitbox };
}

/** The set's `hitbox` for a facing, in frame pixels, mirrored with the frame (the engine's setHitbox in
 *  client/src/engine/hitbox.ts), or null: then the figure is the frame's width × share, feet to the frame's top. */
export function heroHitbox(hero, facing) {
  const h = hero.hitbox;
  if (!h) return null;
  const dirs = hero.directions ?? ['down', 'left', 'right', 'up'], f = facing ?? 'down';
  const row = Math.max(0, dirs.indexOf(f)), mirrored = f === 'left' && !dirs.includes('left');
  const b = typeof h.width === 'number' ? h : h[dirs[row] ?? f];
  if (!b || typeof b.width !== 'number') return null;
  const x = b.x ?? 0;
  return { x: mirrored ? hero.fw - x - b.width : x, y: b.y ?? 0, width: b.width, height: b.height };
}

/** His body box in world units with his feet at p: the set's hitbox placed on the frame, or null. */
function hitFigure(hero, p, d, facing) {
  const hb = heroHitbox(hero, facing);
  if (!hb) return null;
  const k = hero.scale * d;
  return { x: p.x + (hb.x - hero.fw / 2) * k, y: p.y - ((hero.fh - hb.y) * k) / 0.75, w: hb.width * k, h: (hb.height * k) / 0.75 };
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
  const hit = hitFigure(hero, stand, d, facing);
  if (hit) return { x: stand.x, y: stand.y, facing, want, heroW: hit.w, heroH: hit.h, figure: hit };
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

/** The sprite objects in a view that can be on screen with him: shown from the start, by a show_object, or by derived
 *  visibility (visible_when / visible_with: a sprite that appears later, the cat eating once it is fed); a hidden
 *  pass_through prop that only flashes up for a moment, like a pose or a run, is not. Each sprite a move_object runs
 *  and leaves standing (no hide_at_end) is also there where its run ends, as `<id>@end`; not a run staged inside a
 *  `play_pose` whose `then` ends the game in a loss, or beside a pose or walk that does (a guard stepping in over a
 *  death: the card comes up over it). */
const shownCache = new WeakMap();
function shownAndRuns(s) {
  let r = shownCache.get(s);
  if (r) return r;
  const shown = new Set(), ends = new Map();
  const scan = (es) => {
    const all = deep(es);
    // the runs staged on the way into a death: inside a pose whose `then` loses, or beside a pose or walk that does
    const fatal = new Set();
    const dies = (e) => ['play_pose', 'traverse'].includes(e?.type) && deep(e.then).some((f) => f.type === 'game_over' && f.result !== 'win');
    const walk = (l) => {
      if (!Array.isArray(l)) return;
      const doomed = l.some(dies);
      for (const e of l) {
        if (!e || typeof e !== 'object') continue;
        if (doomed && e.type === 'move_object') fatal.add(e);
        if (dies(e)) for (const st of e.steps || []) for (const f of deep(st?.effects)) fatal.add(f);
        for (const c of children(e)) walk(c);
      }
    };
    walk(es);
    for (const e of all) {
    if (e.type === 'show_object') shown.add(e.object);
    if (e.type === 'move_object' && !fatal.has(e) && e.object && Array.isArray(e.path) && e.path.length && !e.hide_at_end && !e.fade_out) {
      const end = e.path[e.path.length - 1];
      const p = Array.isArray(end) ? { x: end[0], y: end[1] } : end;
      if (Number.isFinite(p?.x) && Number.isFinite(p?.y)) {
        if (!ends.has(e.object)) ends.set(e.object, new Map());
        ends.get(e.object).set(`${p.x},${p.y}`, p);
      }
    }
  } };
  for (const o of s.objects || []) for (const i of o.interactions || []) scan(i.then);
  for (const ev of s.events || []) scan(ev.then || ev.effects);
  for (const v of s.views || []) scan(v.on_enter);
  for (const it of s.items || []) for (const x of it.examine || []) scan(x.then);
  for (const c of s.combinations || []) scan(c.then);
  for (const w of s.puzzle_widgets || []) { scan(w.on_solve); scan(w.on_fail); }
  r = { shown, ends };
  shownCache.set(s, r);
  return r;
}
export function visibleSprites(s, v) {
  const { shown, ends } = shownAndRuns(s);
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const derived = (o) => o.visible_with !== undefined || (Array.isArray(o.visible_when) && o.visible_when.length > 0);
  const out = (v.objects || []).map((id) => objs.get(id)).filter((o) => o?.sprite?.frame_width && o.position
    && (o.initially_visible !== false || ((shown.has(o.id) || derived(o)) && !o.sprite.pass_through)));
  for (const o of [...out]) for (const p of ends.get(o.id)?.values() ?? []) {
    if (Math.abs(p.x - o.position.x) < 1 && Math.abs(p.y - o.position.y) < 1) continue;
    out.push({ ...o, id: `${o.id}@end`, position: { x: p.x, y: p.y } });
  }
  return out;
}

/** A sprite the player watches: a person (it, or the object it goes with, answers Talk), or one that shows a change
 *  (it appears later: initially hidden, visible_when, visible_with; or it is where a move_object left it). */
function watched(s, o, objs) {
  const talks = (x) => (x?.interactions || []).some((i) => i.verb === 'talk');
  if (talks(o) || (o.visible_with && talks(objs.get(o.visible_with)))) return true;
  return o.id.endsWith('@end') || o.initially_visible === false || o.visible_with !== undefined || (Array.isArray(o.visible_when) && o.visible_when.length > 0);
}

/** His figure's box with his feet at p in view v (his idle set, the depth scale there). */
/** Check (e)'s reach at p: a fifth of his drawn height at that depth in units, or CUT when his sheet's size is unknown. */
export function cutReach(s, v, p) {
  const hero = heroSet(s, v);
  if (!hero.fh) return CUT;
  return CUT_SHARE * (hero.fh * hero.scale * depthScaleAt(v.walk_area, p.y, p.x)) / 0.75;
}

/** Check (f): "flag=value" for every walk_area zone flag an event's trigger reads (flag_is, any depth) while its effects,
 *  at any depth, end the game in a loss: a floor zone that kills. */
export function deathZoneFlags(s) {
  const out = new Set();
  const reads = (c, acc) => {
    for (const x of Array.isArray(c) ? c : [c]) {
      if (!x || typeof x !== 'object') continue;
      if (x.type === 'flag_is' && x.flag) acc.push(`${x.flag}=${x.value ?? 'true'}`);
      if (x.conditions) reads(x.conditions, acc);
    }
    return acc;
  };
  for (const e of s.events || []) {
    if (!deep(e.effects).some((f) => f.type === 'game_over' && f.result !== 'win')) continue;
    for (const k of reads(e.trigger ? [e.trigger] : e.when, [])) out.add(k);
  }
  return out;
}

/** How far outside every floor an arrival may be (units) before (g) calls it off the floor. */
export const OFF_FLOOR = 8;
/** Whether p is on (or within OFF_FLOOR of) one of the floors the view can have: its walk_area and each variant's. */
export function onSomeFloor(v, p) {
  const floors = [v.walk_area?.floor, ...(v.walk_area_variants || []).map((w) => w.walk_area?.floor)].filter((f) => Array.isArray(f) && f.length > 2);
  if (!floors.length) return true;
  const d = OFF_FLOOR;
  const probes = [p, { x: p.x + d, y: p.y }, { x: p.x - d, y: p.y }, { x: p.x, y: p.y + d }, { x: p.x, y: p.y - d }];
  return floors.some((f) => probes.some((q) => inPoly(q, f)));
}

const inPoly = (p, poly) => {
  let c = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > p.y) !== (yj > p.y) && p.x < ((xj - xi) * (p.y - yi)) / (yj - yi) + xi) c = !c;
  }
  return c;
};

/** The deadly zone p stands in ("flag=value"), or null. */
export function deathZoneAt(v, p, deadly) {
  for (const z of v.walk_area?.zones || []) {
    const k = `${z.flag}=${z.value ?? 'true'}`;
    if (deadly.has(k) && Array.isArray(z.region) && inPoly(p, z.region)) return k;
  }
  return null;
}

export function figureAt(s, v, p, share = FIGURE) {
  const hero = heroSet(s, v), d = depthScaleAt(v.walk_area, p.y, p.x);
  const hit = hitFigure(hero, p, d, p.facing ?? v.character?.facing);
  if (hit) return hit;
  const w = hero.fw * hero.scale * d * share, h = (hero.fh * hero.scale * d) / 0.75;
  return { x: p.x - w / 2, y: p.y - h, w, h };
}

/** The sprites his figure stands on at p: over COVER of a sprite's box, feet within DEPTH of his. */
export function onSprites(sprites, p, fig) {
  return sprites.filter((o) => Math.abs(o.position.y - p.y) <= DEPTH && overlap(fig, objectBox(o)) > COVER * area(objectBox(o))).map((o) => o.id);
}

/** The sprites his figure hides at p: drawn behind him (feet more than DEPTH farther back than his, not a floor or
 *  front layer, not a backdrop-sized picture) and over COVER of their box under his figure: the far schooner in the
 *  window, a person across the counter. */
export function hidesSprites(sprites, p, fig) {
  return sprites.filter((o) => o.position.y < p.y - DEPTH && o.layer !== 'floor' && o.layer !== 'front' && !backdrop(objectBox(o))
    && overlap(fig, objectBox(o)) > COVER * area(objectBox(o))).map((o) => o.id);
}

/** Every set_view anywhere in the adventure, with where it puts him: [{ view, at, where, placement }] (objects'
 *  interactions with dialogue choices, delays, sequences and poses' then inside them; events; views' on_enter; items'
 *  examine; combinations). A set_view with no "at" puts him on the view's own character spot (`placement: true`). */
export function arrivals(s) {
  const out = [];
  const byId = new Map((s.views || []).map((v) => [v.id, v]));
  const scan = (es, where) => { for (const e of deep(es)) {
    if (e.type !== 'set_view' || !e.view) continue;
    if (e.at && Number.isFinite(e.at.x) && Number.isFinite(e.at.y)) out.push({ view: e.view, at: e.at, where });
    else if (!e.at && byId.get(e.view)?.character) { const c = byId.get(e.view).character; out.push({ view: e.view, at: { x: c.x, y: c.y }, where, placement: true }); }   // no "at": the view's own spot
  } };
  for (const o of s.objects || []) for (const i of o.interactions || []) scan(i.then, `${o.id} [${i.verb}]`);
  for (const ev of s.events || []) scan(ev.then || ev.effects, `event ${ev.id}`);
  for (const v of s.views || []) scan(v.on_enter, `${v.id} on_enter`);
  for (const it of s.items || []) for (const x of it.examine || []) scan(x.then, `item ${it.id}`);
  for (const c of s.combinations || []) scan(c.then, 'combination');
  return out;
}

// walkable.ts itself (findPath, lookStop, lookDistance), bundled once with esbuild: the range approaches follow his
// real path. null when esbuild or the client sources aren't there (the range checks are then skipped).
let engineGeo;
export function walkGeometry() {
  if (engineGeo !== undefined) return engineGeo;
  try {
    const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
    const esbuild = createRequire(join(root, 'client', 'package.json'))('esbuild');
    const out = join(mkdtempSync(join(tmpdir(), 'stand-spot-')), 'walk.cjs');
    esbuild.buildSync({ stdin: { contents: "export * from './walkable';", resolveDir: join(root, 'client/src/engine'), loader: 'ts' },
      bundle: true, platform: 'node', format: 'cjs', outfile: out, logLevel: 'error' });
    engineGeo = createRequire(out)(out);
  } catch { engineGeo = null; }
  return engineGeo;
}

/** The engine's look/talk range for an object in a view (getLookRange): its own, the view's, the setting's; null for
 *  none, an exit, walk_to: false or a view he doesn't walk in. */
export function rangeOf(s, v, o, verb) {
  if (!walking(s, v) || !o || o.walk_to === false || isExit(o)) return null;
  const key = verb === 'talk' ? 'talk_range' : 'look_range';
  const r = o[key] ?? v[key] ?? s.setting?.[key];
  return typeof r === 'number' && r > 0 ? r : null;
}

/** Where a Look/Talk with a range walks him from each start (the view's start spot, every arrival into it):
 *  [{ id, verb, from, stop, on: [ids] }] for the stops that put him on a sprite. */
export function rangeApproaches(s, v, file, starts = null) {
  if (!walking(s, v)) return [];
  const W = walkGeometry();
  if (!W) return [];
  const share = figureShare(s, file);
  const area = v.walk_area, sprites = visibleSprites(s, v);
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const from = starts ?? [{ x: v.character.x, y: v.character.y, what: 'its start spot' },
    ...arrivals(s).filter((a) => a.view === v.id).map((a) => ({ x: a.at.x, y: a.at.y, what: `arriving at (${a.at.x},${a.at.y})` }))];
  const out = [], seen = new Set();
  for (const id of v.objects || []) {
    const o = objs.get(id);
    for (const verb of ['look', 'talk']) {
      if (verb === 'talk' && !(o?.interactions || []).some((i) => i.verb === 'talk')) continue;
      const range = rangeOf(s, v, o, verb);
      if (range === null) continue;
      const stand = standSpot(s, v, o, share);
      if (!stand) continue;
      for (const f of from) {
        const here = W.isOnFloor(area, f) ? f : W.nearestFloorPoint(area, f);
        if (W.lookDistance(area, here, stand) <= range) continue;
        const stop = W.lookStop(area, W.findPath(area, here, stand), stand, range);
        const key = `${id} ${verb} ${Math.round(stop.x)},${Math.round(stop.y)}`;
        if (seen.has(key)) continue;
        seen.add(key);
        const on = onSprites(sprites, stop, figureAt(s, v, stop, share));
        if (on.length) out.push({ id, verb, from: f.what, stop, on });
      }
    }
  }
  return out;
}

/** Every stand spot in a view, with what is wrong with it: [{ id, spot, on: [ids], hides: [ids], reach, back }]. */
export function viewStands(s, v, file) {
  const share = figureShare(s, file);
  if (!walking(s, v)) return [];
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const here = (v.objects || []).map((id) => objs.get(id)).filter(Boolean);
  // sprites that can be on screen with him: shown from the start, or by a show_object (a hidden pass_through prop that
  // only flashes up for a moment, like a pose or a run, is not)
  const sprites = visibleSprites(s, v);
  const heroName = s.character?.name;
  const out = [];
  for (const o of here) {
    const its = (o.interactions || []).filter((i) => WALK_VERBS.has(i.verb));
    if (!its.length || isExit(o) || o.walk_to === false) continue;
    const spot = standSpot(s, v, o, share);
    if (!spot) continue;
    const on = onSprites(sprites, spot, spot.figure);
    // (d) only for sprites worth watching: a person (answers Talk, or goes with one that does) or a sprite that shows
    // a change (it appears later, or a run leaves it there); never the thing itself or what this click takes away
    const gone = new Set([o.id]);
    for (const i of its) for (const e of deep(i.then)) if (e.type === 'hide_object' && e.object) gone.add(e.object);
    const hides = hidesSprites(sprites.filter((x) => !gone.has(x.id) && !gone.has(x.id.replace(/@end$/, '')) && watched(s, x, objs)), spot, spot.figure);
    const g = backdrop(objectBox(o)) ? 0 : reachGap(spot.figure, objectBox(o));
    const reach = spot.heroW > 0 && g > REACH * spot.heroW ? g / spot.heroW : 0;
    // character.talk_facing "side"/"camera": the engine turns him round for his own lines, so his back is never to us
    const turnsToTalk = ['side', 'camera'].includes(s.character?.talk_facing);
    const back = !turnsToTalk && spot.facing === 'up' && o.walk_to?.facing !== 'up' && its.some((i) => backToUs(i.then, heroName));
    // (g) the sprites the click plays on (not the thing itself, nor what it takes away), behind him
    const plays = new Set();
    for (const i of its) for (const e of deep(i.then)) {
      if (['play_animation', 'set_animation', 'move_object'].includes(e.type) && e.object && !gone.has(e.object)) plays.add(e.object);
    }
    const over = plays.size ? hidesSprites(sprites.filter((x) => plays.has(x.id) || plays.has(x.id.replace(/@end$/, ''))), spot, spot.figure) : [];
    out.push({ id: o.id, spot, on, hides, reach, back, over });
  }
  return out;
}

export function check(s, ctx = {}) {
  if (!s.character) return [];
  const prefix = ctx.prefix || '';
  const ok = s.metadata?.lint?.stand_spot || {};
  const on = [], far = [], back = [], hide = [];
  const hidesOn = s.metadata?.lint?.stand_spot_hides === true;   // check (d) is opt-in
  const overOn = s.metadata?.lint?.stand_spot_over === true;     // check (g) is opt-in
  const over = [], offFloor = [];
  for (const v of s.views || []) {
    if (prefix && !v.id.startsWith(prefix)) continue;
    for (const r of viewStands(s, v, ctx.file)) {
      if (ok[r.id]) continue;
      const at = `${r.id} (${Math.round(r.spot.x)},${Math.round(r.spot.y)})`;
      if (r.on.length) on.push({ v: v.id, t: `${at} on ${r.on.join('+')}` });
      if (hidesOn && r.hides?.length && !ok[`hide:${r.id}`]) hide.push({ v: v.id, t: `${at} hides ${r.hides.join('+')}` });
      if (r.reach) far.push({ v: v.id, t: `${at} ${r.reach.toFixed(1)} widths` });
      if (overOn && r.over?.length && !ok[`over:${r.id}`]) over.push({ v: v.id, t: `${at} in front of ${r.over.join('+')}` });
      if (r.back) back.push({ v: v.id, t: at });
    }
  }
  // arrivals: a set_view "at" that puts (or walks) him in on top of a sprite
  const arrive = [], cut = [], death = [], seenAt = new Set();
  let cutMax = 0;
  const deadly = deathZoneFlags(s);
  const cutOn = s.metadata?.lint?.stand_spot_cut === true;   // check (e) is opt-in
  const views = new Map((s.views || []).map((v) => [v.id, v]));
  const share = s.character ? figureShare(s, ctx.file) : FIGURE;
  for (const a of arrivals(s)) {
    const v = views.get(a.view);
    if (!v || !walking(s, v) || (prefix && !v.id.startsWith(prefix))) continue;
    const key = `arrive:${v.id}:${a.at.x},${a.at.y}`;
    if (ok[key] || seenAt.has(key)) continue;
    seenAt.add(key);
    const on = onSprites(visibleSprites(s, v), a.at, figureAt(s, v, a.at, share));
    if (on.length) arrive.push({ v: v.id, t: `(${a.at.x},${a.at.y})${a.placement ? ' (no "at": the view\'s own spot)' : ''} from ${a.where} on ${on.join('+')}` });
    if (cutOn && v.walk_area) {
      const n = cutReach(s, v, a.at);
      if (atFootOfCut(v.walk_area, a.at, n)) { cut.push({ v: v.id, t: `(${a.at.x},${a.at.y}) from ${a.where}` }); cutMax = Math.max(cutMax, n); }
    }
    if (overOn && !onSomeFloor(v, a.at)) offFloor.push({ v: v.id, t: `(${a.at.x},${a.at.y}) from ${a.where}` });
    const z = deathZoneAt(v, a.at, deadly);
    if (z) death.push({ v: v.id, t: `(${a.at.x},${a.at.y})${a.placement ? ' (the view\'s own spot)' : ''} from ${a.where} in ${z}` });
  }
  // the view's own spot (a password, a test start, a set_view with no "at" or a tour put him there) in a death zone
  for (const v of s.views || []) {
    if (!walking(s, v) || (prefix && !v.id.startsWith(prefix)) || v.character?.x == null) continue;
    const p = { x: v.character.x, y: v.character.y }, key = `arrive:${v.id}:${p.x},${p.y}`;
    if (ok[key] || seenAt.has(`death:${key}`)) continue;
    const z = deathZoneAt(v, p, deadly);
    if (z && !death.some((d) => d.v === v.id && d.t.startsWith(`(${p.x},${p.y})`))) death.push({ v: v.id, t: `(${p.x},${p.y}) (the view's own spot) in ${z}` });
  }
  // range approaches: a Look or Talk that walks him into range and stops him on a sprite
  const approach = [];
  for (const v of s.views || []) {
    if (prefix && !v.id.startsWith(prefix)) continue;
    for (const r of rangeApproaches(s, v, ctx.file)) {
      if (ok[r.id] || ok[`${r.verb}:${r.id}`]) continue;
      approach.push({ v: v.id, t: `${r.verb} ${r.id} from ${r.from} stops at (${Math.round(r.stop.x)},${Math.round(r.stop.y)}) on ${r.on.join('+')}` });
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
  if (hide.length) out.push(`stand spot: ${hide.length} Hand/use spot(s) put his figure in front of a sprite farther back (it covers over ${COVER * 100}% of it: a far ship in a window, a person behind a counter): ${byView(hide)}. Move the spot aside so the thing stays in view, or list "hide:<id>" in metadata.lint.stand_spot with why`);
  if (arrive.length) out.push(`stand spot: ${arrive.length} arrival spot(s) (a set_view's "at", or the view's own spot) put him on top of a sprite (his figure covers over ${COVER * 100}% of it, feet at the same depth): ${byView(arrive)}. Give it an "at" (or move it) on open floor clear of every person and prop, or list "arrive:<view>:<x>,<y>" in metadata.lint.stand_spot with why`);
  if (death.length) out.push(`stand spot: ${death.length} arrival spot(s) put him inside a floor zone whose flag an event reads to kill him (he dies on arrival, with no warning and no choice): ${byView(death)}. Move the "at" (and the view's own spot) out of the zone's region, onto safe floor`);
  if (cut.length) out.push(`stand spot: ${cut.length} arrival spot(s) put his feet within ${Math.round(cutMax)} units below the foot of something cut out of the floor (a fifth of his height there; a fire ring, a fern clump, a prop: its exclusion may stop short of its front, and his boots stand on it): ${byView(cut)}. Extend the floor mask's exclude box past the thing's front plus his boots' depth and trace the floor again, or move the "at"; list "arrive:<view>:<x>,<y>" in metadata.lint.stand_spot with why if it reads right`);
  if (over.length) out.push(`stand spot: ${over.length} Hand/use spot(s) put his figure in front of the sprite the click plays on (it covers over ${COVER * 100}% of it: the reaction plays behind his back): ${byView(over)}. Move the walk_to aside so the reaction shows beside him, or list "over:<id>" in metadata.lint.stand_spot with why`);
  if (offFloor.length) out.push(`stand spot: ${offFloor.length} arrival spot(s) are off every floor the view can have (more than ${OFF_FLOOR} units outside: over furniture or a wall): ${byView(offFloor)}. Move the "at" onto open floor, or list "arrive:<view>:<x>,<y>" in metadata.lint.stand_spot with why`);
  if (approach.length) out.push(`stand spot: ${approach.length} look/talk range approach(es) stop him on top of a sprite: ${byView(approach)}. Give the thing a walk_to on open floor beside it (he walks toward it until in range), change its range, or list "look:<id>"/"talk:<id>" in metadata.lint.stand_spot with why`);
  if (back.length) out.push(`stand spot: ${back.length} Hand/use spot(s) end with his back to us while he speaks (he faces up, no set_character facing): ${byView(back)}. Give walk_to a side facing, or add {"type": "set_character", "facing": "down"} before the line`);
  return out;
}
