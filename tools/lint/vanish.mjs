// Vanish: a living thing on screen that a click hides pops out of existence. Warns when a player interaction (an
// object's interaction, a dialogue choice in it) runs hide_object on an animated sprite object (columns x rows above 1)
// that can be on screen with him there (shown from the start, or by a show_object), with nothing to carry it off in the
// same effects: no move_object or play_animation on it, no fade_out on its sprite, no other sprite shown in its room
// in its place (a swap: the cat that sits becomes the cat that runs), and no cut away (set_view, game_over, a fade to
// black). Pickups (the clicked thing hidden with an add_item: it goes in his pocket), poses (shown by play_pose) and
// pass_through props are skipped. Run it off with move_object
// (ADVENTURE_SCHEMA → move_object), or list it in metadata.lint.vanish: object id -> why.
import { deep, list } from './util.mjs';

export function check(s, ctx = {}) {
  const prefix = ctx.prefix || '';
  const ok = s.metadata?.lint?.vanish || {};
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const viewsOf = new Map();
  for (const v of s.views || []) for (const id of v.objects || []) { if (!viewsOf.has(id)) viewsOf.set(id, []); viewsOf.get(id).push(v.id); }
  const shown = new Set(), poses = new Set();
  const scan = (es) => { for (const e of deep(es)) {
    if (e.type === 'show_object') shown.add(e.object);
    if (e.type === 'start_hiding') { if (e.object) poses.add(e.object); for (const st of e.steps || []) poses.add(st.object); }
    if (e.type === 'play_pose') { if (e.object) poses.add(e.object); for (const st of e.steps || []) poses.add(st.object); for (const a of e.also || []) poses.add(a.object ?? a); }
  } };
  for (const o of s.objects || []) for (const i of o.interactions || []) scan(i.then);
  for (const ev of s.events || []) scan(ev.then || ev.effects);
  const living = (o) => {
    const sp = o?.sprite;
    return sp && (sp.columns ?? 1) * (sp.rows ?? 1) > 1 && !sp.pass_through && !poses.has(o.id) && !(sp.fade_out > 0) &&
      (o.initially_visible !== false || shown.has(o.id));
  };
  const share = (a, b) => (viewsOf.get(a) || []).filter((v) => (viewsOf.get(b) || []).includes(v));
  const found = new Map();
  for (const o of s.objects || []) {
    const rooms = (viewsOf.get(o.id) || []).filter((v) => !prefix || v.startsWith(prefix));
    if (!rooms.length) continue;
    for (const i of o.interactions || []) {
      const es = deep(i.then);
      if (es.some((e) => e.type === 'set_view' || e.type === 'game_over' || (e.type === 'visual_cue' && e.cue === 'fade_to_black'))) continue;
      const pickup = es.some((e) => e.type === 'add_item');   // the thing clicked is taken: it goes in his pocket
      for (const e of es) {
        if (e.type !== 'hide_object' || (pickup && e.object === o.id) || ok[e.object] || !living(objs.get(e.object))) continue;
        const where = share(o.id, e.object);
        if (!where.length) continue;   // hidden in another room: he doesn't see it go
        const carried = es.some((x) => ((x.type === 'move_object' || x.type === 'play_animation') && x.object === e.object) ||
          (x.type === 'show_object' && x.object !== e.object && objs.get(x.object)?.sprite && share(x.object, e.object).length));
        if (carried) continue;
        const k = `${e.object} (${where[0]}, by ${o.id} ${i.verb}${i.item ? ' ' + i.item : ''})`;
        found.set(e.object, found.get(e.object) || k);
      }
    }
  }
  if (!found.size) return [];
  return [`vanish: ${found.size} animated sprite(s) a click hides with nothing to carry them off, so they pop out of existence: ${list([...found.values()], 6)}. Run it off with move_object (or play_animation, a sprite fade_out, a swap to another sprite), or list it in metadata.lint.vanish with why`];
}
