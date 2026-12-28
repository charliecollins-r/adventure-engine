/**
 * End cards keep hyphenated words whole (Tilly's win card at 1280 wide, panel Dec 27 2026: "puzzle-" at the end of
 * one line and "solver" on the next). A browser may break after any hard hyphen, so a word with a hyphen between
 * letters is marked to be set without a break inside it; the rest of the text wraps at its spaces as usual.
 *
 * Pure: the text in, its pieces out (plain strings; the card renders each as text, never as HTML).
 */
export interface WordPiece { text: string; whole: boolean }

export function wholeWordPieces(text: string): WordPiece[] {
  const out: WordPiece[] = [];
  // a run of non-space characters holding a hyphen between two letters or digits ("puzzle-solver", "Yo-Yo,")
  const re = /\S*[\p{L}\p{N}][-\u2010][\p{L}\p{N}]\S*/gu;
  let at = 0;
  for (const m of text.matchAll(re)) {
    const i = m.index ?? 0;
    if (i > at) out.push({ text: text.slice(at, i), whole: false });
    out.push({ text: m[0], whole: true });
    at = i + m[0].length;
  }
  if (at < text.length) out.push({ text: text.slice(at), whole: false });
  return out;
}
