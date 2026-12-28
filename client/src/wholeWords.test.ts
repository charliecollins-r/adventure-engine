import { describe, expect, it } from 'vitest';
import { wholeWordPieces } from './wholeWords';

describe('wholeWordPieces: hyphenated words are kept whole on an end card', () => {
  it('marks a word with a hyphen between letters, keeping its punctuation with it', () => {
    expect(wholeWordPieces('"For my best puzzle-solver. The cocoa\'s warm."')).toEqual([
      { text: '"For my best ', whole: false },
      { text: 'puzzle-solver.', whole: true },
      { text: ' The cocoa\'s warm."', whole: false },
    ]);
  });
  it('leaves text with no such word alone, and a dash between spaces is no word', () => {
    expect(wholeWordPieces('Home - at last')).toEqual([{ text: 'Home - at last', whole: false }]);
    expect(wholeWordPieces('')).toEqual([]);
  });
  it('joins back to the same text', () => {
    const t = 'A yo-yo, a well-thumbed Bible and twenty-two stars.';
    expect(wholeWordPieces(t).map((p) => p.text).join('')).toBe(t);
    expect(wholeWordPieces(t).filter((p) => p.whole).map((p) => p.text)).toEqual(['yo-yo,', 'well-thumbed', 'twenty-two']);
  });
});
