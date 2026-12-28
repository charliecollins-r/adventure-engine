// A pose ends where he stands (Tilly's round 9, the independent panel's polish lead: at the end of the fishing kneel
// she popped from kneeling to standing about 45 units to the right, at the crack's stand spot). A play_pose shows a
// sprite in the hero's place and gives his place back when it ends; he comes back where he stood before it (the
// object's walk_to, the end of the walk the pose is the `then` of, or the first point of a walk its own `then` sets
// him down at). The figure's feet on the pose's last frame (the opaque pixels' bottom row, the median x of the last 25
// rows) should be within 30 units of that spot, or he jumps as he comes back. Pose-fit checks the sprite's anchor as
// it starts; this checks the drawn feet as it ends.
//
// Skipped: poses with hide_player: false (someone else: the cat), a last step on one of his own sprite sets (drawn on
// him where he stands), and a last step whose sprite fades out (`fade_out`: one figure at a time by design, GameView,
// up onto a chest and down again).
//
// Advisory (a note under --strict) unless metadata.lint.pose_end is set: `true` makes it a warning; an object
// `{"<pose id>": "why"}` turns it on and accepts those poses. tools/lint/pose_end.py reads the frames.
import { spawnSync } from 'child_process';
import { dirname, join, resolve } from 'path';
import { fileURLToPath } from 'url';

const SCRIPT = join(dirname(fileURLToPath(import.meta.url)), 'pose_end.py');
const SCALE_Y = 0.75;   // the 960x720 authoring space drawn into the 960x540 picture

/** The frame a pose's sprite shows as the pose ends: the last of a one-shot, else the one its time reaches. */
export function endFrame(sp, seconds) {
  const seq = Array.isArray(sp.sequence) && sp.sequence.length ? sp.sequence : null;
  const n = seq ? seq.length : Math.max(1, sp.columns ?? 1);
  let i = n - 1;
  if (sp.loop !== false && (sp.frame_rate ?? 0) > 0) i = Math.floor(seconds * sp.frame_rate - 1e-6) % n;
  i = Math.max(0, i);
  return seq ? seq[i] : i;
}

/** Feet in the frame (frame pixels) → the authoring space, for a sprite at `pos` (bottom centre). */
export function feetAt(pos, sp, feet) {
  const s = sp.scale ?? 1;
  const dx = (feet.fx + 0.5 - sp.frame_width / 2) * s * (sp.flip ? -1 : 1);
  return { x: pos.x + dx, y: pos.y - (sp.frame_height - 1 - feet.fy) * s / SCALE_Y };
}

/** Every hero pose in an effect list with where he stands when it ends: [{ pose, at }]. `at` the spot he is at as the
 *  list runs; a traverse moves it to its last point for its `then`. */
export function posesWithSpots(es, at, out = []) {
  for (const e of Array.isArray(es) ? es : []) {
    if (!e || typeof e !== 'object') continue;
    if (e.type === 'play_pose' && e.hide_player !== false) {
      // a `then` that opens with a walk from a set point (no from_here) sets him down at its first point
      const lead = Array.isArray(e.then) ? e.then.find((x) => x?.type === 'traverse') : null;
      const after = lead && !lead.from_here && lead.path?.length && e.then[0] === lead ? { x: lead.path[0][0], y: lead.path[0][1], what: 'the walk its then sets him down on' } : at;
      if (after) out.push({ pose: e, at: after });
    }
    for (const st of e.steps || []) if (Array.isArray(st?.effects)) posesWithSpots(st.effects, at, out);
    if (e.type === 'traverse' && e.path?.length) {
      const p = e.path[e.path.length - 1];
      posesWithSpots(e.then, { x: p[0], y: p[1], what: 'the end of the walk it follows' }, out);
    } else if (Array.isArray(e.then)) posesWithSpots(e.then, at, out);
    for (const k of ['else', 'effects', 'chain']) if (Array.isArray(e[k])) posesWithSpots(e[k], at, out);
    for (const b of e.beats || []) if (Array.isArray(b?.effects)) posesWithSpots(b.effects, at, out);
    for (const c of e.choices || []) if (Array.isArray(c?.then)) posesWithSpots(c.then, at, out);
  }
  return out;
}

export function check(s, ctx = {}, { maxOffset = 30 } = {}) {
  if (!ctx.file || !s.character) return [];
  const cfg = s.metadata?.lint?.pose_end;
  const accepted = cfg && typeof cfg === 'object' ? cfg : {};
  const on = !!cfg;
  const prefix = ctx.prefix || '';
  const dir = dirname(resolve(ctx.file));
  const objOf = Object.fromEntries((s.objects || []).map((o) => [o.id, o]));
  const found = [];   // { pid, id, verb, view, at, pos, sp, frame, seconds }
  const seen = new Set();
  for (const v of s.views || []) {
    if (prefix && !v.id.startsWith(prefix)) continue;
    for (const id of v.objects || []) {
      const o = objOf[id];
      for (const it of o?.interactions || []) {
        const w = o.walk_to;
        const stand = it.in_place ? null : w ? { x: w.x, y: w.y, what: `${id}'s walk_to` } : null;
        for (const { pose, at } of posesWithSpots(Array.isArray(it.then) ? it.then : [it.then], stand)) {
          const steps = pose.steps?.length ? pose.steps : pose.object ? [{ object: pose.object, seconds: pose.seconds ?? 0 }] : [];
          const last = steps[steps.length - 1];
          if (!last?.object || last.sprite_set) continue;
          const p = objOf[last.object];
          const sp = p?.sprite;
          if (!sp?.file || !sp.frame_width || !sp.frame_height || sp.fade_out || accepted[last.object]) continue;
          const key = `${v.id}:${id}:${last.object}:${Math.round(at.x)},${Math.round(at.y)}`;
          if (seen.has(key)) continue;
          seen.add(key);
          found.push({ pid: last.object, id, verb: it.verb === 'use_item' ? `${it.item} on it` : it.verb, view: v.id, at, pos: p.position ?? { x: 0, y: 0 }, sp, frame: endFrame(sp, last.seconds ?? 0) });
        }
      }
    }
  }
  if (!found.length) return [];
  const q = found.map((f) => ({ file: join(dir, f.sp.file), fw: f.sp.frame_width, fh: f.sp.frame_height, frame: f.frame }));
  const r = spawnSync('python3', [SCRIPT], { input: JSON.stringify(q), encoding: 'utf8', maxBuffer: 8 * 2 ** 20 });
  if (r.status !== 0 || r.error) return r.error?.code === 'ENOENT' ? [] : [`pose end: could not read the pose sprites (${(r.stderr || '').trim().split('\n').pop()})`];
  let feet;
  try { feet = JSON.parse(r.stdout); } catch { return []; }
  const off = [];
  found.forEach((f, i) => {
    if (!feet[i]) return;
    const at = feetAt(f.pos, f.sp, feet[i]);
    const d = Math.hypot(at.x - f.at.x, at.y - f.at.y);
    if (d > maxOffset) off.push(`${f.pid} (${f.id}, ${f.verb}, in ${f.view}) ends with its feet at (${Math.round(at.x)}, ${Math.round(at.y)}), ${Math.round(d)} units from ${f.at.what} (${Math.round(f.at.x)}, ${Math.round(f.at.y)})`);
  });
  if (!off.length) return [];
  return [`pose end${on ? '' : ' advisory'}: ${off.length} pose(s) whose last frame's feet are more than ${maxOffset} units from where the hero stands when it ends, so he jumps as he comes back: walk him to the pose's feet first (a from_here traverse, the pose in its then) and back after, move the pose, or fade it out (sprite fade_out)${on ? ' (or accept one in metadata.lint.pose_end with why)' : ''}: ${off.slice(0, 5).join('; ')}${off.length > 5 ? `; … ${off.length - 5} more` : ''}`];
}
