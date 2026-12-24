import { describe, expect, it } from 'vitest';
import { advanceWalk, fadeOutOpacity, walkFrame, WALK_MAX_FRAME, WALK_SUBSTEP } from './walkStep';

/** Walk for `seconds` at `fps` frames a second; returns the distance covered. */
function walkFor(seconds: number, fps: number, speedAt: (t: number) => number): number {
  let p = { travelled: 0, walkTime: 0 };
  const frames = Math.round(seconds * fps);
  for (let i = 0; i < frames; i++) p = advanceWalk(p, 1 / fps, speedAt);
  return p.travelled;
}

describe('walkStep', () => {
  it('covers the same ground per second at any frame rate', () => {
    const flat = () => 120;
    for (const fps of [60, 30, 20, 15, 10, 5]) expect(walkFor(4, fps, flat)).toBeCloseTo(480, 6);
  });

  it('the old 50 ms cap lost a quarter of the distance at 15 fps; this does not', () => {
    const old = (fps: number) => { let d = 0; for (let i = 0; i < 4 * fps; i++) d += 120 * Math.min(0.05, 1 / fps); return d; };
    expect(old(15)).toBeCloseTo(360, 6);
    expect(walkFor(4, 15, () => 120)).toBeCloseTo(480, 6);
  });

  it('a frame of 50 ms or less is one step at the speed where it starts (as before)', () => {
    let calls = 0;
    const a = advanceWalk({ travelled: 10, walkTime: 1 }, 0.04, (t) => { calls++; return 100 + t; });
    expect(a.travelled).toBeCloseTo(10 + 110 * 0.04, 9);
    expect(a.walkTime).toBeCloseTo(1.04, 9);
    expect(calls).toBe(2);   // once for the reported speed, once for the step
    expect(a.dt).toBeCloseTo(0.04, 9);
  });

  it('a long frame is taken in sub-steps, each at its own spot\'s speed', () => {
    // speed drops to a crawl past 10 units (walking up the room): one big step would overshoot far into the slow part
    const speedAt = (t: number) => (t < 10 ? 200 : 20);
    const a = advanceWalk({ travelled: 0, walkTime: 0 }, 0.2, speedAt);
    expect(a.travelled).toBeCloseTo(10 + 20 * 0.15, 6);   // one fast sub-step, three slow ones
    expect(a.travelled).toBeLessThan(200 * 0.2);
    // and at 60 fps the same 0.2 s lands within a sub-step's worth of it
    let p = { travelled: 0, walkTime: 0 };
    for (let i = 0; i < 12; i++) p = advanceWalk(p, 1 / 60, speedAt);
    expect(Math.abs(p.travelled - a.travelled)).toBeLessThan(200 * WALK_SUBSTEP);
  });

  it('a stall counts for a quarter second at most, never a teleport', () => {
    const a = advanceWalk({ travelled: 0, walkTime: 0 }, 30, () => 150);
    expect(a.dt).toBe(WALK_MAX_FRAME);
    expect(a.travelled).toBeCloseTo(150 * WALK_MAX_FRAME, 6);
    expect(advanceWalk({ travelled: 5, walkTime: 2 }, -1, () => 150).travelled).toBe(5);
    expect(advanceWalk({ travelled: 5, walkTime: 2 }, NaN, () => 150).travelled).toBe(5);
    expect(advanceWalk({ travelled: 5, walkTime: 2 }, Infinity, () => 150).travelled).toBe(5);
  });

  it('stops sub-stepping at the path\'s end but keeps the cycle\'s clock in step with real time', () => {
    const a = advanceWalk({ travelled: 0, walkTime: 0 }, 0.25, () => 100, 6);
    expect(a.travelled).toBeGreaterThanOrEqual(6);
    expect(a.travelled).toBeLessThanOrEqual(10);
    expect(a.walkTime).toBeCloseTo(0.25, 9);
  });

  it('a negative speed never walks him backwards', () => {
    expect(advanceWalk({ travelled: 5, walkTime: 0 }, 0.1, () => -50).travelled).toBe(5);
  });

  it('a footstep falls as the cycle enters a plant frame (0 and columns / 2)', () => {
    // six columns at 8 fps: plants on frames 0, 3, 6, 9…
    const steps: number[] = [];
    let last = -1;
    for (let t = 0; t < 1.5; t += 1 / 60) {
      const f = walkFrame(t, 8, 6, last);
      if (f.changed) { if (f.step) steps.push(f.frameNo); last = f.frameNo; }
    }
    expect(steps).toEqual([0, 3, 6, 9]);
  });

  it('a long frame that skips a plant frame still sounds its step, once', () => {
    expect(walkFrame(0.55, 8, 6, 2)).toEqual({ frameNo: 4, changed: true, step: true });     // 2 → 4, over the plant on 3
    expect(walkFrame(0.55, 8, 6, 3)).toEqual({ frameNo: 4, changed: true, step: false });    // 3 → 4: the plant already sounded
    expect(walkFrame(2.0, 8, 6, 2)).toEqual({ frameNo: 16, changed: true, step: true });     // a stall: one step, not five
    expect(walkFrame(0.3, 8, 6, 2)).toEqual({ frameNo: 2, changed: false, step: false });
  });

  it('the same number of footsteps at 12 fps as at 60', () => {
    const count = (fps: number) => { let n = 0, last = -1; for (let i = 0; i <= 3 * fps; i++) { const f = walkFrame(i / fps, 7.4, 6, last); if (f.changed) { if (f.step) n++; last = f.frameNo; } } return n; };
    expect(count(12)).toBe(count(60));
  });
});

describe('fadeOutOpacity (a traverse\'s fade_out)', () => {
  it('is full until the last fade_out seconds, then ramps straight down to 0 at the end', () => {
    expect(fadeOutOpacity(100, 50, 1)).toBe(1);       // 2 s left
    expect(fadeOutOpacity(50, 50, 1)).toBe(1);        // 1 s left: the fade starts
    expect(fadeOutOpacity(25, 50, 1)).toBeCloseTo(0.5);
    expect(fadeOutOpacity(0, 50, 1)).toBe(0);
    expect(fadeOutOpacity(-3, 50, 1)).toBe(0);
  });
  it('no fade_out (or no speed) never fades', () => {
    expect(fadeOutOpacity(0, 50, 0)).toBe(1);
    expect(fadeOutOpacity(0, 0, 1)).toBe(1);
  });
});
