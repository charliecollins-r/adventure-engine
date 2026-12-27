// A pose fits where it plays: a play_pose shows a sprite in the hero's place, so it must be drawn at his size where
// he stands (his frame height x scale x the floor's depth there) and stand where he stood (its bottom-centre anchor
// at the interaction's walk_to). Otherwise he visibly grows, shrinks or jumps as the pose starts and ends. Poses
// with hide_player: false are someone else (the cat trotting after her) and are skipped; the middle steps of a
// sequence may play elsewhere (sitting up in the chair), so only the first and last are held to the walk_to.
// A pose that truly differs (kneeling, climbing onto a chair, a sheet anchored where the action is) is listed in
// metadata.lint.pose_fit, pose id -> why it is right, and skipped.
// Compare the two side by side with: node tools/preview-hotspots.mjs <adventure.json> <view> --pose <pose ids>
//
// The legacy pose chain counts as a pose too: a start_hiding whose `object` is a sprite object (the hero hidden and
// that sprite shown in his place: lying in the bunk; its `steps`, the way in, before it), or a start_hiding followed in the same effect list by the
// show_object of a sprite object. All the legacy poses an interaction plays (a chain of them nested in delays) are
// checked like one play_pose's steps: each for its size, the first and last for where they stand: the first at the
// walk_to (where he stood; skipped when the chain starts while he already hides, is_hiding: getting up out of the
// bunk), the last at its start_hiding's `at` (where the engine puts him when he gets up), else the walk_to.
import { deep, children, condsDeep } from './util.mjs';

/** The sprite objects a legacy pose chain shows in the hero's place, per effect list, in play order: for each
 *  start_hiding, its own `object` if that is a sprite, else every show_object of a sprite after it in the same list
 *  (up to the next start_hiding or stop_hiding).
 *  Returns [{ start, objects, list, hidden }] (`start` the start_hiding effect; `hidden` when it plays in a branch
 *  taken only while he already hides, a conditional_effect on is_hiding). Nested lists are walked too, after their
 *  parent list's poses. */
export function legacyPoses(es, objOf, out = [], hidden = false) {
  if (!Array.isArray(es)) return out;
  const isSprite = (id) => !!(id && objOf[id]?.sprite);
  es.forEach((e, i) => {
    if (e?.type !== 'start_hiding') return;
    // its way in (start_hiding.steps) first: the poses he passes through on the way into it, in play order
    const objects = (e.steps || []).map((st) => st?.object).filter((id) => isSprite(id));
    if (isSprite(e.object)) { out.push({ start: e, objects: [...objects, e.object], list: es, hidden }); return; }
    if (objects.length) { out.push({ start: e, objects, list: es, hidden }); return; }
    // a hiding spot with no sprite of its own: the sprite shown next in the same list stands in for him (a sprite
    // shown after a start_hiding that already has its pose is someone else: a face at the door window)
    for (const x of es.slice(i + 1)) {
      if (x?.type === 'start_hiding' || x?.type === 'stop_hiding') break;   // the next pose, or he is back
      if (x?.type === 'show_object' && isSprite(x.object) && !objects.includes(x.object)) objects.push(x.object);
    }
    if (objects.length) out.push({ start: e, objects, list: es, hidden });
  });
  // a branch taken only while he hides (a conditional_effect on is_hiding: getting up out of the bunk) starts hidden
  const onHiding = (e) => e?.type === 'conditional_effect' && condsDeep(e.when || []).some((c) => c.type === 'is_hiding');
  for (const e of es) for (const l of children(e)) legacyPoses(l, objOf, out, hidden || (onHiding(e) && l === e.then));
  return out;
}

/** The floor's scale with his feet at (x, y): the engine's depthScaleAt (client/src/engine/walkable.ts). */
export function depthScaleAt(area, y, x = 0) {
  const k = area?.scale ?? 1;
  const ds = area?.depth_scale;
  if (!ds) return k;
  let t;
  if (ds.far_at && ds.near_at) {
    const [fx, fy] = ds.far_at, [nx, ny] = ds.near_at;
    const dx = nx - fx, dy = ny - fy, len2 = dx * dx + dy * dy;
    if (!len2) return k;
    t = ((x - fx) * dx + (y - fy) * dy) / len2;
  } else {
    if (ds.far_y == null || ds.near_y == null || ds.near_y === ds.far_y) return k;
    t = (y - ds.far_y) / (ds.near_y - ds.far_y);
  }
  t = Math.max(0, Math.min(1, t));
  return k * (ds.far + t * (ds.near - ds.far));
}

export function check(s, ctx = {}, { tolerance = 0.2, maxOffset = 30 } = {}) {
  const ch = s.character;
  if (!ch) return [];
  const prefix = ctx.prefix || '';
  const objOf = Object.fromEntries((s.objects || []).map((o) => [o.id, o]));
  const sized = [], moved = [];
  const seen = new Set();
  const accepted = s.metadata?.lint?.pose_fit || {};
  for (const v of s.views || []) {
    if (prefix && !v.id.startsWith(prefix)) continue;
    const setName = v.character?.sprite_set && ch.sprite_sets?.[v.character.sprite_set] ? v.character.sprite_set : ch.sprite_sets?.idle ? 'idle' : Object.keys(ch.sprite_sets || {})[0];
    const set = ch.sprite_sets?.[setName] || {};
    const heroFh = set.frame_height ?? ch.frame_height;
    const heroScale = (set.scale ?? ch.scale ?? 1) * (v.character?.scale ?? 1);
    for (const id of v.objects || []) {
      const o = objOf[id];
      const w = o?.walk_to;
      for (const it of o?.interactions || []) {
        // where he stands for it: the walk_to, or, for an `in_place` interaction that opens with a walk from where he
        // is (`traverse.from_here`), that walk's end (Follow the Water's lane strip, cut from the fallen tops' spot)
        const lead = it.in_place ? (Array.isArray(it.then) ? it.then[0] : it.then) : null;
        const end = lead?.type === 'traverse' && lead.from_here && lead.path?.length ? lead.path[lead.path.length - 1] : null;
        const stand = end ? { x: end[0], y: end[1], what: `the walk ${id}'s ${it.verb} opens with` } : w ? { ...w, what: `${id}'s walk_to` } : null;
        // each chain: [{ pid, ref (where he stands for it), end (held to ref) }]
        const chains = !stand ? [] : deep(it.then).filter((e) => e.type === 'play_pose' && e.hide_player !== false)
          .map((e) => (e.steps?.length ? e.steps.map((st) => st.object) : e.object ? [e.object] : []))
          .map((ids) => ids.map((pid, i) => ({ pid, ref: stand, end: i === 0 || i === ids.length - 1 })));
        // the legacy chain: all its start_hiding poses in the interaction, one chain like a play_pose's steps
        const startsHidden = condsDeep(it.when || []).some((c) => c.type === 'is_hiding');
        // the first pose starts where he stood (the walk_to; not when he already hides), the last ends where he gets
        // up (its start_hiding's at, else the walk_to)
        const walkRef = stand;
        const legacy = legacyPoses(it.then, objOf).flatMap((p) => p.objects.map((pid) => ({ pid, p })))
          .map(({ pid, p }, i, all) => {
            const getUp = p.start.at ? { ...p.start.at, what: `the start_hiding at of ${id}'s ${it.verb}` } : walkRef;
            const refs = [i === 0 && !p.hidden && !startsHidden && walkRef, i === all.length - 1 && getUp].filter(Boolean)
              .filter((r, k, rs) => rs.findIndex((q) => q.x === r.x && q.y === r.y) === k);   // the same spot once
            return { pid, ref: getUp || walkRef, refs };
          })
          .filter((x) => x.ref);
        if (legacy.length) chains.push(legacy);
        for (const poses of chains) for (const { pid, ref, end, refs = end ? [ref] : [] } of poses) {
          const p = objOf[pid];
          if (!p?.sprite || seen.has(`${v.id}:${id}:${pid}`) || accepted[pid]) continue;
          seen.add(`${v.id}:${id}:${pid}`);
          const hero = heroFh * heroScale * (v.walk_area ? depthScaleAt(v.walk_area, ref.y, ref.x) : 1);
          const pose = p.sprite.frame_height * (p.sprite.scale ?? 1);
          if (hero > 0 && Math.abs(pose - hero) / hero > tolerance)
            sized.push(`${pid} (${Math.round(pose)} tall) played from ${id} in ${v.id}, where the hero is ${Math.round(hero)} tall (${pose > hero ? '+' : ''}${Math.round((pose / hero - 1) * 100)}%)`);
          for (const r of refs) {
            const off = Math.hypot((p.position?.x ?? 0) - r.x, (p.position?.y ?? 0) - r.y);
            if (off > maxOffset) moved.push(`${pid} anchored at (${p.position?.x}, ${p.position?.y}), ${Math.round(off)} units from ${r.what} (${r.x}, ${r.y}) in ${v.id}`);
          }
        }
      }
    }
  }
  const out = [];
  if (sized.length) out.push(`pose fit: ${sized.length} pose(s) drawn more than ${Math.round(tolerance * 100)}% off the hero's height where they play (frame_height x scale against the hero's frame_height x scale x the floor's depth at walk_to): the hero grows or shrinks as the pose starts. Set the pose's scale so they match, unless the pose truly is shorter (lying, crouching) and its frame is cropped to the figure (then list it in metadata.lint.pose_fit with why): ${sized.slice(0, 5).join('; ')}${sized.length > 5 ? `; … ${sized.length - 5} more` : ''}`);
  if (moved.length) out.push(`pose fit: ${moved.length} pose(s) whose bottom-centre anchor is more than ${maxOffset} units from where the hero stands to play them (the object's walk_to): the hero jumps as it starts. Move the pose's position to the walk_to, or the walk_to to the pose (or, when the anchor is right, list it in metadata.lint.pose_fit with why): ${moved.slice(0, 5).join('; ')}${moved.length > 5 ? `; … ${moved.length - 5} more` : ''}`);
  return out;
}
