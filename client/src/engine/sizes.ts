/**
 * Size and perspective (SCENARIO_SCHEMA → Size and perspective): which sheet draws a figure at a size, and how big.
 *
 * A sprite set (or an object sprite) may carry `sizes`: the same frames drawn at other sizes. The figure's size
 * multiplier `m` (the floor's depth_scale and walk_area.scale, times the placement's scale) picks the nearest of the
 * sizes the art exists at, the set itself being size 1 ("nearest" as a ratio: 0.7 is nearer 0.5 than 1). In a
 * pixel-art game that sheet is drawn exactly at its own scale, never in between, so every pixel it draws is a whole
 * game pixel and the figure changes size in steps as he walks. In a painted game it is scaled on by m / size, so the
 * size is smooth and the best-drawn sheet does the work.
 */
import type { SpriteSize } from './types';

export interface SizedSheet {
  file: string;
  frame_width: number;
  frame_height: number;
  /** The scale to draw the sheet at (sheet pixels to 960x540 units). */
  scale: number;
  /** 0: the set's own sheet at its own size; otherwise 1 + the index into `sizes`. */
  index: number;
  /** The size it stands for (1 for the set itself). */
  size: number;
}

interface Sheetish { file: string; frame_width: number; frame_height: number; scale: number; sizes?: SpriteSize[] }

/** The sheet that draws a figure at size multiplier `m` (> 0), and the scale to draw it at. */
export function pickSize(base: Sheetish, m: number, pixelArt: boolean): SizedSheet {
  const own: SizedSheet = { file: base.file, frame_width: base.frame_width, frame_height: base.frame_height, scale: base.scale, index: 0, size: 1 };
  const k = m > 0 && Number.isFinite(m) ? m : 1;
  let best = own, gap = Math.abs(Math.log(k));
  (base.sizes ?? []).forEach((sz, i) => {
    if (!(sz.size > 0)) return;
    const d = Math.abs(Math.log(k / sz.size));
    if (d < gap - 1e-9) {
      gap = d;
      best = sz.file
        ? { file: sz.file, frame_width: sz.frame_width ?? base.frame_width, frame_height: sz.frame_height ?? base.frame_height,
            scale: sz.scale ?? base.scale, index: i + 1, size: sz.size }
        : { file: base.file, frame_width: base.frame_width, frame_height: base.frame_height, scale: sz.scale ?? base.scale * sz.size, index: i + 1, size: sz.size };
    }
  });
  if (pixelArt) {
    // Without sizes a pixel-art figure is drawn at its one size (as before sizes existed: no in-between scale).
    return best;
  }
  return { ...best, scale: best.scale * (k / best.size) };
}

/** Is (x, y) inside the polygon (even-odd)? Points on the edge count as inside for a horizontal ray's rule. */
export function inRegion(poly: [number, number][], x: number, y: number): boolean {
  let c = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
  }
  return c;
}
