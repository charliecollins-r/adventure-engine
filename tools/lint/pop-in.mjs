// Pop-in: a living thing that appears out of nowhere. The mirror of vanish. Warns when a click (an object's
// interaction), an event or a phase's on_enter runs show_object on an animated sprite object (columns x rows above 1)
// with nothing to bring it on at that moment (in the same list of effects, not a later beat or delay): no move_object or
// play_animation on it, no fade_in on its sprite, no other sprite in its room hidden in its place within 80 units (a
// swap: the sitting cat becomes the running cat; a swap across the room is a jump), and no cut (set_view,
// game_over, a fade to black: the room is new or unseen). Poses (shown by play_pose or start_hiding), pass_through
// props and one-shot sheets (`loop: false`: the frames themselves fly it in, Blackmarsh's drone) are skipped. The Marguerite's grouper popped in when rung instead of swimming in (owner, Dec 19 2026). Bring it
// on with move_object from off-frame or out of a doorway (ADVENTURE_SCHEMA → move_object) or a sprite fade_in, or list
// it in metadata.lint.pop_in: object id -> why (it is shown while he is in another room).
import { deep, list } from './util.mjs';

export function check(s, ctx = {}) {
  const prefix = ctx.prefix || '';
  const ok = s.metadata?.lint?.pop_in || {};
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const viewsOf = new Map();
  for (const v of s.views || []) for (const id of v.objects || []) { if (!viewsOf.has(id)) viewsOf.set(id, []); viewsOf.get(id).push(v.id); }
  const poses = new Set();
  const sources = [];   // [label, effects]
  for (const o of s.objects || []) for (const i of o.interactions || []) sources.push([`${o.id} ${i.verb}${i.item ? ' ' + i.item : ''}`, i.then, o.id]);
  for (const ev of s.events || []) sources.push([`event ${ev.id}`, ev.then || ev.effects]);
  for (const ph of s.phases || []) sources.push([`phase ${ph.id}`, ph.on_enter]);
  for (const [, es] of sources) for (const e of deep(es)) {
    if (e.type === 'start_hiding') { if (e.object) poses.add(e.object); for (const st of e.steps || []) poses.add(st.object); }
    if (e.type === 'play_pose') { if (e.object) poses.add(e.object); for (const st of e.steps || []) poses.add(st.object); for (const a of e.also || []) poses.add(a.object ?? a); }
  }
  const living = (o) => {
    const sp = o?.sprite;
    return sp && (sp.columns ?? 1) * (sp.rows ?? 1) > 1 && !sp.pass_through && sp.loop !== false && !poses.has(o.id) && !(sp.fade_in > 0);
  };
  const share = (a, b) => (viewsOf.get(a) || []).filter((v) => (viewsOf.get(b) || []).includes(v));
  const found = new Map();
  const near = (a, b) => {
    const pa = a?.position, pb = b?.position;
    return pa && pb && Math.hypot((pa.x ?? 0) - (pb.x ?? 0), (pa.y ?? 0) - (pb.y ?? 0)) <= 80;
  };
  const lists = (x, out = []) => {   // every list of effects, each walked on its own: a beat, a delay, a step, a then
    if (Array.isArray(x)) { if (x.some((e) => e && typeof e === 'object' && e.type)) out.push(x); x.forEach((v) => lists(v, out)); }
    else if (x && typeof x === 'object') Object.values(x).forEach((v) => lists(v, out));
    return out;
  };
  for (const [label, effects, clicked] of sources) {
    if (deep(effects).some((e) => e.type === 'set_view' || e.type === 'game_over' || (e.type === 'visual_cue' && e.cue === 'fade_to_black'))) continue;
    for (const es of lists(effects)) for (const e of es) {
      if (!e || e.type !== 'show_object' || ok[e.object] || found.has(e.object) || !living(objs.get(e.object))) continue;
      const rooms = (viewsOf.get(e.object) || []).filter((v) => !prefix || v.startsWith(prefix));
      if (!rooms.length) continue;
      if (clicked && !share(clicked, e.object).length) continue;   // a click shows it in another room: he doesn't see it come
      const brought = es.some((x) => x && (((x.type === 'move_object' || x.type === 'play_animation') && x.object === e.object) ||
        (x.type === 'hide_object' && x.object !== e.object && objs.get(x.object)?.sprite && share(x.object, e.object).length &&
          near(objs.get(x.object), objs.get(e.object)))));
      if (brought) continue;
      found.set(e.object, `${e.object} (${rooms[0]}, by ${label})`);
    }
  }
  if (!found.size) return [];
  return [`pop-in: ${found.size} animated sprite(s) shown with nothing to bring them on, so they appear out of nowhere: ${list([...found.values()], 6)}. Bring it on with move_object from off-frame or out of a doorway (or a sprite fade_in, a swap from another sprite), or list it in metadata.lint.pop_in with why`];
}
