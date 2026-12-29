import { describe, expect, it } from 'vitest';
import { stripNamePx, trayNamePx, wordWidthPx, blocksExit, boxesOverlap, tabSide, coversAny, freeTabTop, tabCandidates, trayButtonSize, trayPlacement, trayPlaceHeld } from './itemTray';

describe('itemTray: where the full-screen item tray goes', () => {
  it('goes in the bar under the picture of a window taller than 16:9 (the playtester\'s 1016x900)', () => {
    const p = trayPlacement({ w: 1016, h: 900 }, { w: 1016, h: 571.5 }, 4, 12);
    expect(p.place).toBe('below');
    expect(p.place === 'below' && p.height).toBeLessThanOrEqual((900 - 571.5) / 2 - 16);
  });
  it('stays inside a 16:9 window', () => {
    for (const [w, h] of [[1280, 720], [1920, 1080], [1366, 768]]) {
      expect(trayPlacement({ w, h }, { w, h: (w * 9) / 16 }, 4, 12).place).toBe('inside');
    }
  });
  it('goes in the bar right of the picture on an ultrawide screen', () => {
    expect(trayPlacement({ w: 2560, h: 1080 }, { w: 1920, h: 1080 }, 6, 13).place).toBe('right');
  });
  it('shrinks the icons before giving up on the bar, and gives up when they still do not fit', () => {
    const big = trayButtonSize(12).h;
    const fit = trayPlacement({ w: 1016, h: 571.5 + 2 * (big + 4) }, { w: 1016, h: 571.5 }, 4, 12);
    expect(fit.place).toBe('below');
    expect(fit.place === 'below' && fit.iconPx).toBeLessThan(48);
    expect(trayPlacement({ w: 1016, h: 640 }, { w: 1016, h: 571.5 }, 4, 12).place).toBe('inside');
    expect(trayPlacement({ w: 1016, h: 900 }, { w: 1016, h: 571.5 }, 0, 12).place).toBe('inside');
  });
  it('tells a cover from a hairline touch', () => {
    expect(boxesOverlap({ x0: 0, y0: 0, x1: 10, y1: 10 }, { x0: 8, y0: 0, x1: 20, y1: 10 })).toBe(false);
    expect(boxesOverlap({ x0: 0, y0: 0, x1: 10, y1: 10 }, { x0: 4, y0: 4, x1: 20, y1: 20 })).toBe(true);
    expect(coversAny([{ x0: 900, y0: 300, x1: 950, y1: 400 }], [{ x0: 880, y0: 360, x1: 960, y1: 580 }])).toBe(true);
  });
  it('moves the tab down the edge to the first clear spot, else clear of the ways out', () => {
    const tab = { x0: 900, x1: 950, h: 60 };
    const c = tabCandidates(80, 480, 60, 20);
    expect(freeTabTop(c, tab, [])).toBe(80);
    expect(freeTabTop(c, tab, [{ box: { x0: 880, y0: 60, x1: 960, y1: 200 }, exit: false }])).toBe(200);
    // every spot covers the leaves: at least keep off the way out
    const leaves = { box: { x0: 880, y0: 0, x1: 960, y1: 540 }, exit: false };
    expect(freeTabTop(c, tab, [leaves, { box: { x0: 880, y0: 60, x1: 960, y1: 260 }, exit: true }])).toBe(260);
    // a staircase filling the right of the room is a way out everywhere: the tab may sit on its edge, never block a
    // narrow way out
    const stair = { box: { x0: 700, y0: 0, x1: 950, y1: 540 }, exit: true };
    const door = { box: { x0: 890, y0: 60, x1: 960, y1: 200 }, exit: true };
    expect(freeTabTop(c, tab, [stair, door])).toBe(200);
    expect(blocksExit({ x0: 900, y0: 0, x1: 950, y1: 60 }, stair.box)).toBe(false);
    expect(blocksExit({ x0: 900, y0: 80, x1: 950, y1: 140 }, door.box)).toBe(true);
  });
  it('goes to the left edge when a way out runs down the whole right edge', () => {
    const c = tabCandidates(80, 480, 60, 20);
    const door = { box: { x0: 820, y0: 60, x1: 960, y1: 540 }, exit: true };
    expect(tabSide(c, 50, 60, 960, 6, [door])).toEqual({ side: 'left', top: 80 });
    // the meters live top left: below them
    expect(tabSide(c, 50, 60, 960, 6, [door], [{ x0: 10, y0: 60, x1: 240, y1: 140 }])).toEqual({ side: 'left', top: 140 });
    // nothing on the right: it stays home
    expect(tabSide(c, 50, 60, 960, 6, [])).toEqual({ side: 'right', top: 80 });
  });
});

describe('stripNamePx: a name under a tray icon wraps at spaces only', () => {
  it('keeps the size when every word fits', () => {
    expect(stripNamePx('Pencil', 17, 69)).toBe(17);
    expect(stripNamePx('Walnut boat', 17, 69)).toBe(17);
  });
  it('steps down a name of short words that needs more than two lines, so it is never cut to an ellipsis', () => {
    for (const name of ['Little Brass Key', 'Magnet on a String', 'Letter for Mr. Little']) {
      const p = stripNamePx(name, 17, 69);
      expect(p).toBeLessThan(17);
      expect(p).toBeGreaterThanOrEqual(Math.floor(17 * 0.6));
    }
  });
  it('shrinks the font for a word too long for the button, never below the floor', () => {
    const px = stripNamePx('Styrofoam Cup', 17, 69);
    expect(px).toBeLessThan(17);
    expect(wordWidthPx('Styrofoam', px)).toBeLessThanOrEqual(69);
    for (const name of ['Ventilation Map', "Preacher's Answer", "Dunleavy's Marker", 'Toothpaste', "Odile's photograph"]) {
      const p = stripNamePx(name, 17, 69);
      const longest = Math.max(...name.split(' ').map((w) => wordWidthPx(w, p)));
      expect(longest <= 69 || p === Math.floor(17 * 0.6)).toBe(true);
    }
    expect(stripNamePx('Supercalifragilisticexpialidocious', 17, 69)).toBe(Math.floor(17 * 0.6));
  });
});

describe('trayNamePx: one name size for the whole tray', () => {
  it('sets every name at the size the name needing the most room takes', () => {
    const p = trayNamePx(['Yo-Yo', 'Horseshoe Magnet'], 17, 69);
    expect(p).toBe(stripNamePx('Horseshoe Magnet', 17, 69));
    expect(p).toBeLessThan(stripNamePx('Yo-Yo', 17, 69));
  });
  it('keeps the full size when every name fits, and with no items', () => {
    expect(trayNamePx(['Pencil', 'Walnut boat'], 17, 69)).toBe(17);
    expect(trayNamePx([], 17, 69)).toBe(17);
  });
});

describe('trayPlaceHeld: the tray keeps its place while the camera moves or a moment plays', () => {
  const rest = { moving: false, locked: false, key: 'k' };
  it('places a tray that has no place yet, even mid-move', () => {
    expect(trayPlaceHeld({ ...rest, moving: true }, null)).toBe(false);
    expect(trayPlaceHeld({ ...rest, locked: true }, null)).toBe(false);
  });
  it('holds through a camera_zoom push and a locked moment, then places again at rest', () => {
    // the Tinker's standoff: placed at rest, the push starts, the things slide, the push settles, the moment ends
    const frames = [
      { moving: false, locked: false },
      { moving: true, locked: true },
      { moving: true, locked: true },
      { moving: false, locked: true },   // camera at rest, the moment still playing
      { moving: false, locked: false },
    ];
    const held = frames.map((f) => trayPlaceHeld({ ...f, key: 'k' }, 'k'));
    expect(held).toEqual([false, true, true, true, false]);
  });
  it('places again once at rest even for the same room state', () => {
    expect(trayPlaceHeld(rest, 'k')).toBe(false);
  });
  it('in a camera_drift room places once per room state and holds between', () => {
    expect(trayPlaceHeld({ ...rest, drift: true }, 'k')).toBe(true);
    expect(trayPlaceHeld({ ...rest, drift: true, key: 'k2' }, 'k')).toBe(false);
  });
  it('a held tab with the placement loop: its edge never changes while the camera moves', () => {
    // simulate: each frame the things move so tabSide would pick another edge; the held loop keeps the first pick
    const exitRight = { box: { x0: 880, y0: 0, x1: 960, y1: 540 }, exit: true };
    const exitLeft = { box: { x0: 0, y0: 0, x1: 80, y1: 540 }, exit: true };
    const cands = tabCandidates(60, 460, 40);
    let placed: string | null = null;
    let side: string | null = null;
    const sides: string[] = [];
    [false, true, true, true, false].forEach((moving, i) => {
      const things = i % 2 ? [exitRight] : [exitLeft];
      if (!trayPlaceHeld({ moving, locked: false, key: 'k' }, placed)) {
        side = tabSide(cands, 30, 40, 960, 6, things).side;
        placed = 'k';
      }
      sides.push(side!);
    });
    expect(sides.slice(0, 4)).toEqual(['right', 'right', 'right', 'right']);
    expect(sides[4]).toBe('right');
  });
});
