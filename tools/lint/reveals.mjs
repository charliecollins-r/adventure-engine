// Names the hero can't know yet (opt-in): metadata.lint.reveals maps a name to the flag that must be true before any
// text may use it, e.g. {"Curator": "curator_glimpsed"}. Every line the player can read (messages, random lines,
// deaths, dialogue prompts and choices, hints, patrol warnings, status lines, combination lines, cutscene lines) is
// walked with the conditions on its path (interaction `when`, conditional_effect, dialogue choice `when`, event
// trigger, hint `when`, and a set_flag earlier on the same path), and a line that names it where the path doesn't
// require the flag is reported. A line's caption counts as its words: its portrait's name, else its speaker's
// (setting.speakers, a variant on its own `when`), else the speaker id.
import { list } from './util.mjs';

const truthy = (v) => v === undefined || v === true || v === 'true';

/** The flags an AND-list of conditions guarantees are true. */
function guaranteed(cs) {
  const out = new Set();
  for (const c of cs || []) {
    if (!c) continue;
    if (c.type === 'flag_is' && truthy(c.value)) out.add(c.flag);
    if (c.type === 'all_of') for (const f of guaranteed(c.conditions)) out.add(f);
    if (c.type === 'any_of' && (c.conditions || []).length) {
      const each = c.conditions.map((x) => guaranteed([x]));
      for (const f of each[0]) if (each.every((g) => g.has(f))) out.add(f);
    }
  }
  return out;
}
const inter = (a, b) => (a === null ? new Set(b) : new Set([...a].filter((x) => b.has(x))));

/** The flags certainly true whenever the player is in each view: what every way in guarantees (a fixed point over
 *  every set_view: its path's conditions, the flags set before it, and what its own room guarantees). The start,
 *  the prologue and views entered from anywhere without a room (events, patrols) guarantee nothing. */
function viewFlags(s, entries) {
  const req = new Map((s.views || []).map((v) => [v.id, null]));   // null = not reached yet (everything)
  for (const v of [s.setting?.initial_view, s.setting?.prologue?.view]) if (v) req.set(v, new Set());
  for (let changed = true, n = 0; changed && n < 50; n++) {
    changed = false;
    for (const v of req.keys()) {
      if (v === s.setting?.initial_view || v === s.setting?.prologue?.view) continue;
      let acc = null;
      for (const e of entries.filter((x) => x.target === v)) {
        const from = e.views.length ? e.views.map((u) => req.get(u)).reduce((a, b) => (a === null ? b : b === null ? a : inter(a, b)), null) : new Set();
        if (from === null) continue;   // its room isn't reached (yet)
        acc = inter(acc, new Set([...from, ...guaranteed(e.path), ...e.set]));
      }
      const old = req.get(v);
      if (acc && (old === null || old.size !== acc.size)) { req.set(v, acc); changed = true; }
    }
  }
  return req;
}

/** Every text the player can read, with the conditions on its path and the flags set before it on that path. */
export function texts(s) {
  const out = [], entries = [];
  let views = [];   // the rooms the current source sits in
  const say = (text, where, path, set) => { if (typeof text === 'string' && text) out.push({ text, where, path, set: new Set(set), views }); };
  const cut = s.setting?.cutscenes || {};
  // the caption a line is framed with (its own portrait's name, else its speaker's: setting.speakers, each variant on
  // its own condition): a name on the portrait reveals as much as one in the words (Blackmarsh's first-room panel,
  // round 2: Preacher's face and name came up on a knock through the wall)
  const speakers = s.setting?.speakers || {};
  const caption = (e, where, path, set) => {
    const own = e.portrait && typeof e.portrait === 'object' ? e.portrait.name : undefined;
    if (own) { say(own, `${where} (portrait)`, path, set); return; }
    if (typeof e.speaker !== 'string' || !e.speaker) return;
    const def = speakers[e.speaker];
    const nameOf = (p) => (p && typeof p === 'object' && p.name) || def?.name || e.speaker;
    if (!def) { say(e.speaker, `${where} (speaker)`, path, set); return; }
    for (const v of def.variants || []) say(nameOf(v.portrait), `${where} (speaker)`, [...path, ...(v.when || [])], set);
    say(nameOf(def.portrait), `${where} (speaker)`, path, set);
  };
  const effs = (es, where, path, set) => {
    set = new Set(set);
    for (const e of es || []) {
      if (!e || typeof e !== 'object') continue;
      switch (e.type) {
        case 'message': say(e.text, where, path, set); caption(e, where, path, set); break;
        case 'random_message': for (const m of e.messages || []) say(m, where, path, set); break;
        case 'game_over': say(e.reason, where, path, set); say(e.title, where, path, set); break;
        case 'show_dialogue':
          say(e.prompt, where, path, set); caption(e, where, path, set);
          for (const ch of e.choices || []) { const p = [...path, ...(ch.when || [])]; say(ch.label, where, p, set); effs(ch.then, where, p, set); }
          break;
        case 'conditional_effect': effs(e.then, where, [...path, ...(e.when || [])], set); effs(e.else, where, path, set); break;
        case 'play_cutscene': for (const sc of cut[e.cutscene] || []) for (const l of sc.lines || []) say(l.text, `${where} › cutscene ${e.cutscene}`, path, set); break;
        case 'set_flag': if (truthy(e.value)) set.add(e.flag); break;
        case 'set_view': entries.push({ target: e.view, path, set: new Set(set), views }); break;
        default: break;
      }
      if (e.type !== 'conditional_effect' && e.type !== 'show_dialogue') {
        effs(e.effects, where, path, set); effs(e.then, where, path, set);
        for (const b of e.beats || []) effs(b.effects, where, path, set);
        for (const st of e.steps || []) effs(st?.effects, where, path, set);
      }
    }
  };
  const roomsOf = new Map();
  for (const v of s.views || []) for (const id of v.objects || []) roomsOf.set(id, [...(roomsOf.get(id) || []), v.id]);
  for (const o of s.objects || []) {
    views = roomsOf.get(o.id) || [];
    for (const it of o.interactions || []) effs(it.then, `${o.id} [${it.verb}${it.item ? ' ' + it.item : ''}]`, it.when || [], []);
  }
  for (const v of s.views || []) {
    views = [v.id];
    for (const h of v.hints || []) { say(h.text, `${v.id} hint`, h.when || [], []); say(h.nudge, `${v.id} hint nudge`, h.when || [], []); }
    effs(v.on_enter, `${v.id} on_enter`, [], []);
  }
  views = [];
  for (const ev of s.events || []) effs(ev.effects, `event ${ev.id}`, [ev.trigger, ...(ev.conditions || [])].filter((c) => c && c.type !== 'timer'), []);
  for (const it of s.items || []) for (const x of it.examine || []) effs(x.then, `item ${it.id}`, x.when || [], []);
  for (const c of s.combinations || []) { const w = `combination ${(c.items || []).join('+')}`; say(c.message, w, c.conditions || [], []); effs(c.then, w, c.conditions || [], []); }
  for (const p of s.patrols || []) {
    say(p.warn_message, `patrol ${p.id}`, p.when || [], []);
    effs(p.on_caught, `patrol ${p.id} on_caught`, p.when || [], []);
    for (const st of p.stops || []) { say(st.warn_message, `patrol ${p.id}`, p.when || [], []); say(st.nearby_message, `patrol ${p.id}`, p.when || [], []); }
  }
  for (const m of s.meters || []) effs(m.on_empty, `meter ${m.id}`, m.active_when || [], []);
  for (const p of s.pursuers || []) effs(p.on_strike, `pursuer ${p.id}`, p.when || [], []);
  for (const a of s.setting?.actions || []) effs(a.effects, `action ${a.id}`, a.when || [], []);
  for (const st of s.setting?.status_line || []) say(st.text, 'setting.status_line', st.when || [], []);
  for (const sc of s.setting?.intro_scenes || []) for (const l of sc.lines || []) say(l.text, 'intro', [], []);
  for (const t of s.setting?.intro_text || []) say(t, 'intro_text', [], []);
  return { lines: out, entries };
}

export function check(s) {
  const reveals = s.metadata?.lint?.reveals;
  if (!reveals || typeof reveals !== 'object') return [];
  const out = [];
  const { lines, entries } = texts(s);
  const req = viewFlags(s, entries);
  const known = (t) => {   // flags certainly true where the line is said: its path, then every room it can be said in
    const g = new Set([...t.set, ...guaranteed(t.path)]);
    const rooms = t.views.map((v) => req.get(v)).filter((x) => x !== undefined);
    if (rooms.length) { const r = rooms.reduce((a, b) => (a === null ? b : b === null ? a : inter(a, b)), null); if (r) for (const f of r) g.add(f); }
    return g;
  };
  for (const [name, flag] of Object.entries(reveals)) {
    const re = new RegExp(`(?<![\\w])${name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\w])`);
    const early = lines.filter((t) => re.test(t.text) && !known(t).has(flag));
    if (!early.length) continue;
    const ex = early.map((t) => { const i = t.text.search(re); return `${t.where}: "${t.text.slice(Math.max(0, i - 30), i + name.length + 30).trim()}"`; });
    out.push(`reveals: ${early.length} line(s) name "${name}" on a path that doesn't require flag "${flag}" (metadata.lint.reveals): the hero can't know the name yet. Gate the line on {"type": "flag_is", "flag": "${flag}"}, or say it without the name: ${list([...new Set(ex)], 4)}`);
  }
  return out;
}
