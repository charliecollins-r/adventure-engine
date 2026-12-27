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
  const name = Math.round(labelPx * 1.25) * 1.15 * 2 + 2;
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
 * The closed tab's top (px from the picture's top) on the right edge: the first of `candidates` where its box covers
 * none of `things`; failing that, the first that touches no way out (`exit`); failing that, the first that blocks
 * none (blocksExit); failing that, the first candidate.
 */
export function freeTabTop(candidates: number[], tab: { x0: number; x1: number; h: number }, things: { box: PxBox; exit: boolean }[]): number {
  const at = (top: number): PxBox => ({ x0: tab.x0, x1: tab.x1, y0: top, y1: top + tab.h });
  const none = (top: number, hit: (t: { box: PxBox; exit: boolean }, b: PxBox) => boolean) => !things.some((t) => hit(t, at(top)));
  return candidates.find((c) => none(c, (t, b) => boxesOverlap(b, t.box)))
    ?? candidates.find((c) => none(c, (t, b) => t.exit && boxesOverlap(b, t.box)))
    ?? candidates.find((c) => none(c, (t, b) => t.exit && blocksExit(b, t.box)))
    ?? candidates[0];
}

/** Candidate tops for the tab: from `top` down in `step` px while the tab still ends above `bottom`. */
export function tabCandidates(top: number, bottom: number, tabH: number, step = 12): number[] {
  const out: number[] = [];
  for (let y = top; y + tabH <= bottom; y += step) out.push(Math.round(y));
  return out.length ? out : [Math.round(top)];
}
