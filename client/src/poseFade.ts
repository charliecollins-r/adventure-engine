// A pose that stands in for the hero (`play_pose` with a sprite `fade_in`/`fade_out`) changes figure one at a time,
// never as a cross-dissolve with two of him on screen (the independent panel's round 7 on Tilly: for a few frames she
// stood on the floor and, as a ghost, on the toy chest's lid). The figure leaving (the hero, or the last pose's
// sprite fading out) fades away first; only then does the next fade in. Presentation only: the engine's state and
// timing are untouched, only when each opacity ramp starts.

/** Seconds a pose sprite's fade-in waits: until the figure leaving it has gone (`clearAt`, performance.now() ms). */
export function poseFadeInDelay(clearAt: number, now: number): number {
  return Math.max(0, clearAt - now) / 1000;
}

/**
 * The hero's opacity while a pose takes his place or gives it back, or undefined once he is fully himself.
 * `out`: from 1 to 0 over `ms` from `start` (the pose's sprite fades in after it).
 * `in`: 0 until `start + wait` (the pose's sprite fading out first), then up to 1 over `ms`.
 */
export function heroPoseFade(kind: 'out' | 'in' | null, now: number, start: number, ms: number, wait = 0): number | undefined {
  if (!kind || ms <= 0) return undefined;
  const t = Math.max(0, Math.min(1, (now - start - (kind === 'in' ? wait : 0)) / ms));
  if (t >= 1) return undefined;
  return kind === 'out' ? 1 - t : t;
}

/** Whether a pose fade is still running (a frame is needed). */
export function poseFadeRunning(kind: 'out' | 'in' | null, now: number, start: number, ms: number, wait = 0): boolean {
  return !!kind && ms > 0 && now < start + (kind === 'in' ? wait : 0) + ms;
}

/**
 * The frame a one-shot sprite (`loop: false`) shows while it fades out: its last, where it stopped. The fading copy is
 * drawn afresh, and started over it showed frame 0 again (Tilly's climb into the armchair stood her back beside the
 * chair as it faded, round 7).
 */
export function lastFrameOf(sprite: { columns: number; sequence?: number[] }): number {
  return sprite.sequence?.length ? sprite.sequence[sprite.sequence.length - 1] : Math.max(0, sprite.columns - 1);
}
