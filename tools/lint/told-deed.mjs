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
// Since the Marguerite's round 13 (the designer: "I reach for the top crate… I snatch my glove back" said a body length
// from the crate, facing the camera) a second rule, same opt-in: a reach. A hero line where his hand goes to the thing
// ("I reach for", "I snatch", "I grab", "I pluck") in a Hand or item use on a thing, with no pose, animation of his or
// traverse in the action, said from a stand spot (`walk_to`) farther than REACH units from the thing's box (its
// hotspot; a 1x1 sprite object's point). His hands span from about 60 to 200 units above his feet; the distance is
// from that span at his x to the box. Show the reach (a play_pose with his grab set, the stand spot where its hand
// lands: advkit.anchors.reach_spot), or move the spot.
// Since the Marguerite's round 15 (the critic: "I run the knife round the wax … I fold the silk … and tie it" over a
// still figure, excused by the tin's lid swapping) the verbs take in running a blade round, folding, cracking and
// untying, and a play_animation counts only on a sprite drawn at least SMALL units tall or wide: a few pixels of a lid
// or a latch moving can't show a pair of hands at work.
// Since the Marguerite's round 16 (the panel: "I ease the loose page out of the log" with the paper's sound over a
// still figure) easing, sliding, drawing, pulling, working or teasing a thing out, free or loose is a hand deed too
// ("I pull back", "I slide out of the hatch" have no thing between and stay out).
// Since Blackmarsh's polish round 12 (Dec 27 2026: "I hang off it for a pull-up", "I splash my face", said over him
// standing mid-floor with no sound at all) a third rule, same opt-in: a body deed, the hero's whole body or his face
// at work (hanging off, a pull-up or push-up, splashing, climbing, stretching), in a Hand or item use, with nothing on
// him on the same way through the action. No sound is needed for it: the words alone claim the picture.
import { deep, list } from './util.mjs';

const DEED = /\bI(?:'ll| will| just)? (?:(tap|taps|rap|knock|bang|hammer|strike|swing|pry|prise|prize|lever|wind|crank|lift|heave|yank|wrench|saw|scrape|scrub|tie|ties|untie|unties|knot|push|pack|wedge|throw|fold|folds|crack|cracks)\b|run (?:[\w']+ ){0,4}(?:round|around)\b|(?:ease|slide|draw|pull|work|tease) (?:[\w']+ ){1,4}(?:out|free|loose)\b)/i;
const SHOWN = new Set(['play_pose', 'traverse', 'start_hiding']);
export const SMALL = 30;

/** The drawn size of an object's sprite (frame size x scale, the larger side), or 0 with none. */
function drawn(s, id) {
  const sp = (s.objects || []).find((o) => o.id === id)?.sprite;
  if (!sp) return 0;
  const k = Number(sp.scale) || 1;
  return Math.max((Number(sp.frame_height) || 0) * k, (Number(sp.frame_width) || 0) * k);
}
const REACH_WORDS = /\bI(?:'ll| will| just)? (reach|reaches|snatch|grab|grabs|pluck|take hold)\b/i;
const REACH = 80;
const BODY_WORDS = /\bI(?:'ll| will| just)? (?:hang (?:off|from|on)|dangle|splash|splashes|climb|climbs|clamber|stretch|do (?:a|one|ten|some|my) (?:pull|push|sit|chin)-?ups?)\b/i;
const HAND_LOW = 60, HAND_HIGH = 200;

/** Distance from his hands' span at the stand spot (x, from y - HAND_HIGH to y - HAND_LOW) to the box [x0, y0, x1, y1]. */
export function reachGap(spot, box) {
  const [x0, y0, x1, y1] = box;
  const dx = spot.x < x0 ? x0 - spot.x : spot.x > x1 ? spot.x - x1 : 0;
  const lo = spot.y - HAND_HIGH, hi = spot.y - HAND_LOW;
  const dy = hi < y0 ? y0 - hi : lo > y1 ? lo - y1 : 0;
  return Math.hypot(dx, dy);
}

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
    if (all.some((e) => SHOWN.has(e.type) || (e.type === 'set_character' && e.sprite_set)
      || (e.type === 'play_animation' && drawn(s, e.object) >= SMALL))) return;
    const line = all.find((e) => heroLine(e) && DEED.test(e.text));
    if (line) found.push(`${where}: "${line.text.length > 60 ? line.text.slice(0, 57) + '…' : line.text}"`);
  };
  const inScope = new Set((s.views || []).filter((v) => v.id.startsWith(prefix)).flatMap((v) => v.objects || []));
  const far = [];
  for (const o of s.objects || []) {
    if (!inScope.has(o.id)) continue;
    for (const i of o.interactions || []) scan(i.then, o.id, `${o.id} ${i.verb}${i.item ? ' ' + i.item : ''}`);
    // the reach: from where he stands to the thing
    const spot = o.walk_to && typeof o.walk_to === 'object' ? o.walk_to : null;
    if (!spot || o.id in accepted || !Number.isFinite(spot.x) || !Number.isFinite(spot.y)) continue;
    const p = o.position || {}, sz = o.size || {};
    if (!Number.isFinite(p.x) || !Number.isFinite(p.y)) continue;
    const box = (sz.width || 1) > 1 || (sz.height || 1) > 1 ? [p.x, p.y, p.x + (sz.width || 0), p.y + (sz.height || 0)] : [p.x, p.y, p.x, p.y];
    for (const i of o.interactions || []) {
      if (i.verb !== 'hand' && i.verb !== 'use_item' || i.in_place) continue;
      // only something on him shows his reach (another thing's play_animation, the fish flaring, does not), and only
      // on the same way through the action: a pose in a branch not taken (the second try's death) shows nothing
      const onHim = (e) => ['play_pose', 'traverse', 'start_hiding'].includes(e.type) || (e.type === 'set_character' && e.sprite_set);
      let line = null;
      const visit = (es, shown) => {
        const here = shown || (es || []).some((e) => e && onHim(e));
        for (const e of es || []) {
          if (!e || typeof e !== 'object') continue;
          if (!here && !line && heroLine(e) && REACH_WORDS.test(e.text)) line = e;
          for (const k of ['then', 'else']) if (Array.isArray(e[k])) visit(e[k], here);
          for (const b of e.beats || []) visit(b?.effects, here);
          for (const st of e.steps || []) visit(st?.effects, true);
        }
      };
      visit(i.then, false);
      const gap = line ? reachGap(spot, box) : 0;
      if (line && gap > REACH) far.push(`${o.id} ${i.verb}${i.item ? ' ' + i.item : ''} (${Math.round(gap)} units off): "${line.text.length > 50 ? line.text.slice(0, 47) + '…' : line.text}"`);
    }
  }
  // the body deed: on the same way through a Hand or item use, nothing on him
  const body = [];
  const onHimB = (e) => ['play_pose', 'traverse', 'start_hiding'].includes(e.type) || (e.type === 'set_character' && e.sprite_set);
  for (const o of s.objects || []) {
    if (!inScope.has(o.id) || o.id in accepted) continue;
    for (const i of o.interactions || []) {
      if (i.verb !== 'hand' && i.verb !== 'use_item') continue;
      let line = null;
      const visit = (es, shown) => {
        const here = shown || (es || []).some((e) => e && onHimB(e));
        for (const e of es || []) {
          if (!e || typeof e !== 'object') continue;
          if (!here && !line && heroLine(e) && BODY_WORDS.test(e.text)) line = e;
          for (const k of ['then', 'else']) if (Array.isArray(e[k])) visit(e[k], here);
          for (const b of e.beats || []) visit(b?.effects, here);
          for (const st of e.steps || []) visit(st?.effects, true);
        }
      };
      visit(i.then, false);
      if (line) body.push(`${o.id} ${i.verb}${i.item ? ' ' + i.item : ''}: "${line.text.length > 50 ? line.text.slice(0, 47) + '…' : line.text}"`);
    }
  }
  for (const c of s.combinations || []) scan(c.then, (c.items || []).join('+'), `combination ${(c.items || []).join('+')}`);
  for (const ev of s.events || []) scan(ev.effects, ev.id, `event ${ev.id}`);
  for (const p of s.patrols || []) scan(p.on_caught, p.id, `patrol ${p.id} on_caught`);
  for (const w of s.puzzle_widgets || []) scan(w.on_solve, w.id, `widget ${w.id} on_solve`);
  const out = body.length ? [`body deed told: ${body.length} action(s) where the hero says his body does something (hangs off a thing, splashes his face, climbs) and nothing shows it on him: ${list(body, 6)}. Play it on him (a play_pose with a sprite_set step, where he stands), or accept the object in metadata.lint.told_deed with why`] : [];
  if (far.length) out.push(`reach out of range: ${far.length} action(s) where the hero says his hand goes to a thing from a stand spot more than ${REACH} units from it, and nothing shows the reach: ${list(far, 6)}. Play the reach on him (a play_pose with his grab set, the stand spot where its hand lands), or accept the object in metadata.lint.told_deed with why`);
  if (!found.length) return out;
  return [...out, `told deed: ${found.length} action(s) where the hero says his hands do something and a sound plays it or a thing appears, but nothing shows him doing it (no play_pose, traverse, or play_animation on a sprite at least ${SMALL} units): ${list(found, 6)}. Play it on him (play_pose with a sprite_set step, the sound on the step), or accept one in metadata.lint.told_deed with why`];
}
