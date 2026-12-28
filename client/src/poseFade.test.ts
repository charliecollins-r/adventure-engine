import { describe, expect, it } from 'vitest';
import { heroPoseFade, lastFrameOf, poseFadeInDelay, poseFadeRunning } from './poseFade';

describe('pose fades: one figure at a time', () => {
  it('the pose waits until the hero has faded out', () => {
    expect(poseFadeInDelay(1350, 1000)).toBeCloseTo(0.35);
    expect(poseFadeInDelay(900, 1000)).toBe(0);
  });
  it('the hero fades out over the pose fade', () => {
    expect(heroPoseFade('out', 1000, 1000, 400)).toBe(1);
    expect(heroPoseFade('out', 1200, 1000, 400)).toBeCloseTo(0.5);
    expect(heroPoseFade('out', 1400, 1000, 400)).toBeUndefined();
  });
  it('the hero stays gone while the pose fades out, then fades in', () => {
    expect(heroPoseFade('in', 1000, 1000, 400, 400)).toBe(0);
    expect(heroPoseFade('in', 1390, 1000, 400, 400)).toBe(0);
    expect(heroPoseFade('in', 1600, 1000, 400, 400)).toBeCloseTo(0.5);
    expect(heroPoseFade('in', 1800, 1000, 400, 400)).toBeUndefined();
    expect(poseFadeRunning('in', 1700, 1000, 400, 400)).toBe(true);
    expect(poseFadeRunning('in', 1800, 1000, 400, 400)).toBe(false);
  });
  it('never two figures at full: the sum of the opacities never passes 1 on the way out', () => {
    // hero out over 350 ms from 0, pose in over 350 ms after a 350 ms wait
    for (let t = 0; t <= 800; t += 10) {
      const hero = heroPoseFade('out', t, 0, 350) ?? (t >= 350 ? 0 : 1);
      const d = poseFadeInDelay(350, 0) * 1000;
      const pose = Math.max(0, Math.min(1, (t - d) / 350));
      expect(hero + pose).toBeLessThanOrEqual(1.0001);
    }
  });
  it('no fade without a kind or a length', () => {
    expect(heroPoseFade(null, 0, 0, 400)).toBeUndefined();
    expect(heroPoseFade('out', 0, 0, 0)).toBeUndefined();
  });
});

describe('lastFrameOf: a one-shot fades out where it stopped', () => {
  it('is the last column, or the sequence\'s last step', () => {
    expect(lastFrameOf({ columns: 4 })).toBe(3);
    expect(lastFrameOf({ columns: 6, sequence: [0, 2, 1] })).toBe(1);
  });
});
