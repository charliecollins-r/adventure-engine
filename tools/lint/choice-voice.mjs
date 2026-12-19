// A dialogue choice the hero picks is something he says. In a voiced game (more than half the lines carry a voice),
// a choice whose `then` has another character answer aloud while the hero's own words stay silent sounds like a
// one-sided conversation: the player clicks a question, nobody asks it, and the answer comes out of nowhere (The
// Harvest's Keth-Vari, fixed Dec 2026). Each such choice should open with the hero saying the label aloud, first
// person and voiced, with the state effects, and the answer in a later beat that waits for his voice
// (advkit CH(label, then, say=clip) builds that; the agent guide, "Dialogue Choices"). Warnings only.
import { deep } from './util.mjs';

const OTHER_STYLES = new Set(['telepathic', 'radio', 'comms']);

/** Every message in the adventure (for the voiced share). */
function messages(x, out = []) {
  if (Array.isArray(x)) { x.forEach((y) => messages(y, out)); return out; }
  if (!x || typeof x !== 'object') return out;
  if (x.type === 'message' && typeof x.text === 'string') out.push(x);
  for (const v of Object.values(x)) messages(v, out);
  return out;
}

/** Every dialogue choice, with where it sits. */
function choices(s) {
  const out = [];
  (function walk(x, where) {
    if (Array.isArray(x)) { x.forEach((y) => walk(y, where)); return; }
    if (!x || typeof x !== 'object') return;
    const here = typeof x.id === 'string' ? x.id : where;
    if (x.type === 'show_dialogue' && Array.isArray(x.choices)) for (const c of x.choices) if (c && Array.isArray(c.then)) out.push([c, here]);
    for (const v of Object.values(x)) walk(v, here);
  })(s, '(root)');
  return out;
}

/** Is this line the hero's own? (no speaker or his name, and not a telepathic, radio or comms voice) */
export function heroLine(e, hero) {
  if (OTHER_STYLES.has(e.style)) return false;
  return !e.speaker || (hero && e.speaker === hero);
}

export function check(s) {
  const all = messages(s);
  if (!all.length) return [];
  const voiced = all.filter((m) => m.voice).length;
  if (voiced / all.length <= 0.5) return [];
  const hero = s.character?.name || null;
  const hits = [];
  for (const [c, where] of choices(s)) {
    for (const e of deep(c.then)) {
      if (e.type !== 'message' || !e.voice) continue;
      if (heroLine(e, hero)) break;   // he speaks first: fine
      hits.push(`${where} › "${String(c.label).slice(0, 40)}" (${e.speaker || e.style || 'another voice'} answers)`);
      break;
    }
  }
  if (!hits.length) return [];
  return [`choice voice: ${hits.length} dialogue choice(s) in a voiced game (${Math.round((100 * voiced) / all.length)}% of lines voiced) have another character answer aloud while the hero's choice stays silent: ${hits.slice(0, 6).join('; ')}${hits.length > 6 ? `; … ${hits.length - 6} more` : ''}. Open each choice with the hero saying it aloud, first person and voiced, then the answer in a beat with after_voice (advkit CH(label, then, say=clip))`];
}
