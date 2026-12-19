import { describe, it, expect } from 'vitest';
import { followSize, pickSize, SIZE_TELEPORT } from './sizes';
import { spriteAt } from './introTimeline';

// character.size_change and intro sprite sizes (ADVENTURE_SCHEMA → Size and perspective)
const ladder = [2, 1.5, 1.25, 0.8, 0.6, 0.5].map((size) => ({ size, file: `s${size}.png`, frame_width: 10, frame_height: 10 }));
const base = { file: 'own.png', frame_width: 10, frame_height: 10, scale: 2, sizes: ladder };

describe('size_change', () => {
  it('follows a walk at once (small changes are never eased)', () => {
    let f = followSize(null, 1, 100, 500, 'lane', 0, 0.4);
    for (let i = 1; i <= 20; i++) {
      f = followSize(f, 1 + i * 0.02, 100, 500 + i * 2, 'lane', i * 16, 0.4);
      expect(f.shown).toBeCloseTo(1 + i * 0.02);
      expect(f.from).toBeNull();
    }
  });

  it('eases a jump in place through every drawn size between', () => {
    let f = followSize(null, 0.5, 100, 500, 'v', 0, 0.4);
    f = followSize(f, 2, 100, 500, 'v', 1000, 0.4);
    expect(f.shown).toBeCloseTo(0.5);                // starts where it was
    expect(f.from).toBe(0.5);
    const picked: number[] = [];
    for (let t = 1000; t <= 1450; t += 16) {
      f = followSize(f, 2, 100, 500, 'v', t, 0.4);
      const p = pickSize(base, f.shown, true).size;
      if (picked.at(-1) !== p) picked.push(p);
    }
    expect(picked).toEqual([0.5, 0.6, 0.8, 1, 1.25, 1.5, 2]);   // one drawn size after the next, the own sheet too
    expect(f.shown).toBe(2);
    expect(f.from).toBeNull();
  });

  it('keeps easing toward a target that moves on', () => {
    let f = followSize(null, 1, 100, 500, 'v', 0, 0.4);
    f = followSize(f, 2, 100, 500, 'v', 0, 0.4);
    f = followSize(f, 2.02, 100, 502, 'v', 200, 0.4);
    expect(f.shown).toBeGreaterThan(1.3);
    expect(f.shown).toBeLessThan(1.5);
    f = followSize(f, 2.04, 100, 504, 'v', 401, 0.4);
    expect(f.shown).toBe(2.04);
  });

  it('snaps on a new room, a teleport, reduced motion (seconds 0) and without the setting', () => {
    const f = followSize(null, 0.5, 100, 500, 'a', 0, 0.4);
    expect(followSize(f, 2, 100, 500, 'b', 10, 0.4).shown).toBe(2);
    expect(followSize(f, 2, 100 + SIZE_TELEPORT + 1, 500, 'a', 10, 0.4).shown).toBe(2);
    expect(followSize(f, 2, 100, 500, 'a', 10, 0).shown).toBe(2);
  });
});

describe('intro sprite sizes', () => {
  it('grows evenly by ratio along a glide and draws each size with its own sheet', () => {
    const s = { ...base, columns: 1, frame_rate: 0, at: [100, 400] as [number, number], size: 0.5,
      move: { to: [100, 600] as [number, number], size: 2, seconds: 4 }, fade: 0 };
    expect(spriteAt(s, 0).size).toBeCloseTo(0.5);
    expect(spriteAt(s, 2).size).toBeCloseTo(1);      // halfway in ratio, eased halfway in time
    expect(spriteAt(s, 4).size).toBeCloseTo(2);
    expect(spriteAt({ ...s, move: undefined }, 3).size).toBe(0.5);
    expect(pickSize(base, spriteAt(s, 4).size, true).file).toBe('s2.png');
  });
});
