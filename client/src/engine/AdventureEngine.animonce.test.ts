import { afterEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

// play_animation `frames`: a reaction drawn on an idle sheet, played once, then back to the sprite's own loop
const obj = (id: string, interactions: unknown[]) => ({ id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true, interactions, sprite: { file: 'crab.png', frame_width: 8, frame_height: 8, columns: 6, rows: 1, frame_rate: 4, scale: 2, sequence: [0, 1] } });
const make = () => new AdventureEngine({
  schema_version: '1.0', metadata: { id: 'once', title: 'Once' }, setting: { initial_view: 'a' }, flags: {}, items: [],
  views: [{ id: 'a', background_key: 'a', objects: ['crab'] }],
  objects: [obj('crab', [
    { verb: 'hand', when: [], then: [{ type: 'play_animation', object: 'crab', frames: [2, 3, 2], fps: 6 }] },
    { verb: 'talk', when: [], then: [{ type: 'play_animation', object: 'crab', frames: [4] }] },
    { verb: 'look', when: [], then: [{ type: 'play_animation', object: 'crab' }] },
  ])],
} as unknown as Adventure);

afterEach(() => { vi.useRealTimers(); });

describe('play_animation frames', () => {
  it('offers the one-shot for its own run while it plays, then the loop again', () => {
    vi.useFakeTimers();
    const e = make();
    expect(e.getAnimationOnce('crab', 4)).toBeUndefined();
    e.interact('crab', 'hand');
    expect(e.getAnimationRun('crab')).toBe(1);
    expect(e.getAnimationOnce('crab', 4)).toEqual({ frames: [2, 3, 2], fps: 6 });
    vi.advanceTimersByTime(1000);                  // 3 frames at 6 fps = 0.5 s (+0.25 s grace): played out
    expect(e.getAnimationOnce('crab', 4)).toBeUndefined();
  });
  it('without fps it plays at the sprite frame rate; a plain play_animation drops the one-shot', () => {
    vi.useFakeTimers();
    const e = make();
    e.interact('crab', 'talk');
    expect(e.getAnimationOnce('crab', 4)).toEqual({ frames: [4], fps: 4 });
    e.interact('crab', 'look');
    expect(e.getAnimationRun('crab')).toBe(2);
    expect(e.getAnimationOnce('crab', 4)).toBeUndefined();
  });
});
