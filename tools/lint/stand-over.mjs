// Stand over: the hero, standing at a thing's own stand spot, covers it with his click box, so a real click can't
// reach it while he stands there. The player draws the hero as one element the size of his frame (or his sprite set's
// `hitbox`), and a click inside it is a click on him; a small sprite object behind it (feet no nearer than his) or any
// plain hotspot (always drawn under the sprites) can't be clicked until he walks aside. The route tools act by object
// id, so they never notice; `tools/playthrough/play.cjs --mouse` logs a ROUTE WARNING (the Marguerite round 14: at its
// spot her frame lay over the whole biscuit tin on the boiler room's ledge, the main route's next click).
//
// For every thing used more than once from where it puts him (two or more of its interactions on a verb other than
// Look change the game: a state, an item, a flag, a score; the tin cut open with the knife, then emptied into the
// oilskin), so the second click is made from the spot the first left him on, with its own walk_to (and each
// walk_to_variants spot), in a view with a walk_area: his click box at that spot (his idle set's frame, or its
// `hitbox`, at the depth scale there, mirrored for a spot facing left), against the thing's click box (a sprite's
// drawn frame from its feet; a plain hotspot's box). Warns when his box covers COVER or more of it and he is drawn in
// front of it. Fix it by moving the stand spot aside (beside the thing, its edge clear of his frame) or the thing out
// from behind him.
//
// A second class, `reaction hidden`: a thing whose Hand, Talk or item answer plays its own animation (play_animation
// or set_animation on itself: the crab throws both claws up), and the hero, at that answer's stand spot, covers
// REACT_COVER or more of it while drawn in front, so the reaction plays under his body. Checked standing (his idle
// set's `hitbox`, or else his drawn figure: the frame narrowed to the opaque columns of its first frame, as
// stand-spot reads it). A prone set's spot is left alone: its glove is meant to lie on the thing it reaches for.
//
// Opt-in for now: metadata.lint.stand_over: true runs it, and { "<object id>": "why" } runs it and
// accepts those (the Marguerite opts in; on Dec 23 2026 it found five in Blackmarsh, the bible and vent grille in
// the cell and the shower drain, not yet looked at).
import { clickBox } from './covered-hotspot.mjs';
import { deep } from './util.mjs';
import { depthScaleAt } from './pose-fit.mjs';
import { figureShare } from './stand-spot.mjs';

export const COVER = 0.9;    // share of the thing's click box under his
export const REACT_COVER = 0.25;   // share of a reacting thing's drawn box under him

/** His click box in 960x720 units with his feet at (x, y), drawn as `set` at depth scale k, facing `facing`. */
export function heroBox(ch, set, x, y, k = 1, facing = 'right') {
  const fw = set.frame_width ?? ch.frame_width, fh = set.frame_height ?? ch.frame_height;
  const sc = (set.scale ?? ch.scale ?? 1) * k;
  if (!fw || !fh) return null;
  let hb = set.hitbox;
  if (hb && !('width' in hb)) hb = hb[facing] || hb.right || hb.down || Object.values(hb)[0];
  const bx = hb ? (hb.x ?? 0) : 0, by = hb ? (hb.y ?? 0) : 0, bw = hb ? hb.width : fw, bh = hb ? hb.height : fh;
  // the frame's x from its left edge, mirrored when he faces left (a right-facing sheet drawn flipped)
  const left = facing === 'left' && hb ? fw - bx - bw : bx;
  const w = bw * sc, h = (bh * sc) / 0.75;
  return { x: x - (fw * sc) / 2 + left * sc, y: y - (fh * sc) / 0.75 + (by * sc) / 0.75, w, h };
}

const CHANGE = new Set(['set_state', 'add_item', 'remove_item', 'transform_item', 'set_flag', 'add_score']);
/** How many of the thing's non-Look interactions change the game (a line alone doesn't). */
export function usesThatChange(o) {
  return (o.interactions || []).filter((i) => i.verb && i.verb !== 'look' && deep(i.then).some((e) => CHANGE.has(e?.type))).length;
}

/** Does the interaction play an animation on the thing itself (its reaction)? */
const reacts = (o, i) => i.verb !== 'look' && deep(i.then).some((e) => (e?.type === 'play_animation' || e?.type === 'set_animation') && (e.object ?? o.id) === o.id);

const overlap = (a, b) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) *
  Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));

export function check(s, ctx = {}) {
  const ch = s.character;
  const set = ch?.sprite_sets?.idle || ch;
  if (!ch || !set) return [];
  const prefix = ctx.prefix || '';
  const opt = s.metadata?.lint?.stand_over;
  if (!opt) return [];
  const ok = typeof opt === 'object' ? opt : {};
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const out = [];
  const standing = [['idle', set]];
  for (const v of s.views || []) {
    if ((prefix && !v.id.startsWith(prefix)) || !v.walk_area) continue;
    for (const id of v.objects || []) {
      const o = objs.get(id);
      if (!o || ok[id]) continue;
      const box = clickBox(o);
      if (!box || !(box.w * box.h)) continue;
      const spots = [o.walk_to, ...(o.walk_to_variants || []).map((wv) => wv.walk_to)].filter((w) => w && typeof w === 'object' && w.x != null && w.y != null);
      if (o.sprite && (o.interactions || []).some((i) => reacts(o, i))) {
        let worst = null;
        for (const w of spots) {
          if (o.position && o.position.y > w.y) continue;
          for (const [n, st] of standing) {
            const hb = heroBox(ch, st, w.x, w.y, depthScaleAt(v.walk_area, w.y, w.x), w.facing || 'right');
            if (hb && !st.hitbox && n === 'idle') { const f = figureShare(s, ctx.file); hb.x += (hb.w * (1 - f)) / 2; hb.w *= f; }
            const share = hb ? overlap(hb, box) / (box.w * box.h) : 0;
            if (share >= REACT_COVER && (!worst || share > worst.share)) worst = { share, w, n };
          }
        }
        if (worst) out.push(`reaction hidden: \`${id}\` in ${v.id}: its reaction plays under the hero, whose ${worst.n} set at its stand spot (${Math.round(worst.w.x)}, ${Math.round(worst.w.y)}) covers ${Math.round(worst.share * 100)}% of it; move the walk_to or the thing until it is clear of him, or accept it in metadata.lint.stand_over with why`);
      }
      if (usesThatChange(o) < 2) continue;
      for (const w of spots) {
        // a sprite whose feet are nearer than his is drawn over him: he can't hide it
        if (o.sprite && o.position && o.position.y > w.y) continue;
        const hb = heroBox(ch, set, w.x, w.y, depthScaleAt(v.walk_area, w.y, w.x), w.facing || 'right');
        if (!hb) continue;
        const share = overlap(hb, box) / (box.w * box.h);
        if (share >= COVER) {
          out.push(`stand over: \`${id}\` in ${v.id}: at its stand spot (${Math.round(w.x)}, ${Math.round(w.y)}) the hero's click box covers ${Math.round(share * 100)}% of it, so a real click can't reach it while he stands there (play.cjs --mouse: ROUTE WARNING); move the walk_to aside until his frame clears it, or accept it in metadata.lint.stand_over with why`);
          break;
        }
      }
    }
  }
  return out;
}
