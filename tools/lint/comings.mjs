// object.enter and object.leave (ADVENTURE_SCHEMA → Coming and going; client/src/engine/comings.ts): a sprite object
// that comes in to its spot as the player enters its room, or goes off when the player reaches for it. Presentation
// only, so the checks are about drawing it right: a sprite to draw, a path of [x, y] feet points on the canvas (the
// first point of an enter and the last of a leave may lie just past the frame's edge: it comes in from, or runs off,
// screen), a time, a facing, known verbs; and, since the soft-lock search sees a leaving object as always there (it
// can be clicked again on every visit), a warning when the click that sends it off changes the game's state; and a
// leave's `with` (a pair or herd that goes together, round 16) naming objects in its room that can go.
// Round 15 (Follow the Water, the Builder): a creature's walk-in and run-off was five effects and a flag per creature.

export const EDGE_X = 160;   // how far past the frame's edge an entry's start or an exit's end may lie
export const EDGE_Y = 120;
export const MAX_SECONDS = 30;   // the engine caps a run at this (comings.ts RUN_MAX_SECONDS)
export const VERBS = ['look', 'hand', 'talk', 'move', 'use_item'];
export const MAX_WITH = 8;     // leave.with: the engine sends at most this many with it (comings.ts LEAVE_MAX_WITH)
const STATE = new Set(['set_flag', 'set_state', 'add_item', 'remove_item', 'transform_item', 'show_object', 'hide_object',
  'move_object', 'add_score', 'advance_phase', 'equip_item', 'unequip_item', 'set_checkpoint', 'meter_set', 'meter_add',
  'meter_transfer', 'set_view', 'game_over']);

const num = (n) => typeof n === 'number' && Number.isFinite(n);
const onCanvas = ([x, y], m = { x: 0, y: 0 }) => x >= -m.x && x <= 960 + m.x && y >= -m.y && y <= 720 + m.y;

function stateTypes(es, out = []) {
  for (const e of es || []) {
    if (!e || typeof e !== 'object') continue;
    if (STATE.has(e.type)) out.push(e.type);
    for (const k of ['then', 'else', 'chain', 'effects']) if (Array.isArray(e[k])) stateTypes(e[k], out);
    for (const b of e.steps || e.beats || []) if (b && Array.isArray(b.effects)) stateTypes(b.effects, out);
  }
  return out;
}

/** Errors and warnings for one object's enter and leave. `sheet(sprite, ctx)` checks a sprite block's file and frames
 *  (the validator's asset + checkSheet), so a run's own sheet is held to the same bar as the object's. `find(id)`
 *  gives another object and `sameRoom(a, b)` says two share a view, for `leave.with` (default: nothing known). */
export function checkObject(o, sheet = () => {}, find = () => undefined, sameRoom = () => false) {
  const errors = [], warnings = [];
  for (const key of ['enter', 'leave']) {
    const r = o[key];
    if (r === undefined) continue;
    const ctx = `object ${o.id} ${key}`;
    if (!r || typeof r !== 'object' || Array.isArray(r)) { errors.push(`${ctx}: must be an object {path, seconds or speed, facing?, sprite?}`); continue; }
    if (!o.sprite) warnings.push(`${ctx}: "${o.id}" has no sprite, so nothing is drawn ${key === 'enter' ? 'coming in' : 'going off'}`);
    const path = r.path;
    if (!Array.isArray(path) || !path.length || !path.every((p) => Array.isArray(p) && p.length === 2 && p.every(num))) {
      errors.push(`${ctx}: needs a "path" of [x, y] points (960x720, the sprite's feet)`);
    } else {
      if (path.length > 32) warnings.push(`${ctx}: ${path.length} points; the engine draws the first 32`);
      const edge = key === 'enter' ? 0 : path.length - 1;   // where it comes in from, or where it runs off to
      path.forEach((p, i) => {
        const ok = i === edge ? onCanvas(p, { x: EDGE_X, y: EDGE_Y }) : onCanvas(p);
        if (!ok) warnings.push(`${ctx}: path point #${i} [${p}] is off the canvas (960x720${i === edge
          ? `; ${key === 'enter' ? 'its first' : 'its last'} point may lie up to ${EDGE_X} x ${EDGE_Y} past the edge` : ''})`);
      });
    }
    if (r.seconds !== undefined && !(num(r.seconds) && r.seconds > 0)) errors.push(`${ctx}: "seconds" must be a number above 0`);
    else if (num(r.seconds) && r.seconds > MAX_SECONDS) warnings.push(`${ctx}: ${r.seconds} s; the engine caps a run at ${MAX_SECONDS} s`);
    if (r.speed !== undefined && !(num(r.speed) && r.speed > 0)) errors.push(`${ctx}: "speed" must be a number above 0`);
    if (r.facing !== undefined && !['left', 'right'].includes(r.facing)) errors.push(`${ctx}: facing "${r.facing}" must be "left" or "right"`);
    if (r.sprite !== undefined) {
      if (!r.sprite || typeof r.sprite !== 'object' || typeof r.sprite.file !== 'string' || !(num(r.sprite.frame_width) && r.sprite.frame_width > 0)
        || !(num(r.sprite.frame_height) && r.sprite.frame_height > 0)) errors.push(`${ctx}: "sprite" must be a sprite block (file, frame_width, frame_height, …)`);
      else sheet(r.sprite, `${ctx} sprite`);
    }
    if (key === 'leave') {
      if (r.fade_out !== undefined && !(num(r.fade_out) && r.fade_out >= 0)) errors.push(`${ctx}: "fade_out" must be a number of seconds, 0 or more`);
      if (r.verbs !== undefined && (!Array.isArray(r.verbs) || !r.verbs.length || r.verbs.some((v) => !VERBS.includes(v))))
        errors.push(`${ctx}: "verbs" must be a list of ${VERBS.join(', ')}`);
      const verbs = new Set(Array.isArray(r.verbs) && r.verbs.length ? r.verbs : ['hand']);
      const sends = (o.interactions || []).filter((it) => verbs.has(it.verb === 'take' ? 'hand' : it.verb));
      if (!sends.length) warnings.push(`${ctx}: no ${[...verbs].join('/')} interaction answers on "${o.id}", so nothing sends it off`);
      if (r.with !== undefined) {
        if (!Array.isArray(r.with) || r.with.some((id) => typeof id !== 'string' || !id))
          errors.push(`${ctx}: "with" must be a list of object ids`);
        else {
          if (r.with.length > MAX_WITH) warnings.push(`${ctx}: "with" names ${r.with.length} objects; the engine sends the first ${MAX_WITH}`);
          for (const id of r.with) {
            const other = find(id);
            if (id === o.id) warnings.push(`${ctx}: "with" names "${o.id}" itself`);
            else if (!other) errors.push(`${ctx}: "with" names unknown object "${id}"`);
            else if (!sameRoom(o.id, id)) warnings.push(`${ctx}: "with" names "${id}", which is not in its room, so it never goes off with it`);
            else if (!other.leave || !other.sprite) warnings.push(`${ctx}: "with" names "${id}", which has no leave (or no sprite) of its own, so it stays put`);
          }
        }
      }
      const changed = [...new Set(sends.flatMap((it) => stateTypes(it.then)))];
      if (changed.length) warnings.push(`${ctx}: the click that sends it off also does ${changed.join(', ')}; a leave is presentation only, so the soft-lock search sees "${o.id}" there on every visit and the player can do it again next time (keep that click to words and sound, or use move_object and a flag)`);
    } else if (r.when !== undefined && !Array.isArray(r.when)) errors.push(`${ctx}: "when" must be a list of conditions`);
  }
  return { errors, warnings };
}

/** Does `o` go off (its object `leave`) when a player's `verb` is answered? (The engine's sendsOff: `leave.verbs`
 *  of known verbs, else Hand; "take" counts as Hand, "use" as use_item.) Lints that ask "does this click show
 *  something" count a leave as drawn: the thing runs off on screen. */
export function leavesOn(o, verb) {
  const l = o && o.leave;
  if (!l || typeof l !== 'object' || !o.sprite || !Array.isArray(l.path) || !l.path.length) return false;
  const vs = Array.isArray(l.verbs) ? l.verbs.filter((v) => VERBS.includes(v)) : [];
  const v = verb === 'take' ? 'hand' : verb === 'use' ? 'use_item' : verb;
  return (vs.length ? vs : ['hand']).includes(v);
}
