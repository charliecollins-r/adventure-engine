// A told deed: the hero says, in the first person, that his hands do something ("I tap the only answer there is",
// "I pry the grating up", "I wind the clock") and the action plays a sound of it, but nothing shows him doing it: no
// play_pose, play_animation, traverse or set_character with a sprite set anywhere in the action. The sound passes for
// the deed and the picture skips the one thing the player did (the Marguerite's climax, round 8: she stood idle
// while her taps played). Show it on him: a play_pose with a `sprite_set` step (his own set, where he stands) or a
// pose object, with the sound on the step. Opt-in (round 8; older games have such lines, voiced, with no frames for
// them): metadata.lint.told_deed turns it on, `true` or {"<object, event or widget id>": "why"} accepting one each.
// Read: object interactions in scope, combinations, events, puzzle widgets' on_solve, patrols' on_caught. A show/hide
// swap of sprites is never counted as showing the deed (whether a swap shows anything at all is the invisible-swap lint).
// Since round 18 of Follow the Water (Dec 22 2026, the builder: "Two turns round the ceiba and a bowline" with the
// rope simply appearing) a show_object counts like a sound: the deed's result appears with nothing showing her make
// it, and a show_object is never counted as showing the deed; tying, pushing and throwing are hand deeds too.
import { deep, list } from './util.mjs';

const DEED = /\bI(?:'ll| will| just)? (tap|taps|rap|knock|bang|hammer|strike|swing|pry|prise|prize|lever|wind|crank|lift|heave|yank|wrench|saw|scrape|scrub|tie|ties|knot|push|pack|wedge|throw)\b/i;
const SHOWN = new Set(['play_pose', 'play_animation', 'traverse', 'start_hiding']);

export function check(s, ctx = {}) {
  const prefix = ctx.prefix || '';
  const hero = String(s.character?.name || '').trim().toLowerCase();
  const opt = s.metadata?.lint?.told_deed;
  if (!opt) return [];
  const accepted = typeof opt === 'object' ? opt : {};
  const found = [];
  const heroLine = (e) => e?.type === 'message' && typeof e.text === 'string'
    && e.style !== 'radio' && e.style !== 'telepathic'
    && (!e.speaker || String(e.speaker).trim().toLowerCase() === hero);
  const scan = (es, id, where) => {
    if (!Array.isArray(es) || id in accepted) return;
    const all = deep(es);
    if (!all.some((e) => e.type === 'play_sound' || e.type === 'show_object'
      || (e.steps || []).some((st) => st?.sound))) return;
    if (all.some((e) => SHOWN.has(e.type) || (e.type === 'set_character' && e.sprite_set))) return;
    const line = all.find((e) => heroLine(e) && DEED.test(e.text));
    if (line) found.push(`${where}: "${line.text.length > 60 ? line.text.slice(0, 57) + '…' : line.text}"`);
  };
  const inScope = new Set((s.views || []).filter((v) => v.id.startsWith(prefix)).flatMap((v) => v.objects || []));
  for (const o of s.objects || []) {
    if (!inScope.has(o.id)) continue;
    for (const i of o.interactions || []) scan(i.then, o.id, `${o.id} ${i.verb}${i.item ? ' ' + i.item : ''}`);
  }
  for (const c of s.combinations || []) scan(c.then, (c.items || []).join('+'), `combination ${(c.items || []).join('+')}`);
  for (const ev of s.events || []) scan(ev.effects, ev.id, `event ${ev.id}`);
  for (const p of s.patrols || []) scan(p.on_caught, p.id, `patrol ${p.id} on_caught`);
  for (const w of s.puzzle_widgets || []) scan(w.on_solve, w.id, `widget ${w.id} on_solve`);
  if (!found.length) return [];
  return [`told deed: ${found.length} action(s) where the hero says his hands do something and a sound plays it or a thing appears, but nothing shows him doing it (no play_pose, play_animation or traverse): ${list(found, 6)}. Play it on him (play_pose with a sprite_set step, the sound on the step), or accept one in metadata.lint.told_deed with why`];
}
