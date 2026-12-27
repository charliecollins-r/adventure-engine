/**
 * The hover name beside the cursor (setting.hover_names, GameView) never sits under a line on screen (Blackmarsh's
 * first-room panel, round 3: the roach's name tucked under the caption while he talked to it): GameView puts it on
 * the other side of the cursor when it would overlap a subtitle, and hides it while both sides do. Nor does it sit on
 * another thing's sprite (Follow the Water's first-room panel, round 3: "Survival tin" over the machete's blade, the one
 * pickup the room's hints point at): of the spots round the cursor it takes the first clear of both (chooseLabelSpot).
 */
export interface Rect { left: number; top: number; right: number; bottom: number }

/** Two screen rectangles overlap by more than `slack` px each way (a hairline touch is not a cover). */
export function labelOverlaps(a: Rect, b: Rect, slack = 1): boolean {
  return Math.min(a.right, b.right) - Math.max(a.left, b.left) > slack && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > slack;
}

/**
 * Which of the label's candidate spots to use: the first that covers no line and no sprite; else the first that
 * covers no line (a sprite under the name is a lesser harm than a line); -1 when every spot covers a line (hide it).
 * `spots` are in order of preference (the usual spot first).
 */
export function chooseLabelSpot(spots: Rect[], lines: Rect[], sprites: Rect[]): number {
  const clearOf = (r: Rect, of: Rect[]) => !of.some((b) => labelOverlaps(r, b));
  const best = spots.findIndex((r) => clearOf(r, lines) && clearOf(r, sprites));
  return best >= 0 ? best : spots.findIndex((r) => clearOf(r, lines));
}
