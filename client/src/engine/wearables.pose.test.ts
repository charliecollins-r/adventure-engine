import { describe, expect, it } from 'vitest';
import { placeWearable } from './wearables';
import type { SpriteSet, WearableOverlay } from './types';

// Follow the Water's polish round 9: the scabbard blinked out on every side-on kneel (the side picture is empty);
// a set's `wear_pose` draws the wearable's own picture for that pose on the set's anchor point
const scabbard = { slot: 'hip', sprite_file: 'front.png', frame_width: 6, frame_height: 20, anchor: 'hip', pivot: [2, 5.5],
  side: { sprite_file: 'side.png', frame_width: 1, frame_height: 1, pivot: [0.5, 0.5] },
  poses: { kneel: { sprite_file: 'kneel.png', frame_width: 8, frame_height: 12, pivot: [6, 2] } } } as WearableOverlay;
const kneel: SpriteSet = { file: 'k.png', columns: 1, rows: 1, wear_pose: 'kneel', anchors: { hip: [[[20, 24]]] } };
const at = { row: 0, column: 0, facing: 'right', mirrored: false, frameLeft: 100, frameTop: 50, frameWidth: 64, scale: 2 };

describe('placeWearable with a set wear_pose', () => {
  it('draws the pose picture on the anchor point instead of the side picture', () => {
    const box = placeWearable(scabbard, kneel, at)!;
    expect(box.file).toBe('kneel.png');
    expect(box.left).toBe(100 + 20 * 2 - 6 * 2);
    expect(box.top).toBe(50 + 24 * 2 - 2 * 2);
    expect(box.width).toBe(16);
  });
  it('mirrors it facing left, like the side picture', () => {
    const box = placeWearable(scabbard, kneel, { ...at, facing: 'left', mirrored: true })!;
    expect(box.mirrored).toBe(true);
    expect(box.left).toBe(100 + (64 - 20) * 2 - (8 - 6) * 2);
  });
  it('falls back to the facing picture when the wearable has no picture for the pose', () => {
    const plain = { ...scabbard, poses: undefined } as WearableOverlay;
    expect(placeWearable(plain, kneel, at)!.file).toBe('side.png');
  });
});
