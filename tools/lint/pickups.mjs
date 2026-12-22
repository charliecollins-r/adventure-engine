// Pickups: a thing the hero takes off the floor, a shelf or a hook (the click adds an item and a sprite in the room
// goes: hidden by the action, or by its own visible_when on the item or a flag the action sets) must be seen taken.
// Follow the Water's machete (owner, Dec 22 2026: "looks like shit"): she stood a stride off, held her arm out at the
// plane, and the blade vanished as the pose began. Two warnings:
//   - "no reach": the sprite goes and nothing plays on the hero (no play_pose, traverse or start_hiding in the
//     action, and no move_object or play_animation carrying the thing off);
//   - "gone before the grab": the sprite goes as a pose's FIRST step shows (its `effects` with no at_frame, or an
//     at_frame on a still sheet, which lands at once), so it is gone before the hand gets there. Put it on a later
//     step (a second step of the same still set), or at_frame on an animated one.
//   - "told pickup": no sprite goes, but an item comes with nothing played on the hero while his own line says he
//     takes it ("I take", "I peel", "I tear", "I keep", "I pocket"): the words tell a deed the screen never shows
//     (Blackmarsh round 24: the hair from the drain, the sheet strip, the breakfast tray). A dialogue answer, a person
//     handing him a thing (a line by another speaker) and an item made by combining are not pickups. Opt-in on its own
//     (metadata.lint.told_pickups: true) beside the pickups lint, so older games can take it up one at a time.
// A sprite hidden beside the pose (at the click) is the deed-before-pose lint's; a pose object of the hero's own (a
// step's object, `also`, `instead_of`) is never the thing taken. Opt-in (older games have bare pickups, recorded):
// metadata.lint.pickups `true`, or {"<object id>": "why"} accepting one each. Only rooms with a floor (a hero there).
import { list } from './util.mjs';

const POSE = new Set(['play_pose', 'traverse', 'start_hiding']);
const truthy = (v) => String(v ?? 'true').toLowerCase();
// his own words for taking a thing with his hands (first person, so a narrator's or another speaker's line never counts)
export const TAKE_WORDS = /\bI(?:'ll| will)?\s+(?:take|peel|tear|rip|keep|pocket|palm|pick(?:\s+\w+)?\s+up|pull|grab|fish|scoop)\b/i;

export function check(s, ctx = {}) {
  const opt = s.metadata?.lint?.pickups;
  if (!opt) return [];
  const accepted = typeof opt === 'object' ? opt : {};
  const prefix = ctx.prefix || '';
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const sets = s.character?.sprite_sets || {};
  const fpsOf = (st) => (st.sprite_set ? sets[st.sprite_set]?.frame_rate : objs.get(st.object)?.sprite?.frame_rate) || 0;
  const noReach = []; const early = []; const told = [];

  for (const v of s.views || []) {
    if (!v.id.startsWith(prefix) || !v.walk_area) continue;
    const here = new Set(v.objects || []);
    for (const oid of v.objects || []) {
      const o = objs.get(oid);
      if (!o || oid in accepted) continue;
      for (const it of o.interactions || []) {
        // every effect with where it lands: 'now' (at the click), 'first' (a pose's first step shows), 'later'
        const effs = []; const poses = []; const carried = new Set(); const poseObjs = new Set();
        const walk = (es, when) => {
          for (const e of Array.isArray(es) ? es : es ? [es] : []) {
            if (!e || typeof e !== 'object') continue;
            effs.push([e, when]);
            if (e.type === 'move_object' || e.type === 'play_animation') carried.add(e.object);
            if (e.type === 'conditional_effect') { walk(e.then, when); walk(e.else, when); }
            else if (e.type === 'delay_then') walk(e.then || e.effects, 'later');
            else if (e.type === 'sequence') for (const b of e.beats || []) walk(b.effects, 'later');
            else if (POSE.has(e.type)) {
              poses.push(e);
              for (const x of [e.object, ...(e.also || []), ...(e.instead_of || [])]) if (x) poseObjs.add(x);
              (e.steps || []).forEach((st, i) => {
                if (st?.object) poseObjs.add(st.object);
                const atOnce = i === 0 && !(st.at_frame > 0 && fpsOf(st) > 0);
                walk(st?.effects, atOnce ? 'first' : 'later');
              });
              walk(e.then, 'later');
            }
          }
        };
        walk(it.then, 'now');
        if (!effs.some(([e]) => e.type === 'add_item')) continue;
        const adds = new Set(effs.filter(([e]) => e.type === 'add_item').map(([e]) => e.item));
        const flags = new Map(effs.filter(([e]) => e.type === 'set_flag').map(([e]) => [e.flag, truthy(e.value)]));
        // the sprites this action takes away, and when
        const gone = new Map();
        for (const [e, when] of effs) if (e.type === 'hide_object' && here.has(e.object)) gone.set(e.object, when);
        for (const id of here) {
          const t = objs.get(id);
          if (!t?.sprite || gone.has(id)) continue;
          for (const c of t.visible_when || []) {
            const by = (c.type === 'not_has_item' && adds.has(c.item))
              ? effs.find(([e]) => e.type === 'add_item' && e.item === c.item)
              : ((c.type === 'flag_not' && flags.get(c.flag) === truthy(c.value))
                || (c.type === 'flag_is' && flags.has(c.flag) && flags.get(c.flag) !== truthy(c.value)))
                ? effs.find(([e]) => e.type === 'set_flag' && e.flag === c.flag) : null;
            if (by) { gone.set(id, by[1]); break; }
          }
        }
        if (s.metadata?.lint?.told_pickups && !gone.size && !poses.length && !carried.size) {
          const said = effs.find(([e]) => e.type === 'message' && (!e.speaker || e.speaker === s.character?.name) && e.style !== 'telepathic' && TAKE_WORDS.test(e.text || ''));
          if (said) told.push(`${v.id}: ${oid} ${it.verb}${it.item ? ' ' + it.item : ''} ("${(said[0].text.match(TAKE_WORDS) || [''])[0]}")`);
        }
        for (const [id, when] of gone) {
          const t = objs.get(id);
          if (!t?.sprite || poseObjs.has(id) || carried.has(id)) continue;
          const label = `${oid} ${it.verb}${it.item ? ' ' + it.item : ''}${id !== oid ? ` (${id})` : ''}`;
          if (!poses.length) noReach.push(`${v.id}: ${label}`);
          else if (when === 'first') early.push(`${v.id}: ${label}`);
        }
      }
    }
  }
  const out = [];
  if (noReach.length) out.push(`pickup with no reach: ${noReach.length} thing(s) leave the room as an item with nothing on the hero taking them: ${list(noReach, 6)}. Play a reach or a kneel on him (play_pose with a sprite_set step) from a spot where its hand point lands on the thing, the item on the step where the hand closes, or accept one in metadata.lint.pickups with why`);
  if (early.length) out.push(`pickup gone before the grab: ${early.length} thing(s) vanish as the pose's first step shows (no at_frame, or at_frame on a still sheet): ${list(early, 6)}. Put the deed on a second step of the same pose (the hand on it) or at_frame on an animated sheet`);
  if (told.length) out.push(`told pickup: ${told.length} item(s) come with a line that says he takes them, and nothing plays on him: ${list(told, 6)}. Show the deed (a play_pose with a sprite_set step, the add_item on the step where his hand closes), or accept one in metadata.lint.pickups with why`);
  return out;
}
