// Reactions the picture never shows: a line that says the thing he talks to, hands something or uses an item on
// reacts ("She sniffs it and closes her eyes", "a paw bats the yo-yo twice", "It flickers. I think that's a yes.",
// "It creaks"), when the interaction shows and plays nothing. The painting stays still and silent, so the words
// narrate a moment the player never sees: the line reads as written blind (Tilly's round 14 rewrote a dozen by hand).
//
// Flagged: a message (or random_message line) in a Talk, Hand or use_item interaction that says a thing moves or
// makes a sound (nods, yawns, blinks, twitches, bats, wags, purrs, creaks, flickers, rattles, closes its eyes …,
// not negated: "never blinks" describes), when nothing in that interaction (however deep: branches, delays, beats,
// a pose's then) draws or plays anything: no play_pose, play_animation, set_animation, set_state, show_object,
// hide_object, move_object, traverse, visual_cue, camera_zoom, set_character, play_sound (or a `sound` on any effect;
// with opt-in metadata.lint.reactions_strict a sound answers only a sound word: "it creaks" with a creak is fine,
// "he tilts the mirror and flashes me in the eye" over a chatter is not: Follow the Water, Dec 21 2026),
// no set_flag of a flag a picture reads (a sprite's frame_when or glow, visible_when, lighting_variants, particles …),
// and no cut away (set_view, show_closeup, play_cutscene, game_over). Looks are left out: they describe.
// Fix: show it (a state sprite, play_animation, a pose; play_sound for a sound), or say it without the reaction.
// A thing that is right as it is goes in metadata.lint.reactions: { "<object id>": "why" }.
// The warning is one class ("reactions: N line(s) …"), so a known count can be accepted in metadata.lint.accept.
import { deep, list } from './util.mjs';
import { leavesOn } from './comings.mjs';

// third person present or past: the thing reacts. Each a regular expression source on word boundaries.
const MOVES = [
  'nods?|nodded', 'yawn(?:s|ed)', 'blink(?:s|ed)', 'wink(?:s|ed)', 'twitch(?:es|ed)', 'flinch(?:es|ed)', 'shiver(?:s|ed)',
  'shudder(?:s|ed)', 'wriggl(?:es|ed)', 'wiggl(?:es|ed)', 'wobbl(?:es|ed)', 'sways|swayed', 'wags|wagged', 'bats|batted',
  'paws at|pawed at', 'sniffs|sniffed', 'licks|licked', 'stretch(?:es|ed)', 'rolls over|rolled over', 'perks up|perked up',
  'flicks (?:an|her|his|its|one) (?:ear|tail)|flicked (?:an|her|his|its|one) (?:ear|tail)', 'shrugs|shrugged',
  'waves (?:a|her|his|its|back)|waved (?:a|her|his|its|back)', 'smiles|smiled', 'grins|grinned', 'frowns|frowned',
  'scowls|scowled', 'flickers|flickered', 'trembles|trembled', 'jiggles|jiggled', 'bobs|bobbed', 'dips|dipped',
  '(?:closes|closed|opens|opened|narrows|narrowed|squeezes|squeezed) (?:her|his|its|their|one) eyes?',
  '(?:turns|turned) (?:her|his|its|their) head', 'looks (?:up|away|at me|back)', 'stares back',
];
// read only under metadata.lint.reactions_strict (they find true misses in older games that would break their accepted
// counts): Follow the Water's capuchin, "He tilts the mirror and flashes me in the eye." over a chatter alone (Dec 21 2026)
const STRICT_MOVES = [
  'tilts|tilted', 'flash(?:es|ed) (?:me|us|her|him|it)', 'hops|hopped', 'shakes (?:a|her|his|its|their)|shook (?:a|her|his|its|their)',
  'glints|glinted', 'cocks (?:her|his|its) head|cocked (?:her|his|its) head',
];
const SOUNDS = [
  'purrs|purred', 'meows|meowed|mews|mewed', 'hiss(?:es|ed)', 'growls|growled', 'barks|barked', 'squeaks|squeaked',
  'chirps|chirped', 'creaks|creaked', 'rattles|rattled', 'clanks|clanked', 'clinks|clinked', 'jingles|jingled',
  'buzz(?:es|ed)', 'beeps|beeped', 'whirs|whirred', 'hums|hummed', 'chimes|chimed', 'dings|dinged', 'squeals|squealed',
  'groans|groaned', 'grunts|grunted', 'sighs|sighed', 'giggles|giggled', 'laughs|laughed', 'snorts|snorted',
];
const NEG = /\b(?:not|never|no|nobody|none|doesn't|didn't|won't|can't|isn't|wasn't|don't|nothing|without)\b[^.!?]{0,20}$/i;
// "when the watcher looks away", "if it blinks": a condition, not a reaction
const IF = /\b(?:when|whenever|if|until|till|once|unless)\b[^.!?,;]{0,30}$/i;
const REACT = new RegExp(`\\b(?:${[...MOVES, ...SOUNDS].join('|')})\\b`, 'gi');
const REACT_STRICT = new RegExp(`\\b(?:${[...MOVES, ...STRICT_MOVES, ...SOUNDS].join('|')})\\b`, 'gi');
const SOUND_ONLY = new RegExp(`^(?:${SOUNDS.join('|')})$`, 'i');

// what draws something; a sound alone answers a sound word ("it creaks") but never a movement ("he tilts the mirror")
const SHOWS = new Set(['play_pose', 'play_animation', 'set_animation', 'set_state', 'show_object', 'hide_object', 'move_object',
  'traverse', 'visual_cue', 'camera_zoom', 'set_character', 'set_view', 'show_closeup', 'play_cutscene',
  'game_over', 'start_hiding', 'stop_hiding', 'open_widget']);

/** The reaction words in a line (not negated), or []. */
export function reactionWords(text, strict = false) {
  const out = [];
  // words in quotes are said or read aloud, not narration
  const plain = String(text).replace(/["“][^"”]*["”]/g, (q) => ' '.repeat(q.length));
  for (const m of plain.matchAll(strict ? REACT_STRICT : REACT)) {
    const before = plain.slice(0, m.index);
    // "I nod", "I've closed his eyes": the hero acting, not the thing
    if (/\bI(?:'ve|'d|'ll)?\s+(?:\w+ly\s+)?$/.test(before) || /\b(?:we|you)\s+$/i.test(before)) continue;
    const clause = before.split(/[.!?]/).pop();
    if (NEG.test(clause) || IF.test(clause)) continue;
    out.push(m[0]);
  }
  return out;
}

/** Flags a picture reads: a condition outside the words and actions (a sprite's frame_when or glow, visible_when,
 *  lighting_variants, particles, foreground, walk_area_variants, screen feeds …). Setting one draws something. */
export function shownFlags(s) {
  const out = new Set();
  const SKIP = new Set(['interactions', 'hints', 'on_enter', 'effects', 'fallbacks', 'examine', 'then', 'else', 'beats']);
  const walk = (x) => {
    if (Array.isArray(x)) { x.forEach(walk); return; }
    if (!x || typeof x !== 'object') return;
    if ((x.type === 'flag_is' || x.type === 'flag_not') && x.flag) out.add(x.flag);
    for (const [k, v] of Object.entries(x)) if (!SKIP.has(k)) walk(v);
  };
  walk(s.objects); walk(s.views);
  return out;
}

export function check(s, ctx = {}) {
  const prefix = ctx.prefix || '';
  const drawn = shownFlags(s);
  const accepted = s.metadata?.lint?.reactions || {};
  // opt-in (metadata.lint.reactions_strict: true): a sound answers only a sound word, never a movement
  const strict = s.metadata?.lint?.reactions_strict === true;
  const inScope = new Set((s.views || []).filter((v) => v.id.startsWith(prefix)).flatMap((v) => v.objects || []));
  const found = [];
  for (const o of s.objects || []) {
    if (!inScope.has(o.id) || accepted[o.id]) continue;
    for (const i of o.interactions || []) {
      if (!['talk', 'hand', 'take', 'use_item'].includes(i.verb) || leavesOn(o, i.verb)) continue;   // a leave runs it off on screen
      const all = deep(i.then);
      if (all.some((e) => SHOWS.has(e.type) || (e.type === 'set_flag' && drawn.has(e.flag)))) continue;
      const sounds = all.some((e) => e.type === 'play_sound' || (typeof e.sound === 'string' && e.sound));
      if (sounds && !strict) continue;
      const texts = [];
      for (const e of all) {
        if (e.type === 'message' && typeof e.text === 'string' && !e.speaker) texts.push(e.text);
        else if (e.type === 'message' && typeof e.text === 'string') texts.push(e.text);
        else if (e.type === 'random_message') for (const m of e.messages || []) texts.push(typeof m === 'string' ? m : m?.text || '');
      }
      for (const t of texts) {
        const w = reactionWords(t, strict).filter((x) => !(sounds && SOUND_ONLY.test(x)));
        if (w.length) found.push(`${o.id} ${i.verb}${i.item ? ' ' + i.item : ''}: "${w[0]}" in "${t.length > 70 ? t.slice(0, 67) + '…' : t}"`);
      }
    }
  }
  if (!found.length) return [];
  return [`reactions: ${found.length} line(s) say a thing reacts (moves or makes a sound) where the interaction shows and plays nothing: ${list(found, 6)}. Show it (a state sprite, play_animation, a pose, play_sound) or say it without the reaction; metadata.lint.reactions accepts an object`];
}
