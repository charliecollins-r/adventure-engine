// Words vs picture (--showcase only): a line that says the room changed must show it. It looks for change PHRASES (a
// verb or a state that says something just changed: "goes dark", "lights up", "swings open", "glows brighter", "is now
// empty", "has opened", "switched off", "woke up"…), not bare words: "dark hair", "an open hand" and "the specimens are
// dead" describe; "the lamp goes dark" changes. Two shapes:
//  - a gated line: a Look line or an entry line (the view's on_enter, an event that fires in the view) gated on flag F in
//    view V, when nothing visual in V reads F: no show/hide (or set_state, set_animation, play_animation, move_object)
//    of an object in V beside the set_flag of F, and no condition on F in V's pictures (sprite frame_when or glow,
//    screen_feed, lighting_variants, walk_area_variants, foreground, particles, cctv; any of V's fields or its objects'
//    fields outside interactions, hints and words). Then the player reads "the lights are out" over a lit room. A
//    phrase the thing's other lines say too is a description, not a change; a flag only a Look sets changes nothing.
//  - a reaction: a line in an interaction (any verb) or an event that says the thing changes as he acts ("It flinches,
//    glows brighter, then settles"; "a split stick of heartwood comes away": a piece split, cut or torn off it), when that action draws nothing: no visual effect (show/hide, set_state,
//    set_animation, play_animation, move_object, play_pose, traverse, visual_cue, camera_zoom, set_character), no flag
//    set that the room's pictures read, and no cut away (set_view, show_closeup, play_cutscene, game_over).
//  - a deed: a Hand, use or Move line where the hero does something to a thing you can see ("I close his eyes", "I set
//    it upright", "I scrape the frost off one window", "I tear the poster down"), when that action draws nothing, as
//    above. The painting still shows the eyes open, the chair on its side: give the thing a state sprite (set_state,
//    show/hide), or say it without the deed.
//  - an event that fires in no particular room (a clock, a flag) is read the same way as a reaction: its line says
//    "nearer", "is coming on", "has turned" and so on, so one of the flags it sets must be read by a picture in some
//    room (a sprite's visible_when or frame_when, a lighting_variants…), or it must draw or cut away itself.
// The phrases: metadata.lint.change_words (a list of phrases replaces the default; false turns the check off);
// metadata.lint.deed_words the same for the deeds. A flag, object or event that is right as it is goes in
// metadata.lint.words_picture: id -> why.
import { deep, condsDeep, list } from './util.mjs';
import { leavesOn } from './comings.mjs';

// Each is a regular expression source, matched case-insensitively on word boundaries.
const STATE = '(?:dark|black|lit|unlit|open|opened|closed|shut|empty|gone|off|on|out|dead|awake|asleep|broken|smashed|shattered|still|silent|quiet|unlocked|locked|free|loose|clear)';
export const CHANGE_PHRASES = [
  `(?:is|are|was|were|it's|it is|they're|they are) now ${STATE}`,          // "is now empty", "are now open"
  `now ${STATE}`, `${STATE}(?:-handed)? now`,                              // "now empty", "gone now", "empty-handed now"
  // third person or past only: "I don't want to go out" is a wish, "the lamp goes out" a change
  `(?:goes|went|gone) (?:dark|black|out|off|dim|dead|quiet|silent|still|slack|limp|red|green|amber|white)`,
  '(?:lights|lit) up', '(?:blinks|blinked|flickers|flickered|winks|winked) (?:out|off|on|awake|to life)',
  '(?:glows|glowed|glowing|burns|burned|shines|shone|pulses|pulsed) (?:brighter|dimmer|stronger|weaker|hotter)',
  '(?:flares|flared) up', '(?:dies|died|dying) (?:down|out|away)', 'fades (?:out|away|to black)',
  '(?:swings|swung|slides|slid|springs|sprang|sprung|falls|fell|pops|popped|flies|flew|bursts|grinds|creaks|creaked|eases|eased|hisses|hissed|snaps|snapped|clicks|clicked|irises|irised|peels|peeled|cracks|cracked|breaks|broke) (?:open|shut|closed|apart)',
  '(?:pops|popped|snaps|snapped|breaks|broke|comes|came) (?:off|free|loose)',
  // a piece taken off the thing (Follow the Water round 21: "a split stick of heartwood comes away" from a stump that
  // looked the same after): the thing must show where it came from. Not "comes away in my glove", which is how a page
  // feels in the hand as it is taken (the Marguerite's ledger: reported to its owner, not counted here)
  '(?:comes|came|splits|split|peels|peeled|tears|tore|breaks|broke) away(?! in (?:my|her|his|their) (?:hands?|gloves?|fingers))', '(?:splits|split) (?:off|open|free|in two)',
  '(?:is|are|was|were) (?:cut|chopped|hacked|split) (?:away|off|down|through|open|out)',
  '(?:has|have|had|has just|have just) (?:opened|closed|shut|gone dark|gone out|broken|vanished|collapsed|switched off)',
  '(?:switches|switched|turns|turned|flicks|flicked|shuts|cuts) (?:it |them |the lights? )?(?:off|on)\\b(?! (?:me|him|her|us|them|my|his|its|the))',
  '(?:powers|powered|shuts|shut|cuts|cut) down', '(?:powers|powered) (?:up|on)',
  '(?:comes|came|roars|roared|hums|hummed|whirs|whirred|sputters|sputtered|springs|sprang|flickers|flickered|blinks|blinked) (?:to life|alive)',
  '(?:opens|opened) (?:its|his|her|their) eyes',
  'no longer (?:lit|glowing|burning|there|locked|moving|breathing|alive|running)',
  '(?:starts|started|begins|began) (?:to glow|glowing|to blink|blinking|flashing|to flash|moving|to move|spinning|to spin)',
  // approach: a thing that comes nearer must be seen to (Halfmoon round 1: "nearer" three times over a lantern pixel
  // that never moved; each stage's flag shows the next picture through visible_when)
  "(?:is|are|she's|he's|it's|they're|she is|he is|it is|they are) (?:still |much |a lot |even )?(?:nearer|closer)",
  '(?:is|are) (?:still )?coming (?:on|in|nearer|closer|this way|straight)',
  '(?:getting|gets|grows|growing|grown) (?:bigger|nearer|closer|brighter)',
  '(?:has|have) (?:turned|come about)(?! (?:the|a|an|my|his|her|its|their|it|them|him|me|us)\\b)',
];

// The hero's own deeds on a visible thing (first person, matched case-sensitively on "I"): a verb that changes how the
// thing looks, then the thing (his/her/its/the/one … noun), or a pronoun and a resulting position (set it upright).
const DEED_VERB = '(?:close|shut|open|tear|rip|scrape|scratch|cut|smash|break|snap|crack|light|blow out|knock over|tip over|pull down|tear down|cover|uncover|straighten|bend|untie|tie)';
export const DEED_PHRASES = [
  `I (?:\\w+ly )?${DEED_VERB} (?:his|her|its|their|the|this|that|one|both) (?:[\\w'-]+ ){0,2}?(?:eyes?|mouth|window|frost|glass|door|lid|panel|seal|curtain|sheet|poster|sign|cover|grate|cage|straps?|ropes?|cords?|wires?|cables?|lamp|light|candle|fire|chair|table|box|drawer|book|map|screen|wall|plant|petals?|web|vines?|growth|skin|membrane|bandage|blanket)\\b`,
  `I (?:\\w+ly )?(?:set|stand|turn|push|pull|knock|tip|roll) (?:it|them|him|her) (?:upright|back up|over|on (?:its|his|her|their) side|onto (?:its|his|her|their) back)\\b`,
];

/** The deed pattern: metadata.lint.deed_words (plain phrases) or the default; null when off. Case-sensitive on "I". */
export function deedPattern(s) {
  const words = s.metadata?.lint?.deed_words;
  if (words === false || s.metadata?.lint?.change_words === false) return null;
  const src = Array.isArray(words) ? words.map((w) => String(w).replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/\s+/g, '\\s+')) : DEED_PHRASES;
  return new RegExp(`\\b(?:${src.join('|')})`);
}
const DEED_VERBS = new Set(['hand', 'take', 'use_item', 'move']);

/** Flags a condition list reads (all_of / any_of opened). */
const flagsIn = (cs) => condsDeep(cs).filter((c) => (c.type === 'flag_is' || c.type === 'flag_not') && c.flag).map((c) => c.flag);

/** Every flag a condition anywhere under this node reads, skipping the keys that hold words, not pictures. */
const WORDS_KEYS = new Set(['interactions', 'hints', 'on_enter', 'fallbacks', 'status_line', 'music_when', 'ambient_audio', 'objects', 'exit_hints']);
function visualFlags(node, out = new Set(), top = true) {
  if (Array.isArray(node)) { for (const x of node) visualFlags(x, out, false); return out; }
  if (!node || typeof node !== 'object') return out;
  if ((node.type === 'flag_is' || node.type === 'flag_not') && node.flag) out.add(node.flag);
  for (const [k, v] of Object.entries(node)) if (!(top && WORDS_KEYS.has(k)) && !(k === 'interactions')) visualFlags(v, out, false);
  return out;
}

/** The lines in an effect list, each with the flags that gate it (its own branches' conditions added). */
function lines(es, gates, out) {
  for (const e of es || []) {
    if (!e || typeof e !== 'object') continue;
    if (e.type === 'message' && e.text) out.push({ text: e.text, gates });
    if (e.type === 'random_message') for (const t of e.messages || []) out.push({ text: t, gates });
    if (e.type === 'conditional_effect') {
      const g = [...gates, ...flagsIn(e.when)];
      lines(e.then, g, out); lines(e.else, g, out);
    } else for (const k of ['then', 'else', 'effects']) if (Array.isArray(e[k])) lines(e[k], gates, out);
    for (const b of e.beats || []) lines(b.effects, gates, out);
    for (const st of e.steps || []) lines(st?.effects, gates, out);
  }
  return out;
}

const VISUAL = new Set(['show_object', 'hide_object', 'set_state', 'set_animation', 'play_animation', 'move_object']);
const DRAWS = new Set([...VISUAL, 'play_pose', 'traverse', 'visual_cue', 'camera_zoom', 'set_character', 'start_hiding', 'stop_hiding']);
const CUTS = new Set(['set_view', 'show_closeup', 'play_cutscene', 'game_over', 'open_widget', 'show_dialogue']);
const short = (t) => (t.length > 60 ? t.slice(0, 57) + '…' : t);

/** The phrase pattern: metadata.lint.change_words (plain phrases) or the default; null when the check is off. */
export function phrasePattern(s) {
  const words = s.metadata?.lint?.change_words;
  if (words === false) return null;
  const src = Array.isArray(words) ? words.map((w) => String(w).replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/\s+/g, '\\s+')) : CHANGE_PHRASES;
  return new RegExp(`\\b(?:${src.join('|')})\\b`, 'i');
}

/** Every finding: { view, from, flag?, phrase, text, kind: 'gated' | 'reaction' }. */
export function findings(s, ctx = {}) {
  const re = phrasePattern(s);
  if (!re) return [];
  const deedRe = deedPattern(s);
  const ok = s.metadata?.lint?.words_picture || {};
  const prefix = ctx.prefix || '';
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  // the objects a set_flag of F changes on screen beside it (in the same effect list, however deep)
  const changesWith = new Map();
  const setOutsideLook = new Set();   // a flag only a Look sets ("I've seen it") can't change the room
  const scanSets = (es, look = false) => {
    const all = deep(es);
    const touched = all.filter((e) => VISUAL.has(e.type) && e.object).map((e) => e.object);
    for (const e of all) if (e.type === 'set_flag' && e.flag) {
      if (!look) setOutsideLook.add(e.flag);
      if (!changesWith.has(e.flag)) changesWith.set(e.flag, new Set());
      for (const id of touched) changesWith.get(e.flag).add(id);
    }
  };
  for (const o of s.objects || []) for (const i of o.interactions || []) scanSets(i.then, i.verb === 'look');
  for (const ev of s.events || []) scanSets(ev.effects);
  for (const v of s.views || []) scanSets(v.on_enter);
  for (const c of Object.values(s.setting?.cutscenes || {})) scanSets(c?.then);
  const eventsIn = (vid) => (s.events || []).filter((ev) => condsDeep(ev.trigger ? [ev.trigger] : []).some((c) => c.type === 'view_is' && c.view === vid));

  const found = [];
  for (const v of s.views || []) {
    if (prefix && !v.id.startsWith(prefix)) continue;
    const here = (v.objects || []).map((id) => objs.get(id)).filter(Boolean);
    const seen = visualFlags(v);
    for (const o of here) for (const f of visualFlags(o)) seen.add(f);
    const shows = (f) => seen.has(f) || here.some((o) => changesWith.get(f)?.has(o.id));

    // 1. gated lines: Look and entry lines on a flag
    const said = [];
    // (a Look or an event that itself draws or cuts away, a shake or a close-up, shows its own words)
    const drawn = (es) => deep(es).some((e) => DRAWS.has(e.type) || CUTS.has(e.type));
    for (const o of here) for (const i of o.interactions || []) if (i.verb === 'look' && !drawn(i.then)) for (const l of lines(i.then, flagsIn(i.when), [])) said.push({ ...l, from: `${o.id} look` });
    for (const l of lines(v.on_enter, [], [])) said.push({ ...l, from: 'on_enter' });
    for (const ev of eventsIn(v.id)) if (!drawn(ev.effects)) for (const l of lines(ev.effects, flagsIn([ev.trigger]), [])) said.push({ ...l, from: `event ${ev.id}` });
    const flagged = new Set();
    for (const l of said) {
      const m = l.text.match(re);
      if (!m) continue;
      // the same phrase in the thing's other lines (said before and after): a description, not a change
      const w = m[0].toLowerCase();
      if (said.some((x) => x !== l && x.from === l.from && x.text.toLowerCase().match(re)?.[0] === w && String(x.gates) !== String(l.gates))) continue;
      for (const f of new Set(l.gates)) {
        if (ok[f] || !setOutsideLook.has(f) || shows(f)) continue;
        found.push({ kind: 'gated', view: v.id, from: l.from, flag: f, phrase: m[0], text: l.text });
        flagged.add(l.text);
        break;
      }
    }

    // 2. reactions: an action whose own words say the thing changes, and nothing is drawn
    const actions = [];
    // an object `leave` on the verb is drawn: it runs off on screen (comings.mjs leavesOn)
    for (const o of here) if (!ok[o.id]) for (const i of o.interactions || []) if (i.verb !== 'look' && !leavesOn(o, i.verb)) actions.push({ from: `${o.id} ${i.verb}${i.item ? ' ' + i.item : ''}`, es: i.then, deeds: DEED_VERBS.has(i.verb) });
    for (const ev of eventsIn(v.id)) if (!ok[ev.id]) actions.push({ from: `event ${ev.id}`, es: ev.effects });
    for (const a of actions) {
      const all = deep(a.es);
      if (drawn(a.es)) continue;
      if (all.some((e) => e.type === 'set_flag' && e.flag && (ok[e.flag] || shows(e.flag)))) continue;
      for (const l of lines(a.es, [], [])) {
        const m = l.text.match(re), d = !m && a.deeds && deedRe ? l.text.match(deedRe) : null;
        if (!(m || d) || flagged.has(l.text)) continue;
        found.push({ kind: m ? 'reaction' : 'deed', view: v.id, from: a.from, phrase: (m || d)[0], text: l.text });
        flagged.add(l.text);
      }
    }
  }

  // 3. events bound to no room (a clock, a flag): their words must show somewhere (any room's pictures read a flag
  // the event sets, or the event draws or cuts away itself)
  const anyView = new Set();
  for (const v of s.views || []) {
    for (const f of visualFlags(v)) anyView.add(f);
    for (const id of v.objects || []) if (objs.get(id)) for (const f of visualFlags(objs.get(id))) anyView.add(f);
  }
  const drawnAny = (es) => deep(es).some((e) => DRAWS.has(e.type) || CUTS.has(e.type));
  const bound = new Set((s.views || []).flatMap((v) => eventsIn(v.id)));
  for (const ev of s.events || []) {
    if (bound.has(ev) || ok[ev.id] || drawnAny(ev.effects)) continue;
    const sets = deep(ev.effects).filter((e) => e.type === 'set_flag' && e.flag).map((e) => e.flag);
    if (sets.some((f) => ok[f] || anyView.has(f) || [...changesWith.get(f) || []].length)) continue;
    for (const l of lines(ev.effects, [], [])) {
      const m = l.text.match(re);
      if (!m) continue;
      found.push({ kind: 'reaction', view: '(any room)', from: `event ${ev.id}`, phrase: m[0], text: l.text });
      break;
    }
  }
  return found;
}

export function format(f) {
  return f.kind === 'gated' ? `${f.view}: ${f.from} on ${f.flag} says "${f.phrase}" ("${short(f.text)}")`
    : f.kind === 'deed' ? `${f.view}: ${f.from} does "${f.phrase}" and the picture doesn't change ("${short(f.text)}")`
    : `${f.view}: ${f.from} says "${f.phrase}" and draws nothing ("${short(f.text)}")`;
}

export function check(s, ctx = {}) {
  if (!ctx.showcase) return [];
  const found = findings(s, ctx);
  if (!found.length) return [];
  return [`words vs picture: ${found.length} line(s) say the room changed, but nothing in the room's picture shows it (show/hide or animate an object as it happens, or read the flag in a sprite frame_when, lighting_variants, foreground…; or say it without the change; or list the flag, object or event in metadata.lint.words_picture with why): ${list(found.map(format), 6)}`];
}
