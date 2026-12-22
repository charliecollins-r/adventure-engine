/**
 * The soft-lock proof's logic fingerprint (tools/softlock-search.mjs --cache, --cache-status): the adventure reduced to
 * what the search can read, so a change that can't alter what a move does keeps a proven segment proven.
 *
 * Kept (anything the engine's state can read): conditions, the effects that change state, items, combinations, exits,
 * events, dialogue choices, keypads, meters, cycles, phases, win/lose, and setting.dev_skip (the segments hash their
 * own two shortcuts). When in doubt, a thing is kept.
 *
 * Left out:
 *  - Where things are drawn and walked (positions, hotspot boxes, walk_to, floors), sprites' pictures, lighting,
 *    particles, music, sounds, cards, the opening cinematic, a creature's enter/leave, hints (read only by --hint-trail, which never uses the
 *    cache) and all of metadata but metadata.lint.clues. In a view with floor zones (walk_area.zones: where he stands
 *    sets a flag) the floors and its objects' positions, boxes, walk_to, look and talk ranges are kept: a Hand there
 *    walks him to the thing's stand spot first, so they decide flags.
 *  - Words, voices, names and sound ids are kept only as "the same as / different from" each other (a sequence waits
 *    for a voice by id, so two lines becoming one must still count): rewording a line keeps the fingerprint.
 *  - An interaction whose effects are all presentation keeps its verb, item and conditions (first match: it still
 *    shadows the interactions after it) but not its effects; one with only such interactions after it is left out
 *    (it shadows nothing that counts) when every interaction that could answer the same click in its place (the same
 *    verb, Hand with a legacy `take`, a use with the same item) is presentation too; never an `in_place` one, nor
 *    while a fallback line plays a `react` on another thing that counts.
 *    Presentation: `message`, `random_message`, `play_sound`,
 *    `camera_zoom`, `visual_cue`, and, when the objects they touch are inert (below), `play_animation`,
 *    `set_animation`, `show_object`, `hide_object` and a `play_pose` (its steps' objects, `also`, `instead_of`); a
 *    `traverse` (not in a game with floor zones, and not one with `along`, `front` or `hide_at_end`); and `sequence`, `delay_then`, `conditional_effect`, `play_pose.then`,
 *    `steps[].effects` and `traverse.then` holding only those. `add_score`, `set_character`, `move_object`,
 *    `show_closeup`, `show_dialogue` and every other type count.
 *  - An inert object is left out whole (and from its view's list): one no condition, exit, event or other object
 *    names (only presentation effects may show, hide, animate or pose it), with only presentation interactions and no
 *    key outside the plain hotspot's (INERT_KEYS); never one in a view with floor zones (a Hand walks him to it,
 *    which sets zone flags). Its visibility can only open or close moves that change nothing, so
 *    adding a look-only mirror or a creature that answers Look, Hand and Talk re-proves nothing.
 *
 * tools/test/softlock-fingerprint.test.mjs checks both directions.
 */
import { createHash } from 'crypto';

const sha = (s) => createHash('sha256').update(s).digest('hex').slice(0, 16);

const GEOMETRY = ['position', 'size', 'walk_to', 'walk_area', 'walk_area_variants', 'look_range', 'talk_range'];
const FP_DROP = new Set([...GEOMETRY, 'depth_scale', 'shadow', 'ambient_lights', 'lighting_variants', 'particles', 'cctv', 'screen_feed',
  'foreground', 'camera_drift', 'enter_camera', 'cover', 'cover_video', 'credits', 'footsteps', 'music', 'music_variants', 'ambient_audio',
  'talk_overlay', 'mouth', 'sounds', 'intro_scenes', 'intro_title', 'hints', 'visual', 'layer', 'enter', 'leave',
  'hover', 'name_in_line']);
const FP_CLASS = new Set(['text', 'voice', 'nudge', 'nudge_voice', 'response', 'name', 'description', 'speaker', 'portrait', 'image',
  'background', 'background_key', 'sound', 'title', 'reason', 'tagline', 'prompt', 'label', 'back_label', 'status_note']);
/** Effects that change nothing the search reads, whatever they name. */
const SAY = new Set(['message', 'random_message', 'play_sound', 'camera_zoom', 'visual_cue']);
/** Effects that only show, hide or animate an object: presentation when that object is inert. */
const SHOW = new Set(['play_animation', 'set_animation', 'show_object', 'hide_object']);
/** The keys a plain hotspot may have and still be inert (no hiding spot, line, cycle-synced sprite, or anything new). */
const INERT_KEYS = new Set(['id', 'name', 'description', 'position', 'size', 'visual', 'sprite', 'layer', 'interactions', 'initially_visible',
  'initial_state', 'walk_to', 'look_range', 'talk_range', 'shadow', 'fallbacks', 'name_in_line', 'enter', 'leave', 'hover', 'visible_when',
  'visible_with', 'screen_feed']);

const zoned = (v) => !!(v?.walk_area?.zones?.length || (v?.walk_area_variants || []).some((w) => w?.walk_area?.zones?.length));
const hasZones = (adv) => (adv.views || []).some(zoned);
/** The views with floor zones and the objects in them: there a Hand or a use walks him to the thing's stand spot
 *  first (the engine places him; the search sees it), so its position, box, walk_to and the floor decide flags. */
function zonedPlaces(adv) {
  const views = new Set((adv.views || []).filter(zoned).map((v) => v.id));
  const objects = new Set((adv.views || []).filter(zoned).flatMap((v) => v.objects || []));
  return { views, objects };
}

/** The objects whose visibility, state and clicks can't change what any move does (see the header). */
export function inertObjects(adv) {
  const objects = adv.objects || [];
  const ids = new Set(objects.map((o) => o?.id).filter((x) => typeof x === 'string'));
  const hard = new Set();          // named somewhere that counts
  // every place an object id appears, outside its own record and its view's list: a presentation effect's target is
  // soft (it may only show, hide, animate or pose it), anything else hard
  const walk = (x, parentEffect, key, self) => {
    if (Array.isArray(x)) { for (const y of x) walk(y, parentEffect, key, self); return; }
    if (typeof x === 'string') {
      if (!ids.has(x) || x === self) return;
      const soft = parentEffect && ((SHOW.has(parentEffect.type) && key === 'object')
        || (parentEffect.type === 'play_pose' && (key === 'object' || key === 'also' || key === 'instead_of' || key === 'steps.object')));
      if (!soft) hard.add(x);
      return;
    }
    if (!x || typeof x !== 'object') return;
    for (const [k, v] of Object.entries(x)) {
      if (parentEffect?.type === 'play_pose' && key === 'steps' && !x.type) { walk(v, parentEffect, k === 'object' ? 'steps.object' : k, self); continue; }
      walk(v, x.type ? x : (key === 'steps' ? parentEffect : null), k, self);
    }
  };
  for (const [k, v] of Object.entries(adv)) {
    if (k === 'objects') { for (const o of v || []) walk(o, null, '', o?.id); continue; }
    if (k === 'views') { for (const view of v || []) for (const [vk, vv] of Object.entries(view || {})) if (vk !== 'objects') walk(vv, null, vk, null); continue; }
    walk(v, null, k, null);
  }
  const zones = hasZones(adv);
  const inZone = zonedPlaces(adv).objects;   // a Hand on one walks him onto a zone flag
  const inert = new Set(objects.filter((o) => ids.has(o?.id) && !hard.has(o.id) && !inZone.has(o.id) && Object.keys(o).every((k) => INERT_KEYS.has(k))
    && !(o.sprite && typeof o.sprite === 'object' && (o.sprite.sync_cycle != null || o.sprite.frame_when != null))).map((o) => o.id));
  // greatest fixed point: an object stays inert while every interaction of its is presentation, which may lean on
  // other inert objects (two creatures that animate each other)
  for (let changed = true; changed;) {
    changed = false;
    for (const o of objects) {
      if (!inert.has(o.id)) continue;
      if (!(o.interactions || []).every((it) => isPresentation(it?.then, inert, zones))) { inert.delete(o.id); changed = true; }
    }
  }
  return inert;
}

/** Whether a list of effects changes nothing the search reads (`inert`: the objects it may show, hide or animate). */
export function isPresentation(effects, inert, zones = false) {
  const pure = (e) => {
    if (!e || typeof e !== 'object') return false;
    if (SAY.has(e.type)) return true;
    if (SHOW.has(e.type)) return typeof e.object === 'string' && inert.has(e.object);
    switch (e.type) {
      case 'sequence': return (e.beats || []).every((b) => all(b?.effects));
      case 'delay_then': return all(e.effects) && all(e.chain);
      case 'conditional_effect': return all(e.then) && all(e.else);
      case 'play_pose': {
        const objs = [e.object, ...(e.also || []), ...(e.instead_of || []), ...(e.steps || []).map((st) => st?.object)].filter((o) => o != null);
        return objs.every((o) => inert.has(o)) && all(e.then) && (e.steps || []).every((st) => all(st?.effects));
      }
      case 'traverse': return !zones && all(e.then) && e.along == null && e.front == null && !e.hide_at_end;   // hide_at_end: hidden as a pose hides him (is_hiding)
      default: return false;
    }
  };
  const all = (list) => list == null || (Array.isArray(list) && list.every(pure));
  return Array.isArray(effects) ? effects.every(pure) : effects == null;
}

/** x with what can't change a move left out (see the header); `words`: keep every word as it is (--fair-keypads). */
export function logicForm(x, words = false) {
  const classes = new Map();
  const cls = (k, v) => { const m = classes.get(k) || classes.set(k, new Map()).get(k); if (!m.has(v)) m.set(v, m.size); return '#' + m.get(v); };
  const walk = (y) => {
    if (Array.isArray(y)) return y.map(walk);
    if (!y || typeof y !== 'object') return y;
    const o = {};
    for (const k of Object.keys(y).sort()) {
      const v = y[k];
      if (!words && FP_DROP.has(k)) continue;
      if (!words && k === 'sprite' && v && typeof v === 'object') {   // (the engine asks only these)
        if (v.sync_cycle != null || v.frame_when != null) o[k] = walk({ sync_cycle: v.sync_cycle ?? null, frame_when: v.frame_when ?? null });
        continue;
      }
      o[k] = !words && FP_CLASS.has(k) && typeof v === 'string' ? cls(k, v) : walk(v);
    }
    return o;
  };
  return walk(x);
}

/** The adventure as the fingerprint sees it: inert objects gone, presentation-only interactions without effects. */
export function logicAdventure(adv, words = false) {
  if (words) return adv;   // --fair-keypads reads the words: keep it all
  const zones = hasZones(adv);
  const inert = inertObjects(adv);
  // the geometry that decides zone flags is kept under its own name (logicForm drops the plain keys)
  const place = zonedPlaces(adv);
  const keepGeometry = (x) => Object.fromEntries(Object.entries(x).map(([k, v]) => [GEOMETRY.includes(k) ? 'zoned_' + k : k, v]));
  // a presentation-only interaction keeps its place (first match: it shadows the ones after it) without its effects;
  // one where every interaction that could answer the click instead is presentation too shadows nothing that counts
  // and is left out (so a new Look or Talk line on a thing that matters re-proves nothing), unless it is `in_place`
  // or a fallback line plays a reaction on another thing that counts (it may show a hidden thing)
  const reacts = (() => {   // a fallback reaction on another thing that isn't inert (on the clicked thing it shows nothing new)
    let found = false;
    const look = (x) => {
      if (found || !x || typeof x !== 'object') return;
      if (Array.isArray(x)) { x.forEach(look); return; }
      if (x.react && typeof x.react === 'object' && x.react.object != null && !inert.has(x.react.object)) { found = true; return; }
      Object.values(x).forEach(look);
    };
    look(adv);
    return found;
  })();
  const strip = (list) => {
    if (!Array.isArray(list)) return list;
    const pure = list.map((it) => !!it && typeof it === 'object' && Array.isArray(it.then) && isPresentation(it.then, inert, zones));
    // could j run when i is gone? the same verb (Hand and a legacy take as one: Hand falls back to take) and, for a
    // use, the same item
    const group = (v) => (v === 'take' ? 'hand' : v);
    const instead = (i, j) => j !== i && group(list[j]?.verb) === group(list[i]?.verb)
      && (list[i]?.verb !== 'use_item' || list[j]?.item === list[i]?.item) && (j > i || list[j]?.verb === 'take');
    const drop = list.map((it, i) => !reacts && pure[i] && !it.in_place && list.every((_, j) => !instead(i, j) || pure[j]));
    return list.flatMap((it, i) => (drop[i] ? [] : [pure[i]
      ? { ...Object.fromEntries(Object.entries(it).filter(([k]) => k !== 'then' && k !== 'response')), then: 'presentation' } : it]));
  };
  return {
    ...adv,
    objects: (adv.objects || []).filter((o) => !inert.has(o?.id))
      .map((o) => (o && Array.isArray(o.interactions) ? { ...o, interactions: strip(o.interactions) } : o))
      .map((o) => (o && place.objects.has(o.id) ? keepGeometry(o) : o)),
    items: (adv.items || []).map((it) => (it && Array.isArray(it.examine) ? { ...it, examine: strip(it.examine) } : it)),
    views: (adv.views || []).map((v) => (v && Array.isArray(v.objects) ? { ...v, objects: v.objects.filter((id) => !inert.has(id)) } : v))
      .map((v) => (v && place.views.has(v.id) ? keepGeometry(v) : v)),
  };
}

/** The adventure's logic fingerprint: setting.dev_skip and passwords left out (a segment adds its own two shortcuts),
 *  and all of metadata but metadata.lint.clues (the clue flags, the only metadata the search reads). */
export function logicFingerprint(adv, words = false) {
  const reduced = logicAdventure(adv, words);
  return sha(JSON.stringify(logicForm({ ...reduced, metadata: { lint: { clues: adv.metadata?.lint?.clues ?? null } },
    setting: { ...adv.setting, dev_skip: null, passwords: null } }, words)));
}

/** A shortcut's effects as the fingerprint sees them (the segment's start and goal). */
export function effectsForm(adv, effects, words = false) {
  return sha(JSON.stringify(logicForm(effects || [], words)));
}

// ---- the previous fingerprint, for proofs recorded before this one (Dec 22 2026) --------------------------------
// A proof recorded by softlock-search.mjs as it was before this module (its full source hashed: LEGACY_TOOLS) under
// the old logic form still counts: that tool searched exactly as this one does, and the old form kept strictly more
// than this one, so an entry that matches it in every part is a proof of the same segment. Proofs still running when
// the fingerprint changed land in the cache under the old key; this keeps them. Remove it once every cache has been
// re-recorded.
export const LEGACY_TOOLS = new Set(['b161aed742835a46']);
const LEGACY_DROP = new Set(['position', 'size', 'walk_to', 'walk_area', 'walk_area_variants', 'depth_scale', 'shadow', 'ambient_lights',
  'lighting_variants', 'particles', 'cctv', 'screen_feed', 'foreground', 'camera_drift', 'enter_camera', 'cover', 'cover_video', 'credits',
  'footsteps', 'music', 'ambient_audio', 'talk_overlay', 'mouth', 'sounds', 'intro_scenes', 'intro_title']);
function legacyForm(x, words = false) {
  const classes = new Map();
  const cls = (k, v) => { const m = classes.get(k) || classes.set(k, new Map()).get(k); if (!m.has(v)) m.set(v, m.size); return '#' + m.get(v); };
  const walk = (y) => {
    if (Array.isArray(y)) return y.map(walk);
    if (!y || typeof y !== 'object') return y;
    const o = {};
    for (const k of Object.keys(y).sort()) {
      const v = y[k];
      if (!words && LEGACY_DROP.has(k)) continue;
      if (!words && k === 'sprite' && v && typeof v === 'object') { o[k] = { sync_cycle: v.sync_cycle ?? null }; continue; }
      o[k] = !words && FP_CLASS.has(k) && typeof v === 'string' ? cls(k, v) : walk(v);
    }
    return o;
  };
  return walk(x);
}
/** The old logic fingerprint, and the old form of a shortcut's effects. */
export function legacyLogicFingerprint(adv, words = false) {
  return sha(JSON.stringify(legacyForm({ ...adv, metadata: { lint: { clues: adv.metadata?.lint?.clues ?? null } }, setting: { ...adv.setting, dev_skip: null, passwords: null } }, words)));
}
export const legacyEffectsForm = (effects, words = false) => sha(JSON.stringify(legacyForm(effects || [], words)));
