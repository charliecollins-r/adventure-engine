// Item promises: a thing whose own Look, Hand or Move says it wants an item ("I'd have to cut my way through", "That's
// a job for the machete", "It needs a spark") while using that item on it gets no answer of its own, only the item's
// or the room's catch-all ("Save the edge for something in my way."): the game tells the player to do the very thing it
// then refuses (Follow the Water's first-room panel, round 3: the lane strip under the fallen tops). The fix is a
// use_item for the item on that thing (the deed itself, or the thing it lies under: an `in_place` copy behind a walk).
//
// A promise is a sentence with a need phrase ("I'd have to", "I'd need", "needs a", "a job for the", "would open it",
// "not bare-handed") that names the item (a word of its id or name) or a verb tied to it: cut/chop/hack for a blade
// (machete, knife, axe, saw…), light/burn/spark for a flame (lighter, matches, torch…), dig for a spade, pry for a bar.
// `metadata.lint.item_promise.verbs` adds verbs per item ({"machete": ["clear", "slash"]}); `allow` lists object ids or
// "object+item" pairs to leave out. Advisory ("item promise advisory"): printed, never failing --strict, unless
// `metadata.lint.accept` names it. Alone: node tools/lint/item-promise.mjs <adventure.json>
import { deep } from './util.mjs';

const NEED = /\b(?:I'd|I would|I'll|I will|I'?m going to) (?:have to|need|want)\b|\bneeds? (?:a|an|the|my|some)\b|\b(?:a )?job for (?:a|an|the|my)\b|\bwould (?:open|cut|clear|light|free|split) (?:it|them|that)\b|\bnot bare-?handed\b|\bwith (?:a|an|the|my) [\w-]+,? I (?:could|can)\b/i;
const FAMILIES = [
  { item: /machete|knife|axe|hatchet|saw|blade|cutlass|shears|scissors|sickle|scythe|cleaver/, verbs: /\b(?:cut|cutting|chop|chopping|hack|slash|strokes?)\b/i },
  { item: /lighter|match|torch|flint|candle|lamp|tinderbox/, verbs: /\b(?:light|burn|spark|sparks|ignite|flame)\b/i },
  { item: /shovel|spade|trowel/, verbs: /\bdig\b/i },
  { item: /crowbar|pry|lever|bar\b/, verbs: /\b(?:pry|prise|prize|lever)\b/i },
];
const STOP = new Set(['the', 'a', 'an', 'of', 'my', 'old', 'new', 'small', 'big', 'piece', 'bit', 'some']);

function sentences(text) {
  return String(text || '').split(/(?<=[.!?])\s+/).filter(Boolean);
}

/** Does a sentence name this item, by a word of its own or a verb of its family (or the adventure's own verbs)? */
function names(sentence, item, extra) {
  const lower = sentence.toLowerCase();
  const own = `${item.id} ${item.name || ''}`.toLowerCase().split(/[^a-z]+/).filter((w) => w.length > 2 && !STOP.has(w));
  if (own.some((w) => new RegExp(`\\b${w}s?\\b`).test(lower))) return true;
  const key = `${item.id} ${item.name || ''}`.toLowerCase();
  if (FAMILIES.some((f) => f.item.test(key) && f.verbs.test(sentence))) return true;
  return (extra[item.id] || []).some((v) => new RegExp(`\\b${v}\\b`, 'i').test(sentence));
}

export function promises(s, { prefix = '' } = {}) {
  const cfg = typeof s.metadata?.lint?.item_promise === 'object' ? s.metadata.lint.item_promise : {};
  const extra = cfg.verbs || {};
  const allow = new Set(cfg.allow || []);
  const inScope = new Set((s.views || []).filter((v) => !prefix || v.id.startsWith(prefix)).flatMap((v) => v.objects || []));
  const out = [];
  for (const o of s.objects || []) {
    if (!inScope.has(o.id) || allow.has(o.id)) continue;
    const used = new Set((o.interactions || []).filter((it) => it.verb === 'use_item').map((it) => it.item));
    for (const it of o.interactions || []) {
      if (!['look', 'hand', 'move', 'take'].includes(it.verb)) continue;
      const lines = deep(Array.isArray(it.then) ? it.then : [it.then]).filter((e) => e.type === 'message').map((e) => e.text);
      for (const line of lines) for (const sen of sentences(line)) {
        const m = NEED.exec(sen);
        if (!m) continue;
        // what is needed: the words from the need phrase to the end of its clause (", and I've got a dozen" is not it)
        const wants = sen.slice(m.index).split(/[,;:]| and | but /)[0] + (/would|bare/i.test(m[0]) ? ` ${sen.slice(0, m.index)}` : '');
        for (const item of s.items || []) {
          if (used.has(item.id) || allow.has(`${o.id}+${item.id}`) || !names(wants, item, extra)) continue;
          out.push({ object: o.id, verb: it.verb, item: item.id, sentence: sen });
          used.add(item.id);   // once per thing and item
        }
      }
    }
  }
  return out;
}

export function check(s, ctx = {}) {
  const p = promises(s, ctx);
  return p.length ? [`item promise advisory: ${p.length} thing(s) whose own words ask for an item that has no use_item on them (only a catch-all answers it: give the thing a use_item for it, or list it in metadata.lint.item_promise.allow): ${p.slice(0, 6).map((x) => `${x.object} [${x.verb}] "${x.sentence}" → ${x.item}`).join('; ')}${p.length > 6 ? `; … ${p.length - 6} more` : ''}`] : [];
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const { readFileSync } = await import('fs');
  const s = JSON.parse(readFileSync(process.argv[2], 'utf8'));
  const p = promises(s);
  for (const x of p) console.log(`${x.object} [${x.verb}] → ${x.item}: ${x.sentence}`);
  console.log(`${p.length} item promise(s)`);
}
