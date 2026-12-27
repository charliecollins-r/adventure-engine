import { describe, expect, it } from 'vitest';
import type { LightSource } from './types';
import { boxClipPath, circleReachesBox, flickerAt, lightCanReach, lightingForBox, maskBox } from './foregroundLight';

const light = (o: Partial<LightSource>): LightSource =>
  ({ x: 0.5, y: 0.5, radius: 0.1, color: [255, 200, 120], alpha: 0.3, pulse_speed: 0.2, pulse_amount: 0.1, ...o }) as LightSource;

describe('maskBox', () => {
  it('maps 960x720 world units to whole canvas px, rounded outward', () => {
    expect(maskBox([[100, 100], [201, 100], [150, 301]], 960, 540)).toEqual({ x: 100, y: 75, w: 101, h: 151 });
  });
  it('clamps to the canvas and drops a box with no pixels', () => {
    expect(maskBox([[-50, -50], [1000, -50], [1000, 800]], 960, 540)).toEqual({ x: 0, y: 0, w: 960, h: 540 });
    expect(maskBox([[-50, 10], [-10, 10], [-20, 50]], 960, 540)).toBeNull();
  });
});

describe('boxClipPath', () => {
  it('puts the polygon in percent of its box', () => {
    const poly: [number, number][] = [[0, 0], [960, 0], [960, 720]];
    expect(boxClipPath(poly, { x: 0, y: 0, w: 960, h: 540 }, 960, 540))
      .toBe('polygon(0.000% 0.000%, 100.000% 0.000%, 100.000% 100.000%)');
    expect(boxClipPath([[480, 360]], { x: 400, y: 200, w: 160, h: 140 }, 960, 540)).toBe('polygon(50.000% 50.000%)');
  });
});

describe('which lights reach a mask', () => {
  const box = { x: 700, y: 300, w: 100, h: 100 };
  it('a circle touching the box reaches it; one short of it does not', () => {
    expect(circleReachesBox(650, 350, 50, box)).toBe(true);
    expect(circleReachesBox(649, 350, 50, box)).toBe(false);
    expect(circleReachesBox(750, 350, 1, box)).toBe(true); // inside
  });
  it('a fixed light counts at its largest pulse (radius × 1.08)', () => {
    // centre (480, 350); radius 0.2 × 960 = 192, × 1.08 = 207.4 → reaches x 687.4, short of 700
    expect(lightCanReach(light({ x: 0.5, y: 350 / 540, radius: 0.2 }), box, 960, 540)).toBe(false);
    // radius 0.22 × 960 × 1.08 = 228 → reaches x 708
    expect(lightCanReach(light({ x: 0.5, y: 350 / 540, radius: 0.22 }), box, 960, 540)).toBe(true);
  });
  it('a light that follows the hero may reach any mask', () => {
    expect(lightCanReach(light({ follow: 'hero', x: 0, y: -0.1, radius: 0.01 }), box, 960, 540)).toBe(true);
  });
  it('keeps only the lights that reach, the same object when all do, null when none', () => {
    const near = light({ x: 750 / 960, y: 350 / 540 });
    const far = light({ x: 0.05, y: 0.05, radius: 0.05 });
    const room = { lights: [near, far], flicker: true, blend: 'screen' as const };
    expect(lightingForBox(room, box, 960, 540)).toEqual({ lights: [near], flicker: true, blend: 'screen' });
    const all = { lights: [near] };
    expect(lightingForBox(all, box, 960, 540)).toBe(all);
    expect(lightingForBox({ lights: [far] }, box, 960, 540)).toBeNull();
    expect(lightingForBox(undefined, box, 960, 540)).toBeNull();
  });
});

describe('flickerAt', () => {
  it('is a function of time alone, between 0.84 and 1', () => {
    expect(flickerAt(1.234)).toBe(flickerAt(1.234));
    for (let t = 0; t < 10; t += 0.37) {
      expect(flickerAt(t)).toBeGreaterThanOrEqual(0.84);
      expect(flickerAt(t)).toBeLessThanOrEqual(1);
    }
  });
});
