import { describe, it, expect } from 'vitest';
import { tetherShown, tetherAttach, tetherFacesSource } from './wearables';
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

describe('tether front_anchor', () => {
  // a prone swim drawn facing right only: the hose at the back of the helmet, and a point on her underside
  const swim = { file: 's.png', frame_width: 162, frame_height: 98, columns: 1, directions: ['right'],
    anchors: { hose: [[[77, 6]]], hose_front: [[[60, 44]]] } } as unknown as SpriteSet;
  const hose: Tether = { from: [100, 700], anchor: 'hose', front_anchor: 'hose_front' };
  it('clips at the front point while she faces where the line comes from', () => {
    expect(tetherFacesSource(hose, 400, 'left')).toBe(true);
    expect(tetherAttach(hose, swim, 0, 0, 162, 98, true)).toEqual([60 / 162, 44 / 98]);
  });
  it('clips at the anchor while the line trails behind her', () => {
    expect(tetherFacesSource(hose, 400, 'right')).toBe(false);
    expect(tetherAttach(hose, swim, 0, 0, 162, 98, false)).toEqual([77 / 162, 6 / 98]);
  });
  it('reads the last fixed via point as where the line comes from', () => {
    const t: Tether = { ...hose, via: [[600, 650], { at: [50, 50], when: [] }] as Tether['via'] };
    expect(tetherFacesSource(t, 400, 'right')).toBe(true);
    expect(tetherFacesSource(t, 400, 'left')).toBe(false);
  });
  it('never on an up or down frame, and a set without the point keeps the anchor', () => {
    expect(tetherFacesSource(hose, 400, 'down')).toBe(false);
    const plain = { ...swim, anchors: { hose: [[[77, 6]]] } } as unknown as SpriteSet;
    expect(tetherAttach(hose, plain, 0, 0, 162, 98, true)).toEqual([77 / 162, 6 / 98]);
  });
  it('is mirrored with the frame by the line itself (TetherLine draws 1 - x on a mirrored frame)', () => {
    // the fraction is the unmirrored frame's; a left-facing frame drawn from the right row mirrors it when drawn
    const [fx] = tetherAttach(hose, swim, 0, 0, 162, 98, true);
    expect(1 - fx).toBeCloseTo(102 / 162);
  });
});
