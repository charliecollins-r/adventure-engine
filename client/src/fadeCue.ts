// The `visual_cue` screen cues as AdventurePlayer draws them (Follow the Water round 24): which cue shows over a game
// that has just ended, and the fade to black's keyframes.
//
// A pulse or a shake stops at game over (the card is up; the room under it is at rest). A fade to black plays out:
// the end card is staged to come in the black (the finale's dip after the launch beaches), and the black hiding the
// moment the game was over popped the room back up bright under a card still fading in, which read as the fade
// coming back to the same shot. It holds its black and fades up behind the card as its own timing says.
//
// Round 25 (Follow the Water, the panel: the room brightened behind the win card about 1.5 s after it came in): a game
// that ends while the fade is still going down or holding its black keeps the black under the card for good
// (`holdsBlack`); only a fade already coming back up when the game ends plays out as timed.

export interface ScreenFade { down: number; hold: number; up: number }
export interface ScreenCue { fade?: ScreenFade }

/** Whether a screen cue is drawn now: a fade always plays out; any other cue only while the game is on. */
export function cueShows(cue: ScreenCue | null | undefined, gameOver: boolean): boolean {
  if (!cue) return false;
  return !!cue.fade || !gameOver;
}

/** The fade's keyframe stops: black from `a`% to `b`% of `total` seconds. */
export function fadeStops(f: ScreenFade): { total: number; a: number; b: number } {
  const total = f.down + f.hold + f.up;
  if (!(total > 0)) return { total: 0, a: 0, b: 100 };
  return { total, a: (f.down / total) * 100, b: ((f.down + f.hold) / total) * 100 };
}

/** A game that ended at `endedAt` (ms) during a fade begun at `startedAt` (ms): whether the black stays under the end
 *  card, and how long it still takes to reach full black (seconds), or null when the fade was already coming back up
 *  (or over) when the game ended. */
export function holdsBlack(f: ScreenFade | undefined, startedAt: number, endedAt: number): { fadeIn: number } | null {
  if (!f) return null;
  const upAt = startedAt + (f.down + f.hold) * 1000;
  if (!(endedAt >= startedAt && endedAt < upAt)) return null;
  return { fadeIn: Math.max(0, (startedAt + f.down * 1000 - endedAt) / 1000) };
}

/** The fade's opacity `ms` after it began: up over `down`, black through `hold`, back to clear over `up`.
 *  AdventurePlayer sets it every animation frame from this (not a CSS animation): a CSS opacity animation runs on the
 *  compositor, which goes on fading while the main thread is still busy drawing the room a set_view in the black
 *  changed, so the fade came back up onto the LAST room and the new one cut in after it (Follow the Water's wall walk
 *  and stairs, Dec 27 2026). Driven from the main thread's frames, the black can only lift over a frame that already
 *  shows the room as it is. */
export function fadeOpacityAt(f: ScreenFade, ms: number): number {
  const t = ms / 1000;
  if (!(t > 0)) return f.down > 0 ? 0 : 1;
  if (t < f.down) return t / f.down;
  if (t < f.down + f.hold) return 1;
  if (t < f.down + f.hold + f.up) return 1 - (t - f.down - f.hold) / f.up;
  return 0;
}
