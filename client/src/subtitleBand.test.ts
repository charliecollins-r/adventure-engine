import { describe, it, expect } from 'vitest';
import { capLines, bandCovers, bandTopFraction, bandAvoids, cornerCovers, portraitPlace, stickySide, wrappedLineCount, coverage, bandBoxes, chooseEdge, keepOffThings, slideAside, slideAsidePortrait, PORTRAIT_W, zoomBox, stickyPortraitSide, PORTRAIT_BAND_W, portraitBandBoxes, portraitBandHides, topBandAt, covers } from './subtitleBand';
import { portraitDraw, PORTRAIT_MAX_H } from './components/PortraitFrame';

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
    // view.name_corner "left" (the Marguerite's launch): the same corner mirrored
    expect(cornerCovers([{ x: 120, y: 700 }], undefined, undefined, 'left')).toBe(true);
    expect(cornerCovers([{ x: 787, y: 704 }], undefined, undefined, 'left')).toBe(false);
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
  it("keeps to a side the portrait names itself while it is clear of him, else the side away", () => {
    // Gus left of the middle at Tank's table: away would be right (over the CO); Tank's portrait asks for left
    const gus = { x0: 0.33, x1: 0.46, y0: 0.5, y1: 0.95 };
    expect(portraitPlace(gus, 'left', true)).toEqual({ side: 'right', top: true });
    expect(portraitPlace(gus, 'left', true, undefined, undefined, true)).toEqual({ side: 'left', top: true });
    expect(portraitPlace(gusLeft, 'left', false, undefined, undefined, true)).toEqual({ side: 'right', top: false });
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

describe('the band keeps off the hero as drawn (subtitle_avoid)', () => {
  // Gus standing at the cell door: x 0.72-0.86, head 0.3, feet 0.86
  const gus = { x0: 0.72, x1: 0.86, y0: 0.3, y1: 0.86 };
  it('measures how much of him a box hides', () => {
    expect(coverage(gus, { x0: 0, x1: 0.5, y0: 0, y1: 1 })).toBe(0);
    expect(coverage(gus, { x0: 0, x1: 1, y0: 0, y1: 1 })).toBeCloseTo(1);
  });
  it('moves a top line (a portrait beside it) down when the top hides his head and the bottom does not', () => {
    // Shoes's portrait at the top (0.09-0.43) over a standing Gus whose head is at 0.3
    expect(chooseEdge({ x0: 0.3, x1: 0.42, y0: 0.3, y1: 0.62 }, bandBoxes(0.12, 0.6, 0.34), true)).toBe(false);
    const high = { x0: 0.4, x1: 0.5, y0: 0.15, y1: 0.55 };   // a figure far back: the top box hides his head, the bottom box not
    expect(chooseEdge(high, bandBoxes(0.12, 0.6), true)).toBe(false);
  });
  it('moves a bottom line up when it hides his feet, unless the room keeps lines low', () => {
    const near = { x0: 0.45, x1: 0.6, y0: 0.45, y1: 0.95 };
    const boxes = bandBoxes(0.12, 0.6);
    expect(chooseEdge(near, boxes, false)).toBe(true);
    expect(chooseEdge(near, boxes, false, { top: false, bottom: true })).toBe(false);
  });
  it('slides the panel to the side away from him when it still hides him', () => {
    const boxes = bandBoxes(0.12, 0.6);
    const a = slideAside({ ...gus, y1: 0.95 }, boxes.bottom)!;
    expect(a.x0).toBeCloseTo(0.1); expect(a.x1).toBeCloseTo(0.7);
    const b = slideAside({ x0: 0.18, x1: 0.3, y0: 0.4, y1: 0.95 }, boxes.bottom)!;
    expect(b.x0).toBeCloseTo(0.32); expect(b.x1).toBeCloseTo(0.9);
    expect(slideAside({ x0: 0, x1: 0.1, y0: 0, y1: 0.1 }, boxes.bottom)).toBeNull();   // clear already
  });
  it('reads his figure through the camera zoom', () => {
    const b = zoomBox({ x0: 0.5, x1: 0.6, y0: 0.4, y1: 0.8 }, { z: 2, tx: -480, ty: -270 })!;
    expect(b.x0).toBeCloseTo(0.5); expect(b.x1).toBeCloseTo(0.7); expect(b.y0).toBeCloseTo(0.3); expect(b.y1).toBeCloseTo(1.1);
    expect(zoomBox(gus, null)).toBe(gus);
  });
});

describe('slideAsidePortrait', () => {
  const box = bandBoxes(0.2, 0.6, 0.34).bottom;
  it('leaves the words about a third of the picture beside a portrait (Don Tito, polish rounds 6-7)', () => {
    const tito = slideAsidePortrait({ x0: 0.3, x1: 0.37, y0: 0.3, y1: 0.68 }, box)!;
    expect(tito.x0).toBeCloseTo(0.39);
    expect(tito.x1 - tito.x0 - PORTRAIT_W).toBeGreaterThanOrEqual(0.32);
    // the plain slide gave the words about a fifth of the picture
    const plain = slideAside({ x0: 0.38, x1: 0.45, y0: 0.3, y1: 0.68 }, box)!;
    expect(plain.x1 - plain.x0 - PORTRAIT_W).toBeLessThan(0.25);
  });
  it('stays put when neither side has room (no narrow column), and is null when the box is clear', () => {
    const mid = { x0: 0.3, x1: 0.62, y0: 0.3, y1: 0.95 };
    expect(slideAsidePortrait(mid, box)).toBeNull();
    expect(slideAsidePortrait({ x0: 0.42, x1: 0.5, y0: 0.3, y1: 0.95 }, box)).toBeNull();   // a phone's Nell by Tito
    expect(slideAsidePortrait({ x0: 0, x1: 0.1, y0: 0, y1: 0.1 }, box)).toBeNull();
  });
});

describe('stickyPortraitSide', () => {
  it("keeps a speaker's portrait on one side for the scene (Don Tito, polish round 7)", () => {
    const first = stickyPortraitSide(null, 'tito', 'trail', 'right');
    expect(stickyPortraitSide(first, 'tito', 'trail', 'left').side).toBe('right');
    expect(stickyPortraitSide(first, 'tito', 'river', 'left').side).toBe('left');
    expect(stickyPortraitSide(first, 'boatman', 'trail', 'left').side).toBe('left');
  });
  it('gives the words a wider band beside a portrait', () => {
    const b = bandBoxes(0.2, 0.6, 0.34).bottom;
    expect(b.x1 - b.x0).toBeCloseTo(PORTRAIT_BAND_W);
  });
});

describe('portraitBandBoxes', () => {
  it('tests the words and the face as two boxes, so low boots clear a short line beside a tall portrait', () => {
    const nell = { x0: 0.4, x1: 0.46, y0: 0.38, y1: 0.7 };
    const parts = portraitBandBoxes(0.17, 0.34, 'right', false);
    expect(portraitBandHides(nell, parts)).toBe(false);          // the words start at 0.83, the face is at the right
    expect(portraitBandHides({ ...nell, x0: 0.2, x1: 0.26 }, portraitBandBoxes(0.17, 0.34, 'left', false))).toBe(true);   // the face over her
    expect(parts[1].x1).toBeCloseTo(0.5 + PORTRAIT_BAND_W / 2);
  });
});

describe('a phone, 844x390 (Follow the Water polish round 8)', () => {
  // the stage is 693x390: lines at the 16 px floor wrap deep, and the meters are a third of the picture wide
  const nell = { x0: 0.36, x1: 0.43, y0: 0.33, y1: 0.65 };
  const tito = { x0: 0.22, x1: 0.3, y0: 0.42, y1: 0.65 };
  const meters = { x0: 0.017, x1: 0.35, y0: 0.115, y1: 0.28 };
  it('draws a big pixel-art face smaller, never at its own size over the picture', () => {
    const h = 390, d = portraitDraw({ w: 177, h: 198 }, Math.round(h * 0.3), true, Math.round(h * PORTRAIT_MAX_H));
    expect(d.h / h).toBeLessThanOrEqual(0.35);
    expect(d.smooth).toBe(true);
    // 1080p keeps the whole 2x, 720p the 1x
    expect(portraitDraw({ w: 177, h: 198 }, 324, true, Math.round(1080 * PORTRAIT_MAX_H))).toEqual({ w: 354, h: 396, smooth: false });
    expect(portraitDraw({ w: 177, h: 198 }, 216, true, Math.round(720 * PORTRAIT_MAX_H)).h).toBe(198);
  });
  it("keeps Don Tito's five-line answer at the bottom: over her boots, not her head and chest", () => {
    const top = topBandAt(meters, 0.5 - PORTRAIT_BAND_W / 2, 0.5 + PORTRAIT_BAND_W / 2).top;
    expect(top).toBeGreaterThan(0.28);   // the final top place is under the meters
    const parts = { bottom: portraitBandBoxes(0.38, 0.37, 'right', false), top: portraitBandBoxes(0.38, 0.37, 'right', true, top) };
    expect(chooseEdge(nell, parts, true, undefined, [tito])).toBe(false);
    expect(covers(nell, parts.bottom)).toBeLessThan(covers(nell, parts.top));
  });
  it('moves a top caption right of the meters when it still has room there, else under them', () => {
    const tray = { x0: 0.86, x1: 0.99, y0: 0.18, y1: 0.5 };
    expect(topBandAt(meters, 0.2, 0.8, 0.09, tray, 0.45)).toEqual({ top: 0.09, x0: 0.37, x1: 0.85 });   // Look at the Cub
    expect(topBandAt(meters, 0.2, 0.8, 0.09, tray, 0.6).top).toBeCloseTo(0.295, 3);                    // too narrow: under them
    expect(topBandAt({ ...meters, x1: 0.13 }, 0.2, 0.8)).toEqual({ top: 0.09, x0: 0.2, x1: 0.8 });     // a laptop
    expect(topBandAt(null, 0.2, 0.8).top).toBe(0.09);
  });
});

describe('keepOffThings: a line keeps off what it is about (message.about)', () => {
  const tin = { x0: 0.48, x1: 0.51, y0: 0.27, y1: 0.33 };          // the Marguerite's tin in the wheelhouse window
  const ida = { x0: 0.43, x1: 0.55, y0: 0.55, y1: 0.98 };          // the hero low and in the middle
  const top = { x0: 0.2, x1: 0.8, y0: 0.09, y1: 0.36 };            // a three-line box at the top, over the window
  const bottom = { x0: 0.2, x1: 0.8, y0: 0.7, y1: 0.985 };         // the same at the foot, over her legs
  it('leaves a line that covers nothing it is about alone', () => {
    expect(keepOffThings([tin], ida, { top: { ...top, y1: 0.2 }, bottom }, true)).toEqual({ top: true, aside: null });
    expect(keepOffThings([], ida, { top, bottom }, true)).toEqual({ top: true, aside: null });
  });
  it('goes to the other edge when that one hides neither the thing nor the hero', () => {
    expect(keepOffThings([tin], null, { top, bottom }, true)).toEqual({ top: false, aside: null });
  });
  it('slides aside of the thing when the other edge would hide the hero, clear of him', () => {
    const r = keepOffThings([tin], ida, { top, bottom }, true);
    expect(r.top).toBe(true);
    expect(r.aside).not.toBeNull();
    expect(r.aside!.x0 >= tin.x1 || r.aside!.x1 <= tin.x0).toBe(true);
  });
  it('keeps to an edge the room or the line rules out', () => {
    expect(keepOffThings([tin], null, { top, bottom }, true, { top: true, bottom: false }).top).toBe(true);
  });
});
