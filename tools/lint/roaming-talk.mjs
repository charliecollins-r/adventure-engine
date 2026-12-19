// A staged moment that follows the hero out of the room: a `sequence` with no `in_view` whose later beats hold a
// dialogue, a voiced line or a locked line. Its later beats run wherever he is by then, so a conversation's choice
// box opens over the next room (The Harvest's Keth-Vari once asked its questions in the Morgue). Give it
// `in_view: true` (advkit SEQ does by default) so leaving drops the rest and the next click starts it again, or write
// `in_view: false` to say the moment is meant to follow him (a death, a briefing under lock_input).
import { deep } from './util.mjs';

const loud = (e) => e.type === 'show_dialogue' || (e.type === 'message' && (e.voice || e.lock_input));

/** Every `sequence` effect anywhere in the adventure, with where it sits. */
function sequences(s) {
  const out = [];
  (function walk(x, where) {
    if (Array.isArray(x)) { x.forEach((y) => walk(y, where)); return; }
    if (!x || typeof x !== 'object') return;
    const here = typeof x.id === 'string' ? x.id : where;
    if (x.type === 'sequence' && Array.isArray(x.beats)) out.push([x, here]);
    for (const v of Object.values(x)) walk(v, here);
  })(s, '(root)');
  return out;
}

export function check(s, ctx = {}) {
  const prefix = ctx.prefix || '';
  const hits = [];
  for (const [seq, where] of sequences(s)) {
    if ('in_view' in seq) continue;   // said either way on purpose
    if (prefix && !String(where).startsWith(prefix) && (s.objects || []).some((o) => o.id === where)) {
      const v = (s.views || []).find((vv) => (vv.objects || []).includes(where));
      if (v && !v.id.startsWith(prefix)) continue;
    }
    const later = seq.beats.slice(1).flatMap((b) => deep(b.effects));
    const what = [...new Set(later.filter(loud).map((e) => (e.type === 'show_dialogue' ? 'a dialogue' : e.voice ? 'a voiced line' : 'a locked line')))];
    if (what.length) hits.push(`${where} (${what.join(', ')})`);
  }
  if (!hits.length) return [];
  return [`roaming talk: ${hits.length} sequence(s) with no in_view hold ${hits.length === 1 ? 'words' : 'words'} in a later beat that will play in whatever room the hero has walked into by then: ${hits.slice(0, 6).join('; ')}${hits.length > 6 ? `; … ${hits.length - 6} more` : ''}. Add "in_view": true (advkit SEQ's default), or "in_view": false if it is meant to follow him`];
}
