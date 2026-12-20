// A scripted walk that leaves the floor (round 11, the Builder and the AI Agent: "nothing would catch the next one").
// Follow the Water's finale once carried her across the river on a `traverse` drawn with her walk set: the engine
// draws a traverse wherever its path goes, so a walk path off the painted floor walks on water, on a table or through
// the plants. This warns on every point of a `traverse` path that lies off the floor of the room it plays in (its
// `walk_area` or any of its `walk_area_variants`, with 6 units of slack), unless the route is meant to leave it:
//   - drawn with a set other than the walk set (a rope, a ladder, a climb, a slide: `sprite_set` not "walk");
//   - `along` a line, `to_floor`, or `from_here` (the floor's own path);
//   - `hide_at_end` (out through a door: the last points may be off the floor) or `front` (a doorway's rim);
//   - part of a staged sequence: its `then` starts another traverse, or it is one's `then` (the gully's beats);
//   - walking off the picture (a point outside 960x720), out of the room (its `then` goes on to a `set_view`: a stair
//     or doorway walk), to a death (its `then` ends in `game_over`: onto the rotten plank), or in at a door (it follows
//     a `set_view` in the same list: only where it ends is checked).
// The room is the object's view, or the last `set_view` before the traverse in the same effect list.
// `metadata.lint.traverse_floor: ["<object id>", ...]` accepts the traverses in those objects' interactions.

const SLACK = 6;

function inPoly(poly, x, y) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

function distToOutline(poly, x, y) {
  let best = Infinity;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [ax, ay] = poly[j], [bx, by] = poly[i];
    const dx = bx - ax, dy = by - ay, L = dx * dx + dy * dy || 1;
    const t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / L));
    best = Math.min(best, Math.hypot(x - (ax + t * dx), y - (ay + t * dy)));
  }
  return best;
}

export function onFloor(wa, x, y) {
  if (!wa || !Array.isArray(wa.floor) || wa.floor.length < 3) return true;
  const inBlocked = (wa.blocked || []).some((b) => Array.isArray(b) && b.length >= 3 && inPoly(b, x, y) && distToOutline(b, x, y) > SLACK);
  if (inBlocked) return false;
  return inPoly(wa.floor, x, y) || distToOutline(wa.floor, x, y) <= SLACK;
}

const pt = (p) => (Array.isArray(p) ? { x: p[0], y: p[1] } : p);

export function find(s) {
  const views = new Map((s.views || []).map((v) => [v.id, v]));
  const ownerView = new Map();
  for (const v of s.views || []) for (const id of v.objects || []) if (!ownerView.has(id)) ownerView.set(id, v.id);
  const accepted = new Set(s.metadata?.lint?.traverse_floor || []);
  const out = [];
  const floors = (vid) => {
    const v = views.get(vid);
    if (!v?.walk_area) return null;
    return [v.walk_area, ...(v.walk_area_variants || []).map((x) => x?.walk_area).filter(Boolean)];
  };
  const leadsTo = (es, type) => (es || []).some((x) => x && typeof x === 'object' && (x.type === type
    || ['then', 'else', 'chain', 'effects'].some((k) => leadsTo(x[k], type)) || (x.beats || []).some((b) => leadsTo(b?.effects, type))));
  const exempt = (e, inTraverse) => inTraverse || (e.sprite_set && e.sprite_set !== 'walk') || e.along || e.to_floor
    || e.from_here || e.hide_at_end || e.front || (e.then || []).some((x) => x && x.type === 'traverse');
  const walk = (effects, vid, where, inTraverse = false) => {
    let room = vid, enteredHere = false;
    for (const e of effects || []) {
      if (!e || typeof e !== 'object') continue;
      if (e.type === 'set_view' && e.view) { room = e.view; enteredHere = true; }
      if (e.type === 'traverse' && Array.isArray(e.path) && room && !exempt(e, inTraverse)) {
        const fl = floors(room);
        const pts = e.path.map(pt);
        const last = pts.length - 1, leaving = leadsTo(e.then, 'set_view') || leadsTo(e.then, 'game_over');
        if (fl && !leaving) for (const [i, p] of pts.entries()) {
          if (p.x < 0 || p.x > 960 || p.y < 0 || p.y > 720) continue;            // walking off the picture
          if (enteredHere && i !== last) continue;                               // in at a door: where it ends counts
          if (!fl.some((wa) => onFloor(wa, p.x, p.y))) { out.push(`${where}: (${p.x}, ${p.y}) off the floor of ${room}`); break; }
        }
      }
      for (const k of ['then', 'else', 'chain']) if (Array.isArray(e[k])) walk(e[k], room, where, inTraverse || (e.type === 'traverse' && k === 'then'));
      if (Array.isArray(e.beats)) for (const b of e.beats) walk(b?.effects, room, where);
      if (Array.isArray(e.steps)) for (const st of e.steps) walk(st?.effects, room, where);
    }
  };
  for (const o of s.objects || []) {
    if (accepted.has(o.id)) continue;
    (o.interactions || []).forEach((it, i) => walk(it.then, ownerView.get(o.id), `${o.id} [${it.verb}${it.item ? ` ${it.item}` : ''}]`));
  }
  return out;
}

export function check(s) {
  const f = find(s);
  return f.length ? [`traverse off the floor: ${f.length} scripted walk(s) drawn with the walk set leave the room's floor (walking on water, through a table or the plants; give the route a pose set, \`hide_at_end\` or \`front\` if it means to, or keep its points on the floor; \`metadata.lint.traverse_floor\` accepts an object): ${f.slice(0, 6).join('; ')}${f.length > 6 ? '; …' : ''}`] : [];
}
