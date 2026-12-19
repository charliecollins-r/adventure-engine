// Delay after a pose: a delay_then whose seconds equal a traverse's or play_pose's seconds in the same effect list is
// timing itself to the pose by hand ("the pose takes 1.3 s, so wait 1.3 s"). Change the pose's length and the two drift
// apart, and a skipped or interrupted pose still waits the full time. Put the effects in the pose's own `then`, which
// runs when the pose ends (ADVENTURE_SCHEMA → traverse, play_pose). A play_pose with steps counts the steps' seconds
// together, and so does a start_hiding with steps (its way in): put what follows in its `then`, which runs once he is
// in the pose. Effects that should run partway through a pose are not caught (their seconds differ).
//
// A sound timed by hand: a delay_then that only plays a sound, beside a play_pose or the show_object or
// play_animation of an animated sprite in the same list ("the mrrp is 0.3 s into the peek"), drifts the moment the
// sheet or its frame rate changes. Put the sound on the frame (sprite.frame_sounds) or on the pose step (its `sound`).
//
// A deed timed beside a pose: any delay_then beside a play_pose or traverse in the same list whose effects (nested)
// show, hide, give, take, score or change a state is staging the pose's moment on a clock of its own, whatever its
// length: a step's `effects` (with `at_frame`) or the pose's `then` says it and stays in step (Tilly, round 18).
// A one-shot play_animation (sprite.loop false) counts as a pose of its frames' length.
//
// The legacy pose chain counts as a pose too: a start_hiding whose `object` is a sprite object, or a start_hiding
// followed in the same list by the show_object of a sprite object (tools/lint/pose-fit.mjs → legacyPoses). Its length
// is its animated sheet's (frames / frame_rate), so a delay_then that long beside it is timing the next pose of the
// chain by hand: a play_pose with steps (each its object and seconds) and a `then` says the same and stays in step.
import { children, list } from './util.mjs';
import { legacyPoses } from './pose-fit.mjs';

const same = (a, b) => typeof a === 'number' && typeof b === 'number' && Math.abs(a - b) < 0.01;
const poseSeconds = (e) => {
  if (e.type === 'traverse') return e.seconds;
  if (e.type === 'play_pose') return e.steps?.length ? e.steps.reduce((t, st) => t + (st.seconds || 0), 0) : e.seconds;
  // a way into hiding (start_hiding.steps): he is in the pose once its steps have shown
  if (e.type === 'start_hiding' && e.steps?.length) return e.steps.reduce((t, st) => t + (st.seconds || 0), 0);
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
  const found = [], sounds = [], deedsBeside = [];
  // what a delay does to the world (not words or sounds): shown, hidden, given or scored
  const DEEDS = new Set(['hide_object', 'show_object', 'add_item', 'remove_item', 'add_score', 'set_state', 'play_animation', 'move_object']);
  const deeds = (es) => lists(es).flat().filter((x) => x && DEEDS.has(x.type)).map((x) => x.type);
  const objOf = new Map((s.objects || []).map((o) => [o.id, o]));
  const frames = (sp) => sp.frames || (sp.columns || 1) * (sp.rows || 1);
  const animated = (id) => { const sp = objOf.get(id)?.sprite; return !!sp && frames(sp) > 1 && sp.frame_rate > 0; };
  // a legacy pose's length: its animated sheets played once (the longest, when it shows more than one)
  const sheetSeconds = (id) => (animated(id) ? frames(objOf.get(id).sprite) / objOf.get(id).sprite.frame_rate : 0);
  const objOfRec = Object.fromEntries(objOf);
  const scan = (es, where) => {
    for (const l of lists(es)) {
      const poses = l.filter((e) => e && (e.type === 'traverse' || e.type === 'play_pose' || e.type === 'start_hiding') && poseSeconds(e) > 0)
        .map((e) => ({ what: `a ${e.type} of ${poseSeconds(e)} s`, seconds: poseSeconds(e) }));
      // legacy chains: only the poses this list itself starts (legacyPoses walks nested lists too)
      const legacy = legacyPoses(l, objOfRec).filter((p) => p.list === l);
      for (const p of legacy) {
        const secs = Math.max(0, ...p.objects.map(sheetSeconds));
        if (secs > 0) poses.push({ what: `a start_hiding pose ${p.objects.join(' + ')} of ${+secs.toFixed(2)} s (its sheet)`, seconds: secs });
      }
      // a one-shot play_animation is a pose too: its frames (sequence, else columns) at its frame rate
      for (const e of l) if (e?.type === 'play_animation' && animated(e.object) && objOf.get(e.object).sprite.loop === false) {
        const sp = objOf.get(e.object).sprite, secs = (sp.sequence?.length || sp.columns || 1) / sp.frame_rate;
        poses.push({ what: `a play_animation of ${e.object} (${+secs.toFixed(2)} s, its frames)`, seconds: secs });
      }
      const staged = l.filter((e) => e && (e.type === 'play_pose' || e.type === 'traverse'));
      const sheet = l.find((e) => e && (e.type === 'play_pose' || ((e.type === 'show_object' || e.type === 'play_animation' || e.type === 'start_hiding') && animated(e.object))));
      for (const d of l) {
        if (d?.type !== 'delay_then') continue;
        const p = poses.find((x) => same(x.seconds, d.seconds));
        if (p) found.push(`${where}: delay_then ${d.seconds} s beside ${p.what}`);
        else if (staged.length && deeds(d.effects).length) deedsBeside.push(`${where}: delay_then ${d.seconds} s (${[...new Set(deeds(d.effects))].join(', ')}) beside a ${staged[0].type}`);
        else if (sheet && (d.effects || []).length && d.effects.every((x) => x?.type === 'play_sound'))
          sounds.push(`${where}: ${d.effects.map((x) => x.sound).join(', ')} ${d.seconds} s into ${sheet.type === 'play_pose' ? 'a play_pose' : sheet.object}`);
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
  const out = [];
  if (found.length) out.push(`delay after a pose: ${found.length} delay_then(s) wait exactly as long as a traverse, play_pose or start_hiding's steps beside them (or a start_hiding pose's sheet); put those effects in the pose's own "then" (it runs when the pose ends or he is in the hiding pose, and stays in step if the pose's seconds change; a start_hiding chain becomes a play_pose with steps): ${list(found, 6)}`);
  if (deedsBeside.length) out.push(`deed timed beside a pose: ${deedsBeside.length} delay_then(s) beside a play_pose or traverse show, hide, give or score something on a clock of their own; put it on the pose (a step's \`effects\`, with \`at_frame\` for a moment inside it, or the pose's \`then\`), so it happens with the pose whatever its length, and still happens if the pose is cut short: ${list(deedsBeside, 6)}`);
  if (sounds.length) out.push(`sound timed by hand: ${sounds.length} delay_then(s) only play a sound partway through a sheet or pose beside them; put the sound on its frame (sprite.frame_sounds: {"3": "mrrp"}) or on the pose step (steps[].sound), so it stays in step if the sheet changes: ${list(sounds, 6)}`);
  return out;
}
