// A line that describes a person as there right now ("Kroll, tapping his baton by the door") where that person's
// sprite may not be on screen (opt-in: metadata.lint.presence maps a name to the objects that draw that person,
// {"Kroll": ["shower_kroll", "kroll_body"]}). A Look whose words see someone the picture doesn't show is the kind of
// slip a player notices at once. Reported when a line in a room names the person in the present tense (the name then
// a sentence opening on the name, then ", <verb>ing" or "stands/sits/leans/waits …") and either none of the person's objects is in that
// room, or every one of them can be hidden (initially_visible false, visible_when, visible_with, or a hide_object
// somewhere) and the line's path doesn't ask for one to be shown (object_visible on its interaction or a
// conditional_effect around it). One warning class ("presence: N …"); `metadata.lint.presence_ok` {object id: why}
// accepts the lines of one object.

const PRESENT = '(?:,\\s*\\w+ing\\b|\\s+(?:stands|sits|leans|waits|paces|watches|sleeps|snores|glares|grins|nods|is standing|is sitting|is leaning|is watching)\\b)';

function hiddenSomewhere(s) {
  const out = new Set();
  const walk = (x) => {
    if (Array.isArray(x)) { x.forEach(walk); return; }
    if (!x || typeof x !== 'object') return;
    if (x.type === 'hide_object' && x.object) out.add(x.object);
    for (const v of Object.values(x)) walk(v);
  };
  walk(s);
  return out;
}

/** [{ object, view, name, text, why }] */
export function find(s) {
  const map = s.metadata?.lint?.presence;
  if (!map || typeof map !== 'object') return [];
  const ok = s.metadata?.lint?.presence_ok || {};
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const hidden = hiddenSomewhere(s);
  const canHide = (id) => { const o = objs.get(id); return !o || o.initially_visible === false || !!o.visible_when || !!o.visible_with || hidden.has(id); };
  const out = [];
  for (const v of s.views || []) {
    const here = new Set(v.objects || []);
    const lines = [];
    const walk = (x, asks, where) => {
      if (Array.isArray(x)) { x.forEach((y) => walk(y, asks, where)); return; }
      if (!x || typeof x !== 'object') return;
      if (x.type === 'message' && typeof x.text === 'string') lines.push({ text: x.text, asks, where });
      if (x.type === 'conditional_effect') {
        walk(x.then, new Set([...asks, ...shownBy(x.when)]), where);
        walk(x.else, asks, where);
        return;
      }
      for (const [k, val] of Object.entries(x)) if (k !== 'when') walk(val, asks, where);
    };
    for (const id of here) {
      if (ok[id]) continue;
      for (const it of objs.get(id)?.interactions || []) walk(it.then, shownBy(it.when), id);
    }
    walk(v.on_enter, new Set(), `${v.id}.on_enter`);
    for (const [name, people] of Object.entries(map)) {
      if (![].concat(people).length) continue;   // never drawn (a voice through a wall): nothing to see or miss
      const re = new RegExp(`(?:^|[.!?"\u201c]\\s*)${name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}${PRESENT}`);
      const inRoom = [].concat(people).filter((p) => here.has(p));
      for (const l of lines) {
        if (!re.test(l.text) || [].concat(people).includes(l.where)) continue;
        if ([].concat(people).includes(objs.get(l.where)?.visible_with)) continue;   // a part shown only with the person (his legs)
        if (!inRoom.length) out.push({ object: l.where, view: v.id, name, text: l.text, why: 'not in this room' });
        else if (inRoom.every(canHide) && !inRoom.some((p) => l.asks.has(p))) out.push({ object: l.where, view: v.id, name, text: l.text, why: `may be hidden (${inRoom.join(', ')})` });
      }
    }
  }
  return out;
}

function shownBy(when) {
  const out = new Set();
  for (const c of when || []) {
    if (c?.type === 'object_visible' && c.object) out.add(c.object);
    if (c?.type === 'all_of') for (const o of shownBy(c.conditions)) out.add(o);
  }
  return out;
}

export function check(s) {
  const f = find(s);
  if (!f.length) return [];
  const shown = f.slice(0, 5).map((x) => `${x.object} (${x.view}): "${x.text.slice(0, 60)}${x.text.length > 60 ? '…' : ''}" sees ${x.name}, ${x.why}`);
  return [`presence: ${f.length} line(s) describe a person as there while their sprite may not be on screen (gate the line on object_visible, or metadata.lint.presence_ok): ${shown.join('; ')}${f.length > 5 ? `; … ${f.length - 5} more` : ''}`];
}
