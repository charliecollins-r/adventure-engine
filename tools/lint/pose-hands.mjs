// Hands on the thing (Halfmoon Ledge's rounds 22-23: the crank turned beside his fists, not in them; his hands rested
// on the gallery rail he says he grips). A pose the hero plays where he stands (a play_pose `sprite_set` step) whose
// hands must land on something in the room: the set names a point per frame in its `anchors` (by default `hands`,
// measured in the script that draws the sheet: advkit.sprites.save_sheet(..., anchors={"hands": pts})), and
// metadata.lint.pose_hands says where that point belongs:
//   {"<sprite set>": {"target": [x, y] (960x720 units), "within": <screen px of the 960x540 picture, default 4>,
//                     "point": "hands", "at": [x, y], "facing": "left"}}
// `at`/`facing` default to every object `walk_to` whose interactions play the set (the spots the pose is really
// played from). Each frame is placed as the player places it (bottom-centre on his feet, a frame drawn for the other
// side mirrored; in a pixel-art game, its left edge and feet rounded to the game grid) and a frame whose point lies
// more than `within` from the target is reported. Opt-in: only the sets listed are checked. A frame's point may be
// null (no hand to check on it).
import { deep } from './util.mjs';

const MIRROR = { left: 'right', right: 'left' };

/** Where the player draws a sheet point (px, py) of a frame, in 960x720 units, for feet (fx, fy) and a facing. */
export function placePoint(s, set, row, [px, py], [fx, fy], mirror) {
  const scale = Number(set.scale ?? s.character?.scale ?? 1);
  const fw = Number(set.frame_width ?? s.character?.frame_width), fh = Number(set.frame_height ?? s.character?.frame_height);
  const pa = s.setting?.pixel_art;
  const W = Number(pa?.width) || 480, H = Number(pa?.height) || 270;
  const sx = scale, sy = scale / 0.75;                       // one sheet pixel in units (the picture is 960x540)
  const x = mirror ? fw - 1 - px : px;
  if (pa) {
    const ux = 960 / W, uy = 720 / H;
    const left = Math.round((fx - (fw * sx) / 2) / ux) * ux;
    const foot = Math.round(fy / uy) * uy;
    return [left + (x + 0.5) * sx, foot - (fh - py - 0.5) * sy];
  }
  return [fx - (fw * sx) / 2 + (x + 0.5) * sx, fy - (fh - py - 0.5) * sy];
}

function spotsFor(s, name) {
  const out = [];
  for (const o of s.objects || []) {
    const w = o.walk_to;
    if (!w || typeof w.x !== 'number') continue;
    const plays = (o.interactions || []).some((i) => deep(i.then || []).some((e) => e.type === 'play_pose'
      && (e.steps || []).some((st) => st?.sprite_set === name)));
    if (plays) out.push({ at: [w.x, w.y], facing: w.facing || 'right', from: o.id });
  }
  return out;
}

export function check(s) {
  const opt = s.metadata?.lint?.pose_hands;
  if (!opt || typeof opt !== 'object') return [];
  const sets = s.character?.sprite_sets || {};
  const found = [];
  for (const [name, want] of Object.entries(opt)) {
    const set = sets[name];
    if (!set) { found.push(`pose hands: metadata.lint.pose_hands names sprite set ${name}, which the hero doesn't have`); continue; }
    const point = want.point || 'hands';
    const pts = set.anchors?.[point];
    if (!Array.isArray(pts)) { found.push(`pose hands: sprite set ${name} gives no \`${point}\` point in its anchors (measure it where the sheet is drawn: save_sheet(..., anchors=...))`); continue; }
    const target = want.target, within = Number(want.within ?? 4);
    if (!Array.isArray(target)) { found.push(`pose hands: metadata.lint.pose_hands.${name} has no target [x, y]`); continue; }
    const spots = Array.isArray(want.at) ? [{ at: want.at, facing: want.facing || 'right', from: 'its `at`' }] : spotsFor(s, name);
    if (!spots.length) { found.push(`pose hands: no object plays sprite set ${name} from a walk_to spot; give pose_hands.${name} an \`at\``); continue; }
    const dirs = set.directions || ['down', 'left', 'right', 'up'];
    for (const sp of spots) {
      let row = dirs.indexOf(sp.facing), mirror = false;
      if (row < 0 && dirs.includes(MIRROR[sp.facing])) { row = dirs.indexOf(MIRROR[sp.facing]); mirror = true; }
      if (row < 0) continue;
      const frames = pts[row] || [];
      const bad = [];
      frames.forEach((p, k) => {
        if (!Array.isArray(p)) return;
        const [x, y] = placePoint(s, set, row, p, sp.at, mirror);
        const d = Math.hypot(x - target[0], (y - target[1]) * 0.75);
        if (d > within) bad.push(`${k} (${d.toFixed(1)} px)`);
      });
      if (bad.length) found.push(`pose hands: sprite set ${name}, played from ${sp.from} at (${sp.at.join(', ')}) facing ${sp.facing}, `
        + `puts its ${point} point more than ${within} px from (${target.join(', ')}) on frame${bad.length > 1 ? 's' : ''} ${bad.join(', ')}. `
        + 'Draw the frames so the hands land on the thing, or move the stand spot');
    }
  }
  return found;
}
