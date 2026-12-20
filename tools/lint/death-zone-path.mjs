// A floor zone that kills must not lie on the way between the room's ways in and out (round 16, Follow the Water: the
// owner, "make sure she can walk to the left without engaging that crocodile ... she's getting caught accidentally
// every time"). A click on open floor walks under every verb, so ordinary walking ends wherever the player clicks:
// the reservoir's way back to the ruin stopped her on the croc's bank, and so did a floor click anywhere in the top
// third of the path. Zones are read where she comes to rest, so the checks are where she stops and the way between:
//   - an exit whose approach (its walk_to, pulled onto the floor) stands inside a killing zone;
//   - the engine's own shortest path (walkable.ts findPath) between any two of the room's arrival spots and exit
//     approaches crossing a killing zone, where a player's floor click on the way is one step from death.
// "Killing zone": a walk_area.zones flag value an event reads to end the game (stand-spot's deathZoneFlags).
// metadata.lint.death_zone_path: { "<view>": "why" } accepts a view.
import { arrivals, deathZoneFlags, deathZoneAt, nearestFloorPoint, walkGeometry } from './stand-spot.mjs';

/** Is o a way out of view `view`: a Move or Hand whose effects (any depth) go to another room? */
const isExitOf = (o, view) => (o.interactions || []).some((i) => ['move', 'hand'].includes(i.verb)
  && [...JSON.stringify(i.then || []).matchAll(/"type":"set_view","view":"([^"]+)"/g)].some((m) => m[1] !== view));

/** The places in view v a player walks between: arrival spots and exit approaches, each { p, what }. */
export function waypoints(s, v) {
  const area = v.walk_area;
  const pts = [];
  const seen = new Set();
  const add = (p, what) => {
    const q = nearestFloorPoint(area, p);
    const k = `${Math.round(q.x)},${Math.round(q.y)}`;
    if (seen.has(k)) return;
    seen.add(k);
    pts.push({ p: { x: q.x, y: q.y }, what });
  };
  for (const a of arrivals(s)) if (a.view === v.id) add(a.at, `arrival (${a.at.x},${a.at.y}) from ${a.where}`);
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  for (const id of v.objects || []) {
    const o = objs.get(id);
    if (!o || !o.walk_to || typeof o.walk_to !== 'object' || !isExitOf(o, v.id)) continue;
    add(o.walk_to, `the way out "${o.id}" (walk_to ${o.walk_to.x},${o.walk_to.y})`);
  }
  return pts;
}

/** Does a path cross a killing zone? The first zone key and point it passes through (sampled every 4 units), or null. */
export function pathThroughZone(v, path, deadly) {
  for (let i = 1; i < path.length; i++) {
    const a = path[i - 1], b = path[i];
    const n = Math.max(1, Math.ceil(Math.hypot(b.x - a.x, b.y - a.y) / 4));
    for (let k = 0; k <= n; k++) {
      const p = { x: a.x + ((b.x - a.x) * k) / n, y: a.y + ((b.y - a.y) * k) / n };
      const z = deathZoneAt(v, p, deadly);
      if (z) return { zone: z, at: p };
    }
  }
  return null;
}

export function check(s, ctx = {}) {
  const deadly = deathZoneFlags(s);
  if (!deadly.size) return [];
  const ok = s.metadata?.lint?.death_zone_path || {};
  const W = walkGeometry();
  const out = [];
  for (const v of s.views || []) {
    if ((ctx.prefix && !v.id.startsWith(ctx.prefix)) || ok[v.id]) continue;
    const area = v.walk_area;
    if (!area?.zones?.length || !Array.isArray(area.floor) || area.floor.length < 3) continue;
    if (!area.zones.some((z) => deadly.has(`${z.flag}=${z.value ?? 'true'}`))) continue;
    const pts = waypoints(s, v);
    const stops = pts.filter((w) => w.what.startsWith('the way out') && deathZoneAt(v, w.p, deadly));
    for (const w of stops) out.push(`death zone path: in ${v.id}, ${w.what} stops her inside ${deathZoneAt(v, w.p, deadly)}, a floor zone an event reads to kill her: taking that way out kills her. Move the walk_to onto safe floor, or shape the zone to the danger itself`);
    if (!W) continue;
    const crossed = [];
    for (let i = 0; i < pts.length; i++) for (let j = i + 1; j < pts.length; j++) {
      const path = W.findPath(area, pts[i].p, pts[j].p);
      const hit = path?.length ? pathThroughZone(v, path, deadly) : null;
      if (hit) crossed.push(`${pts[i].what} to ${pts[j].what} through ${hit.zone} at (${Math.round(hit.at.x)},${Math.round(hit.at.y)})`);
    }
    if (crossed.length) out.push(`death zone path: in ${v.id}, the shortest walk between ${crossed.length} pair(s) of its ways in and out crosses a floor zone an event reads to kill her, so a floor click on the way is one step from death: ${crossed.slice(0, 3).join('; ')}${crossed.length > 3 ? ' …' : ''}. Shape the zone to the danger (the bank at the water, not the path past it), or the floor (blocked) so ordinary walks stay clear; metadata.lint.death_zone_path accepts a view with why`);
  }
  return out;
}
