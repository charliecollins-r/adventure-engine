// The same line said twice in one action: one click (an interaction, an event, a dialogue choice, an item's look, a
// combination) whose effects show the same words twice on one way through them: a sequence beat that repeats a line
// said a beat earlier, a pose's `then` that says what its step already said, a branch that adds the line its parent
// already had (Blackmarsh's opening once said Danny's line twice). Branches are followed one at a time (a
// conditional's `then` or its `else`), and a dialogue's choices are each their own action, so lines that can never
// both be shown are never compared. Lines under 12 characters ("Hm.", "No.") are left out.
// One warning class ("said twice: …"), so a known count can be accepted in metadata.lint.accept.
import { list } from './util.mjs';

const MAX_PATHS = 64;
const norm = (t) => String(t).toLowerCase().replace(/[^a-z0-9' ]+/g, ' ').replace(/\s+/g, ' ').trim();

/** Every way through a list of effects, as the lines said on it (capped: past MAX_PATHS the rest are not followed). */
function paths(es) {
  let out = [[]];
  const add = (more) => {
    const next = [];
    for (const a of out) for (const b of more) { next.push([...a, ...b]); if (next.length >= MAX_PATHS) break; }
    out = next;
  };
  for (const e of es || []) {
    if (!e || typeof e !== 'object') continue;
    if (e.type === 'message' && e.text) add([[e.text]]);
    else if (e.type === 'show_dialogue' && e.prompt) add([[e.prompt]]);
    else if (e.type === 'conditional_effect') add([...paths(e.then), ...paths(e.else)]);
    else if (e.type === 'sequence') for (const b of e.beats || []) add(paths(b.effects));
    else if (e.type === 'play_pose') { for (const st of e.steps || []) add(paths(st?.effects)); add(paths(e.then)); }
    else if (e.type !== 'random_message') { add(paths(e.effects)); add(paths(e.then)); }
  }
  return out;
}

export function check(s, ctx = {}) {
  const prefix = ctx.prefix || '';
  const found = [];
  const scan = (es, where) => {
    const dup = new Set();
    for (const p of paths(es)) {
      const seen = new Set();
      for (const t of p) {
        const n = norm(t);
        if (n.length < 12) continue;
        if (seen.has(n)) dup.add(t);
        seen.add(n);
      }
    }
    for (const t of dup) found.push(`${where}: "${t.length > 60 ? t.slice(0, 57) + '…' : t}"`);
    // each choice is an action of its own
    const choices = (x) => {
      for (const e of x || []) {
        if (!e || typeof e !== 'object') continue;
        if (e.type === 'show_dialogue') for (const ch of e.choices || []) scan(ch.then, `${where} › "${String(ch.label || '').slice(0, 30)}"`);
        for (const k of ['then', 'else', 'effects']) choices(e[k]);
        for (const b of e.beats || []) choices(b.effects);
        for (const st of e.steps || []) choices(st?.effects);
      }
    };
    choices(es);
  };
  const inScope = new Set((s.views || []).filter((v) => v.id.startsWith(prefix)).flatMap((v) => (v.objects || []).map((o) => (typeof o === 'string' ? o : o?.id))));
  for (const o of s.objects || []) if (inScope.has(o.id)) for (const it of o.interactions || []) scan(it.then, `${o.id} ${it.verb}${it.item ? ' ' + it.item : ''}`);
  for (const v of s.views || []) if (v.id.startsWith(prefix)) scan(v.on_enter, `${v.id} on_enter`);
  if (!prefix) {
    for (const ev of s.events || []) scan(ev.effects || ev.then, `event ${ev.id}`);
    for (const p of s.phases || []) scan(p.on_enter, `phase ${p.id}`);
    for (const it of s.items || []) for (const x of it.examine || []) scan(x.then, `item ${it.id}`);
    for (const c of s.combinations || []) scan(c.then, `combination ${(c.items || []).join('+')}`);
  }
  return found.length ? [`said twice: ${found.length} action(s) show the same line twice on one way through them (a beat, a pose's then or a branch repeating a line already said); say it once: ${list(found, 6)}`] : [];
}
