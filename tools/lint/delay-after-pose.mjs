// Delay after a pose: a delay_then whose seconds equal a traverse's or play_pose's seconds in the same effect list is
// timing itself to the pose by hand ("the pose takes 1.3 s, so wait 1.3 s"). Change the pose's length and the two drift
// apart, and a skipped or interrupted pose still waits the full time. Put the effects in the pose's own `then`, which
// runs when the pose ends (SCENARIO_SCHEMA → traverse, play_pose). A play_pose with steps counts the steps' seconds
// together. Effects that should run partway through a pose are not caught (their seconds differ).
import { children, list } from './util.mjs';

const same = (a, b) => typeof a === 'number' && typeof b === 'number' && Math.abs(a - b) < 0.01;
const poseSeconds = (e) => {
  if (e.type === 'traverse') return e.seconds;
  if (e.type === 'play_pose') return e.steps?.length ? e.steps.reduce((t, st) => t + (st.seconds || 0), 0) : e.seconds;
  return undefined;
};

/** Every effect list under an effect list (the list itself first). */
function lists(es, out = []) {
  if (!Array.isArray(es)) return out;
  out.push(es);
  for (const e of es) for (const l of children(e)) lists(l, out);
  return out;
}

export function check(s, ctx = {}) {
  const prefix = ctx.prefix || '';
  const found = [];
  const scan = (es, where) => {
    for (const l of lists(es)) {
      const poses = l.filter((e) => e && (e.type === 'traverse' || e.type === 'play_pose') && poseSeconds(e) > 0);
      for (const d of l) {
        if (d?.type !== 'delay_then') continue;
        const p = poses.find((e) => same(poseSeconds(e), d.seconds));
        if (p) found.push(`${where}: delay_then ${d.seconds} s beside a ${p.type} of ${poseSeconds(p)} s`);
      }
    }
  };
  const inScope = new Set((s.views || []).filter((v) => v.id.startsWith(prefix)).flatMap((v) => v.objects || []));
  for (const o of s.objects || []) {
    if (!inScope.has(o.id)) continue;
    for (const i of o.interactions || []) scan(i.then, `${o.id} ${i.verb}${i.item ? ' ' + i.item : ''}`);
  }
  for (const v of s.views || []) if (v.id.startsWith(prefix)) scan(v.on_enter, `${v.id} on_enter`);
  for (const ev of s.events || []) scan(ev.effects, `event ${ev.id}`);
  for (const it of s.items || []) for (const x of it.examine || []) scan(x.then, `item ${it.id}`);
  for (const c of s.combinations || []) scan(c.then, `combination ${(c.items || []).join('+')}`);
  for (const [id, c] of Object.entries(s.setting?.cutscenes || {})) scan(c?.then, `cutscene ${id}`);
  if (!found.length) return [];
  return [`delay after a pose: ${found.length} delay_then(s) wait exactly as long as a traverse or play_pose beside them; put those effects in the pose's own "then" (it runs when the pose ends, and stays in step if the pose's seconds change): ${list(found, 6)}`];
}
