// A silent sound: a line says a sound happens ("It rings faintly", "BONNNG", "the hatch clangs shut", "a hiss") and
// the action that says it plays nothing: no play_sound, no pose step's `sound`, no sound on a set_view or game_over
// anywhere in it. The words promise the player's ears something the speakers never give (the Marguerite's funnel,
// round 10: "It rings faintly" over silence). Play the sound beside the line, or say something that isn't a sound.
// Opt-in (most older games have a few such lines): metadata.lint.sound_words turns it on, `true` or
// {"<object, event or widget id>": "why"} accepting one each. Read: object interactions in scope, combinations,
// events and puzzle widgets' on_solve. A line said over a sound the room already loops (its ambient bed) still counts:
// the action itself is silent.
import { deep, list } from './util.mjs';

export const SOUND = /\b(rings|ringing|rang|clang|clangs|clanged|clank|clanks|clunk|clunks|creak|creaks|creaking|hiss|hisses|hissing|thud|thuds|thump|thumps|splash|splashes|chime|chimes|whistles|whistling|boom|booms|bangs|banged|crackles|rattles|rattling|squeal|squeals|shriek|shrieks|shrieked|bo+n+g+|cla+ng+|do+ng+)\b/i;

// "It doesn't even creak", "something that rings": a sound denied or wished for, not heard
const NOT_HEARD = /(?:n['’]t|\bnot|\bnever|\bno|\bthat|\bwhich|\bto)\s+(?:even\s+)?$/i;
export function saysSound(text) {
  const re = new RegExp(SOUND.source, 'gi');
  for (let m; (m = re.exec(text));) if (!NOT_HEARD.test(text.slice(Math.max(0, m.index - 16), m.index))) return true;
  return false;
}

export function check(s, ctx = {}) {
  const prefix = ctx.prefix || '';
  const opt = s.metadata?.lint?.sound_words;
  if (!opt) return [];
  const accepted = typeof opt === 'object' ? opt : {};
  const found = [];
  const sounds = (all) => all.some((e) => e.type === 'play_sound' || (typeof e.sound === 'string' && e.sound)
    || (e.steps || []).some((st) => st?.sound));
  const scan = (es, id, where) => {
    if (!Array.isArray(es) || id in accepted) return;
    const all = deep(es);
    if (sounds(all)) return;
    const line = all.find((e) => e?.type === 'message' && typeof e.text === 'string' && e.style !== 'radio'
      && saysSound(e.text));
    if (line) found.push(`${where}: "${line.text.length > 60 ? line.text.slice(0, 57) + '…' : line.text}"`);
  };
  const inScope = new Set((s.views || []).filter((v) => v.id.startsWith(prefix)).flatMap((v) => v.objects || []));
  for (const o of s.objects || []) {
    if (!inScope.has(o.id)) continue;
    for (const i of o.interactions || []) {
      if (i.verb === 'look') continue;   // a Look describes; it may name a sound the thing makes when struck
      scan(i.then, o.id, `${o.id} ${i.verb}${i.item ? ' ' + i.item : ''}`);
    }
  }
  for (const c of s.combinations || []) scan(c.then, (c.items || []).join('+'), `combination ${(c.items || []).join('+')}`);
  for (const ev of s.events || []) scan(ev.effects, ev.id, `event ${ev.id}`);
  for (const w of s.puzzle_widgets || []) scan(w.on_solve, w.id, `widget ${w.id} on_solve`);
  if (!found.length) return [];
  return [`silent sound: ${found.length} action(s) whose line says a sound happens and plays none: ${list(found, 6)}. Play it beside the line (play_sound, or a pose step's sound), or accept one in metadata.lint.sound_words with why`];
}
