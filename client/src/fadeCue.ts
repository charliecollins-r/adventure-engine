// The `visual_cue` screen cues as AdventurePlayer draws them (Follow the Water round 24): which cue shows over a game
// that has just ended, and the fade to black's keyframes.
//
// A pulse or a shake stops at game over (the card is up; the room under it is at rest). A fade to black plays out:
// the end card is staged to come in the black (the finale's dip after the launch beaches), and the black hiding the
// moment the game was over popped the room back up bright under a card still fading in, which read as the fade
// coming back to the same shot. It holds its black and fades up behind the card as its own timing says.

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
