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
export function cornerCovers(points: { x: number; y: number }[], xFrom = 0.66, yFrom = 0.85, side: 'left' | 'right' = 'right'): boolean {
  // side 'left': the name in the bottom-left corner instead (view.name_corner), the same corner mirrored
  return points.some((p) => (side === 'left' ? p.x / 960 <= 1 - xFrom : p.x / 960 >= xFrom) && p.y / 720 >= yFrom);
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
 * the band, `message.position: "top"`). `chosen`: the portrait names its own side (Portrait.side), tried first, the
 * side away from him only when it would cover him (Blackmarsh's polish round 11: Tank's face, sent away from Gus,
 * covered the CO standing at the detector).
 */
export function portraitPlace(
  hero: FigureBox | null,
  preferred: 'left' | 'right' = 'left',
  linesTop = false,
  size = { w: 0.19, h: 0.36 },
  band = { from: 0.2, to: 0.8, bottom: 0.015, top: 0.09 },
  chosen = false,
): PortraitPlace {
  if (!hero) return { side: preferred, top: linesTop };
  const mid = (hero.x0 + hero.x1) / 2;
  const away: 'left' | 'right' = mid < 0.42 ? 'right' : mid > 0.58 ? 'left' : preferred;
  // a side the portrait asks for itself (Portrait.side) is tried first: away from him only when it would cover him
  const first = chosen ? preferred : away;
  const order: ('left' | 'right')[] = [first, first === 'left' ? 'right' : 'left'];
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

/** The two parts of a line with a portrait, as boxes (picture fractions): the words, `bandH` tall across the
 *  portrait band less the portrait's column, and the portrait itself, `portraitH` tall at its side. Whether the line
 *  hides the hero is read from these (portraitBandHides), not from one box as tall as the portrait across the whole
 *  band: Don Tito's four lines at the foot kept clear of Nell's boots, but the full-height box met them and slid the
 *  words into a narrow column beside her (Follow the Water's polish round 7). */
export function portraitBandBoxes(bandH: number, portraitH: number, side: 'left' | 'right', top: boolean, topAt = 0.09): FigureBox[] {
  const x0 = 0.5 - PORTRAIT_BAND_W / 2, x1 = 0.5 + PORTRAIT_BAND_W / 2;
  const yb = (h: number) => (top ? { y0: topAt, y1: Math.min(1, topAt + h) } : { y0: Math.max(0, 1 - h), y1: 1 });
  const face = side === 'left' ? { x0, x1: x0 + PORTRAIT_W } : { x0: x1 - PORTRAIT_W, x1 };
  const words = side === 'left' ? { x0: x0 + PORTRAIT_W, x1 } : { x0, x1: x1 - PORTRAIT_W };
  return [{ ...words, ...yb(bandH) }, { ...face, ...yb(portraitH) }];
}

/** Whether a line with a portrait hides the hero (either of its two parts covers more than HIDES_HERO of him). */
export function portraitBandHides(hero: FigureBox | null, parts: FigureBox[]): boolean {
  return !!hero && parts.some((b) => coverage(hero, b) > HIDES_HERO);
}

/** A speaker's portrait side, kept for the whole scene (Follow the Water's polish round 7: Don Tito's portrait sat
 *  right of his ocote line and left of his tortilla line in one visit, as the hero stood a little to one side or the
 *  other). The first line a speaker says in a room picks the side (portraitPlace); later lines by the same speaker in
 *  the same room keep it. A new room or another speaker chooses afresh. */
export function stickyPortraitSide(
  prev: { who: string; view: string; side: 'left' | 'right' } | null, who: string, view: string, side: 'left' | 'right',
): { who: string; view: string; side: 'left' | 'right' } {
  if (prev && prev.who === who && prev.view === view) return prev;
  return { who, view, side };
}

/** The band's side, chosen once per line (round 11 at the Marguerite's funnel: the talk box jumped from the top to the
 *  bottom in the middle of one line as the pose that sent it up ended). `prev` is the last choice; while the same
 *  line (`key`, the shown lines) is up, its side stays, and a new line takes the side worked out for it now. An
 *  empty key (no line) forgets the choice. */
export function stickySide(prev: { key: string; top: boolean } | null, key: string, top: boolean): { key: string; top: boolean } {
  if (key && prev && prev.key === key) return prev;
  return { key, top };
}

/** How much of the figure `box` hides, as a fraction of the figure's area (0 when they don't meet). */
export function coverage(fig: FigureBox, box: FigureBox): number {
  const w = Math.min(fig.x1, box.x1) - Math.max(fig.x0, box.x0);
  const h = Math.min(fig.y1, box.y1) - Math.max(fig.y0, box.y0);
  if (w <= 0 || h <= 0) return 0;
  return (w * h) / Math.max(1e-6, (fig.x1 - fig.x0) * (fig.y1 - fig.y0));
}

/** A box (picture fractions) as a camera_zoom shows it: pushed in `z` times and moved by `tx`, `ty` (960x540 picture
 *  pixels, the player's fxCam). No camera, or z 1 with no offset: the box as it is. */
export function zoomBox(b: FigureBox | null, cam: { z: number; tx: number; ty: number } | null): FigureBox | null {
  if (!b || !cam || (cam.z === 1 && !cam.tx && !cam.ty)) return b;
  const X = (x: number) => (x * 960 * cam.z + cam.tx) / 960, Y = (y: number) => (y * 540 * cam.z + cam.ty) / 540;
  return { x0: X(b.x0), x1: X(b.x1), y0: Y(b.y0), y1: Y(b.y1) };
}

/** A box hides the hero when it covers more than this share of his drawn figure (a head is about a sixth of it). */
export const HIDES_HERO = 0.03;

/**
 * The subtitle band's two places as boxes in picture fractions (setting.subtitle_avoid). The band is `bandH` tall
 * (1 - bandTopFraction, its bottom gap included) and `w` wide, centred; at the bottom it sits on the picture's foot,
 * at the top `topAt` down (fsLinesTop, 9%). A portrait beside the line (`portraitH`, about 0.34 with its name) makes
 * the row the whole panel wide and at least that tall.
 */
/** The band's width with a portrait beside the words (Follow the Water's polish round 7: in the plain 60% band the
 *  portrait left Don Tito's long lines a third of the picture, five lines deep); 14% in from each side, clear of the
 *  room name and the hint button in the bottom-right corner. */
export const PORTRAIT_BAND_W = 0.72;

export function bandBoxes(bandH: number, w = 0.6, portraitH = 0, topAt = 0.09): { bottom: FigureBox; top: FigureBox } {
  const width = portraitH > 0 ? PORTRAIT_BAND_W : Math.min(0.6, w);
  const x0 = 0.5 - width / 2, x1 = 0.5 + width / 2;
  const h = Math.max(bandH, portraitH);
  return { bottom: { x0, x1, y0: Math.max(0, 1 - h), y1: 1 }, top: { x0, x1, y0: topAt, y1: Math.min(1, topAt + h) } };
}

/**
 * Which edge the line goes to, so it doesn't hide the hero (the panel: a standing Gus under a top box while Shoes
 * speaks, his feet under the yard's bottom box, his torso in the drone's camera zoom). `wantTop` is the edge chosen
 * so far (a pose under the band, a portrait, the room's or the line's own position); if that edge's box hides his
 * figure and the other edge's doesn't (and is allowed), the line goes there; both hide him, to the edge that hides
 * less (`others`: the speaker's own sprite, counted at half weight). Neither: the edge stays. An edge may be given as
 * its parts (portraitBandBoxes: the words and the face).
 */
export function chooseEdge(
  hero: FigureBox | null, boxes: { bottom: FigureBox | FigureBox[]; top: FigureBox | FigureBox[] }, wantTop: boolean,
  allow: { top: boolean; bottom: boolean } = { top: true, bottom: true }, others: FigureBox[] = [],
): boolean {
  if (!hero) return wantTop;
  const hides = (b: FigureBox | FigureBox[]) => covers(hero, b) > HIDES_HERO;
  // both edges hide him: the edge that hides less of him (and of whoever else is on screen, at half weight) wins, so
  // a tall line on a phone sits over his boots rather than over his head and chest (Follow the Water's polish round 8:
  // Don Tito's five-line answer at 844x390 went up over Nell and Tito both)
  const score = (b: FigureBox | FigureBox[]) => covers(hero, b) + 0.5 * others.reduce((n, o) => n + covers(o, b), 0);
  const want = wantTop ? boxes.top : boxes.bottom, other = wantTop ? boxes.bottom : boxes.top;
  if (!hides(want) || !(wantTop ? allow.bottom : allow.top)) return wantTop;
  if (!hides(other) || score(other) < score(want) - 0.02) return !wantTop;
  return wantTop;
}

/** How much of `fig` one box, or a line's parts together (the words and the portrait beside them), hide. */
export function covers(fig: FigureBox, b: FigureBox | FigureBox[]): number {
  return Math.min(1, (Array.isArray(b) ? b : [b]).reduce((n, p) => n + coverage(fig, p), 0));
}

/**
 * Where the top band goes (fractions of the picture): `topAt` (9%) down across `x0`..`x1`, unless a HUD panel there
 * (`hud`: the meters, top left) meets it. On a laptop the meters sit left of the band; on a phone they are about a
 * third of the picture wide and a caption at 9% went over "19/20" (Follow the Water's polish round 8). Then the band
 * moves right of the panel, as wide as fits short of the right side's HUD (`right`: the items tray; else 10% in) if
 * that leaves it `minW`; else it starts just under the panel. The band's final place is what is tested against the
 * hero, so a push down that lands on him sends the line to the bottom (chooseEdge).
 */
export function topBandAt(
  hud: FigureBox | null, x0: number, x1: number, topAt = 0.09, right: FigureBox | null = null, minW = Infinity, gap = 0.015,
): { top: number; x0: number; x1: number } {
  if (!hud || hud.x1 <= x0 || hud.x0 >= x1 || hud.y1 <= topAt) return { top: topAt, x0, x1 };
  const nx0 = hud.x1 + 0.02;
  const nx1 = Math.min(right && right.y0 < topAt + 0.45 ? right.x0 - 0.01 : 0.9, x1 + (nx0 - x0));
  if (nx1 - nx0 >= minW) return { top: topAt, x0: nx0, x1: nx1 };
  return { top: Math.min(0.6, hud.y1 + gap), x0, x1 };
}

/**
 * The box still hides him at either edge (or the other edge isn't allowed): slide it sideways to the side away from
 * him, as wide as fits there (at most `maxW`, at least `minW`), `margin` clear of his figure and `edge` in from the
 * picture's sides (the HUD's corners: the item tab, the room name and the hint button).
 * Returns the box's new left and right edges (picture fractions), or null when it is clear or nothing fits.
 */
export function slideAside(hero: FigureBox | null, box: FigureBox, minW = 0.3, maxW = 0.6, margin = 0.02, edge = 0.1): { x0: number; x1: number } | null {
  if (!hero || coverage(hero, box) <= HIDES_HERO) return null;
  const left = () => { const x1 = hero.x0 - margin, x0 = Math.max(edge, x1 - maxW); return x1 - x0 >= minW ? { x0, x1 } : null; };
  const right = () => { const x0 = hero.x1 + margin, x1 = Math.min(1 - edge, x0 + maxW); return x1 - x0 >= minW ? { x0, x1 } : null; };
  return (hero.x0 + hero.x1) / 2 >= 0.5 ? left() ?? right() : right() ?? left();
}

/** A portrait's frame beside the line, as a fraction of the picture's width with its gap (PortraitFrame at 30% of
 *  the picture's height, 4:5, plus the gap). */
export const PORTRAIT_W = 0.21;

/**
 * slideAside for a line with a speaker's portrait beside it: the portrait takes about a fifth of the box, so the box
 * must leave the words at least `textMinW` (about a third of the picture, raised from a quarter in polish round 7:
 * three or four lines of a long line; Follow the Water's polish round 6: Don Tito's ocote line squeezed into a
 * seven-line column beside his face). It may come
 * nearer the picture's sides (3.5% in on the left, where the portrait may cover the room name; 4.5% in on the right, so
 * its frame keeps clear of the hint button at 1920x1080: the Tinker's green, Dec 28 2026). When neither side
 * has room, the line stays where it is (null): over him for a few seconds is better than the plain slide's narrow
 * column beside a portrait (polish round 7: Don Tito's ocote line ten words deep on a phone, 844x390).
 */
export function slideAsidePortrait(hero: FigureBox | null, box: FigureBox, textMinW = 0.32): { x0: number; x1: number } | null {
  if (!hero || coverage(hero, box) <= HIDES_HERO) return null;
  const minW = textMinW + PORTRAIT_W;
  const left = () => { const x1 = hero.x0 - 0.02, x0 = Math.max(0.035, x1 - 0.8); return x1 - x0 >= minW ? { x0, x1 } : null; };
  const right = () => { const x0 = hero.x1 + 0.02, x1 = Math.min(0.955, x0 + 0.8); return x1 - x0 >= minW ? { x0, x1 } : null; };
  const wide = (hero.x0 + hero.x1) / 2 >= 0.5 ? left() ?? right() : right() ?? left();
  return wide;
}

/**
 * message.about: the things a line is about kept clear as the hero is (the Marguerite's tobacco tin in the wheelhouse
 * window, panel Dec 27 2026: on a phone the second look's caption went up over the window it described). Given the
 * edge already chosen (`top`, after chooseEdge kept off the hero), the line goes to the other edge if that one hides
 * neither the things nor the hero (and is allowed); else, if its box still hides a thing, it slides aside of the
 * things, unless that would put it over the hero (a single box only: a line with a portrait stays put).
 */
export function keepOffThings(
  things: FigureBox[], hero: FigureBox | null, boxes: { bottom: FigureBox | FigureBox[]; top: FigureBox | FigureBox[] }, top: boolean,
  allow: { top: boolean; bottom: boolean } = { top: true, bottom: true }, edge = 0.1,
): { top: boolean; aside: { x0: number; x1: number } | null } {
  if (!things.length) return { top, aside: null };
  const hidesThing = (b: FigureBox | FigureBox[]) => things.some((t) => covers(t, b) > HIDES_HERO);
  const hidesHero = (b: FigureBox | FigureBox[]) => !!hero && covers(hero, b) > HIDES_HERO;
  const want = top ? boxes.top : boxes.bottom, other = top ? boxes.bottom : boxes.top;
  if (!hidesThing(want)) return { top, aside: null };
  if ((top ? allow.bottom : allow.top) && !hidesThing(other) && !hidesHero(other)) return { top: !top, aside: null };
  if (Array.isArray(want)) return { top, aside: null };
  const hit = things.filter((t) => covers(t, want) > HIDES_HERO);
  const union: FigureBox = { x0: Math.min(...hit.map((t) => t.x0)), x1: Math.max(...hit.map((t) => t.x1)), y0: Math.min(...hit.map((t) => t.y0)), y1: Math.max(...hit.map((t) => t.y1)) };
  const aside = slideAside(union, want, 0.3, 0.6, 0.02, edge);
  if (!aside || hidesHero({ ...want, x0: aside.x0, x1: aside.x1 })) return { top, aside: null };
  return { top, aside };
}
