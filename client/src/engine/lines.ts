import type { ObjectLine, PointXY } from './types';

/**
 * object.line geometry, shared by the engine (traverse.along) and the renderer (GameView draws the line).
 * A line at rest is one quadratic curve from `from` to `to` whose middle hangs `sag` below the straight line.
 * Under the hero's weight it sinks: at a fraction t of the way along, the point under him is `dip * 4t(1-t)` lower
 * (deepest in the middle, nothing at the anchored ends), and the line runs from each end to that point.
 */

export const LINE_SAG = 20;
export const LINE_DIP = 18;

/** The resting curve's control point (a quadratic Bézier through `from` and `to`, sagging `sag` at its middle). */
export function restControl(line: ObjectLine): PointXY {
  const [x0, y0] = line.from, [x1, y1] = line.to;
  // a quadratic's midpoint is (p0 + 2c + p1) / 4, so a control point 2*sag below the chord's middle hangs it by sag
  return [(x0 + x1) / 2, (y0 + y1) / 2 + 2 * (line.sag ?? LINE_SAG)];
}

/** The point a fraction t (0..1) along the resting line. */
export function restPoint(line: ObjectLine, t: number): PointXY {
  const c = restControl(line), [x0, y0] = line.from, [x1, y1] = line.to, u = 1 - t;
  return [u * u * x0 + 2 * u * t * c[0] + t * t * x1, u * u * y0 + 2 * u * t * c[1] + t * t * y1];
}

/** The point a fraction t along the line with the hero's weight on it at t. */
export function loadedPoint(line: ObjectLine, t: number): PointXY {
  const [x, y] = restPoint(line, t);
  return [x, y + (line.dip ?? LINE_DIP) * 4 * t * (1 - t)];
}

/** The route a traverse.along takes: `steps`+1 points from the end nearer `start` to the other, `grip` above the
 *  loaded line (the hanging pose's frame top over its fists). */
export function lineRoute(line: ObjectLine, start: { x: number; y: number } | null, grip = 0, steps = 12): PointXY[] {
  const d = (p: PointXY) => (start ? Math.hypot(p[0] - start.x, p[1] - start.y) : 0);
  const reverse = !!start && d(line.to) < d(line.from);
  const out: PointXY[] = [];
  for (let i = 0; i <= steps; i++) {
    const t = reverse ? 1 - i / steps : i / steps;
    const [x, y] = loadedPoint(line, t);
    out.push([Math.round(x), Math.round(y - grip)]);
  }
  return out;
}

/** The fraction along the line nearest to x (the line runs left to right or right to left; x is clamped). */
export function fractionAtX(line: ObjectLine, x: number): number {
  let best = 0, bestD = Infinity;
  for (let i = 0; i <= 64; i++) {
    const t = i / 64, d = Math.abs(restPoint(line, t)[0] - x);
    if (d < bestD) { bestD = d; best = t; }
  }
  return best;
}

/** SVG path data (in the units of the given scale) for the line, at rest or loaded at fraction `load`. */
export function linePath(line: ObjectLine, sx: number, sy: number, load?: number): string {
  const P = (p: PointXY) => `${(p[0] * sx).toFixed(1)} ${(p[1] * sy).toFixed(1)}`;
  if (load === undefined) return `M ${P(line.from)} Q ${P(restControl(line))} ${P(line.to)}`;
  // loaded: two gentle curves meeting under him, each keeping a little of the rest sag
  const m = loadedPoint(line, load);
  const s = (line.sag ?? LINE_SAG) * 0.3;
  const c1: PointXY = [(line.from[0] + m[0]) / 2, (line.from[1] + m[1]) / 2 + s * load];
  const c2: PointXY = [(m[0] + line.to[0]) / 2, (m[1] + line.to[1]) / 2 + s * (1 - load)];
  return `M ${P(line.from)} Q ${P(c1)} ${P(m)} Q ${P(c2)} ${P(line.to)}`;
}
