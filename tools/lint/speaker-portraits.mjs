// Who is talking must be readable at a glance. In a game that shows portraits, every person who speaks gets one: a
// character who speaks with a portrait on some lines and none on others, or who never has one while the others do
// (a bookie talking through a door slit, a face a few pixels wide), leaves the player guessing who said it. A line's
// speaker is its `speaker`, else its portrait's `name`. The hero, a voice on a tannoy or a narrator may speak without
// one by design: name them in metadata.lint.no_portrait (e.g. ["Gus"]). A speaker's setting.speakers portrait counts.
// Warnings only.
import { deep } from './util.mjs';

/** Every speaker's lines: { lines: Map(speaker -> { with, without, where }), anyPortrait }. */
export function speakerLines(s) {
  const lines = new Map();   // speaker -> { with, without, where }
  let anyPortrait = !!Object.values(s.setting?.speakers || {}).some((d) => d?.portrait || d?.variants?.length);
  // setting.speakers: a line with a speaker and no portrait of its own is framed with the speaker's
  const framed = (e) => !!e.portrait || !!(e.speaker && (s.setting?.speakers?.[e.speaker]?.portrait || s.setting?.speakers?.[e.speaker]?.variants?.length));
  const visit = (list, where) => {
    for (const e of deep(list)) {
      if (e.type !== 'message') continue;
      if (e.portrait) anyPortrait = true;
      const who = e.speaker || (typeof e.portrait === 'object' ? e.portrait?.name : null);
      if (!who) continue;
      const r = lines.get(who) || lines.set(who, { with: 0, without: 0, where: [] }).get(who);
      if (framed(e)) r.with++; else { r.without++; if (r.where.length < 3) r.where.push(where); }
    }
  };
  for (const o of s.objects || []) for (const it of o.interactions || []) visit(it.then, `${o.id} › ${it.verb}`);
  for (const it of s.items || []) for (const x of it.examine || []) visit(x.then, `${it.id} › examine`);
  for (const ev of s.events || []) visit(ev.effects, `event ${ev.id}`);
  for (const v of s.views || []) visit(v.on_enter, `${v.id} › on_enter`);
  for (const ph of s.phases || []) visit(ph.on_enter, `phase ${ph.id}`);
  for (const p of s.patrols || []) visit(p.on_caught, `patrol ${p.id}`);
  return { lines, anyPortrait };
}

export function check(s) {
  const { lines, anyPortrait } = speakerLines(s);
  if (!anyPortrait) return [];
  const exempt = new Set(s.metadata?.lint?.no_portrait || []);
  const withOne = [...lines].filter(([, r]) => r.with > 0).map(([n]) => n);
  const out = [];
  for (const [who, r] of lines) {
    if (exempt.has(who) || !r.without) continue;
    if (r.with) out.push(`portraits: ${who} speaks ${r.without} of ${r.with + r.without} lines with no portrait (${r.where.join('; ')}): give every line of theirs the same portrait, so the player always sees who is talking`);
    else out.push(`portraits: ${who} speaks ${r.without} line(s) with no portrait while ${withOne.slice(0, 3).join(', ')}${withOne.length > 3 ? ' and others' : ''} have one (${r.where.join('; ')}): add a portrait, or list ${JSON.stringify(who)} in metadata.lint.no_portrait if they speak unseen by design (the hero, a tannoy)`);
  }
  return out;
}
