import { describe, expect, it } from 'vitest';
import { cardFitZoom, shouldCelebrate } from './EndScreen';

// the Marguerite's round 19: at 1280x720 the win card ran past the screen (its picture's top cut off, the buttons on
// its inner border); the card is now zoomed to fit the overlay's 96vh
describe('cardFitZoom', () => {
  it('a card that fits is left at its size', () => {
    expect(cardFitZoom(600, 1036)).toBe(1);
  });
  it('a card taller than the screen is zoomed to fit (835 px of card in 691 px at 1280x720)', () => {
    expect(cardFitZoom(835, 720 * 0.96)).toBeCloseTo(0.828, 3);
    expect(cardFitZoom(835, 657 * 0.96)).toBeCloseTo(0.755, 3);
  });
  it('never below its floor (past it the overlay scrolls), and 1 for a card not yet laid out', () => {
    expect(cardFitZoom(2000, 400)).toBe(0.55);
    expect(cardFitZoom(0, 700)).toBe(1);
    expect(cardFitZoom(800, 0)).toBe(1);
  });
});

describe('shouldCelebrate', () => {
  it('wins throw confetti unless the ending says not', () => {
    expect(shouldCelebrate({ won: true })).toBe(true);
    expect(shouldCelebrate({ won: true, celebrate: false })).toBe(false);
    expect(shouldCelebrate({ won: false })).toBe(false);
  });
});
