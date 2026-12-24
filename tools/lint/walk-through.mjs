// A scripted walk through a sprite (Follow the Water round 24, the Builder: the snake's second try walked her straight
// through the driftwood heap and stopped her on the snake, and nothing caught it: `traverse-floor` exempts a walk to a
// death and a `from_here` walk, and `path-solid` needs the furniture named by hand). The engine draws a `traverse`
// wherever its path goes, so a path whose feet pass through the foot of a sprite standing in the room (a creature, a
// heap, a person) shows her walking through it.
//
// For every `traverse` drawn with the walk set (no `sprite_set`, or "walk") and not `along` a line, in any action,
// event or combination, beats, pose steps and `then`s included, a walk to a death included (that is where the snake's
// went): her feet sampled every 8 units along the path (a `from_here` walk: the engine's own path on the floor from the
// thing's stand spot, walkable.ts findPath, then on to the end; only the end when she starts nowhere known) against each sprite standing in the room as she walks (the sprites visible there, `visibleSprites`
// as the stand-spot lint reads them, and any the same action shows before the walk; never one on the floor layer, a
// backdrop-sized picture, one the pose hides with `instead_of`, or one the action hides before the walk). A point
// inside a sprite's foot (the middle 70% of its drawn width, within its depth band: a sixth of its drawn height, at
// least 10 units, above its feet and 8 below) is a walk through it; the end point inside it is a walk onto it.
//
// Two more (round 25, the Builder: the snake's first try passed): an `in_place` action starts wherever she stands, so
// its `from_here` walks are tried from every start a player can have in that room (every arrival into it, the view's
// own spot and every stand spot there: an object's walk_to); and the walk is also checked against her whole figure,
// not only her feet: her figure's box (the stand-spot lint's, from her idle set) covering more than half of a small
// sprite's box (smaller than her figure) whose feet are within half her drawn height of hers is a walk across it (her
// torso passed over the coiled snake at the floor's neck below it). Only for a sprite the action itself is about (the
// thing clicked, or one its effects name: a play_animation on it, a pose's instead_of, a hide): walking in front of a
// fruit or a butterfly on the way is ordinary depth; crossing the snake she is going to reach for is not. The run she starts in is left out (a stand spot
// beside the thing is the stand-spot lint's).
//
// And a detour (round 26, the Director: the snake's second try walked her 210 units off to the heap's left stand spot,
// her back to us, then all the way back round while "It isn't slow…" played): an action that is not `in_place` first
// walks her to its thing's stand spot (walk_to) and only then runs its own `from_here` walk to where the deed happens
// (the end of its last walk). From a start nearer that end (every start the in_place check tries, and every place an
// action's walk leaves her in the room), an approach that takes her more than DETOUR figure widths farther from it
// before coming back is a detour: answer the action in place (`in_place: true`), or move the stand spot.
//
// And a V (round 28, the Director: the snake's walk from the cane, or from where the warning left her, went 150 units
// down and left to a waypoint under the heap and back): for an `in_place` action, from every start (as the detour
// check takes them), a corner of its first `from_here` walk's path on the floor, or that walk's end, more than DETOUR
// figure widths farther from where the action's walks end than the start is. Fix it with one `from_here` walk to
// where the deed happens, and a floor that keeps her off what is in the way.
//
// And a far stand spot for a danger (round 29, the Director and the Player: a first Hand on the snake walked her about
// 310 units off to the heap's far stand spot to say "I don't", the danger nowhere near her): an action that is not
// `in_place` and opens with no walk of its own, on a deadly thing (one with an action that ends in a death card),
// that is itself the death or its warning (it sets a flag a deadly action of the same thing reads), walks her to the
// thing's stand spot; one FAR figure widths or more from the thing's box is reported. Stage it where the danger is
// (`in_place` with a walk "from here" to it, as the deadly try does), or move the stand spot.
//
// Opt-in: `metadata.lint.walk_through: true`, or `{ accept: { "<object id>[ <verb>]": "why" } }` (Follow the Water
// opts in). Fix it by routing the path round the thing (in front of it, below its feet; or behind it), or stopping
// short of it.
import { visibleSprites, objectBox, walkGeometry, figureAt, arrivals } from './stand-spot.mjs';

const STEP = 8;
const pt = (p) => (Array.isArray(p) ? { x: p[0], y: p[1] } : p && typeof p === 'object' ? { x: p.x, y: p.y } : null);


/** The foot of a sprite: where a figure's feet would stand inside it. */
export function footOf(o) {
  const b = objectBox(o);
  const band = Math.max(10, b.h / 6);
  return { x0: b.x + b.w * 0.15, x1: b.x + b.w * 0.85, y0: o.position.y - band, y1: o.position.y + 8 };
}
const inFoot = (f, p) => p.x > f.x0 && p.x < f.x1 && p.y > f.y0 && p.y < f.y1;
const areaOf = (b) => Math.max(0, b.w) * Math.max(0, b.h);
function overlap(a, b) {
  const w = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x), h = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
  return w > 0 && h > 0 ? w * h : 0;
}
export const DETOUR = 1.5;
export const FAR = 2;       // figure widths from a deadly thing's box to its stand spot, for its death or warning   // figure widths an approach may take her away from where the deed happens before coming back
export const ACROSS = 0.5;   // share of a small sprite's box her figure may cover as she walks past it

/** The first sampled point (after the run she starts in) where her figure covers most of a small sprite near her
 *  depth, or -1. */
export function acrossAt(s, v, pts, o) {
  const b = objectBox(o);
  const hit = pts.map((p) => {
    const fig = figureAt(s, v, p);
    return areaOf(b) < areaOf(fig) && Math.abs(o.position.y - p.y) <= fig.h / 2 && overlap(fig, b) > ACROSS * areaOf(b);
  });
  let i = 0;
  while (i < hit.length && hit[i]) i++;
  return hit.indexOf(true, i);
}

function sample(pts) {
  const out = [];
  for (let i = 0; i < pts.length; i++) {
    if (i === 0) { out.push(pts[0]); continue; }
    const a = pts[i - 1], b = pts[i], n = Math.max(1, Math.ceil(Math.hypot(b.x - a.x, b.y - a.y) / STEP));
    for (let k = 1; k <= n; k++) out.push({ x: a.x + ((b.x - a.x) * k) / n, y: a.y + ((b.y - a.y) * k) / n });
  }
  return out;
}

export function find(s) {
  const opt = s.metadata?.lint?.walk_through;
  if (!opt) return [];
  const accept = (typeof opt === 'object' && opt.accept) || {};
  const views = new Map((s.views || []).map((v) => [v.id, v]));
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const ownerView = new Map();
  for (const v of s.views || []) for (const id of v.objects || []) if (!ownerView.has(id)) ownerView.set(id, v.id);
  const spriteCache = new Map();
  const standing = (vid) => {
    if (!spriteCache.has(vid)) {
      const v = views.get(vid);
      spriteCache.set(vid, v ? visibleSprites(s, v).filter((o) => o.layer !== 'floor' && objectBox(o).w < 480) : []);
    }
    return spriteCache.get(vid);
  };
  const found = [];
  const named = (effects, out = new Set()) => {
    for (const e of effects || []) {
      if (!e || typeof e !== 'object') continue;
      if (typeof e.object === 'string') out.add(e.object);
      for (const id of e.instead_of || []) out.add(id);
      for (const k of ['then', 'else', 'chain']) if (Array.isArray(e[k])) named(e[k], out);
      for (const b of e.beats || []) named(b?.effects, out);
      for (const st of e.steps || []) named(st?.effects, out);
      for (const c of e.choices || []) named(c?.then, out);
    }
    return out;
  };
  // ctx: { room, start, shown: Set, hidden: Set }
  const walk = (effects, ctx, where) => {
    let room = ctx.room;
    const shown = new Set(ctx.shown), hidden = new Set(ctx.hidden);
    for (const e of effects || []) {
      if (!e || typeof e !== 'object') continue;
      if (e.type === 'set_view' && e.view) room = e.view;
      if (e.type === 'show_object' && e.object) { shown.add(e.object); hidden.delete(e.object); }
      if (e.type === 'hide_object' && e.object) { hidden.add(e.object); shown.delete(e.object); }
      const inner = { ...ctx, room, shown, hidden };
      if (e.type === 'play_pose') for (const id of e.instead_of || []) inner.hidden = new Set([...inner.hidden, id]);
      if (e.type === 'traverse' && Array.isArray(e.path) && e.path.length && room && !e.along
          && (!e.sprite_set || e.sprite_set === 'walk')) {
        const v = views.get(room);
        const path = e.path.map(pt).filter(Boolean);
        const end = path[path.length - 1];
        let pts;
        if (e.from_here && ctx.start && v?.walk_area?.floor?.length > 2) {
          // the engine's own path on the floor (walkable.ts findPath), then on to the end if that is off it
          const W = walkGeometry();
          const route = W ? W.findPath(v.walk_area, ctx.start, end) : null;
          pts = sample(route?.length ? [...route, end] : [ctx.start, end]);
        } else if (e.from_here) pts = [end];
        else pts = sample(path);
        const here = [...standing(room).filter((o) => !inner.hidden.has(o.id.replace(/@end$/, ''))),
          ...[...shown].map((id) => objs.get(id)).filter((o) => o?.sprite?.frame_width && o.position && o.layer !== 'floor'
            && !o.sprite.pass_through && (views.get(room)?.objects || []).includes(o.id))];
        const from = ctx.label ? ` from ${ctx.label}` : '';
        for (const o of here) {
          const f = footOf(o);
          const i = pts.findIndex((p) => inFoot(f, p));
          const id = o.id.replace(/@end$/, '');
          if (i >= 0) {
            const onto = inFoot(f, end);
            found.push(`${where}: ${onto ? 'ends on' : 'walks through'} ${id} in ${room}${from} at (${Math.round(pts[onto ? pts.length - 1 : i].x)}, ${Math.round(pts[onto ? pts.length - 1 : i].y)})`);
            break;
          }
          const j = v && ctx.about?.has(id) ? acrossAt(s, v, pts, o) : -1;
          if (j >= 0) {
            found.push(`${where}: her figure crosses ${id} in ${room}${from} at (${Math.round(pts[j].x)}, ${Math.round(pts[j].y)})`);
            break;
          }
        }
        inner.start = end;
        inner.label = '';
        ctx = { ...ctx, start: end, label: '' };
      }
      for (const k of ['then', 'else', 'chain']) if (Array.isArray(e[k])) walk(e[k], inner, where);
      if (Array.isArray(e.beats)) for (const b of e.beats) walk(b?.effects, inner, where);
      if (Array.isArray(e.steps)) for (const st of e.steps) walk(st?.effects, inner, where);
      if (Array.isArray(e.choices)) for (const c of e.choices) walk(c?.then, inner, where);
    }
  };
  // every start a player can have in a room: each arrival into it, its own spot and every stand spot there
  const arr = arrivals(s);
  const startsCache = new Map();
  const startsIn = (vid) => {
    if (!startsCache.has(vid)) {
      const v = views.get(vid), out = [], seen = new Set();
      const add = (p, label) => {
        if (!p || !Number.isFinite(p.x) || !Number.isFinite(p.y)) return;
        const k = `${Math.round(p.x)},${Math.round(p.y)}`;
        if (!seen.has(k)) { seen.add(k); out.push({ p: { x: p.x, y: p.y }, label }); }
      };
      for (const a of arr) if (a.view === vid) add(a.at, `the arrival (${Math.round(a.at.x)}, ${Math.round(a.at.y)})`);
      if (v?.character) add(v.character, `the view's spot (${v.character.x}, ${v.character.y})`);
      for (const id of v?.objects || []) { const w = objs.get(id)?.walk_to; if (w && typeof w.x === 'number') add(w, `${id}'s stand spot`); }
      startsCache.set(vid, out);
    }
    return startsCache.get(vid);
  };
  // the walks an action makes, in order, with the room each is in ([{ room, end, from_here }])
  const walksIn = (effects, room, out = []) => {
    for (const e of effects || []) {
      if (!e || typeof e !== 'object') continue;
      if (e.type === 'set_view' && e.view) room = e.view;
      if (e.type === 'traverse' && Array.isArray(e.path) && e.path.length && !e.along && (!e.sprite_set || e.sprite_set === 'walk')) {
        const end = pt(e.path[e.path.length - 1]);
        if (end) out.push({ room, end, from_here: !!e.from_here });
      }
      for (const k of ['then', 'else', 'chain']) if (Array.isArray(e[k])) walksIn(e[k], room, out);
      for (const b of e.beats || []) walksIn(b?.effects, room, out);
      for (const st of e.steps || []) walksIn(st?.effects, room, out);
      for (const c of e.choices || []) walksIn(c?.then, room, out);
    }
    return out;
  };
  const has = (effects, types) => JSON.stringify(effects || []).match(new RegExp(`"type":"(${types})"`)) !== null;
  // the first walk or pose an action plays, in order (beats, steps and thens included)
  const firstMove = (effects) => {
    for (const e of effects || []) {
      if (!e || typeof e !== 'object') continue;
      if (e.type === 'traverse' || e.type === 'play_pose') return e;
      for (const k of ['then', 'else', 'chain']) if (Array.isArray(e[k])) { const m = firstMove(e[k]); if (m) return m; }
      for (const b of e.beats || []) { const m = firstMove(b?.effects); if (m) return m; }
    }
    return null;
  };
  const leftAt = new Map();   // room → where actions' walks leave her (never a way out or a death)
  for (const o of s.objects || []) {
    const room = ownerView.get(o.id);
    for (const it of o.interactions || []) {
      if (has(it.then, 'set_view|game_over')) continue;
      for (const wk of walksIn(it.then, room).slice(-1)) {   // her last walk: where she is left
        if (!wk.room) continue;
        if (!leftAt.has(wk.room)) leftAt.set(wk.room, []);
        leftAt.get(wk.room).push({ it, p: wk.end, label: `where ${o.id} [${it.verb}${it.item ? ` ${it.item}` : ''}] leaves her (${Math.round(wk.end.x)}, ${Math.round(wk.end.y)})` });
      }
    }
  }
  const detour = (o, it, room, w, where) => {
    if (it.in_place || !w || !room || has(it.then, 'set_view')) return null;
    const first = firstMove(it.then);   // the action opens with its own walk "from here", before any deed
    if (!first || first.type !== 'traverse' || !first.from_here) return null;
    const walks = walksIn([first], room);
    const v = views.get(room);
    const end = walks[walks.length - 1].end;
    const fw = v ? figureAt(s, v, end).w : 90;
    const far = Math.hypot(w.x - end.x, w.y - end.y);
    let worst = null;
    for (const st of [...startsIn(room), ...(leftAt.get(room) || []).filter((x) => x.it !== it)]) {   // not its own end
      const away = far - Math.hypot(st.p.x - end.x, st.p.y - end.y);
      if (away > DETOUR * fw && (!worst || away > worst.away)) worst = { away, st };
    }
    return worst ? `${where}: detours from ${worst.st.label} to ${o.id}'s stand spot (${w.x}, ${w.y}), ${Math.round(worst.away)} units farther from where its walk ends (${Math.round(end.x)}, ${Math.round(end.y)}), then back` : null;
  };
  // a V (round 28, the Director: from the cane, or where the warning left her, the snake's walk went 150 units down
  // and left to a waypoint under the heap and back): an in_place action's first walk "from here" goes by the floor's
  // own path to its end; from each start (as the detour check takes them), a corner of that path, or its end, more than
  // DETOUR figure widths farther from where the action's walks end than the start is, is a walk away and back
  const vee = (o, it, room, where) => {
    if (!it.in_place || !room) return null;
    const walks = walksIn(it.then, room).filter((x) => x.room === room);
    const first = walks.find((x) => x.from_here);
    if (!first) return null;
    const v = views.get(room);
    const end = walks[walks.length - 1].end;
    const fw = v ? figureAt(s, v, end).w : 90;
    const W = v?.walk_area?.floor?.length > 2 ? walkGeometry() : null;
    let worst = null;
    for (const st of [...startsIn(room), ...(leftAt.get(room) || []).filter((x) => x.it !== it)]) {
      const route = W ? W.findPath(v.walk_area, st.p, first.end) : null;
      const pts = [...(route?.length ? route.slice(1) : []), first.end];
      const near = Math.hypot(st.p.x - end.x, st.p.y - end.y);
      for (const p of pts) {
        const away = Math.hypot(p.x - end.x, p.y - end.y) - near;
        if (away > DETOUR * fw && (!worst || away > worst.away)) worst = { away, st, p };
      }
    }
    return worst ? `${where}: walks away and back from ${worst.st.label}: by (${Math.round(worst.p.x)}, ${Math.round(worst.p.y)}), ${Math.round(worst.away)} units farther from where its walk ends (${Math.round(end.x)}, ${Math.round(end.y)}) than she started` : null;
  };
  // a far stand spot for a danger (round 29: the snake's first Hand walked her 310 units off to say "I don't")
  // a death card: a game_over that isn't the win (the finale's flash ends in one)
  const dies = (effects) => [...JSON.stringify(effects || []).matchAll(/\{"type":"game_over"(,"result":"([a-z]+)")?/g)].some((m) => m[2] !== 'win');
  const flagsSet = (effects, out = new Set()) => {
    for (const m of JSON.stringify(effects || []).matchAll(/"type":"set_flag","flag":"([^"]+)"/g)) out.add(m[1]);
    return out;
  };
  const reads = (when) => new Set([...JSON.stringify(when || []).matchAll(/"flag":"([^"]+)"/g)].map((m) => m[1]));
  const farDanger = (o, it, room, w, where) => {
    if (it.in_place || !w || !room || has(it.then, 'set_view') || it.verb === 'look') return null;
    const deadly = (o.interactions || []).filter((x) => dies(x.then));
    if (!deadly.length) return null;
    const own = dies(it.then);
    const warns = !own && [...flagsSet(it.then)].some((f) => deadly.some((x) => x !== it && reads(x.when).has(f)));
    if (!own && !warns) return null;
    const first = firstMove(it.then);
    if (first && first.type === 'traverse' && first.from_here) return null;   // its own walk: the detour check's
    const v = views.get(room);
    if (!v?.walk_area?.floor || !o.position) return null;
    const b = objectBox(o);
    const dx = Math.max(b.x - w.x, 0, w.x - (b.x + b.w)), dy = Math.max(b.y - w.y, 0, w.y - (b.y + b.h));
    const far = Math.hypot(dx, dy), fw = figureAt(s, v, w).w;
    return fw > 0 && far >= FAR * fw ? `${where}: its ${own ? 'death' : 'warning'} walks her to ${o.id}'s stand spot (${w.x}, ${w.y}), ${Math.round(far)} units (${(far / fw).toFixed(1)} figure widths) from it: meet the danger where it is (in_place, a walk from here to it) or move the stand spot` : null;
  };
  for (const o of s.objects || []) {
    if (accept[o.id]) continue;
    const w = o.walk_to && typeof o.walk_to.x === 'number' ? { x: o.walk_to.x, y: o.walk_to.y } : null;
    for (const it of o.interactions || []) {
      if (accept[`${o.id} ${it.verb}`]) continue;
      const room = ownerView.get(o.id), where = `${o.id} [${it.verb}${it.item ? ` ${it.item}` : ''}]`;
      const starts = it.in_place ? startsIn(room) : [{ p: w, label: '' }];
      const d = detour(o, it, room, w, where) || vee(o, it, room, where) || farDanger(o, it, room, w, where);
      if (d) found.push(d);
      const before = found.length;
      for (const st of starts.length ? starts : [{ p: null, label: '' }]) {
        walk(it.then, { room, start: st.p, label: st.label, about: named(it.then, new Set([o.id])), shown: new Set(), hidden: new Set() }, where);
        if (found.length > before) break;   // one finding an action
      }
    }
  }
  for (const ev of s.events || []) {
    if (accept[ev.id]) continue;
    const viewOf = (c) => (!c || typeof c !== 'object' ? null : c.type === 'view_is' ? c.view
      : (c.conditions || []).map(viewOf).find(Boolean) || null);
    const vid = viewOf(ev.trigger) || (ev.when || []).map(viewOf).find(Boolean);
    walk(ev.effects, { room: vid, start: null, shown: new Set(), hidden: new Set() }, `event ${ev.id}`);
  }
  return found;
}

export function check(s) {
  const f = find(s);
  return f.length ? [`walk through a sprite: ${f.length} scripted walk(s) pass through or stop on a sprite standing in the room, or detour to a stand spot first (route the path round it, in front of its feet or behind it, or stop short; a detour: answer it in_place; \`metadata.lint.walk_through.accept\` takes an object or "object verb" with a reason): ${f.slice(0, 6).join('; ')}${f.length > 6 ? '; …' : ''}`] : [];
}
