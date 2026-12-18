import { describe, expect, it } from 'vitest';
import { particleRamp } from './IntroCinematic';

describe('intro particles ramp-in', () => {
  it('is at full strength at once without fade_in or grow', () => {
    const r = particleRamp({ count: 10 }, 0);
    expect(r.fade).toBe(1);
    expect(r.born(9)).toBe(-Infinity);
  });
  it('fade_in raises the whole effect from nothing over its seconds', () => {
    expect(particleRamp({ count: 10, fade_in: 2 }, 0).fade).toBe(0);
    expect(particleRamp({ count: 10, fade_in: 2 }, 1).fade).toBe(0.5);
    expect(particleRamp({ count: 10, fade_in: 2 }, 5).fade).toBe(1);
  });
  it('grow bears the particles one by one over its seconds', () => {
    const early = particleRamp({ count: 10, grow: 5 }, 1);
    expect(early.born(0)).toBe(0);
    expect(early.born(2)).toBe(1);
    expect(early.born(3)).toBeNull();
    const all = particleRamp({ count: 10, grow: 5 }, 5);
    expect(all.born(9)).toBe(4.5);
  });
});
