// Look range (ADVENTURE_SCHEMA → Look range): once a walking adventure uses `look_range` anywhere, the standard should
// hold across the board. Quiet in an adventure that never mentions it. Warns, one line per kind:
//   - a small detail (a hotspot or sprite at most SMALL units on both sides) that answers Look in a walking view and
//     can be looked at from across the room: no range of its own and no default reaches it (give it one, or write
//     `look_range: false` to say it's meant to be seen from anywhere);
//   - a big thing (BIG units on a side, or a quarter of the picture) that inherits a numeric default: he would walk
//     up to a window or a wall to look at it (give it `look_range: false`);
//   - a `look_range` the engine ignores: on an exit, on `walk_to: false`, or on an object shown only in views that
//     don't walk.
import { deep, list } from './util.mjs';

export const SMALL = 60;     // game units: both sides at most this = a small detail
export const BIG = 320;      // either side at least this (or a quarter of 960x720) = a big thing

const isExit = (o) => (o.interactions || []).some((i) => i.verb === 'move' && deep(i.then).some((e) => e.type === 'set_view' || e.type === 'game_over'));
const looks = (o) => (o.interactions || []).some((i) => i.verb === 'look');
const walking = (v) => !!(v.walk_area && Array.isArray(v.walk_area.floor) && v.walk_area.floor.length >= 3 && v.character);

/** The box the player sees: the sprite's drawn frame when it has one, else the hotspot. */
export function boxOf(o) {
  const sp = o.sprite;
  if (sp && sp.frame_width && sp.frame_height) {
    const k = sp.scale ?? 1;
    return { w: sp.frame_width * k, h: (sp.frame_height * k) / 0.75 };
  }
  return { w: o.size?.width ?? 0, h: o.size?.height ?? 0 };
}

export function check(s, ctx = {}) {
  const prefix = ctx.prefix || '';
  const all = [s.setting?.look_range, ...(s.views || []).map((v) => v.look_range), ...(s.objects || []).map((o) => o.look_range)];
  if (!all.some((r) => r !== undefined)) return [];
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const small = [], big = [], ignored = [];
  const seen = new Set();
  const walkViewsOf = new Map();
  for (const v of s.views || []) for (const id of v.objects || []) {
    if (!walkViewsOf.has(id)) walkViewsOf.set(id, []);
    if (walking(v)) walkViewsOf.get(id).push(v.id);
  }
  for (const v of s.views || []) {
    if (prefix && !v.id.startsWith(prefix)) continue;
    if (!walking(v)) continue;
    for (const id of v.objects || []) {
      const o = objs.get(id);
      if (!o || seen.has(id) || !looks(o) || isExit(o) || o.walk_to === false) continue;
      seen.add(id);
      if (o.look_range !== undefined) continue;   // said on purpose, either way
      const r = v.look_range ?? s.setting?.look_range;
      const { w, h } = boxOf(o);
      if (w <= SMALL && h <= SMALL && typeof r !== 'number') small.push(`${id} (${v.id}, ${Math.round(w)}x${Math.round(h)})`);
      else if ((w >= BIG || h >= BIG || w * h >= (960 * 720) / 4) && typeof r === 'number') big.push(`${id} (${v.id}, ${Math.round(w)}x${Math.round(h)}, inherits ${r})`);
    }
  }
  for (const o of s.objects || []) {
    if (typeof o.look_range !== 'number') continue;
    const vs = walkViewsOf.get(o.id);
    if (prefix && !(vs || []).some((x) => x.startsWith(prefix)) && !(s.views || []).some((v) => v.id.startsWith(prefix) && (v.objects || []).includes(o.id))) continue;
    const why = isExit(o) ? 'an exit' : o.walk_to === false ? 'walk_to: false' : vs && !vs.length ? 'shown only in views that don\'t walk' : null;
    if (why) ignored.push(`${o.id} (${why})`);
  }
  const out = [];
  if (small.length) out.push(`look range: ${small.length} small detail(s) in walking views can be looked at from across the room (the adventure uses look_range elsewhere): ${list(small, 6)}. Give each a look_range (about 100-160), or "look_range": false if it should be seen from anywhere`);
  if (big.length) out.push(`look range: ${big.length} big thing(s) inherit a look range, so he walks up to them just to look: ${list(big, 6)}. Give each "look_range": false`);
  if (ignored.length) out.push(`look range: the engine ignores look_range on ${list(ignored, 6)}`);
  return out;
}
