// Shadowed: a line the player can never get because another one always wins.
//   - Interactions are first-match: on one object, a later interaction with the same verb (and the same item, for
//     use_item) whose `when` holds every time an earlier one's does never runs. Two copies of a look, or a copied
//     look [bribed] after the object's own look [bribed] (advkit answers_like), are the usual cause.
//   - Hints are last-match: in one view, an earlier hint whose `when` holds every time a later one's does is never
//     shown. (A later hint with no `when` at all is the validator's own "unconditional hint after conditional ones".)
// "Holds every time" is decided on the conditions as an AND-list of atoms: all_of is opened, flag_is with no value
// reads as "true", and every other condition (any_of, negations, …) is one atom compared by canonical JSON. A list
// that has every atom of another (a superset) can only hold when that one holds too. Nothing else is inferred, so a
// warning is always a real dead line (no false positives); a shadow that needs reasoning about any_of or
// complementary flags is not found. Fix: move the narrower one above (interactions) or below (hints), or drop it.

/** Canonical JSON: object keys sorted, so key order never makes two equal conditions differ. */
export function canon(x) {
  if (Array.isArray(x)) return `[${x.map(canon).join(',')}]`;
  if (x && typeof x === 'object') return `{${Object.keys(x).sort().filter((k) => x[k] !== undefined).map((k) => `${JSON.stringify(k)}:${canon(x[k])}`).join(',')}}`;
  return JSON.stringify(x);
}

/** The atoms of an AND-list of conditions (all_of opened, flag values normalised). */
export function atoms(cs, out = new Set()) {
  for (const c of cs || []) {
    if (!c || typeof c !== 'object') continue;
    if (c.type === 'all_of') { atoms(c.conditions, out); continue; }
    if (c.type === 'flag_is' || c.type === 'flag_not') {
      out.add(canon({ ...c, value: c.value ?? 'true' }));   // the engine reads no value as 'true'
      continue;
    }
    out.add(canon(c));
  }
  return out;
}

/** Does every atom of `small` appear in `big`? (then `big` holding means `small` holds) */
export const covers = (big, small) => [...small].every((a) => big.has(a));

const said = (es) => {
  for (const e of es || []) {
    if (!e || typeof e !== 'object') continue;
    if (e.type === 'message' && e.text) return e.text;
    for (const k of ['then', 'effects']) { const t = Array.isArray(e[k]) && said(e[k]); if (t) return t; }
    for (const b of e.beats || []) { const t = said(b.effects); if (t) return t; }
    for (const st of e.steps || []) { const t = said(st?.effects); if (t) return t; }
  }
  return '';
};
const quote = (t) => (t ? ` ("${t.length > 60 ? t.slice(0, 57) + '…' : t}")` : '');
/** A short reading of a condition list: flag, !flag, item:x, obj=state, in:view, else the condition's JSON. */
function short(c) {
  const v = c.value ?? 'true';
  switch (c.type) {
    case 'flag_is': return v === 'true' ? c.flag : `${c.flag}=${v}`;
    case 'flag_not': return v === 'true' ? `!${c.flag}` : `${c.flag}!=${v}`;
    case 'has_item': return `item:${c.item}`;
    case 'not_has_item': return `!item:${c.item}`;
    case 'object_state': return `${c.object}=${c.state}`;
    case 'view_is': return `in:${c.view}`;
    case 'is_hiding': return c.object ? `hiding:${c.object}` : 'hiding';
    case 'all_of': return (c.conditions || []).map(short).join(' & ');
    default: return canon(c).replace(/"/g, '');
  }
}
const whenText = (cs) => (cs && cs.length ? cs.map(short).join(' & ') : 'always');
const same = (a, b) => canon([...atoms(a)].sort()) === canon([...atoms(b)].sort());

/** The interactions on `o` that can never run: [{ index, by, verb, item }] (index shadowed by index `by`). */
export function shadowedInteractions(o) {
  const out = [];
  const its = o.interactions || [];
  const a = its.map((i) => atoms(i.when));
  its.forEach((it, j) => {
    for (let i = 0; i < j; i++) {
      const e = its[i];
      if (e.verb !== it.verb || (it.verb === 'use_item' && e.item !== it.item)) continue;
      if (covers(a[j], a[i])) { out.push({ index: j, by: i, verb: it.verb, item: it.item }); break; }
    }
  });
  return out;
}

/** The hints of a view that are never shown: [{ index, by }] (index masked by the later hint `by`). Later hints with
 *  no `when` are left to the validator's own unconditional-hint warning. */
export function shadowedHints(v) {
  const out = [];
  const hs = v.hints || [];
  const a = hs.map((h) => atoms(h.when));
  hs.forEach((h, i) => {
    for (let j = hs.length - 1; j > i; j--) {
      if (!a[j].size) continue;
      if (covers(a[i], a[j])) { out.push({ index: i, by: j }); break; }
    }
  });
  return out;
}

export function check(s, ctx = {}) {
  const prefix = ctx.prefix || '';
  const out = [];
  const inScope = new Set();
  for (const v of s.views || []) if (!prefix || v.id.startsWith(prefix)) for (const id of v.objects || []) inScope.add(id);
  for (const o of s.objects || []) {
    if (prefix && !inScope.has(o.id)) continue;
    const its = o.interactions || [];
    for (const x of shadowedInteractions(o)) {
      const it = its[x.index], by = its[x.by];
      out.push(`shadowed: ${o.id} ${x.verb}${x.item ? ' ' + x.item : ''} #${x.index}${quote(said(it.then) || it.response)} never runs: #${x.by} above it ${same(by.when, it.when) ? `has the same conditions (${whenText(it.when)})` : `(when ${whenText(by.when)}) matches whenever it does (when ${whenText(it.when)})`}, and the first match wins. Move it above #${x.by}, narrow #${x.by}, or drop it.`);
    }
  }
  for (const v of s.views || []) {
    if (prefix && !v.id.startsWith(prefix)) continue;
    const hs = v.hints || [];
    for (const x of shadowedHints(v)) {
      out.push(`shadowed: view ${v.id} hint #${x.index}${quote(hs[x.index].text)} is never shown: the later hint #${x.by} ${same(hs[x.by].when, hs[x.index].when) ? `has the same conditions (${whenText(hs[x.index].when)})` : `(when ${whenText(hs[x.by].when)}) matches whenever it does (when ${whenText(hs[x.index].when)})`}, and the last match wins. Move it below #${x.by}, or drop it.`);
    }
  }
  return out;
}
