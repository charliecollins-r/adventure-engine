import { describe, expect, it } from 'vitest';
import { cueShows, fadeStops } from './fadeCue';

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
});
