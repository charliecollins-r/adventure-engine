// Covered hotspot: a thing the player can't click because another thing's box lies over it. The player draws every
// plain hotspot (an object without a sprite) as a box in the view's `objects` order, so a later box is on top
// (GameView.tsx: same z-index, document order), and a `nav_` box (z 2) is on top of every other plain box (z 1); any
// sprite object that takes clicks (no `pass_through`) is drawn above every plain box (z 4, or the walking layer). A
// small thing listed before the big thing it sits on (a letterbox before its door) is therefore never clicked: every
// click goes to the door. The owner couldn't post the letter in As Big as It Looks for exactly this, and nothing saw
// it, since the route tools click by object id.
//
// Two classes, by how much of a plain hotspot's box lies under the box of one object drawn above it in the same view,
// both shown at once:
//   - `covered hotspot` (80% or more): only a click at its very edge reaches it, or none. A warning --strict counts.
//   - `partly covered hotspot` (30% to under 80%): the thing drawn there isn't the thing you click over that part of
//     it (Blackmarsh's breakfast tray was 59% under the cell door: a click on its right half opened the guard's
//     question; the human-feel audit, Dec 20 2026). Advisory for now: printed, and a note under --strict, not a
//     failure (tools/lint/accept.mjs ADVISORY), until the games it names have been looked at.
// Conservative about "at once": the one on top must be always there (shown from the start, never
// hidden by a hide_object, no visible_when or visible_with), and the covered one must be able to show (from the start,
// by a show_object, or through visible_when/visible_with) and have interactions of its own. A cover that answers
// exactly as it does (the same interactions: a guard at the gate who speaks for it) does no harm. Sprites are not
// checked for being covered (their boxes are drawn by depth in walking rooms), only as what covers. Of several
// covers the one over the most of it is named. Fix it by listing the small thing after the big one, or shrinking the
// big box around it. metadata.lint.covered_hotspot: { "<covered id>": "why" } accepts one (either class).
import { deep } from './util.mjs';

/** The share of a hotspot's box under one cover: all but covered from COVERED, partly covered from PARTLY. */
export const COVERED = 0.8;
export const PARTLY = 0.3;

/** The box an object takes clicks in, in 960x720 units: a plain hotspot's position/size, a sprite's drawn frame
 *  (position is its feet, bottom-centre; the player draws frame px × scale on a 960x540 stage). */
export function clickBox(o) {
  const sp = o.sprite;
  if (sp) {
    if (sp.pass_through) return null;
    const s = sp.scale ?? 1, w = (sp.frame_width ?? 0) * s, h = ((sp.frame_height ?? 0) * s) / 0.75;
    if (!w || !h || !o.position) return null;
    return { x: o.position.x - w / 2, y: o.position.y - h, w, h };
  }
  if (!o.position || !o.size || !(o.size.width > 0) || !(o.size.height > 0)) return null;
  return { x: o.position.x, y: o.position.y, w: o.size.width, h: o.size.height };
}

const overlap = (a, b) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) *
  Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));

export function check(s, ctx = {}) {
  const prefix = ctx.prefix || '';
  const ok = s.metadata?.lint?.covered_hotspot || {};
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const shown = new Set(), hidden = new Set();
  const scan = (es) => { for (const e of deep(es)) {
    if (e.type === 'show_object' && e.object) shown.add(e.object);
    if (e.type === 'hide_object' && e.object) hidden.add(e.object);
  } };
  for (const o of s.objects || []) for (const i of o.interactions || []) scan(i.then);
  for (const ev of s.events || []) scan(ev.then || ev.effects);
  for (const c of s.combinations || []) scan(c.then);
  for (const it of s.items || []) scan(it.examine?.then);
  for (const p of s.setting?.passwords || []) scan(p.effects);
  for (const d of s.setting?.dev_skip || []) scan(d.effects);
  // a part that goes with another, or shown by a condition, can come and go: never counted as always there
  const always = (o) => o.initially_visible !== false && !hidden.has(o.id) && !o.visible_when && !o.visible_with;
  const canShow = (o) => o.initially_visible !== false || shown.has(o.id) || !!o.visible_with || !!o.visible_when;
  const above = (lower, upper, li, ui) => {
    if (upper.sprite) return !upper.sprite.pass_through;       // sprites are drawn over every plain box
    const ln = lower.id.startsWith('nav_'), un = upper.id.startsWith('nav_');
    if (un !== ln) return un;                                    // nav_ boxes sit a layer up
    return ui > li;                                              // the same layer: the later one is on top
  };
  const out = [];
  for (const v of s.views || []) {
    if (prefix && !v.id.startsWith(prefix)) continue;
    const ids = (v.objects || []).filter((id) => objs.has(id));
    ids.forEach((id, li) => {
      const o = objs.get(id);
      if (o.sprite || ok[id] || !(o.interactions || []).length || !canShow(o)) return;
      const box = clickBox(o);
      if (!box) return;
      // the cover over the most of it
      let worst = null;
      for (let ui = 0; ui < ids.length; ui++) {
        if (ui === li) continue;
        const u = objs.get(ids[ui]);
        if (!always(u) || !above(o, u, li, ui)) continue;
        const ub = clickBox(u);
        if (!ub) continue;
        const share = overlap(box, ub) / (box.w * box.h);
        if (share < PARTLY || (worst && share <= worst.share)) continue;
        if (JSON.stringify(u.interactions || []) === JSON.stringify(o.interactions)) continue;   // an alias: the same answers
        worst = { u, ui, share };
      }
      if (!worst) return;
      const { u, ui, share } = worst;
      const how = u.sprite ? 'its sprite is drawn over it' : ui > li ? 'listed after it' : 'a nav_ box, a layer up';
      const pc = Math.round(100 * share);
      const fix = u.sprite ? 'Move or shrink one, or make the sprite pass_through.' : 'List the small thing last (or shrink the big box).';
      if (share >= COVERED) {
        out.push(`covered hotspot: \`${id}\` ${pc >= 100 ? "can't be clicked" : 'is all but covered'} in ${v.id}: \`${u.id}\` (${how}) covers ${pc}% of it${pc >= 100 ? '' : ', so only a click at its very edge reaches it'}. ${fix}`);
      } else {
        out.push(`partly covered hotspot: \`${id}\` is ${pc}% under \`${u.id}\` (${how}) in ${v.id}: a click on that part of it goes to \`${u.id}\`. ${fix} (Advisory: not counted by --strict yet.)`);
      }
    });
  }
  return out;
}
