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
 * Which of the label's candidate spots to use: the first that covers no line, no face and no sprite; else the first
 * that covers no line and no face (a sprite under the name is a lesser harm); -1 when every spot covers a line or a
 * face (hide it).
 * `spots` are in order of preference (the usual spot first).
 */
export function chooseLabelSpot(spots: Rect[], lines: Rect[], sprites: Rect[], faces: Rect[] = []): number {
  const clearOf = (r: Rect, of: Rect[]) => !of.some((b) => labelOverlaps(r, b));
  // a face is kept clear like a line (Tilly's polish lead, round 8: "Toy Shelf" across her face on the chest): never
  // covered, the name hidden when every spot would cover one
  const best = spots.findIndex((r) => clearOf(r, lines) && clearOf(r, faces) && clearOf(r, sprites));
  return best >= 0 ? best : spots.findIndex((r) => clearOf(r, lines) && clearOf(r, faces));
}

/**
 * The hero's head and shoulders on screen: the top part of his drawn frame, which the hover name keeps off as it keeps
 * off a sprite (Tilly's independent panel, round 7: standing in the open doorway, "Round Door" sat on her face). The
 * whole figure would push the name off most things he stands near; the face is what a name must never hide.
 */
export function heroHeadRect(frame: Rect, share = 0.45): Rect | null {
  const h = frame.bottom - frame.top, w = frame.right - frame.left;
  if (!(h > 0 && w > 0)) return null;
  return { left: frame.left, top: frame.top, right: frame.right, bottom: frame.top + h * share };
}
