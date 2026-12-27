import { describe, it, expect } from 'vitest';
import { portraitSide, roomBeside, sideOf, HERO_HALF, ROOM_MIN } from './components/DialogueOverlay';

describe('a conversation keeps off the hero', () => {
  it('moves the box away from him', () => {
    expect(sideOf({ x: 0.25, y: 0.8 })).toBe('right');
    expect(sideOf({ x: 0.75, y: 0.8 })).toBe('left');
    expect(sideOf({ x: 0.5, y: 0.8 })).toBe('centre');
  });
  it("puts the speaker's portrait on the box's outer side, never back over him", () => {
    expect(portraitSide('left', { x: 0.25, y: 0.8 })).toBe('right');   // box right, face at its right
    expect(portraitSide('right', { x: 0.75, y: 0.8 })).toBe('left');
    expect(portraitSide('right', { x: 0.5, y: 0.8 })).toBe('right');   // centred: the author's side
    expect(portraitSide(undefined, null)).toBe('left');
  });
  it('stops the box short of his figure when it moves aside (Gus at Ruiz\'s table)', () => {
    // a 1280 x 720 screen, the picture full width (scale 4/3): he stands at 0.76
    const room = roomBeside({ x: 0.76, y: 0.8 }, 4 / 3, 1280)!;
    expect(room).toBe(Math.round(0.76 * 1280 - HERO_HALF * 1280 - 0.03 * 1280));
    expect(room).toBeLessThan(0.76 * 1280 - 0.05 * 1280);              // clear of his back
    expect(roomBeside({ x: 0.24, y: 0.8 }, 4 / 3, 1280)).toBe(room);     // the mirror, on the right
    expect(roomBeside({ x: 0.6, y: 0.8 }, 4 / 3, 1280)).toBe(640);
    expect(roomBeside({ x: 0.6, y: 0.8 }, 4 / 3, 900)).toBe(Math.round(ROOM_MIN * 1280));   // never too narrow to read
    expect(roomBeside({ x: 0.5, y: 0.8 }, 4 / 3, 1280)).toBeNull();      // centred: no limit
    // pillarboxed (a 4:3 window): the picture's offset counts
    expect(roomBeside({ x: 0.8, y: 0.8 }, 1, 1200)).toBe(Math.round(120 + 0.8 * 960 - HERO_HALF * 960 - 36));
  });
});
