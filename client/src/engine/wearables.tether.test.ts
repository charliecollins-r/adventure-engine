import { describe, it, expect } from 'vitest';
import { tetherShown, tetherAttach } from './wearables';
import type { SpriteSet, Tether } from './types';

const withHands = { file: 'd.png', frame_width: 50, frame_height: 80, columns: 2, anchors: { hands: [[[40, 30], [41, 31]]] } } as unknown as SpriteSet;
const walk = { file: 'w.png', frame_width: 50, frame_height: 80, columns: 4 } as unknown as SpriteSet;

describe('tether only_with_anchor', () => {
  const line: Tether = { from: [484, 402], anchor: 'hands', only_with_anchor: true };
  it('is drawn on a frame whose set gives the anchor, at that point', () => {
    expect(tetherShown(line, withHands, 0, 1)).toBe(true);
    expect(tetherAttach(line, withHands, 0, 1, 50, 80)).toEqual([41 / 50, 31 / 80]);
  });
  it('is hidden on a set without the point (her walk)', () => {
    expect(tetherShown(line, walk, 0, 0)).toBe(false);
  });
  it('is always drawn without the option', () => {
    expect(tetherShown({ from: [0, 0], anchor: 'hands' }, walk, 0, 0)).toBe(true);
  });
});
