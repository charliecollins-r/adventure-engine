/**
 * The verb cursors: hand-placed pixel art in the Sierra tradition (an eye, a walking man, a pointing hand, a speech
 * bubble, and a sigil for using an item), drawn on a 16x16 grid and shown at twice that size so every pixel reads,
 * with a dark outline, three-step shading, a highlight and a soft one-pixel drop shadow. Rendered as crisp-edged SVG,
 * so they stay sharp on high-DPI screens.
 *
 * The art is in cursorSets.ts, one entry per set (the default Classic gold, and the sets the store unlocks). This
 * module turns a set into CSS cursor values and images; cursorChoice.ts says which set this player wears, and
 * useCursors() hands the game the worn set's cursors.
 */
import { useSyncExternalStore } from 'react';
import { CURSOR_HOT, cursorSetDef, DEFAULT_CURSOR_SET, type CursorArt, type CursorKind } from './cursorSets';
import { subscribeCursorChoice, wornCursorSet } from './cursorChoice';

/** The halo of a lit cursor (over a thing the player can click): one warm pixel all round the drawing. */
export const LIT_HALO = '#fff3c0';

/** One SVG per grid: a path per colour, the shadow first, offset one pixel down and right. `lit` adds a one-pixel
 *  light halo round the drawing (under it), so the same cursor reads as "lit" with no second set of art. */
export function svgOf(grid: readonly string[], art: Pick<CursorArt, 'palette' | 'shadow'>, lit = false): string {
  const rows = grid.map((r) => r.replace(/ /g, '').padEnd(16, '.').slice(0, 16));
  const byColour: Record<string, string> = {};
  let shadow = '';
  rows.forEach((row, y) => {
    [...row].forEach((c, x) => {
      const fill = Object.prototype.hasOwnProperty.call(art.palette, c) ? art.palette[c] : undefined;
      if (!fill) return;
      byColour[fill] = (byColour[fill] ?? '') + `M${x} ${y}h1v1h-1z`;
      shadow += `M${x + 1} ${y + 1}h1v1h-1z`;
    });
  });
  const paths = Object.entries(byColour).map(([fill, d]) => `<path fill='${fill}' d='${d}'/>`).join('');
  let halo = '';
  if (lit) {
    const filled = (x: number, y: number) => y >= 0 && y < rows.length && x >= 0 && x < 16 && Object.prototype.hasOwnProperty.call(art.palette, rows[y][x]) && !!art.palette[rows[y][x]];
    for (let y = 0; y < 17; y++) for (let x = 0; x < 17; x++) {
      if (filled(x, y)) continue;
      let near = false;
      for (let dy = -1; dy <= 1 && !near; dy++) for (let dx = -1; dx <= 1; dx++) if (filled(x + dx, y + dy)) { near = true; break; }
      if (near) halo += `M${x} ${y}h1v1h-1z`;
    }
  }
  return `<svg xmlns='http://www.w3.org/2000/svg' width='34' height='34' viewBox='0 0 17 17' shape-rendering='crispEdges'><path fill='${art.shadow}' d='${shadow}'/>${halo ? `<path fill='${LIT_HALO}' d='${halo}'/>` : ''}${paths}</svg>`;
}

const dataUrl = (svg: string) => `data:image/svg+xml,${encodeURIComponent(svg)}`;

/** A CSS cursor value. `hot` is in grid pixels; the cursor is drawn at 2x. */
function cursorOf(svg: string, [hotX, hotY]: readonly [number, number], fallback: string): string {
  return `url("${dataUrl(svg)}") ${hotX * 2} ${hotY * 2}, ${fallback}`;
}

const FALLBACK: Record<CursorKind, string> = { look: 'help', move: 'crosshair', hand: 'pointer', talk: 'text', use: 'crosshair' };

export interface CursorSet {
  id: string;
  /** a verb (look, move, hand, talk, auto) → its CSS cursor value */
  verbs: Record<string, string>;
  /** the same verbs lit (a light halo): shown over a thing the player can click (setting.hover_names) */
  lit: Record<string, string>;
  /** the use cursor (an item with no picture, or while its picture loads) */
  use: string;
  /** a verb (and 'use') → its image as a data URL, for showing it elsewhere (the verb nudge, co-op cursors) */
  icons: Record<string, string>;
  /** each cursor's SVG text, for previews and tests */
  svgs: Record<CursorKind, string>;
}

const rendered = new Map<string, CursorSet>();

/** A set's cursors, rendered once. An id not in the catalog is the default set. */
export function cursorSet(id: unknown): CursorSet {
  const def = cursorSetDef(id);
  const hit = rendered.get(def.id);
  if (hit) return hit;
  const svgs = Object.fromEntries((['look', 'move', 'hand', 'talk', 'use'] as CursorKind[])
    .map((k) => [k, svgOf(def.art.grids[k], def.art)])) as Record<CursorKind, string>;
  const verbs: Record<string, string> = {
    look: cursorOf(svgs.look, CURSOR_HOT.look, FALLBACK.look),
    move: cursorOf(svgs.move, CURSOR_HOT.move, FALLBACK.move),
    hand: cursorOf(svgs.hand, CURSOR_HOT.hand, FALLBACK.hand),
    talk: cursorOf(svgs.talk, CURSOR_HOT.talk, FALLBACK.talk),
  };
  verbs.auto = verbs.hand; // setting.simple_verbs: the one smart click wears the pointing hand
  const lit: Record<string, string> = Object.fromEntries((['look', 'move', 'hand', 'talk'] as CursorKind[])
    .map((k) => [k, cursorOf(svgOf(def.art.grids[k], def.art, true), CURSOR_HOT[k], FALLBACK[k])]));
  lit.auto = lit.hand;
  const icons: Record<string, string> = {
    look: dataUrl(svgs.look), move: dataUrl(svgs.move), hand: dataUrl(svgs.hand), talk: dataUrl(svgs.talk), use: dataUrl(svgs.use),
  };
  icons.auto = icons.hand;
  const set: CursorSet = { id: def.id, verbs, lit, use: cursorOf(svgs.use, CURSOR_HOT.use, FALLBACK.use), icons, svgs };
  rendered.set(def.id, set);
  return set;
}

/** The worn set's cursors, kept current when the player changes set or ownership is learned (or lost). */
export function useCursors(): CursorSet {
  const id = useSyncExternalStore(subscribeCursorChoice, wornCursorSet, () => DEFAULT_CURSOR_SET);
  return cursorSet(id);
}

// The default set, for the places that always show the default (the Build page's diagrams) and older callers.
const CLASSIC = cursorSet(DEFAULT_CURSOR_SET);
export const VERB_CURSORS: Record<string, string> = CLASSIC.verbs;
export const USE_ITEM_CURSOR = CLASSIC.use;
/** The raw images (data URLs), for showing a verb's icon elsewhere. */
export const VERB_ICONS: Record<string, string> = Object.fromEntries(Object.entries(CLASSIC.icons).filter(([k]) => k !== 'use'));
/** For previews and tests. */
export const CURSOR_SVGS = CLASSIC.svgs;
