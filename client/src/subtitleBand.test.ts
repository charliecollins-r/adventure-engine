import { describe, it, expect } from 'vitest';
import { capLines, bandCovers, bandTopFraction, bandAvoids, cornerCovers } from './subtitleBand';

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
  it('keeps clear of pose figures by default, of the hero and patrols only when asked', () => {
    const top = bandTopFraction(1, 16, 540);
    const fish = [{ x: 432, y: 627 }], hero = { x: 480, y: 700 }, patrol = [{ x: 300, y: 690 }];
    expect(bandAvoids(undefined, top, fish, hero, patrol)).toBe(true);          // kneeling at the crack
    expect(bandAvoids(undefined, top, [{ x: 812, y: 510 }], hero)).toBe(false); // sitting up in the chair
    expect(bandAvoids(undefined, top, [], hero, patrol)).toBe(false);           // just walking: only when asked
    expect(bandAvoids(true, top, [], hero)).toBe(true);
    expect(bandAvoids(true, top, [], null, patrol)).toBe(true);
    expect(bandAvoids(false, top, fish, hero, patrol)).toBe(false);
  });

  it('hides the room name while a pose kneels in the bottom-right corner', () => {
    expect(cornerCovers([{ x: 787, y: 704 }])).toBe(true);    // Tilly petting Biscuit on the pouf
    expect(cornerCovers([{ x: 423, y: 627 }])).toBe(false);   // fishing at the crack
    expect(cornerCovers([{ x: 812, y: 510 }])).toBe(false);   // sitting up in the chair
    expect(cornerCovers([])).toBe(false);
  });
});
