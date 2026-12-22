// An early hint listed late (Halfmoon round 19, the Player and the Builder): hints are last-match, so a hint that
// already holds when the game begins (its `when` true for the starting kit, e.g. [has_item wet_matches]) and sits
// after other conditional hints in a view's list wins over every one of them until it stops holding. Halfmoon's
// "Set the wet matches on the hot stove to dry" sat late in three rooms' lists, so until the matches were dry no
// other hint (the cat, the notice, the green book) ever showed. List it before the specific ones (right after the
// room's unconditional opener), or gate it so it only holds once nothing more specific does.
//
// The start state is read from the first phase's on_enter (the engine's starting kit: add_item, set_flag) and each
// object's initial `state`; flags are otherwise unset and only the starting kit is held. Conditions the lint can't
// decide from that (clock, meters, cycles, …) make the hint undecided, and it is skipped: a warning is a real shadow.
//
// Opt-in (`metadata.lint.early_hint: true`): a hint ladder that starts true on purpose (a first step that should
// win until it is done) is a choice some games make; `{allow: [view ids]}` accepts a room's list as it is.

function startState(s) {
  const items = new Set(), flags = new Map(), states = new Map();
  for (const o of s.objects || []) if (o.state !== undefined) states.set(o.id, String(o.state));
  const first = (s.phases || [])[0];
  for (const e of first?.on_enter || []) {
    if (e?.type === 'add_item' && e.item) items.add(e.item);
    else if (e?.type === 'set_flag' && e.flag) flags.set(e.flag, String(e.value ?? 'true'));
  }
  return { items, flags, states, view: s.setting?.initial_view };
}

/** true / false, or undefined when the lint can't tell from the start state. */
export function holdsAtStart(cs, st, viewId) {
  let out = true;
  for (const c of cs || []) {
    const v = one(c, st, viewId);
    if (v === false) return false;
    if (v === undefined) out = undefined;
  }
  return out;
}
function one(c, st, viewId) {
  if (!c || typeof c !== 'object') return undefined;
  const flag = st.flags.get(c.flag) ?? 'false';
  switch (c.type) {
    case 'flag_is': return flag === String(c.value ?? 'true');
    case 'flag_not': return flag !== String(c.value ?? 'true');
    case 'has_item': return st.items.has(c.item);
    case 'not_has_item': return !st.items.has(c.item);
    case 'object_state': return st.states.has(c.object) ? st.states.get(c.object) === String(c.state) : undefined;
    case 'view_is': return c.view === viewId;
    case 'not_in_view': return c.view !== viewId;
    case 'all_of': return holdsAtStart(c.conditions, st, viewId);
    case 'any_of': {
      const vs = (c.conditions || []).map((x) => one(x, st, viewId));
      return vs.some((v) => v === true) ? true : vs.every((v) => v === false) ? false : undefined;
    }
    default: return undefined;
  }
}

export function find(s) {
  const st = startState(s), out = [];
  for (const v of s.views || []) {
    const hints = v.hints || [];
    hints.forEach((h, j) => {
      if (!h || !Array.isArray(h.when) || !h.when.length) return;          // unconditional: the validator's own check
      if (holdsAtStart(h.when, st, v.id) !== true) return;
      const before = hints.slice(0, j).filter((x) => Array.isArray(x?.when) && x.when.length).length;
      if (before) out.push(`${v.id}.hints[${j}] "${String(h.text).slice(0, 50)}" holds from the start and follows ${before} conditional hint${before > 1 ? 's' : ''}`);
    });
  }
  return out;
}

export function check(s) {
  const opt = s.metadata?.lint?.early_hint;
  if (!opt) return [];
  const allow = new Set(opt.allow || []);
  const f = find(s).filter((w) => !allow.has(w.slice(0, w.indexOf('.hints['))));
  return f.length ? [`early hint listed late: hints are last-match, so a hint that holds from the start wins over every conditional hint above it until it stops holding (list it first, after the room's opener): ${f.join('; ')}`] : [];
}
