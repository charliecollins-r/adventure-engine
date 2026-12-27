import { describe, expect, it, vi } from 'vitest';
import { neighbourBackgrounds, neighbourViews, pictureReady } from './roomFade';
import type { Adventure } from './engine/types';

const adventure = {
  views: [
    { id: 'crash', background_file: 'backgrounds/crash.webp', objects: ['to_creek', 'climb', 'tin'] },
    { id: 'creek', background_file: 'backgrounds/creek.webp', objects: ['to_crash'] },
    { id: 'canopy', background_file: 'backgrounds/canopy.webp', objects: [] },
    { id: 'night', background_file: 'backgrounds/crash.webp', objects: [] },
  ],
  objects: [
    { id: 'to_creek', interactions: [{ verb: 'move', then: [{ type: 'set_view', view: 'creek' }] }] },
    // a set_view deep in a scripted walk's then, behind a delay
    { id: 'climb', interactions: [{ verb: 'move', then: [{ type: 'traverse', path: [], then: [{ type: 'delay_then', seconds: 0.1,
      effects: [{ type: 'set_view', view: 'canopy' }, { type: 'set_view', view: 'night' }, { type: 'set_view', view: 'crash' }] }] }] }] },
    { id: 'tin', interactions: [{ verb: 'look', then: [{ type: 'message', text: 'A tin.' }] }] },
    { id: 'to_crash', interactions: [{ verb: 'move', then: [{ type: 'set_view', view: 'crash' }] }] },
  ],
} as unknown as Adventure;

describe('the rooms one door away', () => {
  it('finds every set_view in the view\'s objects, however deep, never the view itself', () => {
    expect(neighbourViews(adventure, 'crash').sort()).toEqual(['canopy', 'creek', 'night']);
    expect(neighbourViews(adventure, 'creek')).toEqual(['crash']);
    expect(neighbourViews(adventure, 'nowhere')).toEqual([]);
  });
  it('lists their pictures once, leaving out a picture this room already shows', () => {
    expect(neighbourBackgrounds(adventure, 'crash').sort()).toEqual(['backgrounds/canopy.webp', 'backgrounds/creek.webp']);
  });
});

describe('waiting for a room\'s picture', () => {
  it('resolves when the picture is decoded', async () => {
    let decoded!: () => void;
    const img = { decode: () => new Promise<void>((r) => { decoded = r; }) } as unknown as HTMLImageElement;
    let done = false;
    const p = pictureReady(img, 10_000).then(() => { done = true; });
    await Promise.resolve();
    expect(done).toBe(false);
    decoded();
    await p;
    expect(done).toBe(true);
  });
  it('resolves on a broken picture, and after the cap on one that never comes', async () => {
    await pictureReady({ decode: () => Promise.reject(new Error('EncodingError')) } as unknown as HTMLImageElement, 10_000);
    vi.useFakeTimers();
    try {
      let done = false;
      const p = pictureReady({ decode: () => new Promise(() => {}) } as unknown as HTMLImageElement, 2500).then(() => { done = true; });
      await vi.advanceTimersByTimeAsync(2400);
      expect(done).toBe(false);
      await vi.advanceTimersByTimeAsync(200);
      await p;
      expect(done).toBe(true);
    } finally { vi.useRealTimers(); }
  });
});
