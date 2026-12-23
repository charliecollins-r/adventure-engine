// A thing run onto the hero, or a hero turned from what she acts on (Follow the Water round 19, the Director: the
// launch ran in and stopped behind Nell, covering her, while her mirror aimed the other way at the fire). Opt-in:
// `metadata.lint.move_near: true` (or `{figure, accept: {"<object id> <verb>[ <item>]": "why"}}`). For each
// interaction on a thing she walks to (`walk_to`), where she stands when it ends is that spot, or the end of the
// last `traverse` she walks in it (a walk set, a path; not a walk to a death); a way out (`set_view`) is skipped; then:
//   - a `move_object` whose end box (its sprite's frame at its scale, bottom-centre on the path's last point)
//     overlaps her figure there by a fifth or more: it lands on her (`figure`: her drawn width in units; default
//     half her idle sheet's width at its scale, the sheet's padding left out);
//   - a `play_pose` or `set_character` (and the stand spot itself, unless a walk took her on) whose `facing` is left or right
//     while what she acts on (the `move_object`'s end, else the thing's own box) lies more than a figure width the
//     other way: she faces away from it.
import { deep, list } from './util.mjs';

const pt = (p) => (Array.isArray(p) ? { x: p[0], y: p[1] } : p && typeof p === 'object' ? { x: p.x, y: p.y } : null);

function box(o) {
  const p = o.position || {}, sz = o.size || {};
  if (o.sprite && !o.sprite.pass_through && sz.width && o.sprite.frame_width) {
    return { cx: p.x, top: p.y - (o.sprite.frame_height * (o.sprite.scale || 1)) / 0.75, bottom: p.y };   // bottom-centre
  }
  return { cx: (p.x || 0) + (sz.width || 0) / 2, top: p.y || 0, bottom: (p.y || 0) + (sz.height || 0) };
}

export function find(s) {
  const opt = s.metadata?.lint?.move_near;
  if (!opt) return [];
  const accept = (typeof opt === 'object' && opt.accept) || {};
  const idle = s.character?.sprite_sets?.idle || {};
  const sc = idle.scale || s.character?.scale || 1;
  const fig = (typeof opt === 'object' && opt.figure) || ((idle.frame_width || 40) * sc) / 2;
  const tall = ((idle.frame_height || 80) * sc) / 0.75;
  const byId = new Map((s.objects || []).map((o) => [o.id, o]));
  const found = [];
  for (const o of s.objects || []) {
    const w = o.walk_to;
    if (!w || typeof w.x !== 'number') continue;
    for (const i of o.interactions || []) {
      const key = `${o.id} ${i.verb}${i.item ? ' ' + i.item : ''}`;
      if (accept[key] || accept[o.id]) continue;
      const all = deep(i.then);
      const staged = new Set();                                             // what a death plays: not her deed
      for (const e of all) if (deep(e.then || []).some((x) => x.type === 'game_over')) deep(e.then).forEach((x) => staged.add(x));
      if (all.some((e) => e.type === 'set_view')) continue;               // a way out: she leaves
      let her = { x: w.x, y: w.y };
      for (const e of all) {
        const dies = deep(e.then || []).some((x) => x.type === 'game_over');   // a walk to a death is staging
        if (e.type === 'traverse' && Array.isArray(e.path) && e.path.length && !e.along && !e.hide_at_end && !dies && (!e.sprite_set || /walk/.test(e.sprite_set))) her = pt(e.path[e.path.length - 1]);
      }
      const runs = all.filter((e) => e.type === 'move_object' && Array.isArray(e.path) && e.path.length);
      for (const m of runs) {
        const end = pt(m.path[m.path.length - 1]);
        const mo = byId.get(m.object);
        const spr = mo?.sprite;
        if (!end || !spr?.frame_width) continue;
        const grow = Array.isArray(m.size) ? m.size[m.size.length - 1] : m.size;    // move_object size: times its scale
        const k = (typeof grow === 'number' ? grow : 1) * (spr.scale || 1);
        const half = (spr.frame_width * k) / 2, h = (spr.frame_height * k) / 0.75;
        const ox = Math.min(her.x + fig / 2, end.x + half) - Math.max(her.x - fig / 2, end.x - half);
        const oy = Math.min(her.y, end.y) - Math.max(her.y - tall, end.y - h);
        if (ox > 0 && oy > 0 && (ox * oy) / (fig * tall) >= 0.2) {
          found.push(`${key}: ${m.object} ends at (${Math.round(end.x)}, ${Math.round(end.y)}) over her at (${Math.round(her.x)}, ${Math.round(her.y)})`);
        }
      }
      const lastRun = runs.length ? pt(runs[runs.length - 1].path[runs[runs.length - 1].path.length - 1]) : null;
      const target = lastRun ? lastRun.x : box(o).cx;
      const away = (f) => (f === 'left' && target > her.x + fig) || (f === 'right' && target < her.x - fig);
      // a walk faces where it goes, so only where she ends up counts: the stand spot (unless a walk moved her) and
      // her poses and turns
      const moved = her.x !== w.x || her.y !== w.y;
      const facings = [...(moved ? [] : [['stand spot', w.facing]]),
        ...all.filter((e) => ['play_pose', 'set_character'].includes(e.type) && e.facing && !staged.has(e)).map((e) => [e.type, e.facing])];
      const bad = facings.filter(([, f]) => away(f));
      if (bad.length) found.push(`${key}: ${bad.map(([t, f]) => `${t} faces ${f}`).join(', ')} with ${lastRun ? runs[runs.length - 1].object + "'s end" : 'the thing'} at x ${Math.round(target)} the other way`);
    }
  }
  return found;
}

export function check(s) {
  const f = find(s);
  return f.length ? [`move near: ${f.length} interaction(s) run a thing onto the hero or turn her away from it; end the run clear of her stand spot and face what she acts on (metadata.lint.move_near.accept takes one with a reason): ${list(f, 6)}`] : [];
}
