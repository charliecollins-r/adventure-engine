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
  it('until stops the effect at a scene time, fade_out easing it down over the seconds before', () => {
    // delay 5: local 2 is scene time 7
    expect(particleRamp({ count: 10, until: 8 }, 2, 7).fade).toBe(1);
    expect(particleRamp({ count: 10, until: 8 }, 3, 8).fade).toBe(0);
    expect(particleRamp({ count: 10, until: 8, fade_out: 2 }, 2, 7).fade).toBe(0.5);
    expect(particleRamp({ count: 10, until: 8, fade_out: 2 }, 4, 9).fade).toBe(0);
    expect(particleRamp({ count: 10, until: 8, fade_out: 2, fade_in: 2 }, 1, 6).fade).toBe(0.5);
  });
});

describe('intro emitters (a particles effect written as a room emitter)', () => {
  it('is told apart from the old motion effect and stepped to the scene clock, the same each run', async () => {
    const { isEmitter, emitterParticles } = await import('./IntroCinematic');
    const legacy = { type: 'particles', motion: 'rise', area: [0, 0, 10, 10], count: 3, color: [1, 1, 1] } as const;
    const e = { type: 'particles', kind: 'drift', count: 6, shape: 'puff', grow: 2, seed: 7 } as const;
    expect(isEmitter(legacy as never)).toBe(false);
    expect(isEmitter(e as never)).toBe(true);
    const a = emitterParticles(e as never, 3, 0, 'back').map((p) => [p.x, p.y, p.size]);
    const replay = emitterParticles(e as never, 1, 0, 'back');      // the clock went back: rebuilt
    expect(replay.length).toBeGreaterThan(0);
    const b = emitterParticles(e as never, 3, 0, 'back').map((p) => [p.x, p.y, p.size]);
    expect(b).toEqual(a);
    expect(emitterParticles(e as never, 3, 0, 'front')).toEqual([]);
  });
});

describe('the caption backing between lines', () => {
  it('holds through a short pause to the next line, not past a long one, a card or the scene end', async () => {
    const { bandHoldsTo, BAND_HOLD_GAP } = await import('./IntroCinematic');
    expect(bandHoldsTo({})).toBe(true);                                   // the default 0.4 s pause
    expect(bandHoldsTo({ pause: BAND_HOLD_GAP })).toBe(true);
    expect(bandHoldsTo({ pause: BAND_HOLD_GAP + 0.1 })).toBe(false);
    expect(bandHoldsTo({ style: 'card' })).toBe(false);
    expect(bandHoldsTo(undefined)).toBe(false);                           // the scene's last line: it fades
  });
});
