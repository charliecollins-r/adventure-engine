// A catch-all line that names a state the thing may not be in.
//
// Follow the Water's first-room panel (Dec 27 2026): the fire ring's Hand interactions were "Warm. I keep it fed…"
// when lit, then "It's laid. Now a spark." with no condition at all, so the bare ring, one of the first things a new
// player touches, said it was laid with nothing in it. The class: an unconditioned interaction listed after siblings
// (same verb, same item) that tell the thing's states apart, whose line names one of those states ("laid", "lit",
// "open") while the thing can still be in a state the line doesn't name when the catch-all is reached.
//
// Low on false alarms by construction: only an object with two or more states (its initial_state and every set_state
// on it, "default" left out), only a catch-all with an empty `when` after at least one sibling gated on this object's
// state, and the states a catch-all can be reached in are the object's states less those an earlier sibling's `when`
// takes whole (a `when` that is exactly one object_state on this object, or an any_of of them). It warns only when
// the catch-all can be reached in the object's initial state, the state a new player meets and the one a later
// state's words most often get wrong (Blackmarsh's "It's already cut." on an open grille is true: open comes after
// cut). A line that names every state it can be reached in ("It's laid, not lit." after the lit and bare answers)
// passes. Lines inside a conditional_effect are
// gated by it and not read. `metadata.lint.state_line` accepts one: `{ "<object> <verb>[ <item>]": "why" }`.

const words = (t) => ` ${String(t).toLowerCase().replace(/[^a-z0-9']+/g, ' ')} `;

function lines(effects, out = []) {
  for (const e of effects ?? []) {
    if (!e || typeof e !== 'object') continue;
    if (e.type === 'conditional_effect') continue;
    if (e.type === 'message' && e.text) out.push(e.text);
    if (e.type === 'random_message') for (const t of e.messages ?? e.texts ?? []) out.push(typeof t === 'string' ? t : t?.text ?? '');
    lines(e.then, out); lines(e.effects, out);
    for (const b of e.beats ?? []) lines(b.effects, out);
    for (const st of e.steps ?? []) lines(st.effects, out);
  }
  return out;
}

function statesOf(s) {
  const st = new Map();
  const add = (id, v) => { if (!id || !v || v === 'default') return; if (!st.has(id)) st.set(id, new Set()); st.get(id).add(v); };
  const objs = Array.isArray(s.objects) ? s.objects : Object.values(s.objects ?? {});
  for (const o of objs) add(o.id, o.initial_state ?? o.state);
  const walk = (v) => {
    if (Array.isArray(v)) { v.forEach(walk); return; }
    if (!v || typeof v !== 'object') return;
    if (v.type === 'set_state') add(v.object, v.state);
    for (const x of Object.values(v)) walk(x);
  };
  walk(s.views); walk(s.objects); walk(s.events); walk(s.items); walk(s.combinations); walk(s.setting);
  return st;
}

export function find(s) {
  const out = [];
  const states = statesOf(s);
  const accept = s.metadata?.lint?.state_line ?? {};
  const objs = Array.isArray(s.objects) ? s.objects : Object.values(s.objects ?? {});
  for (const o of objs) {
    const all = states.get(o.id);
    if (!all || all.size < 2) continue;
    const acts = o.interactions ?? [];
    acts.forEach((a, i) => {
      if (Array.isArray(a.when) ? a.when.length : a.when) return;
      const key = `${o.id} ${a.verb}${a.item ? ` ${a.item}` : ''}`;
      if (accept[key]) return;
      const before = acts.slice(0, i).filter((b) => b.verb === a.verb && (b.item ?? null) === (a.item ?? null));
      const onState = (c) => c?.type === 'object_state' && c.object === o.id;
      if (!before.some((b) => (Array.isArray(b.when) ? b.when : []).some(onState))) return;
      const reach = new Set(all);
      // a sibling whose whole `when` is this object's state (or an any_of of them) takes those states whole
      for (const b of before) {
        const c = Array.isArray(b.when) && b.when.length === 1 ? b.when[0] : null;
        const of = onState(c) ? [c] : c?.type === 'any_of' && (c.conditions ?? []).length && c.conditions.every(onState) ? c.conditions : [];
        for (const x of of) reach.delete(x.state);
      }
      const first = o.initial_state ?? o.state;
      for (const text of lines(a.then)) {
        const w = words(text);
        const named = [...all].filter((x) => w.includes(` ${x.toLowerCase().replace(/_/g, ' ')} `));
        if (!named.length) continue;
        const missed = [...reach].filter((x) => !named.includes(x));
        if (missed.includes(first)) out.push({ key, text, named, missed });
      }
    });
  }
  return out;
}

export function check(s) {
  return find(s).map((f) => `state line with no state: ${f.key}: "${f.text}" names ${f.named.join('/')} but has no condition, so it is also said when the thing is ${f.missed.join('/')} (gate it on the state it names, and give the other state its own line)`);
}
