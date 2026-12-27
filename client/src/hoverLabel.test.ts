import { describe, expect, it } from 'vitest';
import { labelOverlaps } from './hoverLabel';

describe('labelOverlaps: the hover name keeps off the subtitle', () => {
  it('sees the roach label under the caption box', () => {
    expect(labelOverlaps({ left: 220, top: 50, right: 370, bottom: 85 }, { left: 0, top: 70, right: 280, bottom: 150 })).toBe(true);
  });
  it('lets a label above the caption or touching its edge be', () => {
    expect(labelOverlaps({ left: 220, top: 20, right: 370, bottom: 70 }, { left: 0, top: 70, right: 280, bottom: 150 })).toBe(false);
    expect(labelOverlaps({ left: 300, top: 50, right: 400, bottom: 120 }, { left: 0, top: 70, right: 280, bottom: 150 })).toBe(false);
  });
});
