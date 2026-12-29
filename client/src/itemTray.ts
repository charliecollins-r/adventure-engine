/**
 * Where the full-screen item tray goes, so it never sits over a room's clickable things (a playtester, Dec 27 2026:
 * at the Crash, the Strangler Fig and the Chicle Grove the right-hand exit lay under the items in a 1016x900 window,
 * and a click on the way out picked up the bananas instead).
 *
 * 1. Outside the picture whenever the window leaves room around the 16:9 stage: a row of items in the bar below it
 *    (a window taller than 16:9, a tablet, 1016x900), or a column in the bar to its right (an ultrawide screen).
 * 2. Inside the picture (the window is 16:9, or the bars are too thin): the column folds to its tab while it would
 *    cover a hotspot (`coversAny`), and the tab moves down the right edge to the first spot clear of the room's
 *    things (`freeTabTop`), clear of the ways out at least.
 *
 * Pure: the player measures the boxes (screen px) and asks.
 */

export interface PxBox { x0: number; y0: number; x1: number; y1: number }

/** Two boxes overlap by more than `slack` px each way (a hairline touch is not a cover). */
export function boxesOverlap(a: PxBox, b: PxBox, slack = 4): boolean {
  return Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0) > slack && Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0) > slack;
}

/** Does any of the boxes cover any of the things? */
export function coversAny(boxes: PxBox[], things: PxBox[], slack = 4): boolean {
  return boxes.some((b) => things.some((t) => boxesOverlap(b, t, slack)));
}

/** One full-screen item button's size (InventoryPanel's strip buttons: the icon, two lines of name, padding). */
export function trayButtonSize(labelPx: number, iconPx = Math.max(44, Math.round(labelPx * 4))): { w: number; h: number; icon: number } {
  const w = Math.max(78, Math.round(labelPx * 6.6), iconPx + 18);
  const name = Math.round(labelPx * 1.45) * 1.15 * 2 + 2; // InventoryPanel stripName: two lines at labelPx × 1.45
  return { w, h: Math.ceil(iconPx + name + 9), icon: iconPx };
}

export type TrayPlace =
  | { place: 'below'; iconPx: number; height: number }
  | { place: 'right'; iconPx: number; width: number }
  | { place: 'inside' };

const GAP = 6;     // between buttons
const EDGE = 8;    // from the picture and the window's edge

/**
 * Where the tray goes for a window `win` showing a picture `pic` (both px, the picture centred) with `n` items.
 * Below the picture if every item fits in the bar under it (icons shrinking to 32 px before giving up), else to its
 * right on the same terms, else inside.
 */
export function trayPlacement(win: { w: number; h: number }, pic: { w: number; h: number }, n: number, labelPx: number): TrayPlace {
  if (n <= 0) return { place: 'inside' };
  const below = (win.h - pic.h) / 2, right = (win.w - pic.w) / 2;
  const base = Math.max(44, Math.round(labelPx * 4));
  for (const icon of [base, Math.round((base + 32) / 2), 32]) {
    const b = trayButtonSize(labelPx, icon);
    // a row (wrapping) under the picture
    const perRow = Math.max(1, Math.floor((win.w - 2 * EDGE + GAP) / (b.w + GAP)));
    const rows = Math.ceil(n / perRow);
    const height = rows * b.h + (rows - 1) * GAP;
    if (height + 2 * EDGE <= below) return { place: 'below', iconPx: icon, height };
    // a column (wrapping) right of the picture
    const perCol = Math.max(1, Math.floor((pic.h - 2 * EDGE + GAP) / (b.h + GAP)));
    const cols = Math.ceil(n / perCol);
    const width = cols * b.w + (cols - 1) * GAP;
    if (width + 2 * EDGE <= right) return { place: 'right', iconPx: icon, width };
  }
  return { place: 'inside' };
}

/** Does the tab block a way out: overlap it across more than half its width (so where they meet, little of the way
 *  out is left to click)? A tab over the edge of a wide way out (a staircase filling the right of the room) does not. */
export function blocksExit(tab: PxBox, exit: PxBox): boolean {
  return boxesOverlap(tab, exit) && Math.min(tab.x1, exit.x1) - Math.max(tab.x0, exit.x0) > 0.5 * (exit.x1 - exit.x0);
}

/**
 * The closed tab's best spot among `candidates` (tops, px from the picture's top) on one edge, and how good it is:
 * level 0 covers none of `things`; 1 touches no way out (`exit`); 2 blocks none (blocksExit); 3 the first candidate.
 */
export function tabSpot(candidates: number[], tab: { x0: number; x1: number; h: number }, things: { box: PxBox; exit: boolean }[]): { top: number; level: number } {
  const at = (top: number): PxBox => ({ x0: tab.x0, x1: tab.x1, y0: top, y1: top + tab.h });
  const none = (top: number, hit: (t: { box: PxBox; exit: boolean }, b: PxBox) => boolean) => !things.some((t) => hit(t, at(top)));
  const tests: ((t: { box: PxBox; exit: boolean }, b: PxBox) => boolean)[] = [
    (t, b) => boxesOverlap(b, t.box),
    (t, b) => t.exit && boxesOverlap(b, t.box),
    (t, b) => t.exit && blocksExit(b, t.box),
  ];
  for (let level = 0; level < tests.length; level++) {
    const top = candidates.find((c) => none(c, tests[level]));
    if (top !== undefined) return { top, level };
  }
  return { top: candidates[0], level: tests.length };
}

/** The closed tab's top on the right edge (tabSpot's top). */
export function freeTabTop(candidates: number[], tab: { x0: number; x1: number; h: number }, things: { box: PxBox; exit: boolean }[]): number {
  return tabSpot(candidates, tab, things).top;
}

/**
 * Which edge the tab goes on: the right (its home) unless the left edge has a better spot (tabSpot's level), as in a
 * room whose way out runs down the whole right edge (Wren's workshop door). `left` is checked against `leftThings`
 * too: the HUD that lives on the left (the meters, a main action button).
 */
export function tabSide(candidates: number[], tabW: number, tabH: number, picW: number, edge: number, things: { box: PxBox; exit: boolean }[], leftThings: PxBox[] = []):
  { side: 'right' | 'left'; top: number } {
  const right = tabSpot(candidates, { x0: picW - edge - tabW, x1: picW - edge, h: tabH }, things);
  if (right.level === 0) return { side: 'right', top: right.top };
  const left = tabSpot(candidates, { x0: edge, x1: edge + tabW, h: tabH }, [...things, ...leftThings.map((box) => ({ box, exit: false }))]);
  return left.level < right.level ? { side: 'left', top: left.top } : { side: 'right', top: right.top };
}

/**
 * Does the tray keep the place it has instead of being placed again now? While the camera eases (a camera_zoom push
 * in or back out, an enter_camera move) or a staged moment plays (engine.isLockedMoment()), the room's clickable things
 * slide across the screen under it, and re-picking the tab's spot at each frame made it hop from one edge to the other
 * and back (the Tinker's witch standoff push-in, Dec 29 2026). So it holds where it was when the move began and is
 * placed again once the camera is at rest and the moment has ended. In a room whose picture breathes (camera_drift,
 * never at rest) it is placed once per `key` (the room as it stands and the settle ticks) and held between.
 * A tray with no place yet is always placed.
 */
export function trayPlaceHeld(now: { moving: boolean; locked: boolean; drift?: boolean; key: string }, placedFor: string | null): boolean {
  if (placedFor === null) return false;
  if (now.moving || now.locked) return true;
  return !!now.drift && placedFor === now.key;
}

/** Candidate tops for the tab: from `top` down in `step` px while the tab still ends above `bottom`. */
export function tabCandidates(top: number, bottom: number, tabH: number, step = 12): number[] {
  const out: number[] = [];
  for (let y = top; y + tabH <= bottom; y += step) out.push(Math.round(y));
  return out.length ? out : [Math.round(top)];
}

/**
 * Georgia's advance widths in em, roughly, for the names under the tray's icons: wide enough to be safe, so a word
 * is never clipped. Narrow letters, wide letters, capitals, the rest.
 */
function georgiaEm(ch: string): number {
  if (/[iljtfr'.,:;!|()\-]/.test(ch)) return 0.34;
  if (/[mwMW]/.test(ch)) return 0.92;
  if (/[A-Z0-9]/.test(ch)) return 0.72;
  if (ch === ' ') return 0.25;
  return 0.56;
}

/** About how wide `word` is set in Georgia at `px`. */
export function wordWidthPx(word: string, px: number): number {
  let em = 0;
  for (const ch of word) em += georgiaEm(ch);
  return em * px;
}

/**
 * The font size for an item's name under its tray icon (InventoryPanel stripName): it wraps only at spaces (never
 * "Styrofoa / m Cup", Blackmarsh's polish round 12), so a single word too long for the button's width gets a smaller
 * font instead, down to `min` of the normal size, and so does a name that would need more than `lines` lines (the tray
 * clamps there with an ellipsis: Tilly's "Magnet on a…"). `widthPx` is the width the text has inside the button.
 */
export function stripNamePx(name: string, px: number, widthPx: number, min = 0.6, lines = 2): number {
  const words = name.split(/\s+/).filter(Boolean);
  const floor = Math.floor(px * min);
  // the lines a greedy wrap at spaces takes at this size (the tray clamps at `lines`, ending in an ellipsis)
  const linesAt = (size: number) => {
    const space = wordWidthPx(' ', size);
    let n = 1, run = 0;
    for (const w of words) {
      const ww = wordWidthPx(w, size);
      if (run && run + space + ww > widthPx) { n++; run = ww; } else run += (run ? space : 0) + ww;
    }
    return n;
  };
  const longest = Math.max(0, ...words.map((w) => wordWidthPx(w, px)));
  let size = longest <= widthPx ? px : Math.max(floor, Math.floor((px * widthPx) / longest));
  // a name of short words that still needs more lines than the tray shows ("Magnet on a String") steps down too
  while (size > floor && linesAt(size) > lines) size--;
  return size;
}

/**
 * One font size for every name in the tray: the size the name that needs the most room gets from stripNamePx, so the
 * names read as one set (Tilly's phone tray, panel Dec 27 2026: "Yo-Yo" full size beside a shrunken "Horseshoe
 * Magnet"). A name still wraps to its two lines at spaces first; only a word too long for the button sets it smaller.
 */
export function trayNamePx(names: string[], px: number, widthPx: number, min = 0.6, lines = 2): number {
  return names.reduce((size, n) => Math.min(size, stripNamePx(n, px, widthPx, min, lines)), px);
}
