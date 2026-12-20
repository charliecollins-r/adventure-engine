// A particle emitter asking for more than the engine draws (round 11, the AI Agent): `count` is clamped to 200
// (client/src/engine/particles.ts MAX_COUNT), so Follow the Water's 420-puff smoke column drew 200 and nobody knew.
// Split a bigger effect into two emitters (a dense foot and a plume) instead.

const MAX = 200;

export function find(s) {
  const out = [];
  for (const v of s.views || []) (v.particles || []).forEach((e, i) => {
    if (e && typeof e.count === 'number' && e.count > MAX) out.push(`${v.id}.particles[${i}] (${e.kind}) count ${e.count}`);
  });
  return out;
}

export function check(s) {
  const f = find(s);
  return f.length ? [`particle count over ${MAX}: the engine draws at most ${MAX} per emitter, the rest never show (split it into two emitters): ${f.join('; ')}`] : [];
}
