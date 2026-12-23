// A path or a floor through solid furniture (the Marguerite's round 13, the Builder: afloat she swam out of the
// purser's office across his desk and ledger, and `traverse-floor` let it through: it exempts a door walk-in's middle
// points and checks only the room's own floors, and the floating floor itself ran over the desk).
//
// Opt-in: `metadata.lint.solid: { "<view>": [[x, y, w, h], ...] }` names the furniture standing in each room (a desk,
// a table, the piano: what no figure is ever drawn over), in 960x720 units. A generator that cuts furniture out of its
// floor masks can write the same boxes here (the Marguerite's build_floors.py SOLID). Then this warns on:
//   - a `traverse` whose path, sampled every 8 units along each leg, puts her feet inside a solid box of the room it
//     plays in, drawn as she is (afloat or on foot: no `sprite_set`, or the walk set; a door walk-in's middle points
//     too). Points off the picture are skipped, and so is a `traverse` `along` a line or drawn with another set (a
//     ladder, a rope, a climb: the set says the route is staged on purpose).
//   - a room's `walk_area` or any `walk_area_variants` floor that holds a solid box's middle: the engine walks (or
//     swims) her across the floor's whole polygon, so a floor over the desk lets any walk cross it.
// The room is the object's view, or the last `set_view` before the traverse in the same effect list (or in a
// `conditional_effect` branch before it).
// `metadata.lint.path_solid: ["<object id>", ...]` accepts the traverses in those objects' interactions.

const STEP = 8;

function inPoly(poly, x, y) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

const inBox = ([bx, by, bw, bh], x, y) => x > bx && x < bx + bw && y > by && y < by + bh;
const pt = (p) => (Array.isArray(p) ? { x: p[0], y: p[1] } : p);

function samples(pts) {
  const out = [];
  for (let i = 0; i < pts.length; i++) {
    if (i === 0) { out.push(pts[0]); continue; }
    const a = pts[i - 1], b = pts[i];
    const n = Math.max(1, Math.ceil(Math.hypot(b.x - a.x, b.y - a.y) / STEP));
    for (let k = 1; k <= n; k++) out.push({ x: a.x + ((b.x - a.x) * k) / n, y: a.y + ((b.y - a.y) * k) / n });
  }
  return out;
}

export function find(s) {
  const solid = s.metadata?.lint?.solid;
  if (!solid || typeof solid !== 'object') return [];
  const accepted = new Set(s.metadata?.lint?.path_solid || []);
  const out = [];
  const ownerView = new Map();
  for (const v of s.views || []) for (const id of v.objects || []) if (!ownerView.has(id)) ownerView.set(id, v.id);
  // floors over furniture
  for (const v of s.views || []) {
    const boxes = solid[v.id];
    if (!Array.isArray(boxes)) continue;
    const floors = [['walk_area', v.walk_area], ...(v.walk_area_variants || []).map((x, i) => [`walk_area_variants[${i}]`, x?.walk_area])];
    for (const [name, wa] of floors) {
      if (!Array.isArray(wa?.floor) || wa.floor.length < 3) continue;
      for (const b of boxes) {
        const cx = b[0] + b[2] / 2, cy = b[1] + b[3] / 2;
        const blocked = (wa.blocked || []).some((p) => Array.isArray(p) && p.length >= 3 && inPoly(p, cx, cy));
        if (inPoly(wa.floor, cx, cy) && !blocked) out.push(`${v.id}.${name}: the floor runs over solid [${b.join(', ')}]`);
      }
    }
  }
  const walk = (effects, vid, where) => {
    let room = vid;
    for (const e of effects || []) {
      if (!e || typeof e !== 'object') continue;
      if (e.type === 'set_view' && e.view) room = e.view;
      const staged = e.sprite_set && e.sprite_set !== 'walk';      // a ladder, a rope, a climb: the set is the staging
      if (e.type === 'traverse' && Array.isArray(e.path) && !e.along && !staged && Array.isArray(solid[room])) {
        const hit = samples(e.path.map(pt)).find((p) => p.x >= 0 && p.x <= 960 && p.y >= 0 && p.y <= 720
          && solid[room].some((b) => inBox(b, p.x, p.y)));
        if (hit) out.push(`${where}: (${Math.round(hit.x)}, ${Math.round(hit.y)}) through something solid in ${room}`);
      }
      // a set_view inside a branch (`conditional_effect`: in afloat at one spot, booted at another) moves the room
      // for what follows it in this list too
      let next = room;
      for (const k of ['then', 'else', 'chain']) if (Array.isArray(e[k])) { const r = walk(e[k], room, where); if (e.type === 'conditional_effect' && r !== room) next = r; }
      if (Array.isArray(e.beats)) for (const b of e.beats) walk(b?.effects, room, where);
      if (Array.isArray(e.steps)) for (const st of e.steps) walk(st?.effects, room, where);
      room = next;
    }
    return room;
  };
  for (const o of s.objects || []) {
    if (accepted.has(o.id)) continue;
    (o.interactions || []).forEach((it) => walk(it.then, ownerView.get(o.id), `${o.id} [${it.verb}${it.item ? ` ${it.item}` : ''}]`));
  }
  return out;
}

export function check(s) {
  const f = find(s);
  return f.length ? [`path through solid: ${f.length} scripted path(s) or floor(s) cross furniture named in metadata.lint.solid (she is drawn over the desk, afloat or on foot; route the path round it or cut it out of the floor; \`metadata.lint.path_solid\` accepts an object): ${f.slice(0, 6).join('; ')}${f.length > 6 ? '; …' : ''}`] : [];
}
