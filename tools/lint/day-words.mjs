// Day-bound words in a line that plays on any day. In a game with a day loop (the time of day and a day counter as
// flags: advkit.adventure.DayLoop), a line that says "today", "tonight", "this morning" or "Day one" must be gated on
// the flags that make it true: the hint, interaction, branch or event it is said in has a condition on the time or
// the day. A catch-all (setting, view or object `fallbacks`) has no conditions at all, so a day word in one is always
// a guess (Blackmarsh, round 17: "Day one" in a fallback heard on day 3). By default any condition on the way to the
// line counts (a hint shown once the plan is sent knows it is the last night); `strict: true` asks for a condition on
// the day flags themselves.
//
// The day flags: `metadata.lint.day_words.flags` if given, else every flag counted up with `set_flag` `add` (the day
// counter) and every flag set to two or more times of day (morning, noon, afternoon, evening, night, dawn, dusk).
// A view whose every way in is gated on a day flag (or set inside a branch, interaction or event that is) is a room
// of that time (the cell at night), and its own lines count as gated.
// Opt-in: "metadata": { "lint": { "day_words": true } }, or the settings: "metadata": { "lint": { "day_words": { "flags": ["time", "day"], "strict": false, "allow": ["<object or view id>", "<a
// phrase>"] } } }. One warning class ("day words: …"), so a known count can be accepted in metadata.lint.accept.
import { condsDeep, list } from './util.mjs';

const WORDS = /\b(today|tonight|this (?:morning|afternoon|evening)|yesterday|tomorrow|last night|first day|day (?:one|two|three|four|five|1|2|3|4|5))\b/i;
const TIMES = new Set(['morning', 'noon', 'midday', 'afternoon', 'evening', 'night', 'dawn', 'dusk', 'lights_out']);

function dayFlags(s) {
  const cfg = s.metadata?.lint?.day_words?.flags;
  if (Array.isArray(cfg)) return new Set(cfg);
  const times = new Map(), out = new Set();
  const walk = (x) => {
    if (Array.isArray(x)) { for (const y of x) walk(y); return; }
    if (!x || typeof x !== 'object') return;
    if (x.type === 'set_flag' && x.flag) {
      if (x.add != null) out.add(x.flag);
      else if (TIMES.has(String(x.value).toLowerCase())) { if (!times.has(x.flag)) times.set(x.flag, new Set()); times.get(x.flag).add(String(x.value)); }
    }
    for (const v of Object.values(x)) if (v && typeof v === 'object') walk(v);
  };
  walk(s);
  for (const [f, vs] of times) if (vs.size >= 2) out.add(f);
  return out;
}

export function check(s, ctx = {}) {
  // opt-in while the showcases adopt it: metadata.lint.day_words (true or the settings object below)
  if (!s.metadata?.lint?.day_words) return [];
  const cfg = typeof s.metadata.lint.day_words === 'object' ? s.metadata.lint.day_words : {};
  const flags = dayFlags(s);
  if (!flags.size) return [];
  const prefix = ctx.prefix || '';
  const allow = (cfg.allow || []).map((a) => String(a).toLowerCase());
  // a line behind any condition was written for a moment of the story (the last night is the night after the plan
  // is sent); only `strict: true` asks for a condition on the day flags themselves
  const pins = cfg.strict ? (cs) => condsDeep(cs).some((c) => c && flags.has(c.flag)) : (cs) => condsDeep(cs).length > 0;
  // views entered only behind a day condition
  const entries = new Map();   // view -> [gated?]
  const scanEntries = (es, gated) => {
    for (const e of es || []) {
      if (!e || typeof e !== 'object') continue;
      if (e.type === 'set_view' && e.view) { if (!entries.has(e.view)) entries.set(e.view, []); entries.get(e.view).push(gated); }
      const g = gated || (e.type === 'conditional_effect' && pins(e.when));
      for (const k of ['then', 'effects']) scanEntries(e[k], e.type === 'conditional_effect' && k === 'then' ? g : gated);
      if (e.type === 'conditional_effect') scanEntries(e.else, gated);
      for (const b of e.beats || []) scanEntries(b.effects, gated);
      for (const st of e.steps || []) scanEntries(st?.effects, gated);
      for (const ch of e.choices || []) scanEntries(ch.then, gated || pins(ch.when));
    }
  };
  for (const o of s.objects || []) for (const it of o.interactions || []) scanEntries(it.then, pins(it.when));
  for (const ev of s.events || []) scanEntries(ev.effects || ev.then, pins(ev.trigger?.conditions || ev.when || ev.conditions));
  for (const v of s.views || []) scanEntries(v.on_enter, false);
  for (const p of s.phases || []) scanEntries(p.on_enter, false);
  for (const it of s.items || []) for (const x of it.examine || []) scanEntries(x.then, pins(x.when));
  for (const c of s.combinations || []) scanEntries(c.then, false);
  for (const c of Object.values(s.setting?.cutscenes || {})) scanEntries(c?.then, false);
  const timedView = (v) => entries.has(v) && entries.get(v).every(Boolean) && v !== s.setting?.initial_view;

  const found = [];
  const say = (text, gated, where) => {
    if (typeof text !== 'string' || gated) return;
    const m = text.match(WORDS);
    if (!m) return;
    const low = text.toLowerCase();
    if (allow.some((a) => where.toLowerCase().split(/[\s›]+/).includes(a) || low.includes(a))) return;
    found.push(`${where}: "${m[1]}" ("${text.length > 70 ? text.slice(0, 67) + '…' : text}")`);
  };
  const lines = (es, gated, where) => {
    for (const e of es || []) {
      if (!e || typeof e !== 'object') continue;
      if (e.type === 'message') say(e.text, gated, where);
      if (e.type === 'random_message') for (const t of e.messages || []) say(t, gated, where);
      if (e.type === 'show_dialogue') {
        say(e.prompt, gated, where);
        for (const ch of e.choices || []) lines(ch.then, gated || pins(ch.when), where);
      }
      if (e.type === 'conditional_effect') { lines(e.then, gated || pins(e.when), where); lines(e.else, gated, where); }
      else for (const k of ['then', 'effects']) lines(e[k], gated, where);
      for (const b of e.beats || []) lines(b.effects, gated, where);
      for (const st of e.steps || []) lines(st?.effects, gated, where);
    }
  };
  const fallbackLines = (fb, where, gated) => {
    const walk = (x) => {
      if (typeof x === 'string') say(x, gated, where);
      else if (Array.isArray(x)) x.forEach(walk);
      else if (x && typeof x === 'object') { if (typeof x.text === 'string') say(x.text, gated, where); else Object.values(x).forEach(walk); }
    };
    walk(fb);
  };
  const views = (s.views || []).filter((v) => v.id.startsWith(prefix));
  const objOf = new Map((s.objects || []).map((o) => [o.id, o]));
  fallbackLines(s.setting?.fallbacks, 'setting.fallbacks', false);
  for (const v of views) {
    const vg = timedView(v.id);
    fallbackLines(v.fallbacks, `view ${v.id} fallbacks`, vg);
    for (const h of v.hints || []) { say(h.text, vg || pins(h.when), `${v.id} hint`); say(h.nudge, vg || pins(h.when), `${v.id} hint`); }
    lines(v.on_enter, vg, `${v.id} on_enter`);
    for (const id of v.objects || []) {
      const o = typeof id === 'string' ? objOf.get(id) : id;
      if (!o) continue;
      // a thing that is only there sometimes (hidden at first, or shown by visible_when) is there at its moment
      const og = vg || o.initially_visible === false || (o.visible_when || []).length > 0;
      fallbackLines(o.fallbacks, `${o.id} fallbacks`, og);
      for (const it of o.interactions || []) lines(it.then, og || pins(it.when), `${o.id} ${it.verb}${it.item ? ' ' + it.item : ''}`);
    }
  }
  if (!prefix) {
    for (const ev of s.events || []) lines(ev.effects || ev.then, pins(ev.trigger?.conditions || ev.when || ev.conditions), `event ${ev.id}`);
    for (const it of s.items || []) {
      say(it.description, false, `item ${it.id}`);
      for (const x of it.examine || []) lines(x.then, pins(x.when), `item ${it.id}`);
      fallbackLines(it.fallback, `item ${it.id} fallback`, false);
    }
    for (const c of s.combinations || []) lines(c.then, false, `combination ${(c.items || []).join('+')}`);
  }
  const uniq = [...new Set(found)];
  return uniq.length ? [`day words: ${uniq.length} line(s) in a game with a day loop (${[...flags].join(', ')}) say what day or time it is with ${cfg.strict ? `no condition on ${flags.size > 1 ? 'those flags' : 'that flag'}` : 'no condition at all (a catch-all, an ungated line)'}, so they can play on the wrong day; gate them (a when on the time or the day) or word them for any day: ${list(uniq, 6)}`] : [];
}
