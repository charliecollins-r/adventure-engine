// A deed shown before its pose: an `add_item` or `hide_object` in the same effect list as a `play_pose` or `traverse`
// runs at once, while the pose is still playing, so the item is in Items (or the thing is gone from the shelf) before
// his hand gets there (The Harvest's morgue climb, round 12: the hook was in Items while he still climbed). Put the
// change in the pose's own `then` (it runs when the pose ends), or on the step it happens (`steps[].effects`).
// Not counted: hiding the pose's own objects or its `instead_of` (put back after), a hide beside a `move_object` or a
// `play_pose` with `hide_player: false` (a stand-in that runs off while he walks: staging, not his deed), and what
// a pose's own `then` does (he has finished by then); a
// `metadata.lint.deed_before_pose` {"<object id> <verb>": "why"} accepts one.
import { children, list } from './util.mjs';

/** Every effect list under an effect list, except those that run after a pose has ended (a pose's `then`: the deed
 *  is done by then, and a next pose beside it, climbing down, shows something else). */
function lists(es, out = []) {
  if (!Array.isArray(es)) return out;
  out.push(es);
  for (const e of es) {
    if (e?.type === 'play_pose' || e?.type === 'traverse') continue;
    for (const l of children(e)) lists(l, out);
  }
  return out;
}

const poseObjects = (e) => new Set([e.object, ...(e.steps || []).map((s) => s.object), ...[].concat(e.also || []), ...[].concat(e.instead_of || [])].filter(Boolean));

export function find(s, ctx = {}) {
  const prefix = ctx.prefix || '';
  const exclude = ctx.exclude || [];
  const ok = s.metadata?.lint?.deed_before_pose || {};
  const inView = (id) => id.startsWith(prefix) && !exclude.some((x) => id.startsWith(x));
  const inScope = new Set((s.views || []).filter((v) => inView(v.id)).flatMap((v) => v.objects || []));
  const found = [];
  const scan = (es, where) => {
    for (const l of lists(es)) {
      const poses = l.filter((e) => e && (e.type === 'play_pose' || e.type === 'traverse'));
      if (!poses.length) continue;
      const mine = new Set(poses.flatMap((p) => [...poseObjects(p)]));
      // a thing that leaves on its own (a move_object stand-in runs off as he walks out) is staging, not his deed
      // or another figure's pose stands in for what is hidden (Biscuit's loaf swapped for her trot: hide_player false)
      const staged = l.some((e) => e?.type === 'move_object' || (e?.type === 'play_pose' && e.hide_player === false));
      for (const e of l) {
        if (e?.type === 'add_item') found.push(`${where}: add_item ${e.item} beside a ${poses[0].type}`);
        else if (e?.type === 'hide_object' && !mine.has(e.object) && !staged) found.push(`${where}: hide_object ${e.object} beside a ${poses[0].type}`);
      }
    }
  };
  for (const o of s.objects || []) {
    if (!inScope.has(o.id)) continue;
    for (const i of o.interactions || []) {
      const key = `${o.id} ${i.verb}${i.item ? ' ' + i.item : ''}`;
      if (!ok[key] && !ok[o.id]) scan(i.then, key);
    }
  }
  for (const it of s.items || []) for (const x of it.examine || []) scan(x.then, `item ${it.id}`);
  for (const c of s.combinations || []) scan(c.then, `combination ${(c.items || []).join('+')}`);
  return found;
}

export function check(s, ctx = {}) {
  const f = find(s, ctx);
  return f.length ? [`deed before its pose: ${f.length} add_item/hide_object(s) run at once beside a play_pose or traverse, so the change shows while the pose still plays; put it in the pose's "then" (or the step's effects); metadata.lint.deed_before_pose accepts one: ${list(f, 6)}`] : [];
}
