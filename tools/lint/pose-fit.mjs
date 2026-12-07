// A pose fits where it plays: a play_pose shows a sprite in the hero's place, so it must be drawn at his size where
// he stands (his frame height x scale x the floor's depth there) and stand where he stood (its bottom-centre anchor
// at the interaction's walk_to). Otherwise he visibly grows, shrinks or jumps as the pose starts and ends. Poses
// with hide_player: false are someone else (the cat trotting after her) and are skipped; the middle steps of a
// sequence may play elsewhere (sitting up in the chair), so only the first and last are held to the walk_to.
// A pose that truly differs (kneeling, climbing onto a chair, a sheet anchored where the action is) is listed in
// metadata.lint.pose_fit, pose id -> why it is right, and skipped.
// Compare the two side by side with: node tools/preview-hotspots.mjs <scenario.json> <view> --pose <pose ids>
import { deep } from './util.mjs';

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
      if (!o?.walk_to) continue;
      const w = o.walk_to;
      for (const it of o.interactions || []) for (const e of deep(it.then)) {
        if (e.type !== 'play_pose' || e.hide_player === false) continue;
        const poses = e.steps?.length ? e.steps.map((st) => st.object) : e.object ? [e.object] : [];
        poses.forEach((pid, i) => {
          const ends = i === 0 || i === poses.length - 1;   // a middle step may play elsewhere (sitting up in the chair)
          const p = objOf[pid];
          if (!p?.sprite || seen.has(`${v.id}:${id}:${pid}`) || accepted[pid]) return;
          seen.add(`${v.id}:${id}:${pid}`);
          const hero = heroFh * heroScale * (v.walk_area ? depthScaleAt(v.walk_area, w.y, w.x) : 1);
          const pose = p.sprite.frame_height * (p.sprite.scale ?? 1);
          const off = Math.hypot((p.position?.x ?? 0) - w.x, (p.position?.y ?? 0) - w.y);
          if (hero > 0 && Math.abs(pose - hero) / hero > tolerance)
            sized.push(`${pid} (${Math.round(pose)} tall) played from ${id} in ${v.id}, where the hero is ${Math.round(hero)} tall (${pose > hero ? '+' : ''}${Math.round((pose / hero - 1) * 100)}%)`);
          if (ends && off > maxOffset)
            moved.push(`${pid} anchored at (${p.position.x}, ${p.position.y}), ${Math.round(off)} units from ${id}'s walk_to (${w.x}, ${w.y}) in ${v.id}`);
        });
      }
    }
  }
  const out = [];
  if (sized.length) out.push(`pose fit: ${sized.length} pose(s) drawn more than ${Math.round(tolerance * 100)}% off the hero's height where they play (frame_height x scale against the hero's frame_height x scale x the floor's depth at walk_to): the hero grows or shrinks as the pose starts. Set the pose's scale so they match, unless the pose truly is shorter (lying, crouching) and its frame is cropped to the figure (then list it in metadata.lint.pose_fit with why): ${sized.slice(0, 5).join('; ')}${sized.length > 5 ? `; … ${sized.length - 5} more` : ''}`);
  if (moved.length) out.push(`pose fit: ${moved.length} pose(s) whose bottom-centre anchor is more than ${maxOffset} units from where the hero stands to play them (the object's walk_to): the hero jumps as it starts. Move the pose's position to the walk_to, or the walk_to to the pose (or, when the anchor is right, list it in metadata.lint.pose_fit with why): ${moved.slice(0, 5).join('; ')}${moved.length > 5 ? `; … ${moved.length - 5} more` : ''}`);
  return out;
}
