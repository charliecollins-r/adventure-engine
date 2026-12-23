/**
 * The words co-op prints for a thing or an item on another player's cursor tag and suggestion pill. The wire carries
 * ids only (protocol.ts); each screen turns them into words here, locally, so the labels read as the hover name does
 * (`hoverName` in engine/hotspotReveal.ts): the thing's or item's `name` as the author wrote it, or the author's own
 * `name_in_line` when there is one. Never the lower-cased name (a "Bartholomew" read as "bartholomew") and never a
 * raw id: a thing with no name falls back to its id made readable ("toy_chest" → "Toy chest").
 */

/** An id made readable: underscores and hyphens to spaces, the first letter capitalised ("bartholomew" → "Bartholomew"). */
export function prettyId(id: string): string {
  const words = id.replace(/[_-]+/g, ' ').replace(/\s+/g, ' ').trim();
  return words ? words[0].toUpperCase() + words.slice(1) : '';
}

/** The label for a named thing or item: its `name_in_line`, else its name as written, else its id made readable. */
export function displayName(id: string, named?: { name?: string; name_in_line?: string } | null): string {
  const own = named?.name_in_line?.trim();
  if (own) return own;
  const name = named?.name?.trim();
  return name || prettyId(id);
}

/** The words on a cursor tag. While that player's suggestion pill is up it already says what they mean, so the tag
 *  keeps only their name: one label at a time. */
export function cursorTagText(name: string, doing: string, suggesting: boolean): string {
  return !suggesting && doing ? `${name} · ${doing}` : name;
}
