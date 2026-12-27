import { describe, expect, it } from 'vitest';
import { chooseLabelSpot, labelOverlaps } from './hoverLabel';

describe('labelOverlaps: the hover name keeps off the subtitle', () => {
  it('sees the roach label under the caption box', () => {
    expect(labelOverlaps({ left: 220, top: 50, right: 370, bottom: 85 }, { left: 0, top: 70, right: 280, bottom: 150 })).toBe(true);
  });
  it('lets a label above the caption or touching its edge be', () => {
    expect(labelOverlaps({ left: 220, top: 20, right: 370, bottom: 70 }, { left: 0, top: 70, right: 280, bottom: 150 })).toBe(false);
    expect(labelOverlaps({ left: 300, top: 50, right: 400, bottom: 120 }, { left: 0, top: 70, right: 280, bottom: 150 })).toBe(false);
  });
});

describe('chooseLabelSpot: the hover name keeps off lines, then sprites', () => {
  const under = { left: 100, top: 124, right: 220, bottom: 148 }, over = { left: 100, top: 52, right: 220, bottom: 76 };
  const blade = { left: 90, top: 120, right: 200, bottom: 150 }, line = { left: 0, top: 40, right: 400, bottom: 90 };
  it('takes the usual spot when it is clear', () => expect(chooseLabelSpot([under, over], [], [])).toBe(0));
  it('steps off a sprite to the next clear spot', () => expect(chooseLabelSpot([under, over], [], [blade])).toBe(1));
  it('keeps off a line before a sprite', () => expect(chooseLabelSpot([under, over], [line], [blade])).toBe(0));
  it('hides when every spot is under a line', () => expect(chooseLabelSpot([under, over], [line, blade], [])).toBe(-1));
});
