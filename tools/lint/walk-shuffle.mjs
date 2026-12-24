// Walk, stop, then shuffle (Blackmarsh, the owner and the polish panel, Dec 24 2026: "it's weird that Gus walks over to
// the tray and then walks up to the left in order to pick it up"). A Hand or item use first walks the hero to the
// object's stand spot (`walk_to`, or a `walk_to_variants` spot); if the interaction then opens with its own
// `traverse` with `from_here` (a reach helper walking him to where his hand meets the thing), he stops at the stand spot
// and steps again. This warns when that traverse's first point is more than 30 units from every stand spot the object
// has. A reach is a one-point walk drawn with the walk set; a route of several points, one drawn with another set (a
// swim, a climb) or one that goes on out of the room is a passage, not a reach. Only effects directly in the
// interaction's `then` (and its `conditional_effect` branches) count: a traverse in a pose's or another walk's `then` comes after the deed (a step back) and is meant. Interactions done `in_place` and
// objects with `walk_to: false` are skipped. Fix: give the object the reach spot as its `walk_to` (the from_here walk
// is then zero-length and the engine skips it), or a `walk_to_variants` entry for the state the deed needs.
// Opt-in: with `metadata.lint.walk_shuffle` set (`true`, or `{"<object id>": "why"}` to accept one) it is a warning
// `--strict` counts (`walk then shuffle`); without it, the same finding is an advisory note (`walk then shuffle
// advisory`, ADVISORY in accept.mjs) that never fails a build. A timed traverse (`seconds`: a float, a staged move) is
// not a reach either.

const LIMIT = 30;
const VERBS = new Set(['hand', 'take', 'use_item', 'use']);   // not Move: a way out walks on into its doorway or stair

const leaves = (v) => JSON.stringify(v ?? null).includes('"set_view"');

function firstWalks(effects, out) {
  for (const e of effects || []) {
    if (!e || typeof e !== 'object') continue;
    if (e.type === 'traverse' && e.from_here && (e.sprite_set ?? 'walk') === 'walk' && Array.isArray(e.path) && e.path.length === 1
        && e.seconds === undefined && !leaves(e.then)) out.push(e.path[0]);
    if (e.type === 'conditional_effect') { firstWalks(e.then, out); firstWalks(e.else, out); }
  }
  return out;
}

const pt = (w) => (w && typeof w === 'object' && typeof w.x === 'number' ? [w.x, w.y] : null);

export function find(s) {
  const opt = s.metadata?.lint?.walk_shuffle;
  const accept = opt && typeof opt === 'object' ? opt : {};
  const out = [];
  for (const o of s.objects || []) {
    if (!o || o.walk_to === false || accept[o.id]) continue;
    const spots = [pt(o.walk_to), ...(o.walk_to_variants || []).map((v) => pt(v.walk_to))].filter(Boolean);
    if (!spots.length) continue;   // he walks to the floor's nearest point: nothing fixed to compare
    for (const i of o.interactions || []) {
      if (!VERBS.has(i.verb) || i.in_place) continue;
      for (const [x, y] of firstWalks(i.then, [])) {
        const d = Math.min(...spots.map(([sx, sy]) => Math.hypot(x - sx, y - sy)));
        if (d > LIMIT) out.push({ object: o.id, verb: i.verb, item: i.item, to: [x, y], d: Math.round(d) });
      }
    }
  }
  return out;
}

export function check(s) {
  const f = find(s);
  if (!f.length) return [];
  const ids = [...new Set(f.map((x) => x.object))];
  const label = s.metadata?.lint?.walk_shuffle ? 'walk then shuffle' : 'walk then shuffle advisory';
  return [`${label}: ${f.length} Hand/use interaction(s) walk him to the object's stand spot, then a from_here traverse walks him on more than ${LIMIT} units (give the object that spot as its walk_to, or a walk_to_variants entry; metadata.lint.walk_shuffle accepts one): ${ids.slice(0, 8).map((id) => { const x = f.find((y) => y.object === id); return `${id} (${x.verb}${x.item ? ` ${x.item}` : ''}, ${x.d} units)`; }).join(', ')}${ids.length > 8 ? ', …' : ''}`];
}
