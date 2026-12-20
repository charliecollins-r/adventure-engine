// A `when` is a list of conditions, all of which must hold. Written as one condition object instead
// (`"when": {"type": "flag_is", ...}`), the engine can't iterate it: it throws, or a check that guards with
// `.length` reads it as no conditions and the thing always applies. Every key ending in `when` (`visible_when`,
// `active_when`, `music_when`, `reveal_when`, ...) and a composite's or event's `conditions` are lists. An event's
// `trigger` is the one place a single condition object belongs; a tutorial step's `done_when` is a trigger too.
// (`--strict` fails on it.)

const NOT_LISTS = new Set(['done_when']);
const isListKey = (k) => !NOT_LISTS.has(k) && (k === 'when' || k.endsWith('_when') || k === 'conditions');

export function find(s) {
  const out = [];
  const walk = (v, path) => {
    if (Array.isArray(v)) { v.forEach((x, i) => walk(x, `${path}[${i}]`)); return; }
    if (!v || typeof v !== 'object') return;
    for (const [k, x] of Object.entries(v)) {
      if (!path && k === 'metadata') continue;   // lint settings and card words, not game logic
      const p = path ? `${path}.${k}` : k;
      if (isListKey(k) && x !== undefined && x !== null && !Array.isArray(x)) out.push(p);
      walk(x, p);
    }
  };
  walk(s, '');
  return out;
}

export function check(s) {
  const f = find(s);
  return f.length ? [`when not a list: ${f.length} condition list(s) written as a single object or value (wrap it in [ ]; the engine reads a when as a list of conditions): ${f.slice(0, 6).join(', ')}${f.length > 6 ? ', …' : ''}`] : [];
}
