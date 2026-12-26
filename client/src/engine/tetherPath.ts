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
 *  trail lays it back over her shoulders and off behind her feet before it drops. */
export function trailPoints(trail: [number, number][] | undefined, end: Pt, behind: -1 | 0 | 1,
  scaleX: number, scaleY: number): Pt[] {
  if (!trail?.length || behind === 0) return [];
  return trail.map(([dx, dy]) => [end[0] + behind * dx * scaleX, end[1] + dy * scaleY] as Pt).reverse();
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
