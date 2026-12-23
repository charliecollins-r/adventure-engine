// Exits answer the same verbs: players learn how doors work in the first room (Move walks through, maybe Hand too)
// and expect every way out to work the same. An exit is an object with an interaction that leads to another room
// (a set_view to a view that isn't a close-up, anywhere in its effects). Warns when an exit answers a different set
// of verbs than most exits do, and when an exit answers Move only under conditions while most answer it always
// (the rest of the time a Move on it gets the engine's catch-all line, or nothing).
import { reachesView, deep, list } from './util.mjs';

const VERBS = ['move', 'hand'];   // the verbs that walk through doors (a Talk that ends in a move is a conversation)
const STORY = new Set(['set_flag', 'add_item', 'remove_item', 'transform_item', 'add_score', 'advance_phase', 'set_checkpoint']);
const POSE = new Set(['start_hiding', 'play_pose']);
const NEG = { flag_is: 'flag_not', flag_not: 'flag_is', has_item: 'not_has_item', not_has_item: 'has_item', is_hiding: 'not_hiding', not_hiding: 'is_hiding',
  object_visible: 'object_hidden', object_hidden: 'object_visible' };
const SAYS = new Set(['message', 'random_message', 'play_sound']);
/** The effects without first lines said on the way: a conditional_effect whose one condition is flag_not x and whose
 *  then only sets x and says things (Follow the Water's door into the reservoir: "That pond's too still, …"). */
const arr = (x) => (Array.isArray(x) ? x : []);
const saysOnly = (x) => SAYS.has(x?.type) || (x?.type === 'sequence' && arr(x.beats).every((b) => arr(b.effects).every(saysOnly)));
const firstLine = (e) => e && e.type === 'conditional_effect' && !arr(e.else).length
  && arr(e.when).length === 1 && e.when[0]?.type === 'flag_not'
  && arr(e.then).every((x) => saysOnly(x) || (x?.type === 'set_flag' && x.flag === e.when[0].flag));
/** At any depth: a first line said as a played walk ends (a traverse's `then`, the Marguerite's tip as Ida lands at the
 *  foot of the shot line) is still a first line, and it may be a `sequence` of lines. */
function stripFirstLines(x) {
  if (Array.isArray(x)) return x.filter((e) => !firstLine(e)).map(stripFirstLines);
  if (x && typeof x === 'object') return Object.fromEntries(Object.entries(x).map(([k, v]) => [k, stripFirstLines(v)]));
  return x;
}
const sig = (c) => `${c.flag || c.item || c.object || ''}=${c.value ?? 'true'}`;

/** Does Move on this object always get an answer: an unconditional Move, or Moves whose single conditions cover
 *  every case (a flag and its opposite, every phase of a cycle, every state the object can be in)? */
function moveAlways(o, s, statesOf) {
  const moves = (o.interactions || []).filter((it) => it.verb === 'move');
  if (moves.some((it) => !(it.when || []).length)) return true;
  const singles = moves.filter((it) => it.when.length === 1).map((it) => it.when[0]);
  if (singles.some((a) => NEG[a.type] && singles.some((b) => b.type === NEG[a.type] && sig(a) === sig(b)))) return true;
  const covers = (type, key, all) => {
    const got = new Set(singles.filter((c) => c.type === type && c[key[0]] === key[1]).map((c) => c[key[2]]));
    return all.length > 0 && all.every((x) => got.has(x));
  };
  for (const c of singles) {
    if (c.type === 'cycle_is') {
      const cy = (s.cycles || []).find((x) => x.id === c.cycle);
      if (cy && covers('cycle_is', ['cycle', c.cycle, 'phase'], cy.phases.map((p) => p.id))) return true;
    }
    if (c.type === 'object_state' && covers('object_state', ['object', c.object, 'state'], [...(statesOf.get(c.object) || [])])) return true;
  }
  return false;
}

/** Every effect list in the adventure (a broad sweep: any array of objects with a `type`). */
function collectEffects(s) {
  const out = [];
  (function walk(x) {
    if (Array.isArray(x)) { if (x.some((e) => e && typeof e.type === 'string')) out.push(...x); x.forEach(walk); }
    else if (x && typeof x === 'object') Object.values(x).forEach(walk);
  })(s);
  return out;
}

export function check(s, ctx = {}) {
  const prefix = ctx.prefix || '';
  const viewOf = Object.fromEntries((s.views || []).map((v) => [v.id, v]));
  const where = new Map();
  for (const v of s.views || []) for (const id of v.objects || []) if (!where.has(id)) where.set(id, v.id);
  const isRoom = (id) => viewOf[id] && !viewOf[id].back_label;
  const statesOf = new Map((s.objects || []).map((o) => [o.id, new Set([o.initial_state ?? 'default'])]));
  for (const e of deep(collectEffects(s))) if (e.type === 'set_state' && statesOf.has(e.object)) statesOf.get(e.object).add(e.state);
  const exits = [];
  for (const o of s.objects || []) {
    const vid = where.get(o.id);
    if (!vid || (prefix && !vid.startsWith(prefix))) continue;
    const verbs = new Set();
    for (const it of o.interactions || []) {
      if (!VERBS.includes(it.verb)) continue;
      if (!(reachesView(it.then) && deep(it.then).some((e) => e.type === 'set_view' && isRoom(e.view) && e.view !== vid))) continue;
      // Move into another room is a way out by definition (the engine's isExit). Hand only when it is plainly a door:
      // a Hand that asks first (show_dialogue) or changes the story (sleeping in a bunk, a guard taking you out) is
      // an action that happens to move you, not a door. So is a Hand played as a pose (crawling into a hole).
      // A first line said on the way (a conditional that only sets its own "not yet" flag and says something) is
      // not a story change: the door is still a door.
      // A Hand that does exactly what a Move on it does (the same conditions, the same effects: Follow the Water's cave
      // mouth, where she holds the torch out on the way in either way) is the same door, pose or not.
      const sameAsMove = it.verb === 'hand' && (o.interactions || []).some((m) => m.verb === 'move'
        && JSON.stringify(m.when || []) === JSON.stringify(it.when || []) && JSON.stringify(m.then) === JSON.stringify(it.then));
      if (it.verb === 'hand' && !sameAsMove && deep(stripFirstLines(it.then)).some((e) => e.type === 'show_dialogue' || STORY.has(e.type) || POSE.has(e.type))) continue;
      verbs.add(it.verb);
    }
    if (verbs.size) exits.push({ id: o.id, view: vid, verbs: VERBS.filter((v) => verbs.has(v)).join('+'), always: verbs.has('move') ? moveAlways(o, s, statesOf) : null });
  }
  if (exits.length < 3) return [];   // too few doors to call any of them the odd one out
  const out = [];
  const bySet = new Map();
  for (const x of exits) { if (!bySet.has(x.verbs)) bySet.set(x.verbs, []); bySet.get(x.verbs).push(x); }
  const ranked = [...bySet].sort((a, b) => b[1].length - a[1].length);
  const [main, mainExits] = ranked[0];
  if (mainExits.length / exits.length >= 0.5) {
    for (const [set, xs] of ranked.slice(1)) {
      const noMove = !set.split('+').includes('move') && main.split('+').includes('move');
      out.push(`exits answer different verbs: ${xs.length} exit(s) take you through on ${set} only, while ${mainExits.length} of ${exits.length} answer ${main}` +
        `${noMove ? ' (Move, the verb players try on a door, does nothing on these)' : ''}. Give every way out the same verbs: ${list(xs.map((x) => `${x.id} (${x.view})`), 5)}`);
    }
  }
  const withMove = exits.filter((x) => x.always !== null);
  const sometimes = withMove.filter((x) => !x.always);
  if (sometimes.length && sometimes.length < withMove.length && withMove.length - sometimes.length >= sometimes.length) {
    out.push(`${sometimes.length} exit(s) answer Move only under conditions, while ${withMove.length - sometimes.length} others always answer it: ` +
      `the rest of the time Move gets the engine's catch-all line. Add a last, unconditional Move with a line of its own ("It's locked."): ${list(sometimes.map((x) => `${x.id} (${x.view})`), 5)}`);
  }
  return out;
}
