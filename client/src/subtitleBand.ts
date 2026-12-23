/** Full-screen subtitle band helpers (setting.subtitle_max_lines, setting.subtitle_avoid). */

/** The lines the band shows: the newest `max` (all of them when max is unset or below 1). */
export function capLines<T>(lines: T[], max?: number): T[] {
  if (!max || max < 1 || lines.length <= max) return lines;
  return lines.slice(lines.length - Math.floor(max));
}

/**
 * Does the bottom subtitle band cover any of these figures? Points are feet in the 960x720 adventure space.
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

/** How many lines the band's words take once wrapped: each text is at least one line, and a long one as many as its
 *  characters need at `emPerChar` (a little wide of the serif's average, so a wrap is never missed) in a panel
 *  `panelPx` wide with letters `fontPx` tall. The band's height (bandTopFraction) is measured in these lines: a
 *  two-line wrap counted as one left the talk box over the hero's boots (Halfmoon round 10). */
export function wrappedLineCount(texts: string[], panelPx: number, fontPx: number, emPerChar = 0.5): number {
  const perLine = Math.max(1, Math.floor(Math.max(1, panelPx) / Math.max(1, fontPx * emPerChar)));
  return texts.reduce((n, t) => n + Math.max(1, Math.ceil((t ?? '').length / perLine)), 0);
}

/** Should the band move to the top (setting.subtitle_avoid)? Unset (the default): while a play_pose figure stands in
 *  the bottom quarter of the picture under the band (a hero kneeling at a crack, riding, fishing: what the pose is
 *  about hangs below its feet, and a wrapped line is taller than the estimate, so poses use the quarter line, not the
 *  band's edge). true: also while the hero's feet or a patrol unit are under the band. false: never. */
export function bandAvoids(
  avoid: boolean | undefined,
  bandTop: number,
  poses: { x: number; y: number }[],
  hero: { x: number; y: number } | null = null,
  patrols: { x: number; y: number }[] = [],
): boolean {
  if (avoid === false) return false;
  if (bandCovers(poses, Math.min(bandTop, 0.75))) return true;
  return !!avoid && bandCovers(hero ? [hero, ...patrols] : patrols, bandTop);
}

/** Is a play_pose figure standing in the bottom-right corner, under the room's name beside the hint button? Points
 *  are feet in the 960x720 space; the name hides while one stands there (Tilly kneeling at Biscuit's pouf), so the
 *  HUD never sits over a pose. */
export function cornerCovers(points: { x: number; y: number }[], xFrom = 0.66, yFrom = 0.85): boolean {
  return points.some((p) => p.x / 960 >= xFrom && p.y / 720 >= yFrom);
}

/** A figure's box in fractions of the picture (0-1): x0..x1 across, y0 (head) .. y1 (feet) down. */
export interface FigureBox { x0: number; x1: number; y0: number; y1: number }

/** Where a line's portrait goes in full screen (message.portrait): beside the subtitle band, at its `side`, at the
 *  bottom of the picture or (`top`) with the line moved up. */
export interface PortraitPlace { side: 'left' | 'right'; top: boolean }

/**
 * Keep a speaker's portrait off the hero (the panel: Dunleavy's face over Gus at the yard gate). The portrait sits at
 * one end of the band, which spans `bandFrom`..`bandTo` across the picture; `size` is its frame in fractions of the
 * picture (about 0.19 wide, 0.36 tall with its name). It goes to the side away from the hero (the author's side when
 * he stands in the middle or isn't drawn); if it would still cover him there (he is low and wide of the middle), the
 * line goes up with its portrait, the side again chosen to miss him. `linesTop`: the line is up already (a pose under
 * the band, `message.position: "top"`).
 */
export function portraitPlace(
  hero: FigureBox | null,
  preferred: 'left' | 'right' = 'left',
  linesTop = false,
  size = { w: 0.19, h: 0.36 },
  band = { from: 0.2, to: 0.8, bottom: 0.015, top: 0.09 },
): PortraitPlace {
  if (!hero) return { side: preferred, top: linesTop };
  const mid = (hero.x0 + hero.x1) / 2;
  const away: 'left' | 'right' = mid < 0.42 ? 'right' : mid > 0.58 ? 'left' : preferred;
  const order: ('left' | 'right')[] = [away, away === 'left' ? 'right' : 'left'];
  const rect = (side: 'left' | 'right', top: boolean): FigureBox => {
    const x0 = side === 'left' ? band.from : band.to - size.w;
    const y0 = top ? band.top : 1 - band.bottom - size.h;
    return { x0, x1: x0 + size.w, y0, y1: y0 + size.h };
  };
  const clear = (r: FigureBox) => r.x1 <= hero.x0 || r.x0 >= hero.x1 || r.y1 <= hero.y0 || r.y0 >= hero.y1;
  for (const top of linesTop ? [true] : [false, true]) {
    const side = order.find((s) => clear(rect(s, top)));
    if (side) return { side, top };
  }
  return { side: away, top: linesTop || hero.y1 > 0.55 };   // covered either way: the side away, up when he is low
}

/** The band's side, chosen once per line (round 11 at the Marguerite's funnel: the talk box jumped from the top to the
 *  bottom in the middle of one line as the pose that sent it up ended). `prev` is the last choice; while the same
 *  line (`key`, the shown lines) is up, its side stays, and a new line takes the side worked out for it now. An
 *  empty key (no line) forgets the choice. */
export function stickySide(prev: { key: string; top: boolean } | null, key: string, top: boolean): { key: string; top: boolean } {
  if (key && prev && prev.key === key) return prev;
  return { key, top };
}
