// Death staging (--showcase): a death card that comes straight after words, with nothing shown or played first.
//
// Why: Blackmarsh's round 21 panel found nine of its twelve deaths cut from a line to the card over the dimmed room,
// Gus just standing there: Kroll never came to the door for Ring of Steel, no torch swept the empty bunk for Count Off,
// no steam for Steam Bath. A King's Quest death is a little scene (the deed, who caught him, then the narrator's card),
// and the card alone reads as a rules text. Stage the moment with what the game already has: a pose on the hero where
// he stands (`play_pose` with `sprite_set` steps and the `game_over` in its `then`), a sprite shown or run
// (`show_object`, `move_object`, `play_animation`), a `visual_cue`, a `camera_zoom`, a sound.
//
// What counts as staging before a lose `game_over`, read along its own chain (the effects before it in its list, and
// before the list's own place in an enclosing `delay_then`, `conditional_effect` or `sequence` (earlier beats)):
// `play_pose`, `traverse` and `play_cutscene` (everything in their steps and `then` is staged), `show_object`,
// `move_object`, `set_animation`, `play_animation`, `visual_cue`, `camera_zoom`, `show_closeup`, `play_sound` (a
// line's sfx= becomes one), and a `set_flag`/`set_state` that a picture reads (an object's `visible_when` or a sprite's
// `frame_when`: Tank standing up as Food Fight's card comes). A card with its own `image` is staged by its picture.
// Not staging: words alone, `hide_object` (a guard's face put away), and the card's own death sting (`game_over.sound`).
// A choice in a dialogue, an interaction, an event, a patrol's `on_caught` and a meter's `on_empty` each start a new
// chain: the prompt the player just answered is not a scene.
//
// The warning, one per death card (by title), class "death-staging":
//   death staging: "Ring of Steel" cuts from words to its card with nothing shown or played first (vent_grille use_item); stage it: …
//
// Settings: "metadata": { "lint": { "death_staging": { "<card title>": "why it is right as it is" } } } accepts a card,
// or "death_staging": false switches the check off. Used by tools/validate-adventure.mjs (--showcase) through
// index.mjs; tests in tools/test/lint.test.mjs.

const STAGING = new Set(['play_pose', 'traverse', 'play_cutscene', 'show_object', 'move_object', 'set_animation', 'play_animation',
  'visual_cue', 'camera_zoom', 'show_closeup', 'play_sound']);

/** The flags and object states a picture reads: an object's visible_when, a sprite's frame_when. */
function pictureReads(s) {
  const flags = new Set(), states = new Set();
  const conds = (cs) => {
    for (const c of Array.isArray(cs) ? cs : cs ? [cs] : []) {
      if (!c || typeof c !== 'object') continue;
      if ((c.type === 'flag_is' || c.type === 'flag_not') && c.flag) flags.add(c.flag);
      if (c.type === 'object_state' && c.object) states.add(c.object);
      conds(c.conditions);
    }
  };
  for (const o of s.objects || []) {
    conds(o.visible_when);
    for (const fw of o.sprite?.frame_when || []) conds(fw.when);
  }
  return { flags, states };
}

/** Is this effect staging (something shown, played or moved), given what pictures read? */
function stages(e, reads) {
  if (!e || typeof e !== 'object') return false;
  if (STAGING.has(e.type)) return true;
  if (e.type === 'set_flag' && reads.flags.has(e.flag)) return true;
  if (e.type === 'set_state' && reads.states.has(e.object)) return true;
  return false;
}

/** Every lose game_over that nothing stages, as [{ title, where }]. */
export function unstaged(s, prefix = '') {
  const reads = pictureReads(s);
  const inScope = (vid) => !prefix || String(vid).startsWith(prefix);
  const objView = new Map();
  for (const v of s.views || []) for (const o of v.objects || []) if (!objView.has(o) || inScope(v.id)) objView.set(o, v.id);
  const out = [];
  // walk a list of effects; `seen`: something was staged before this list began; returns whether the list stages
  const list = (effects, seen, where) => {
    for (const e of Array.isArray(effects) ? effects : effects ? [effects] : []) {
      if (!e || typeof e !== 'object') continue;
      if (e.type === 'game_over') {
        if (e.result !== 'win' && !seen && !e.image) out.push({ title: e.title || e.reason || '(untitled)', where });
        continue;
      }
      if (e.type === 'play_pose' || e.type === 'traverse' || e.type === 'play_cutscene') {
        for (const st of e.steps || []) list(st?.effects, true, where);
        list(e.then, true, where);
        seen = true;
        continue;
      }
      if (e.type === 'start_hiding') { for (const st of e.steps || []) list(st?.effects, seen, where); list(e.then, seen || !!e.steps?.length, where); continue; }
      if (e.type === 'delay_then') { if (list(e.effects, seen, where)) seen = true; continue; }
      if (e.type === 'conditional_effect') {
        const a = list(e.then, seen, where), b = list(e.else, seen, where);
        if (a && b) seen = true;
        continue;
      }
      if (e.type === 'sequence') {
        for (const beat of e.beats || []) if (list(beat?.effects, seen, where)) seen = true;
        continue;
      }
      if (e.type === 'show_dialogue') {
        for (const ch of e.choices || []) list(ch?.then, false, where);   // a choice is a new chain
        continue;
      }
      if (e.type === 'move_object') list(e.then, true, where);
      if (stages(e, reads)) seen = true;
    }
    return seen;
  };
  const inter = (i, where) => list(i?.then, false, where);
  for (const o of s.objects || []) {
    if (objView.has(o.id) && !inScope(objView.get(o.id))) continue;
    for (const i of o.interactions || []) inter(i, `${o.id} ${i.verb}${i.item ? ' ' + i.item : ''}`);
    for (const pool of Object.values(o.fallbacks || {})) if (Array.isArray(pool)) for (const f of pool) if (f && typeof f === 'object') list(f.then, false, o.id);
  }
  for (const v of s.views || []) {
    if (!inScope(v.id)) continue;
    list(v.on_enter, false, `${v.id} on_enter`);
    for (const i of v.interactions || []) inter(i, `${v.id} ${i.verb}`);
  }
  for (const it of s.items || []) for (const i of it.examine || []) inter(i, `item ${it.id}`);
  for (const c of s.combinations || []) list(c.then, false, `combine ${(c.items || []).join('+')}`);
  for (const ev of s.events || []) list(ev.effects, false, `event ${ev.id}`);
  // a patrol is in scope when one of its stops is in a view in scope (the --views prefix; --exclude leaves views out)
  const viewIds = new Set((s.views || []).map((v) => v.id));
  const patrolIn = (p) => !p.stops?.length || p.stops.some((st) => (st.views || []).some((v) => viewIds.has(v) && inScope(v)));
  for (const p of s.patrols || []) if (patrolIn(p)) list(p.on_caught, false, `patrol ${p.id} on_caught`);
  for (const p of s.pursuers || []) list(p.on_caught, false, `pursuer ${p.id} on_caught`);
  for (const m of s.meters || []) list(m.on_empty, false, `meter ${m.id} on_empty`);
  for (const ph of s.phases || []) list(ph.on_enter, false, `phase ${ph.id}`);
  return out;
}

export function check(s, ctx = {}) {
  if (!ctx.showcase) return [];
  const cfg = s.metadata?.lint?.death_staging;
  if (cfg === false) return [];
  const accepted = cfg && typeof cfg === 'object' ? cfg : {};
  const byTitle = new Map();
  for (const { title, where } of unstaged(s, ctx.prefix || '')) {
    if (accepted[title]) continue;
    if (!byTitle.has(title)) byTitle.set(title, []);
    if (!byTitle.get(title).includes(where)) byTitle.get(title).push(where);
  }
  return [...byTitle].map(([title, wheres]) =>
    `death staging: "${title}" cuts from words to its card with nothing shown or played first (${wheres.slice(0, 3).join('; ')}${wheres.length > 3 ? `; +${wheres.length - 3} more` : ''}); ` +
    'stage the catch before the card (a play_pose with sprite_set steps and the game_over in its then, a sprite shown or moved, a visual_cue, a sound), ' +
    'or accept it with a reason in metadata.lint.death_staging');
}
