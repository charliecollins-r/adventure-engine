import { describe, it, expect } from 'vitest';
import { tetherAttach, anchorPoint } from './wearables';
import type { SpriteSet, Tether } from './types';

// tether.anchor: the hero's line clips onto a named body point per frame (sprite set `anchors`), the shape a
// wearable's `anchor` reads; frames and sets without the point fall back to `attach`.
describe('tether.anchor', () => {
  const sink = {
    file: 'sink.png', columns: 3, rows: 1, frame_rate: 2, frame_width: 150, frame_height: 100,
    anchors: { hose: [[[75, 20], [100, 50], [120, 80]]] },
  } as unknown as SpriteSet;
  const tether: Tether = { from: [480, 0], attach: [0.5, 0.18], anchor: 'hose' };

  it('clips on at the frame\'s point, as fractions of the set\'s own frame', () => {
    expect(tetherAttach(tether, sink, 0, 0, 150, 100)).toEqual([0.5, 0.2]);
    expect(tetherAttach(tether, sink, 0, 2, 150, 100)).toEqual([0.8, 0.8]);
  });

  it('a row or column past the list reads its last entry, like a wearable\'s anchor', () => {
    expect(anchorPoint(sink, 'hose', 3, 9)).toEqual([120, 80]);
    expect(tetherAttach(tether, sink, 2, 5, 150, 100)).toEqual([0.8, 0.8]);
  });

  it('a set without the point, or a tether without anchor, uses attach (default the waist)', () => {
    const walk = { file: 'w.png', columns: 6, rows: 4, frame_rate: 8 } as unknown as SpriteSet;
    expect(tetherAttach(tether, walk, 1, 2, 150, 100)).toEqual([0.5, 0.18]);
    expect(tetherAttach({ from: [0, 0], anchor: 'hose' }, walk, 0, 0, 150, 100)).toEqual([0.5, 0.55]);
    expect(tetherAttach({ from: [0, 0], attach: [0.4, 0.3] }, sink, 0, 1, 150, 100)).toEqual([0.4, 0.3]);
    expect(tetherAttach(tether, undefined, 0, 0, 150, 100)).toEqual([0.5, 0.18]);
  });
});
