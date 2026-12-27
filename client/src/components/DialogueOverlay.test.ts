import { describe, expect, it } from 'vitest';
import { choicesBelow } from './DialogueOverlay';

describe('choicesBelow (the ▾ cue and bottom fade of a long choice list)', () => {
  it('shows while choices lie below the fold and goes once scrolled to the end', () => {
    expect(choicesBelow({ scrollHeight: 400, scrollTop: 0, clientHeight: 300 })).toBe(true);
    expect(choicesBelow({ scrollHeight: 400, scrollTop: 100, clientHeight: 300 })).toBe(false);
    expect(choicesBelow({ scrollHeight: 400, scrollTop: 98.5, clientHeight: 300 })).toBe(false); // fractional scroll
  });
  it('never shows for a list that fits', () => {
    expect(choicesBelow({ scrollHeight: 300, scrollTop: 0, clientHeight: 300 })).toBe(false);
  });
});
