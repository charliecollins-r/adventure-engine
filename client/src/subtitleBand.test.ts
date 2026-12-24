import { describe, it, expect } from 'vitest';
import { capLines, bandCovers, bandTopFraction, bandAvoids, cornerCovers, portraitPlace, stickySide, wrappedLineCount } from './subtitleBand';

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

describe('a speaker portrait beside the line', () => {
  // Gus at the yard gate: low on the left, the portrait's own side (left) would cover him
  const gusLeft = { x0: 0.2, x1: 0.3, y0: 0.55, y1: 0.95 };
  it('goes to the side away from the hero', () => {
    expect(portraitPlace(gusLeft, 'left')).toEqual({ side: 'right', top: false });
    expect(portraitPlace({ x0: 0.7, x1: 0.8, y0: 0.55, y1: 0.95 }, 'right')).toEqual({ side: 'left', top: false });
  });
  it("keeps the author's side when nobody is drawn, or the hero is clear of it", () => {
    expect(portraitPlace(null, 'right')).toEqual({ side: 'right', top: false });
    expect(portraitPlace({ x0: 0.45, x1: 0.55, y0: 0.2, y1: 0.5 }, 'left')).toEqual({ side: 'left', top: false });
  });
  it('goes up with the line when he is low and wide enough to be under either side', () => {
    const wide = { x0: 0.25, x1: 0.75, y0: 0.6, y1: 0.98 };   // a pose lying across the floor
    expect(portraitPlace(wide, 'left')).toEqual({ side: 'left', top: true });
  });
  it('picks the clear side when the line is already up', () => {
    const highLeft = { x0: 0.2, x1: 0.3, y0: 0.05, y1: 0.4 };
    expect(portraitPlace(highLeft, 'left', true)).toEqual({ side: 'right', top: true });
  });
});

describe('wrappedLineCount', () => {
  it('counts a long line as the lines it wraps to, a short one as one', () => {
    // a panel 400 px wide, 16 px letters: 50 characters a line
    expect(wrappedLineCount(['Short.'], 400, 16)).toBe(1);
    expect(wrappedLineCount(['x'.repeat(50)], 400, 16)).toBe(1);
    expect(wrappedLineCount(['x'.repeat(51)], 400, 16)).toBe(2);
    expect(wrappedLineCount(['x'.repeat(130), 'Two.'], 400, 16)).toBe(4);
    expect(wrappedLineCount([''], 400, 16)).toBe(1);
  });

  it('moves the band off a hero whose feet a wrapped line covers', () => {
    // one line's band leaves feet at 0.86 clear; the same words wrapped to three lines cover them
    const hero = { x: 480, y: 0.86 * 720 };
    const one = bandTopFraction(1, 16, 540);
    const three = bandTopFraction(wrappedLineCount(['x'.repeat(140)], 400, 16), 16, 540);
    expect(bandAvoids(true, one, [], hero)).toBe(false);
    expect(bandAvoids(true, three, [], hero)).toBe(true);
  });
});


describe('stickySide', () => {
  it('keeps a line on the side it was first shown, until the line changes', () => {
    let side = stickySide(null, 'I swing the hammer.', true);
    expect(side.top).toBe(true);
    side = stickySide(side, 'I swing the hammer.', false);   // the pose under the band ended mid-line
    expect(side.top).toBe(true);
    side = stickySide(side, 'And out of the funnel comes Bartholomew.', false);
    expect(side.top).toBe(false);
    side = stickySide(side, '', true);                        // no line: forgotten
    expect(stickySide(side, 'And out of the funnel comes Bartholomew.', true).top).toBe(true);
  });
});
