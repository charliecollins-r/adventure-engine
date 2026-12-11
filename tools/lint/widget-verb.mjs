// A puzzle widget opened by Look or Talk: the lock panel comes up over the very words the player asked for (Tilly's
// round 16 bug: a Look at the door opened the keypad over its description). Open widgets from Hand, Move, an item or
// a close-up's own interaction; a Look or Talk says what it is. `metadata.lint.widget_verb` {object id: why} accepts one.

const opens = (x) => {
  if (Array.isArray(x)) return x.some(opens);
  if (!x || typeof x !== 'object') return false;
  if (x.type === 'open_widget') return true;
  return Object.entries(x).some(([k, v]) => k !== 'when' && opens(v));
};

export function find(s) {
  const ok = s.metadata?.lint?.widget_verb || {};
  const out = [];
  for (const o of s.objects || []) {
    if (ok[o.id]) continue;
    for (const it of o.interactions || []) if ((it.verb === 'look' || it.verb === 'talk') && opens(it.then)) out.push(`${o.id}.${it.verb}`);
  }
  return [...new Set(out)];
}

export function check(s) {
  const f = find(s);
  return f.length ? [`widget verb: ${f.length} Look/Talk answer(s) open a puzzle widget over their own words (open it from Hand or an item; metadata.lint.widget_verb accepts one): ${f.slice(0, 6).join(', ')}${f.length > 6 ? ', …' : ''}`] : [];
}
