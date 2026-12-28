import { describe, expect, it } from 'vitest';
import { chooseLabelSpot, heroHeadRect, labelOverlaps } from './hoverLabel';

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

describe('heroHeadRect: the name keeps off the hero\'s face', () => {
  it('is the top of his frame', () => {
    expect(heroHeadRect({ left: 100, top: 200, right: 160, bottom: 400 })).toEqual({ left: 100, top: 200, right: 160, bottom: 290 });
  });
  it('is nothing for an empty frame', () => {
    expect(heroHeadRect({ left: 0, top: 0, right: 0, bottom: 0 })).toBeNull();
  });
  it('turns the name to a spot off her face', () => {
    const head = heroHeadRect({ left: 500, top: 300, right: 560, bottom: 500 })!;
    const onFace = { left: 510, top: 320, right: 600, bottom: 340 };
    const above = { left: 510, top: 260, right: 600, bottom: 280 };
    expect(chooseLabelSpot([onFace, above], [], [head])).toBe(1);
  });
  it('never sits on a face, even when every spot is on a sprite (a pose fading out on the chest)', () => {
    const head = heroHeadRect({ left: 500, top: 300, right: 560, bottom: 500 })!;
    const onFace = { left: 510, top: 320, right: 600, bottom: 340 };
    const above = { left: 510, top: 260, right: 600, bottom: 280 };
    const shelf = { left: 400, top: 250, right: 700, bottom: 290 };
    expect(chooseLabelSpot([onFace, above], [], [shelf], [head])).toBe(1);
    expect(chooseLabelSpot([onFace], [], [], [head])).toBe(-1);
  });
});
