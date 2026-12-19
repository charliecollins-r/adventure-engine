// A face the player must recognise has to be big enough to read. A sprite drawn as a character's face (its object id
// or name has the word "face": `kroll_face`, `face_dunleavy`) that is under about 24 units tall or wide on the
// 960x720 stage (frame size x scale) is a few pixels of skin at full screen: the guards at Blackmarsh's door slit
// couldn't be told apart. That is fine when every line the character speaks carries a portrait (who it is goes in the
// portrait, the way Sierra did it); otherwise warn: add a portrait to their lines, or a close-up. The character is the
// object's name (or its id without "face"), matched as a word in each line's speaker ("Kroll" speaks as "Sgt. Kroll").
// Warnings only. ART_GUIDE → Pixel-Art Games (a face seen through a slit); ADVENTURE_SCHEMA → Portraits.
import { speakerLines } from './speaker-portraits.mjs';

export const MIN_FACE = 24;
const isFace = (x) => typeof x === 'string' && /(^|[^a-z])face([^a-z]|$)/i.test(x);
const esc = (x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

/** The sprite's size on the 960x720 stage. */
function stageSize(sp) {
  const w = Number(sp.frame_width), h = Number(sp.frame_height), k = Number(sp.scale ?? 1);
  return Number.isFinite(w) && Number.isFinite(h) && w > 0 && h > 0 ? { w: w * k, h: h * k } : null;
}

export function check(s, { prefix = '' } = {}) {
  const inScope = new Set((s.views || []).filter((v) => !prefix || v.id.startsWith(prefix)).flatMap((v) => v.objects || []));
  const { lines } = speakerLines(s);
  const out = [];
  for (const o of s.objects || []) {
    if (!o.sprite || !inScope.has(o.id) || !(isFace(o.id) || isFace(o.name))) continue;
    const size = stageSize(o.sprite);
    if (!size || Math.min(size.w, size.h) >= MIN_FACE) continue;
    const who = (isFace(o.name) ? '' : o.name) || o.id.replace(/(^|_)face(_|$)/i, '$1').replace(/^_|_$/g, '');
    const re = new RegExp(`(?<![A-Za-z0-9])${esc(who)}(?![A-Za-z0-9])`, 'i');
    const theirs = [...lines].filter(([sp]) => re.test(sp));
    const bare = theirs.reduce((n, [, r]) => n + r.without, 0);
    if (theirs.length && !bare) continue;   // every line of theirs has a portrait: the portrait says who it is
    const why = theirs.length ? `${bare} of their lines have no portrait` : 'no line of theirs has a portrait';
    out.push(`face size: ${o.id} (${who}) is a face ${Math.round(size.w)}x${Math.round(size.h)} units on the 960x720 stage, under about ${MIN_FACE}, and ${why}: the player can't tell who it is. Give every line of theirs a portrait, or show the face in a close-up (ART_GUIDE → Pixel-Art Games: a face through a slit)`);
  }
  return out;
}
