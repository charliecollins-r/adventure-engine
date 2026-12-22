import { describe, expect, it } from 'vitest';
import { carrySet } from './wearables';
import type { SpriteSet, WearableOverlay } from './types';

const set = (file: string): SpriteSet => ({ file, columns: 1, rows: 1 });
const sets = { idle: set('i.png'), walk: set('w.png'), idle_torch: set('it.png'), walk_torch: set('wt.png') };
const torch = { slot: 'hand', sprite_file: 't.png', frame_width: 4, frame_height: 8,
  sprite_sets: { idle: 'idle_torch', walk: 'walk_torch', kneel: 'kneel_torch' } } as WearableOverlay;

describe('carrySet (wearable sprite_sets)', () => {
  it('draws her from the carry set while the thing is worn', () => {
    expect(carrySet('walk', [torch], sets)).toBe('walk_torch');
    expect(carrySet('idle', [undefined, torch], sets)).toBe('idle_torch');
  });
  it('keeps the placed set when nothing worn names one, or the carry set is missing', () => {
    expect(carrySet('walk', [], sets)).toBe('walk');
    expect(carrySet('walk', undefined, sets)).toBe('walk');
    expect(carrySet('talk', [torch], sets)).toBe('talk');
    expect(carrySet('kneel', [torch], sets)).toBe('kneel');
  });
  it('draws only the facings the carry set has (left mirrored from right)', () => {
    const side = { ...sets, walk_torch: { ...set('wt.png'), directions: ['right'] as SpriteSet['directions'] } };
    expect(carrySet('walk', [torch], side, 'right')).toBe('walk_torch');
    expect(carrySet('walk', [torch], side, 'left')).toBe('walk_torch');
    expect(carrySet('walk', [torch], side, 'down')).toBe('walk');
    expect(carrySet('walk', [torch], side, 'up')).toBe('walk');
  });
});
