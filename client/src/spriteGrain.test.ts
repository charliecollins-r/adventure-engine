import { describe, expect, it } from 'vitest';
import { grainOf, withGrain, GRAIN_URL } from './spriteGrain';

describe('sprite_grain', () => {
  it('the view overrides the game; 0 or unset is off; never in a pixel-art game', () => {
    expect(grainOf({})).toBeNull();
    expect(grainOf({ sprite_grain: 0.35 })).toEqual({ amount: 0.35, scale: 1.5 });
    expect(grainOf({ sprite_grain: { amount: 0.4, scale: 2 } })).toEqual({ amount: 0.4, scale: 2 });
    expect(grainOf({ sprite_grain: 0.35 }, { sprite_grain: 0 })).toBeNull();
    expect(grainOf({}, { sprite_grain: 0.2 })).toEqual({ amount: 0.2, scale: 1.5 });
    expect(grainOf({ sprite_grain: 0.35, pixel_art: { width: 480 } })).toBeNull();
  });
  it('adds the grain after the room light; "none" keeps a sprite as painted', () => {
    expect(withGrain(undefined, true)).toBe(GRAIN_URL);
    expect(withGrain('brightness(0.5)', true)).toBe(`brightness(0.5) ${GRAIN_URL}`);
    expect(withGrain('brightness(0.5)', false)).toBe('brightness(0.5)');
    expect(withGrain('none', true)).toBeUndefined();
    expect(withGrain(undefined, false)).toBeUndefined();
  });
});
