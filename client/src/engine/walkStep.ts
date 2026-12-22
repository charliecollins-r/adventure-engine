/**
 * Walking by elapsed time (TECHNICAL_DEEP_DIVE → Click-to-walk): each animation frame moves the hero by the real time
 * since the last one, so he covers the same ground per second at 15 fps as at 60. The path is exact geometry (a
 * polyline inside the floor, walkable.ts findPath), and he only ever moves ALONG it, so a long frame can't carry him
 * through a blocked edge; but his speed changes with depth along the way, so a long frame is taken in sub-steps of
 * at most WALK_SUBSTEP seconds, each at the speed of the spot it starts from, and a stall (a hidden tab, a debugger)
 * counts for at most WALK_MAX_FRAME seconds.
 *
 * Until Dec 20 2026 a frame counted for at most 0.05 s and nothing more: below 20 fps he waded.
 */
export const WALK_SUBSTEP = 0.05;
export const WALK_MAX_FRAME = 0.25;

export interface WalkProgress {
  /** Distance covered along the path (game units) and time spent walking (seconds: the walk cycle's clock). */
  travelled: number;
  walkTime: number;
}

export interface WalkAdvance extends WalkProgress {
  /** The seconds this frame counted for (after the stall cap). */
  dt: number;
  /** The speed of the last sub-step (units a second): what the paced motion's stride is drawn from. */
  speed: number;
}

/**
 * Advance a walk by `elapsed` seconds. `speedAt(travelled)` is his speed at that distance along the path (depth
 * scaling, the floor's own speed). `length` stops the sub-steps at the path's end (he never overshoots a corner's
 * speed change past it). A frame of 0.05 s or less is one step, exactly as before.
 */
export function advanceWalk(p: WalkProgress, elapsed: number, speedAt: (travelled: number) => number, length = Infinity): WalkAdvance {
  const dt = Math.min(WALK_MAX_FRAME, Math.max(0, Number.isFinite(elapsed) ? elapsed : 0));
  let { travelled, walkTime } = p;
  let left = dt;
  let speed = speedAt(travelled);
  // at most ceil(0.25 / 0.05) = 5 sub-steps (the epsilon keeps float crumbs from adding a sixth)
  while (left > 1e-9) {
    const d = Math.min(WALK_SUBSTEP, left);
    speed = speedAt(travelled);
    travelled += Math.max(0, speed) * d;
    walkTime += d;
    left -= d;
    if (travelled >= length) { walkTime += left; break; }
  }
  return { travelled, walkTime, dt, speed };
}

/**
 * The walk cycle's frame after a step, and whether a footstep falls in it. A step sounds as the cycle enters a plant
 * frame (every `round(columns / 2)` frames from the walk's start). When a long frame skips right over a plant frame,
 * its step still sounds (once: a stall never fires a burst), late rather than lost.
 */
export function walkFrame(walkTime: number, frameRate: number, columns: number, lastFrame: number): { frameNo: number; changed: boolean; step: boolean } {
  const frameNo = Math.floor(walkTime * frameRate);
  if (frameNo === lastFrame) return { frameNo, changed: false, step: false };
  const every = Math.max(1, Math.round(columns / 2));
  // a plant frame in (lastFrame, frameNo]: the first multiple of `every` after lastFrame
  const nextPlant = (Math.floor(lastFrame / every) + 1) * every;
  return { frameNo, changed: true, step: nextPlant <= frameNo };
}

/** A traverse's `fade_out`: how opaque the hero is drawn with `left` units of the route still to go, at `speed` units
 *  a second, fading over the last `fadeOut` seconds (1 until then, 0 at the end; a straight ramp). */
export function fadeOutOpacity(left: number, speed: number, fadeOut: number): number {
  if (!(fadeOut > 0) || !(speed > 0)) return 1;
  return Math.max(0, Math.min(1, left / speed / fadeOut));
}
