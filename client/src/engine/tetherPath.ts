/**
 * The SVG path of a tether (a diver's hose, a rope) from its fixed end through `via`/`rest` points to the figure.
 * The first stretch hangs in a sagging curve; from the first point on the line runs through every point as a smooth
 * curve (Catmull-Rom as cubic Béziers), never a corner: a hose laid along the floor bends, it doesn't kink at right
 * angles (the Marguerite, round 10). The tangent at the first point carries on from the sag's curve. Every call makes
 * the same commands for the same number of points, so two paths can be animated between (the figure's bob).
 */
export type Pt = [number, number];

const f = (n: number) => Math.round(n * 100) / 100;

function handle(p: Pt, v: Pt, max: number): Pt {
  const l = Math.hypot(v[0], v[1]);
  const k = l > max && l > 0 ? max / l : 1;
  return [p[0] + v[0] * k, p[1] + v[1] * k];
}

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
    // each handle no longer than half its stretch: beside a long stretch, a short one (a floor corner's lift point,
    // 22 units on) took a handle longer than itself and the curve looped back in a J where the line left the sand
    // (the Marguerite's bow, polish round 7)
    const chord = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
    const c1 = handle(p1, [(p2[0] - p0[0]) / 6, (p2[1] - p0[1]) / 6], chord / 2);
    const c2 = handle(p2, [-(p3[0] - p1[0]) / 6, -(p3[1] - p1[1]) / 6], chord / 2);
    // the last stretch, to the figure, never bulges above the higher of its two ends: coming up steeply from a point
    // below and behind the clip, the curve overshot it in a small hook over her back (the Marguerite's music salon,
    // polish round 7)
    if (i === chain.length - 2) {
      const top = Math.min(p1[1], p2[1]);
      c1[1] = Math.max(c1[1], top);
      c2[1] = Math.max(c2[1], top);
    }
    path += ` C ${f(c1[0])} ${f(c1[1])} ${f(c2[0])} ${f(c2[1])} ${p2[0]} ${p2[1]}`;
  }
  return path;
}

/** `slack` (tether.slack): every long run between two of the line's points (`minRun` screen px across or more; the
 *  first stretch, from `from`, keeps its own sag) bows down through a middle point dropped `slack` times its width, so
 *  a hose laid a long way across the floor lies slack instead of ruled straight (the Marguerite, polish round 8: the
 *  dining saloon's run from the doorway to the teacup). A steep run (more down than across) is left as it hangs. */
export function slackPoints(points: Pt[], slack: number | undefined, minRun: number): Pt[] {
  if (!slack || points.length < 2) return points;
  const out: Pt[] = [points[0]];
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1], b = points[i];
    const dx = Math.abs(b[0] - a[0]), dy = Math.abs(b[1] - a[1]);
    if (dx >= minRun && dx > dy) out.push([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + slack * dx]);
    out.push(b);
  }
  return out;
}

/** A resting line's rise from the floor up to the figure (`from`, the floor corner, to `to`, the first trail point or
 *  the clip) at least `minRun` screen px tall and steeper than it is wide hangs slack: the corner moves `2 * slack`
 *  times the rise's height toward the side the line comes from (`toward`: -1 left, 1 right) and the rise leans into
 *  it, so a long drop under a swimmer bends down into the floor run like slack hose, not a ruled rod (the
 *  Marguerite's polish round 9: the teacup crab's three hundred pixels of straight line down past her suit). Returns
 *  that shift (signed, screen px), or 0 when there is no slack or the rise is short or shallow. Decide it with the
 *  figure at rest, so a bob keeps its points. */
/** The shortest rise (960x720 units) riseShift leans: polish round 11 (the Marguerite's music salon: a rise of about
 *  125 units, under the old 160, still fell in a ruled vertical and turned a square corner onto the boards). */
export const RISE_MIN = 80;
export function riseShift(from: Pt, to: Pt, slack: number | undefined, toward: -1 | 1, minRun: number): number {
  if (!slack) return 0;
  const dx = to[0] - from[0], dy = from[1] - to[1];
  if (dy < minRun || Math.abs(dx) > dy) return 0;
  return toward * 2 * slack * dy;
}

/** Where a resting line meets the floor (screen px): under the clip `x`, or `restBehind` (960x720 units, times `scaleX`)
 *  further behind the figure on a side-on frame (`behind` -1 left, 1 right, 0 none), so it rises up his back. On a
 *  front or back frame (`behind` 0), `restSide` units to the side the line comes from (`toward` -1 left, 1 right), so
 *  it rises behind his shoulder instead of dropping out between his legs. There it is never nearer than `minSidePx`
 *  (screen px; TetherLine gives half the figure's drawn frame and a little): a line drawn behind a figure that comes
 *  down under it is hidden by the body all the way up, and shows only where it meets the floor at a boot, as if
 *  plugged into the heel (the Marguerite's launch, panel Dec 27 2026: `rest_side` 4 with Ida facing us). */
export function restX(x: number, behind: -1 | 0 | 1, restBehind: number | undefined, scaleX: number,
  restSide?: number, toward: -1 | 1 = 1, minSidePx = 0): number {
  if (behind === 0) return x + toward * Math.max((restSide ?? 0) * scaleX, minSidePx);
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

/** A resting line never runs on along the floor past the point it rises to (`target`: its first trail point or the
 *  clip, screen x) on the far side from where it comes (`lastFixed`): laid behind a figure that faces the line's
 *  source, it ran under her boots past the bend and hooked back up to her front (a J on the sand at the Marguerite's
 *  bow, polish round 7). Then it comes down right under the target and rises straight to it. */
export function restPastTarget(rx: number, lastFixed: number, target: number): number {
  if (lastFixed <= target && rx > target) return target;
  if (lastFixed >= target && rx < target) return target;
  return rx;
}

/** Which way is behind the figure on screen for the row drawn: a right-facing row is -1 (his back to the left), flipped
 *  or drawn facing left it is 1, a front or back row 0 (TetherLine's `rest_behind`). */
/** Which way is behind an object sprite's figure (its `tether`'s `rest_behind` side): a `side_on` sheet is drawn facing
 *  right, so its back is left, or right when `flip` mirrors it; any other sprite has no side (0: `rest_side` then). */
export function objectBehind(sprite: { side_on?: boolean; flip?: boolean }): -1 | 0 | 1 {
  return sprite.side_on ? (sprite.flip ? 1 : -1) : 0;
}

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

/** A line whose fixed point is close to the figure goes straight to it. The first of the line's fixed points, in
 *  order from its fixed end (`chain`: `from`, then each `via`, screen px), within `within` units (960x720) of the clip
 *  `end`, from which the rest of the line would dip at least `DIRECT_DIP` units below both it and the clip (down to
 *  `floorY`, where a resting line lies, or a lower `via`) only to climb back: from there the line is drawn as one
 *  short sag to the figure, never down to the floor and back up beside itself (a resting line laid down the wall from
 *  a porthole right beside her hung as a doubled loop under her: the Marguerite's stair hall, polish round 7). A line
 *  that goes on up to her (a ladder's head, a ledge) keeps its points. -1 when there is none. Decide it with the
 *  figure at rest, so a bob keeps its points. */
export const DIRECT_WITHIN = 120;
export const DIRECT_DIP = 60;
export function directIndex(chain: Pt[], end: Pt, scaleX: number, scaleY: number, floorY: number,
  within = DIRECT_WITHIN): number {
  return chain.findIndex(([x, y], i) => {
    if (Math.hypot((x - end[0]) / scaleX, (y - end[1]) / scaleY) > within) return false;
    const low = Math.max(floorY, ...chain.slice(i + 1).map((p) => p[1]));
    return low - Math.max(y, end[1]) >= DIRECT_DIP * scaleY;
  });
}

/** A long steep rise up to a prone swimmer bows out like slack hose instead of standing as a ruled rod (the
 *  Marguerite's polish round 12: afloat in five rooms the line dropped plumb from under her to the boards). Each
 *  stretch between two of `pts` (not the first, from `from`, nor the last, to the figure) that rises toward the figure
 *  by at least `minRise` screen px and is steeper than 2:1 gets a middle point pushed `BOW` times its height sideways,
 *  the way the line was running along the floor before it (its last mostly level stretch), so it leaves the boards
 *  carrying on the way it came and curves up to her, never turning a square corner into a plumb line. A rise with no
 *  level stretch before it (straight out of a hatch) is left alone. `plan` (from a call with the figure at rest)
 *  fixes which stretches bow, so a bob keeps the same number of points. */
export const BOW = 0.18;
export function bowPlan(from: Pt, pts: Pt[], minRise: number): number[] {
  const out: number[] = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1];
    const rise = a[1] - b[1];
    if (rise < minRise || Math.abs(b[0] - a[0]) * 2 > rise) { out.push(0); continue; }
    let dir = 0;
    for (let j = i; j >= 0 && !dir; j--) {
      const p = j ? pts[j - 1] : from, q = pts[j];
      const dx = q[0] - p[0], dy = q[1] - p[1];
      if (Math.abs(dx) > 2 && Math.abs(dx) >= 1.5 * Math.abs(dy)) dir = Math.sign(dx);
    }
    out.push(dir);
  }
  return out;
}
export function bowPoints(pts: Pt[], plan: number[]): Pt[] {
  const out: Pt[] = [];
  pts.forEach((p, i) => {
    out.push(p);
    const dir = plan[i], b = pts[i + 1];
    if (dir && b) out.push([(p[0] + b[0]) / 2 + dir * BOW * Math.abs(p[1] - b[1]), (p[1] + b[1]) / 2]);
  });
  return out;
}

/** A corner where the line turns more than 60 degrees (not a doubling back: those have their own U points) is cut
 *  into two points `r` on either side of it, at most `rMax` screen px and 40% of either stretch, so the curve bends
 *  round it instead of kinking: a square bracket where the hose leaves the helmet, or a right angle where it meets the
 *  boards, reads as a rod on a hinge on the game grid (the Marguerite's polish round 12). `plan` as for bowPlan. */
export function filletPlan(from: Pt, pts: Pt[], end: Pt): boolean[] {
  return pts.map((p, i) => {
    const a = i ? pts[i - 1] : from, b = pts[i + 1] ?? end;
    const ax = p[0] - a[0], ay = p[1] - a[1], bx = b[0] - p[0], by = b[1] - p[1];
    const la = Math.hypot(ax, ay), lb = Math.hypot(bx, by);
    if (!la || !lb) return false;
    const cos = (ax * bx + ay * by) / (la * lb);
    return cos < 0.5 && cos > -0.6;
  });
}
export function filletPoints(from: Pt, pts: Pt[], end: Pt, plan: boolean[], rMax: number): Pt[] {
  const out: Pt[] = [];
  pts.forEach((p, i) => {
    if (!plan[i]) { out.push(p); return; }
    const a = i ? pts[i - 1] : from, b = pts[i + 1] ?? end;
    const la = Math.hypot(p[0] - a[0], p[1] - a[1]) || 1, lb = Math.hypot(b[0] - p[0], b[1] - p[1]) || 1;
    const r = Math.max(0.5, Math.min(rMax, 0.4 * la, 0.4 * lb));
    out.push([p[0] - ((p[0] - a[0]) / la) * r, p[1] - ((p[1] - a[1]) / la) * r],
      [p[0] + ((b[0] - p[0]) / lb) * r, p[1] + ((b[1] - p[1]) / lb) * r]);
  });
  return out;
}
