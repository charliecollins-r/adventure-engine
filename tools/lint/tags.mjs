// Tags: metadata.tags show as small chips on the adventure card (AdventureCard.tsx) and become Steam Workshop tags
// (docs/STEAM_WORKSHOP.md), so they must stay short and few. Warns on a tag that isn't a non-empty string, one whose
// words run over MAX_LEN characters (the family prefix doesn't count), a tag given twice (ignoring case and spaces),
// more than MAX_TAGS tags, and an unknown family prefix ("theme:", "feature:", "style:" are the families; a plain tag
// with no prefix is fine).
// SCENARIO_SCHEMA → Metadata → Tags.

export const MAX_LEN = 24;
export const MAX_TAGS = 10;
export const FAMILIES = ['theme', 'feature', 'style'];

/** "theme: prison break" → { family: "theme", text: "prison break" }; a plain tag → { family: null, text }. */
export function parseTag(tag) {
  const m = /^\s*([a-z]+)\s*:\s*(.+?)\s*$/i.exec(String(tag));
  return m ? { family: m[1].toLowerCase(), text: m[2] } : { family: null, text: String(tag).trim() };
}

export function check(s) {
  const tags = s?.metadata?.tags;
  if (tags == null) return [];
  if (!Array.isArray(tags)) return ['tags: metadata.tags must be a list of short strings'];
  const out = [];
  if (tags.length > MAX_TAGS) out.push(`tags: ${tags.length} tags, more than ${MAX_TAGS} (the card shows about four; keep the ones that make this adventure distinct)`);
  const seen = new Set();
  for (const t of tags) {
    if (typeof t !== 'string' || !t.trim()) { out.push(`tags: ${JSON.stringify(t)} is not a non-empty string`); continue; }
    const { family, text } = parseTag(t);
    if (text.length > MAX_LEN) out.push(`tags: "${t}" is ${text.length} characters, over ${MAX_LEN} (not counting its family prefix: a tag is a chip on the card, a few words)`);
    if (family && !FAMILIES.includes(family)) out.push(`tags: "${t}" has an unknown family "${family}:" (use ${FAMILIES.map((f) => `"${f}:"`).join(', ')} or no prefix)`);
    const key = `${family ?? ''}:${text.toLowerCase().replace(/\s+/g, ' ')}`;
    if (seen.has(key)) out.push(`tags: "${t}" is given twice`);
    seen.add(key);
  }
  return out;
}
