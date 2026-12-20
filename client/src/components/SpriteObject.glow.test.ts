import { describe, expect, it } from 'vitest';
import { glowCss, pixelGlowRings } from './SpriteObject';
import type { SpriteGlow } from '../engine/types';

const lens: SpriteGlow = { color: [255, 214, 140], radius: 13, period: 2.6, brightness: 1.1, low: 0.75 };

describe('sprite.glow in a pixel-art game', () => {
  it('shares the radius out as up to three rings, each a whole number of game pixels thick', () => {
    // 480x270: one game pixel is 2 CSS px; radius 13 is 6.5 game pixels → three rings of two
    const { rings, pad } = pixelGlowRings(lens, 2, 1);
    expect(rings.map((r) => r.reach)).toEqual([4, 8, 12]);
    for (const r of rings) expect(r.reach % 2).toBe(0);
    expect(pad).toBe(14);
    // painted inner over outer, the bands read 0.55, 0.32 and 0.15: falling outward
    const seen = [0, 1, 2].map((i) => 1 - rings.slice(i).reduce((k, r) => k * (1 - r.alpha), 1));
    expect(seen.map((v) => +v.toFixed(2))).toEqual([0.55, 0.32, 0.15]);
  });

  it('keeps a small glow to one ring and a one-pixel ring square', () => {
    const { rings } = pixelGlowRings({ radius: 2 }, 2, 1);
    expect(rings).toEqual([{ reach: 2, cut: 0, alpha: 0.45 }]);
  });

  it('brightens the sprite with no blur when the rings draw the halo; a painted game keeps its drop-shadows', () => {
    expect(glowCss(lens, undefined, 1, true).css).not.toContain('drop-shadow');
    expect(glowCss(lens, undefined, 1, true).css).toContain('brightness(1.100)');
    expect(glowCss(lens, undefined, 1).css).toContain('drop-shadow');
  });

  it('never writes a value from the JSON into the page unchecked', () => {
    const bad = { color: ['red;}</style><script>', 0, 0], radius: 'x', brightness: 'y' } as unknown as SpriteGlow;
    const { css } = glowCss(bad, undefined, 1);
    expect(css).not.toMatch(/script|NaN/);
    expect(pixelGlowRings(bad, 2, 1).rings.every((r) => Number.isFinite(r.reach) && Number.isFinite(r.alpha))).toBe(true);
  });
});
