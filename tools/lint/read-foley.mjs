// Read-out foley: a voiced narration line that only names the sound playing beside it ("The door bangs." over the
// slot clank, "A pause down the pipe." over a cough). Spoken by the hero, it is a narrator reading the sound effects,
// the clearest text-to-speech tell a hostile player quotes. Flagged: a voiced message with no speaker and no quote,
// of at most six words, with no first person (I, me, my, we, ...), in the same effect list (or sequence beat) as a
// play_sound. A line ending in "!" or "?" is said to someone (Follow the Water's "Here! Over here!" shouted at the
// launch over its engine), not a sound read out, so it is left alone. Let the sound carry it: drop the line (and its clip), or give the pause a real silence (a beat's wait).
import { children, list } from './util.mjs';

const FIRST = /\b(i|i'm|i've|i'd|i'll|me|my|mine|myself|we|us|our)\b/i;
const words = (t) => (t.match(/[A-Za-z0-9']+/g) || []).length;

function lists(es, out = []) {
  if (!Array.isArray(es)) return out;
  out.push(es);
  for (const e of es) for (const l of children(e)) lists(l, out);
  return out;
}

export function check(s, ctx = {}) {
  const prefix = ctx.prefix || '';
  const found = [];
  const scan = (es, where) => {
    for (const l of lists(es)) {
      const sound = l.find((e) => e?.type === 'play_sound');
      if (!sound) continue;
      for (const e of l) {
        if (e?.type !== 'message' || !e.voice || e.speaker) continue;
        const t = (e.text || '').trim();
        if (!t || /^["“']/.test(t) || words(t) > 6 || FIRST.test(t) || /[!?]["”']?$/.test(t)) continue;
        found.push(`${where}: "${t}" (with ${sound.sound})`);
      }
    }
  };
  const inScope = new Set((s.views || []).filter((v) => v.id.startsWith(prefix)).flatMap((v) => v.objects || []));
  for (const o of s.objects || []) {
    if (!inScope.has(o.id)) continue;
    for (const i of o.interactions || []) scan(i.then, `${o.id} ${i.verb}${i.item ? ' ' + i.item : ''}`);
  }
  for (const v of s.views || []) if (v.id.startsWith(prefix)) scan(v.on_enter, `${v.id} on_enter`);
  for (const ev of s.events || []) scan(ev.effects, `event ${ev.id}`);
  for (const p of s.patrols || []) scan(p.on_caught, `patrol ${p.id} on_caught`);
  for (const c of s.combinations || []) scan(c.then, `combination ${(c.items || []).join('+')}`);
  if (!found.length) return [];
  return [`read-out foley: ${found.length} voiced narration line(s) only name the sound playing beside them, a narrator reading the sound effects; drop the line and its clip and let the sound (or a beat's wait) carry it: ${list(found, 6)}`];
}
