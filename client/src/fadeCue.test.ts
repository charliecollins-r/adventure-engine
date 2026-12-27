import { describe, expect, it } from 'vitest';
import { cueShows, fadeStops, holdsBlack, fadeOpacityAt } from './fadeCue';

describe('screen cues over a game that has ended', () => {
  it('a fade to black plays out under the end card; a pulse or shake stops', () => {
    const fade = { fade: { down: 1.2, hold: 3, up: 0.8 } };
    expect(cueShows(fade, false)).toBe(true);
    expect(cueShows(fade, true)).toBe(true);        // the card comes in the black, not over the room popped back
    expect(cueShows({}, false)).toBe(true);
    expect(cueShows({}, true)).toBe(false);
    expect(cueShows(null, false)).toBe(false);
  });
  it('the fade is black from the end of the way down to the end of the hold', () => {
    const s = fadeStops({ down: 1, hold: 2, up: 1 });
    expect(s.total).toBe(4);
    expect(s.a).toBeCloseTo(25);
    expect(s.b).toBeCloseTo(75);
    expect(fadeStops({ down: 0, hold: 0, up: 0 })).toEqual({ total: 0, a: 0, b: 100 });
  });
  it('a game that ends in the black keeps the black under its card (round 25)', () => {
    const f = { down: 1.2, hold: 3, up: 0.8 };
    expect(holdsBlack(f, 1000, 2400)).toEqual({ fadeIn: 0 });            // ended in the hold: black stays
    expect(holdsBlack(f, 1000, 1600)!.fadeIn).toBeCloseTo(0.6);          // ended on the way down: black in 0.6 s more
    expect(holdsBlack(f, 1000, 5300)).toBeNull();                        // already coming back up
    expect(holdsBlack(f, 1000, 900)).toBeNull();                         // ended before the fade began
    expect(holdsBlack(undefined, 1000, 1500)).toBeNull();
  });
});

describe('the fade to black, frame by frame', () => {
  it('goes down, holds its black and comes back up from the time since it began', () => {
    const f = { down: 1, hold: 2, up: 0.5 };
    expect(fadeOpacityAt(f, 0)).toBe(0);
    expect(fadeOpacityAt(f, 500)).toBeCloseTo(0.5);
    expect(fadeOpacityAt(f, 1000)).toBe(1);
    expect(fadeOpacityAt(f, 2999)).toBe(1);
    expect(fadeOpacityAt(f, 3250)).toBeCloseTo(0.5);
    expect(fadeOpacityAt(f, 3500)).toBe(0);
    expect(fadeOpacityAt(f, 9000)).toBe(0);
  });
  it('a fade with no way down starts black', () => {
    expect(fadeOpacityAt({ down: 0, hold: 1, up: 1 }, 0)).toBe(1);
    expect(fadeOpacityAt({ down: 0, hold: 1, up: 1 }, 500)).toBe(1);
  });
});
