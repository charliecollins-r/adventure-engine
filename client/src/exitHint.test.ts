import { describe, it, expect } from 'vitest';
import { exitArrow, exitHintPlace, exitHintOverName } from './exitHint';

describe('exit hint', () => {
  it('points toward the edge the way out lies on', () => {
    expect(exitArrow({ x: 520, y: 516, w: 160, h: 24 })).toBe('↓');      // the lane at the frame's foot
    expect(exitArrow({ x: 0, y: 300, w: 100, h: 160 })).toBe('←');
    expect(exitArrow({ x: 840, y: 280, w: 120, h: 150 })).toBe('→');
    expect(exitArrow({ x: 415, y: 0, w: 80, h: 130 })).toBe('↑');
    expect(exitArrow({ x: 400, y: 200, w: 80, h: 100 })).toBe('↑');      // a way on through the middle of the picture
    expect(exitArrow({ x: 400, y: 380, w: 120, h: 80 })).toBe('↓');      // ... low in the picture
    expect(exitArrow({ x: 45, y: 135, w: 105, h: 270 })).toBe('←');      // a doorway in the left wall
    expect(exitArrow({ x: 745, y: 75, w: 155, h: 322 })).toBe('→');      // ... and in the right
  });
  it('takes the edge a corner box runs furthest along, and an own exit_arrow first', () => {
    // Follow the Water's crash (first-room panel, Dec 27 2026): the creek's path off the left edge down to the foot
    expect(exitArrow({ x: 0, y: 255, w: 100, h: 285 })).toBe('←');
    expect(exitArrow({ x: 830, y: 247.5, w: 130, h: 262.5 })).toBe('→');  // the fig's path off the right edge
    expect(exitArrow({ x: 425, y: 135, w: 115, h: 165 })).toBe('↑');      // the game trail climbing the middle
    expect(exitArrow({ x: 0, y: 433, w: 380, h: 107 })).toBe('↓');        // wide along the foot from the left corner
    expect(exitArrow({ x: 0, y: 255, w: 100, h: 285 }, 960, 540, 40, 'down')).toBe('↓');
    expect(exitArrow({ x: 400, y: 200, w: 80, h: 100 }, 960, 540, 40, 'right')).toBe('→');
    expect(exitArrow({ x: 400, y: 200, w: 80, h: 100 }, 960, 540, 40, 'sideways')).toBe('↑');   // unknown: from the box
  });
  it('sits above the hotspot, or under it near the top', () => {
    expect(exitHintPlace({ x: 400, y: 300, w: 100, h: 50 }, { w: 80, h: 20 }, null)).toEqual({ x: 410, y: 274 });
    expect(exitHintPlace({ x: 400, y: 10, w: 100, h: 50 }, { w: 80, h: 20 }, null)).toEqual({ x: 410, y: 66 });
    // top to foot (a wall of bars): inside, at its middle, never off the picture's bottom edge
    expect(exitHintPlace({ x: 860, y: 0, w: 100, h: 540 }, { w: 80, h: 20 }, null)).toEqual({ x: 870, y: 260 });
  });
  it('moves beside the hero when it would cover him', () => {
    // the lane: hotspot at the foot, the hero standing just above it at x 560-640
    const hero = { x0: 560 / 960, x1: 640 / 960, y0: 300 / 540, y1: 500 / 540 };
    const p = exitHintPlace({ x: 520, y: 516, w: 160, h: 24 }, { w: 120, h: 22 }, hero);
    expect(p.x + 120 <= 560 || p.x >= 640).toBe(true);
    expect(p.y).toBe(516 - 6 - 22);
    // nowhere beside him: under the hotspot instead
    const wide = { x0: 0, x1: 1, y0: 0.3, y1: 0.6 };
    expect(exitHintPlace({ x: 400, y: 300, w: 100, h: 50 }, { w: 80, h: 20 }, wide)).toEqual({ x: 410, y: 356 });
  });
  it("says when the label runs into the room's name at the bottom right", () => {
    // the keeper's room stair at the foot of the picture, its label above it in the corner (Halfmoon polish round 7)
    expect(exitHintOverName({ x: 790, y: 478 }, { w: 150, h: 22 })).toBe(true);
    expect(exitHintOverName({ x: 410, y: 478 }, { w: 150, h: 22 })).toBe(false);   // mid-foot: clear of the name
    expect(exitHintOverName({ x: 790, y: 200 }, { w: 150, h: 22 })).toBe(false);   // a door up the right wall
  });
});
