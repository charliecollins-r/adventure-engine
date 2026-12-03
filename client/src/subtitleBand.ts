/** Full-screen subtitle band helpers (setting.subtitle_max_lines, setting.subtitle_avoid). */

/** The lines the band shows: the newest `max` (all of them when max is unset or below 1). */
export function capLines<T>(lines: T[], max?: number): T[] {
  if (!max || max < 1 || lines.length <= max) return lines;
  return lines.slice(lines.length - Math.floor(max));
}

/**
 * Does the bottom subtitle band cover any of these figures? Points are feet in the 960x720 scenario space.
 * The band spans `xFrom`..`xTo` (fractions of the picture's width) and its top edge is `bandTop` (a fraction of
 * the picture's height from the top). A figure whose feet are below the band's top edge is partly hidden by it.
 */
export function bandCovers(points: { x: number; y: number }[], bandTop: number, xFrom = 0.12, xTo = 0.78): boolean {
  return points.some((p) => {
    const fx = p.x / 960, fy = p.y / 720;
    return fy > bandTop && fx >= xFrom - 0.04 && fx <= xTo + 0.04;
  });
}

/** Where the band's top edge sits (fraction of the picture's height): `lines` lines of `linePx` (screen px) plus
 *  padding, above a `bottomPx` gap, in a picture `pictureH` screen px tall. */
export function bandTopFraction(lines: number, linePx: number, pictureH: number, bottomPx = 14): number {
  const h = bottomPx + lines * linePx * 1.45 + linePx * 1.2;
  return Math.max(0, 1 - h / Math.max(1, pictureH));
}
