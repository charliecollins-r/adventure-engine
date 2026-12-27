/**
 * The hover name beside the cursor (setting.hover_names, GameView) never sits under a line on screen (Blackmarsh's
 * first-room panel, round 3: the roach's name tucked under the caption while he talked to it): GameView puts it on
 * the other side of the cursor when it would overlap a subtitle, and hides it while both sides do.
 */
export interface Rect { left: number; top: number; right: number; bottom: number }

/** Two screen rectangles overlap by more than `slack` px each way (a hairline touch is not a cover). */
export function labelOverlaps(a: Rect, b: Rect, slack = 1): boolean {
  return Math.min(a.right, b.right) - Math.max(a.left, b.left) > slack && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > slack;
}
