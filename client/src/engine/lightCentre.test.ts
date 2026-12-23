import { describe, expect, it } from 'vitest';
import { lightCentre } from './lightCentre';

const base = { radius: 0.2, color: [255, 255, 255] as [number, number, number], pulse_speed: 0, pulse_amount: 0, alpha: 0.3 };

describe('lightCentre', () => {
  it('draws a fixed light at its fractions of the canvas', () => {
    expect(lightCentre({ ...base, x: 0.5, y: 0.25 }, 960, 540, { x: 10, y: 10 })).toEqual([480, 135]);
  });
  it('draws a following light at the hero, offset by its fractions', () => {
    expect(lightCentre({ ...base, x: 0, y: -0.1, follow: 'hero' }, 960, 540, { x: 300, y: 450 })).toEqual([300, 396]);
  });
  it('draws no following light when the hero is not on screen', () => {
    expect(lightCentre({ ...base, x: 0, y: 0, follow: 'hero' }, 960, 540, null)).toBeNull();
  });
});
