import { describe, expect, it } from 'vitest';
import { clickableBoxes, nudgeSpot, NUDGE_SPOTS } from './nudgePlace';

describe('nudgeSpot', () => {
  it('stays in the middle when nothing clickable is under it', () => {
    expect(nudgeSpot([], 0.06, 0.05, 0.01)).toEqual({ x: 0.5, clear: true });
  });
  it("moves off a hotspot at the top centre (Blackmarsh's caged light)", () => {
    // the Caged Light: 444, 9, 76 x 61 in 960x720 units
    const light = clickableBoxes([{ interactions: [{}], position: { x: 444, y: 9 }, size: { width: 76, height: 61 } }]);
    const spot = nudgeSpot(light, 0.06, 0.05, 0.01);
    expect(spot.clear).toBe(true);
    expect(spot.x).not.toBe(0.5);
    expect(Math.abs(spot.x - 0.5)).toBeGreaterThan(0.03 + (76 / 960) / 2);
  });
  it('takes the spot that covers least, and lets clicks through, when every spot covers something', () => {
    const band = [{ x0: 0, x1: 1, y0: 0, y1: 0.03 }, { x0: 0.6, x1: 0.64, y0: 0, y1: 0.2 }];
    const spot = nudgeSpot(band, 0.06, 0.05, 0.01);
    expect(spot.clear).toBe(false);
    expect(NUDGE_SPOTS).toContain(spot.x);
    expect(spot.x).not.toBe(0.62);
  });
});

describe('clickableBoxes', () => {
  it('skips things with no interactions, pass-through sprites and placeholders', () => {
    const boxes = clickableBoxes([
      { position: { x: 0, y: 0 }, size: { width: 100, height: 100 } },
      { interactions: [{}], position: { x: 0, y: 0 }, size: { width: 2, height: 2 } },
      { interactions: [{}], position: { x: 480, y: 360 }, size: { width: 0, height: 0 }, sprite: { pass_through: true, frame_width: 10, frame_height: 10, scale: 2 } },
    ]);
    expect(boxes).toEqual([]);
  });
  it('reads a sprite as GameView clicks it: bottom centre, its height over 0.75', () => {
    const [b] = clickableBoxes([{ interactions: [{}], position: { x: 480, y: 360 }, size: { width: 0, height: 0 }, sprite: { frame_width: 48, frame_height: 30, scale: 2 } }]);
    expect(b.x0 * 960).toBeCloseTo(432);
    expect(b.x1 * 960).toBeCloseTo(528);
    expect(b.y0 * 720).toBeCloseTo(280);
    expect(b.y1 * 720).toBeCloseTo(360);
  });
});
