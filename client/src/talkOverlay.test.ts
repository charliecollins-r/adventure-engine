import { describe, it, expect } from 'vitest';
import { talkShape, talkOverlayPatch, overlayFacesThisWay } from './talkOverlay';
import type { TalkOverlay } from './engine/types';

const ov = (extra: Partial<TalkOverlay> = {}): TalkOverlay =>
  ({ file: 'm.png', frame_width: 30, frame_height: 20, shapes: 4, anchor: [[100, 50]], ...extra });

describe('talk overlay', () => {
  it('maps openness to a shape like the full talk sheets (closed row 0 to wide open)', () => {
    const o = ov();
    expect([0, 0.2, 0.34, 0.5, 0.67, 1, 1.5, -1].map((v) => talkShape(o, v))).toEqual([0, 1, 1, 2, 2, 3, 3, 0]);
    expect(talkShape(ov({ shapes: 1 }), 1)).toBe(0);
  });

  it('draws nothing while silent', () => {
    expect(talkOverlayPatch(ov(), 4, 1, 0, 0, null)).toBeNull();
    expect(talkOverlayPatch(ov({ anchor: [] }), 4, 1, 0, 0, 1)).toBeNull();
  });

  it('one anchor and one column serve every frame', () => {
    expect(talkOverlayPatch(ov(), 11, 1, 7, 0, 1)).toEqual({ sx: 0, sy: 60, x: 100, y: 50 });
  });

  it('per-column anchors and patches follow the base column', () => {
    const o = ov({ columns: 3, anchor: [[1, 2], [3, 4], [5, 6]] });
    expect(talkOverlayPatch(o, 3, 1, 2, 0, 1 / 3)).toEqual({ sx: 60, sy: 20, x: 5, y: 6 });
    // shared anchor list, single patch column
    expect(talkOverlayPatch(ov({ anchor: [[1, 2], [3, 4], [5, 6]] }), 3, 1, 1, 0, 0)).toEqual({ sx: 0, sy: 0, x: 3, y: 4 });
    // out-of-range columns clamp
    expect(talkOverlayPatch(o, 3, 1, 9, 0, 0)?.x).toBe(5);
  });

  it('per-frame anchors (columns x rows, row-major) follow the direction row too', () => {
    const anchor: [number, number][] = [[0, 0], [1, 1], [10, 10], [11, 11]];
    const o = ov({ anchor, columns: 4 });
    expect(talkOverlayPatch(o, 2, 2, 1, 1, 1)).toEqual({ sx: 90, sy: 60, x: 11, y: 11 });
    // per-column anchors are shared by every row
    expect(talkOverlayPatch(ov({ anchor: [[0, 0], [1, 1]], columns: 2 }), 2, 2, 1, 1, 0)).toEqual({ sx: 30, sy: 0, x: 1, y: 1 });
  });

  it('is drawn for every facing but his back unless directions say otherwise; left mirrors right', () => {
    expect(['down', 'left', 'right', 'up', undefined].map((f) => overlayFacesThisWay(ov(), f as never))).toEqual([true, true, true, false, true]);
    const o = ov({ directions: ['right'] });
    expect(['down', 'left', 'right'].map((f) => overlayFacesThisWay(o, f as never))).toEqual([false, true, true]);
  });
});
