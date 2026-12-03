import { describe, it, expect } from 'vitest';
import { capLines, bandCovers, bandTopFraction } from './subtitleBand';

describe('subtitle band', () => {
  it('keeps the newest lines up to the cap', () => {
    expect(capLines(['a', 'b', 'c', 'd'], 2)).toEqual(['c', 'd']);
    expect(capLines(['a', 'b'], 2)).toEqual(['a', 'b']);
    expect(capLines(['a', 'b', 'c'])).toEqual(['a', 'b', 'c']);
    expect(capLines(['a', 'b', 'c'], 0)).toEqual(['a', 'b', 'c']);
  });
  it('finds a figure standing under the band', () => {
    const top = bandTopFraction(2, 16, 540);   // about 0.8 of the picture
    expect(top).toBeGreaterThan(0.7);
    expect(top).toBeLessThan(0.9);
    expect(bandCovers([{ x: 480, y: 700 }], top)).toBe(true);     // feet at the bottom, mid-picture
    expect(bandCovers([{ x: 480, y: 400 }], top)).toBe(false);    // standing higher up
    expect(bandCovers([{ x: 930, y: 700 }], top)).toBe(false);    // beside the band (right edge)
    expect(bandCovers([], top)).toBe(false);
  });
});
