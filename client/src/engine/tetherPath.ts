/**
 * The SVG path of a tether (a diver's hose, a rope) from its fixed end through `via`/`rest` points to the figure.
 * The first stretch hangs in a sagging curve; from the first point on the line runs through every point as a smooth
 * curve (Catmull-Rom as cubic Béziers), never a corner: a hose laid along the floor bends, it doesn't kink at right
 * angles (the Marguerite, round 10). The tangent at the first point carries on from the sag's curve. Every call makes
 * the same commands for the same number of points, so two paths can be animated between (the figure's bob).
 */
export type Pt = [number, number];

const f = (n: number) => Math.round(n * 100) / 100;

export function tetherPath(from: Pt, sag: number, points: Pt[], end: Pt): string {
  const [x1, y1] = from;
  if (!points.length) return `M ${x1} ${y1} Q ${(x1 + end[0]) / 2} ${Math.max(y1, end[1]) + sag} ${end[0]} ${end[1]}`;
  const [ax, ay] = points[0];
  const q: Pt = [(x1 + ax) / 2, Math.max(y1, ay) + sag];
  let path = `M ${x1} ${y1} Q ${q[0]} ${q[1]} ${ax} ${ay}`;
  const chain: Pt[] = [...points, end];
  for (let i = 0; i < chain.length - 1; i++) {
    const p1 = chain[i], p2 = chain[i + 1];
    // before the first point stands the sag's control point, so the curve leaves it the way the sag came in
    const p0: Pt = i === 0 ? q : chain[i - 1];
    const p3: Pt = chain[i + 2] ?? p2;
    const c1: Pt = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
    const c2: Pt = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
    path += ` C ${f(c1[0])} ${f(c1[1])} ${f(c2[0])} ${f(c2[1])} ${p2[0]} ${p2[1]}`;
  }
  return path;
}

/** Where a resting line meets the floor (screen px): under the clip `x`, or `restBehind` (960x720 units, times `scaleX`)
 *  further behind the figure on a side-on frame (`behind` -1 left, 1 right, 0 none), so it rises up his back. On a
 *  front or back frame (`behind` 0), `restSide` units to the side the line comes from (`toward` -1 left, 1 right), so
 *  it rises behind his shoulder instead of dropping out between his legs. */
export function restX(x: number, behind: -1 | 0 | 1, restBehind: number | undefined, scaleX: number,
  restSide?: number, toward: -1 | 1 = 1): number {
  if (behind === 0) return x + toward * (restSide ?? 0) * scaleX;
  return x + behind * (restBehind ?? 0) * scaleX;
}

/** A resting line never comes down beyond the last fixed point it comes from (`lastFixed`, screen px) on the far side
 *  from the figure at `x`: laid `rest_side`/`rest_behind` past it, the line doubled back on itself in a hairpin (the
 *  Marguerite's boiler ledge, a few steps right of the ladder's head the hose came up, ran left and turned back). Then
 *  it comes down halfway between that point and the figure. */
export function restClamp(rx: number, lastFixed: number, x: number): number {
  if (lastFixed <= x && rx < lastFixed) return (lastFixed + x) / 2;
  if (lastFixed >= x && rx > lastFixed) return (lastFixed + x) / 2;
  return rx;
}

/** Which way is behind the figure on screen for the row drawn: a right-facing row is -1 (his back to the left), flipped
 *  or drawn facing left it is 1, a front or back row 0 (TetherLine's `rest_behind`). */
export function sideBehind(drawn: string, flipped: boolean): -1 | 0 | 1 {
  if (drawn === 'right') return flipped ? 1 : -1;
  if (drawn === 'left') return 1;
  return 0;
}


/** A sprite set's `tether_trail` on a side-on frame (`behind` -1 or 1): its points, given relative to the clip in
 *  960x720 units (x toward the figure's back, y down), as screen px around the clip `end`, farthest first (the order
 *  the line runs from its fixed end). A front or back frame (`behind` 0) or no trail: none. A prone swimmer's hose
 *  rose ruler-straight from the deck to the crown of her helmet across her body (the Marguerite, polish round 5): the
 *  trail lays it back over her shoulders and off behind her feet before it drops.
 *  With `toward` (screen x of the line's next fixed point: its last `via`, or `from`), the trail turns toward it: a
 *  point is kept only while it lies no more than halfway to that x (and `TRAIL_MARGIN` units short of it), so the line
 *  never runs out past the point it is going to, or drops straight down beside it, and doubles back in a U or a hairpin (the Marguerite, polish round 6: past her boots and
 *  back, over the life ring, the steel door, the stair hall's porthole glass and the safe's dial). When none is left
 *  (the next point is ahead of her, or just behind) one short point stays, `TRAIL_SHORT` units behind the clip. A trail
 *  cut short turns down at once through a point `TRAIL_DROP` units under its last point (rising steeply straight to
 *  it, the curve overshot it in a hook over her helmet). Decided by the x's alone, so a bobbing figure's
 *  two paths keep the same number of points. */
export const TRAIL_MARGIN = 24;
export const TRAIL_SHORT = 30;
export const TRAIL_DROP = 40;
export function trailPoints(trail: [number, number][] | undefined, end: Pt, behind: -1 | 0 | 1,
  scaleX: number, scaleY: number, toward?: number): Pt[] {
  if (!trail?.length || behind === 0) return [];
  let kept = trail;
  if (toward !== undefined) {
    const room = (behind * (toward - end[0])) / scaleX;    // units the next point lies behind the clip
    kept = trail.filter(([dx]) => dx <= Math.min(room - TRAIL_MARGIN, room / 2));
    const cut = kept.length < trail.length;
    if (!kept.length) kept = [[Math.min(trail[0][0], TRAIL_SHORT), trail[0][1]]];
    if (cut) {     // cut short: down from the last point kept
      const [lx, ly] = kept[kept.length - 1];
      kept = [...kept, [lx, ly + TRAIL_DROP]];
    }
  }
  return kept.map(([dx, dy]) => [end[0] + behind * dx * scaleX, end[1] + dy * scaleY] as Pt).reverse();
}

/** A line that comes to a fixed point (`corner`, from `prev`) and leaves it almost the way it came (for `next`: an
 *  angle sharper than about 105 degrees), as a hose laid down a wall to the floor and back up to a swimmer above it
 *  does: a second point `r` px on toward `next` along the floor and a little up, so the line turns through a U, never a
 *  V or a cusp (the Marguerite's stair hall, polish round 6). Else the corner alone. Call it with the figure at rest
 *  (not each bob frame), so its two paths keep the same number of points. */
export function bendNeeded(prev: Pt, corner: Pt, next: Pt): boolean {
  const ax = corner[0] - prev[0], ay = corner[1] - prev[1], bx = next[0] - corner[0], by = next[1] - corner[1];
  const la = Math.hypot(ax, ay), lb = Math.hypot(bx, by);
  if (!la || !lb) return false;
  return (ax * bx + ay * by) / (la * lb) < -0.25;
}
export function bendPoint(corner: Pt, next: Pt, r: number): Pt {
  return [corner[0] + (next[0] >= corner[0] ? 1 : -1) * r, corner[1] - r * 0.3];
}

/** The resting line's floor point `corner`, rounded where the line turns back on itself there (it comes along the floor
 *  from `prev` one way and leaves for `next` the other): a second point `r` px past the corner and a little up, so
 *  the curve through both is a U, never a V (the Marguerite's dining saloon and galley, polish round 5). Decided by
 *  the x's alone, so a bobbing figure's line keeps the same number of points and its two paths can be animated. */
export function roundTurn(prev: Pt, corner: Pt, next: Pt, r: number): Pt[] {
  const inDx = corner[0] - prev[0], outDx = next[0] - corner[0];
  if (Math.abs(inDx) < r || Math.abs(outDx) < r || Math.sign(inDx) === Math.sign(outDx)) return [corner];
  return [corner, [corner[0] + Math.sign(inDx) * r, corner[1] - r * 0.8]];
}

/** A point `r` px on from the resting line's floor corner toward where it goes next (the clip, or a trail point): the
 *  curve leaves the floor along the rise instead of dipping under the corner first. Through the corner alone the
 *  curve's tangent there ran from the point before it straight at the clip far above, so the line sagged 10-15 units
 *  below the floor line (the Marguerite's boiler ledge, polish round 6: under the deck's lip to the waterline). */
export function liftPoint(corner: Pt, next: Pt, r: number): Pt {
  const dx = next[0] - corner[0], dy = next[1] - corner[1];
  const l = Math.hypot(dx, dy);
  if (l <= r * 2) return [corner[0], corner[1] - Math.min(r, l / 2)];
  return [corner[0] + (dx / l) * r, corner[1] + (dy / l) * r];
}
