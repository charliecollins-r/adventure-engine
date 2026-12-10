import { describe, it, expect } from 'vitest';
import { portraitSide, sideOf } from './components/DialogueOverlay';

describe('a conversation keeps off the hero', () => {
  it('moves the box away from him', () => {
    expect(sideOf({ x: 0.25, y: 0.8 })).toBe('right');
    expect(sideOf({ x: 0.75, y: 0.8 })).toBe('left');
    expect(sideOf({ x: 0.5, y: 0.8 })).toBe('centre');
  });
  it("puts the speaker's portrait on the box's outer side, never back over him", () => {
    expect(portraitSide('left', { x: 0.25, y: 0.8 })).toBe('right');   // box right, face at its right
    expect(portraitSide('right', { x: 0.75, y: 0.8 })).toBe('left');
    expect(portraitSide('right', { x: 0.5, y: 0.8 })).toBe('right');   // centred: the author's side
    expect(portraitSide(undefined, null)).toBe('left');
  });
});
