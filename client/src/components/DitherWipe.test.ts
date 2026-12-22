import { describe, expect, it } from 'vitest';
import { covered, WIPE_W, WIPE_H, BAYER8 } from './DitherWipe';

const coverage = (p: number) => {
  let n = 0;
  for (let y = 0; y < WIPE_H; y++) for (let x = 0; x < WIPE_W; x++) if (covered(x, y, p)) n++;
  return n / (WIPE_W * WIPE_H);
};

describe('DitherWipe', () => {
  it('uses every Bayer 8x8 threshold once', () => {
    expect([...BAYER8].sort((a, b) => a - b)).toEqual(Array.from({ length: 64 }, (_, i) => i));
  });
  it('is clear at 0, covered at 1, and fills steadily in between', () => {
    expect(coverage(0)).toBe(0);
    expect(coverage(1)).toBe(1);
    let last = 0;
    for (let p = 0.1; p < 1; p += 0.1) { const c = coverage(p); expect(c).toBeGreaterThanOrEqual(last); last = c; }
    expect(coverage(0.5)).toBeGreaterThan(0.25);
    expect(coverage(0.5)).toBeLessThan(0.85);
  });
  it('sweeps from the top left: the left edge covers before the right', () => {
    const col = (x: number) => { let n = 0; for (let y = 0; y < WIPE_H; y++) if (covered(x, y, 0.4)) n++; return n; };
    expect(col(8)).toBeGreaterThan(col(470));
  });
});
