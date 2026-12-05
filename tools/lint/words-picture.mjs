// Words vs picture (--showcase only): a line that says the room changed must show it. For a Look line or an entry line
// (the view's on_enter, an event that fires in the view) gated on flag F in view V whose words hold a change word
// ("dark", "open", "lit", "gone", "broken"…), warns when nothing visual in V reads F: no show/hide (or set_state,
// set_animation, play_animation, move_object) of an object in V next to the set_flag of F, and no condition on F in
// V's pictures (sprite frame_when or glow, screen_feed, lighting_variants, walk_area_variants, foreground, particles,
// cctv; any of V's fields or its objects' fields outside interactions, hints and words). Then the player reads "the
// lights are out" over a lit room. A word the thing's other lines say too (the dead man is dead before and after) is a
// description, not a change, and is skipped. Flags only a Look sets (knowing, having seen) are skipped: looking changes nothing.
// The words: metadata.lint.change_words (a list replaces the default; false turns the check off). A flag that is
// right as it is goes in metadata.lint.words_picture: flag -> why.
import { deep, condsDeep, list } from './util.mjs';

// "on" and "off" alone are mostly prepositions, so the default takes them only as a light or a machine's state.
export const CHANGE_WORDS = ['dark', 'darkness', 'open', 'opened', 'lit', 'unlit', 'woke', 'awake', 'gone', 'broken',
  'smashed', 'shattered', 'closed', 'shut', 'empty', 'flickering', 'dead', 'glowing', 'switched on', 'switched off',
  'turned on', 'turned off', 'lights on', 'lights off', 'lights out', 'is on', 'is off', 'are on', 'are off'];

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
  }
  return out;
}

export function check(s, ctx = {}) {
  if (!ctx.showcase) return [];
  const words = s.metadata?.lint?.change_words;
  if (words === false) return [];
  const list_ = Array.isArray(words) ? words : CHANGE_WORDS;
  const re = new RegExp(`\\b(${list_.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})\\b`, 'i');
  const ok = s.metadata?.lint?.words_picture || {};
  const prefix = ctx.prefix || '';
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  // the objects a set_flag of F changes on screen beside it (in the same effect list, however deep)
  const changesWith = new Map();
  const VISUAL = new Set(['show_object', 'hide_object', 'set_state', 'set_animation', 'play_animation', 'move_object']);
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

  const found = [];
  for (const v of s.views || []) {
    if (prefix && !v.id.startsWith(prefix)) continue;
    const here = (v.objects || []).map((id) => objs.get(id)).filter(Boolean);
    const seen = visualFlags(v);
    for (const o of here) for (const f of visualFlags(o)) seen.add(f);
    const shows = (f) => seen.has(f) || here.some((o) => changesWith.get(f)?.has(o.id));
    const said = [];
    for (const o of here) for (const i of o.interactions || []) if (i.verb === 'look') for (const l of lines(i.then, flagsIn(i.when), [])) said.push({ ...l, from: `${o.id} look` });
    for (const l of lines(v.on_enter, [], [])) said.push({ ...l, from: 'on_enter' });
    for (const ev of s.events || []) {
      const cs = ev.trigger ? [ev.trigger] : [];
      if (!condsDeep(cs).some((c) => c.type === 'view_is' && c.view === v.id)) continue;
      for (const l of lines(ev.effects, flagsIn(cs), [])) said.push({ ...l, from: `event ${ev.id}` });
    }
    for (const l of said) {
      const m = l.text.match(re);
      if (!m) continue;
      // the same word in the thing's other lines (the dead man is dead before and after): a description, not a change
      const w = m[0].toLowerCase();
      if (said.some((x) => x !== l && x.from === l.from && x.text.toLowerCase().match(re)?.[0] === w && String(x.gates) !== String(l.gates))) continue;
      for (const f of new Set(l.gates)) {
        if (ok[f] || !setOutsideLook.has(f) || shows(f)) continue;
        found.push(`${v.id}: ${l.from} on ${f} says "${m[0]}" ("${l.text.length > 60 ? l.text.slice(0, 57) + '…' : l.text}")`);
        break;
      }
    }
  }
  if (!found.length) return [];
  return [`words vs picture: ${found.length} line(s) say the room changed, but nothing in the room's picture reads the flag that gates them (show/hide an object as the flag is set, or a sprite frame_when, lighting_variants, foreground…; or list the flag in metadata.lint.words_picture with why): ${list(found, 6)}`];
}
