import { describe, it, expect } from 'vitest';
import { lineSeconds, cameraAt, coverCamera, spriteAt, ease, cueSeconds, dissolveAlpha, sceneLoopVolume, introSkipLands, LOOP_VOLUME } from './introTimeline';
import type { IntroSprite } from './types';

const sprite = (extra: Partial<IntroSprite> = {}): IntroSprite => ({
  file: 'a.png', frame_width: 100, frame_height: 100, columns: 4, frame_rate: 2, scale: 1, at: [100, 500], ...extra,
});

describe('intro timeline', () => {
  it('times a line by its voice clip, else by its length with a 3 s floor', () => {
    expect(lineSeconds({ text: 'Hi' }, 5)).toBeCloseTo(5.3);
    expect(lineSeconds({ text: 'Hi' })).toBe(3);
    expect(lineSeconds({ text: 'x'.repeat(100) })).toBeCloseTo(6);
    expect(lineSeconds({ text: 'Hi' }, NaN)).toBe(3);
  });

  it('eases the camera from its start to its end', () => {
    const cam = { from: { zoom: 1 }, to: { zoom: 1.2, y: -40 }, seconds: 10 };
    expect(cameraAt(cam, 0)).toEqual({ zoom: 1, x: 0, y: 0 });
    expect(cameraAt(cam, 20)).toEqual({ zoom: 1.2, x: 0, y: -40 });
    expect(cameraAt(cam, 5).zoom).toBeCloseTo(1.1);
    expect(cameraAt(undefined, 3)).toEqual({ zoom: 1, x: 0, y: 0 });
    // `delay`: held at `from`, then the move in its own `seconds` (a push-in kept for the last moment)
    const late = { from: { zoom: 1.06 }, to: { zoom: 1.3 }, seconds: 1.5, delay: 5.5 };
    expect(cameraAt(late, 0).zoom).toBeCloseTo(1.06);
    expect(cameraAt(late, 5.5).zoom).toBeCloseTo(1.06);
    expect(cameraAt(late, 6.25).zoom).toBeGreaterThan(1.06);
    expect(cameraAt(late, 6.25).zoom).toBeLessThan(1.3);
    expect(cameraAt(late, 7).zoom).toBeCloseTo(1.3);
    expect(cameraAt(late, 20).zoom).toBeCloseTo(1.3);
    expect(ease(-1)).toBe(0);
    expect(ease(2)).toBe(1);
  });

  it('moves, scales and spins a sprite and respects delay and until', () => {
    const s = sprite({ move: { to: [300, 100], scale: 0.5, seconds: 4 }, spin: 90, delay: 1, until: 9, fade: 0 });
    expect(spriteAt(s, 0.5).visible).toBe(false);
    const mid = spriteAt(s, 3);
    expect(mid.x).toBeCloseTo(200);
    expect(mid.scale).toBeCloseTo(0.75);
    expect(mid.rotation).toBeCloseTo(180);
    expect(spriteAt(s, 6).x).toBe(300);
    expect(spriteAt(s, 9.5).visible).toBe(false);
  });

  it('plays frames in a custom order, looping or holding the last', () => {
    const s = sprite({ frames: [0, 0, 3], frame_rate: 1 });
    expect([0, 1, 2, 3].map((t) => spriteAt(s, t + 0.1).column)).toEqual([0, 0, 3, 0]);
    expect(spriteAt({ ...s, loop: false }, 10).column).toBe(3);
  });
});

describe('intro cues', () => {
  it('resolves start, line:N and end, and null until they happen', () => {
    const times = { lines: [0.8, 12.4], end: null };
    expect(cueSeconds(undefined, times)).toBe(0);
    expect(cueSeconds('start', times)).toBe(0);
    expect(cueSeconds('line:2', times)).toBe(12.4);
    expect(cueSeconds('line:3', times)).toBeNull();
    expect(cueSeconds('end', times)).toBeNull();
    expect(cueSeconds('end', { lines: [], end: 20 })).toBe(20);
  });
});

describe('the cutscene camera never shows past the picture', () => {
  // the painting covers 960x720 at zoom 1; on screen its left edge sits at (-480 - x) * zoom + 480 (+ shake), and so on
  const edges = (c: { zoom: number; x: number; y: number }, sh = 0) => ({
    left: (-480 - c.x) * c.zoom + 480 + sh, right: (480 - c.x) * c.zoom + 480 - sh,
    top: (-360 - c.y) * c.zoom + 360 + sh, bottom: (360 - c.y) * c.zoom + 360 - sh,
  });
  const covers = (c: { zoom: number; x: number; y: number }, sh = 0) => {
    const e = edges(c, sh);
    return e.left <= 1e-9 && e.right >= 960 - 1e-9 && e.top <= 1e-9 && e.bottom >= 720 - 1e-9;
  };

  it('leaves a move that stays inside the picture alone', () => {
    expect(coverCamera({ zoom: 1.14, x: 40, y: -30 })).toEqual({ zoom: 1.14, x: 40, y: -30 });
    expect(coverCamera({ zoom: 1, x: 0, y: 0 })).toEqual({ zoom: 1, x: 0, y: 0 });
  });

  it('clamps a pan past the edge (The Harvest\'s old stars shot: x 115 at zoom 1.14 showed a black band on the right)', () => {
    const c = coverCamera({ zoom: 1.14, x: 115, y: 40 });
    expect(c.x).toBeCloseTo(480 * (1 - 1 / 1.14));
    expect(c.y).toBe(40);
    expect(covers(c)).toBe(true);
    expect(Math.abs(coverCamera({ zoom: 1, x: 0, y: -30 }).y)).toBe(0);   // no zoom, no room to pan
  });

  it('never zooms out past the picture', () => {
    expect(coverCamera({ zoom: 0.8, x: 0, y: 0 }).zoom).toBe(1);
  });

  it('covers a shake: zooms just enough and keeps the pan that far from each edge', () => {
    for (const sh of [1.5, 2, 3]) {
      for (const cam of [{ zoom: 1, x: 0, y: 0 }, { zoom: 1.14, x: 115, y: -60 }, { zoom: 1.02, x: -40, y: 30 }]) {
        const c = coverCamera(cam, sh);
        expect(covers(c, sh)).toBe(true);
        expect(covers({ ...c }, -sh)).toBe(true);
      }
    }
    expect(coverCamera({ zoom: 1, x: 0, y: 0 }, 3).zoom).toBeCloseTo(1 + 3 / 360);
  });

  it('every point of an eased move is covered', () => {
    const move = { from: { zoom: 1 }, to: { zoom: 1.14, x: 115, y: 40 }, seconds: 14 };
    for (let t = 0; t <= 14; t += 0.5) expect(covers(coverCamera(cameraAt(move, t)))).toBe(true);
  });
});

describe('a dissolve between intro scenes', () => {
  it('fades the outgoing frame from whole to nothing over its seconds, eased', () => {
    expect(dissolveAlpha(0, 1.6)).toBe(1);
    expect(dissolveAlpha(0.8, 1.6)).toBeCloseTo(0.5, 5);
    expect(dissolveAlpha(0.2, 1.6)).toBeGreaterThan(0.9);          // eased: slow to start
    expect(dissolveAlpha(1.6, 1.6)).toBe(0);
    expect(dissolveAlpha(5, 1.6)).toBe(0);
  });
});

describe('a scene loop\'s volume (loop_volume)', () => {
  it('defaults to the mixer\'s loop gain', () => {
    expect(sceneLoopVolume({})).toBe(LOOP_VOLUME);
    expect(LOOP_VOLUME).toBe(0.7);
  });
  it('takes the scene\'s loop_volume, clamped to 0..1', () => {
    expect(sceneLoopVolume({ loop_volume: 0.35 })).toBe(0.35);
    expect(sceneLoopVolume({ loop_volume: 0 })).toBe(0);
    expect(sceneLoopVolume({ loop_volume: 2 })).toBe(1);
    expect(sceneLoopVolume({ loop_volume: -1 })).toBe(0);
    expect(sceneLoopVolume({ loop_volume: Number.NaN })).toBe(LOOP_VOLUME);
  });
});

describe('skipping the opening cinematic', () => {
  it('lands in a playable prologue when there is one (it has its own skip)', () => {
    expect(introSkipLands(true)).toBe('prologue');
  });
  it('lands at the game\'s start without one', () => {
    expect(introSkipLands(false)).toBe('start');
  });
});
