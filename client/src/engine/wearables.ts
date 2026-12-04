import type { SpriteSet, WearableOverlay } from './types';

/** Where an equipped wearable is drawn on the hero's current frame, in screen pixels (or null: not drawn). */
export interface WearableBox {
  file: string;
  left: number;
  top: number;
  width: number;
  height: number;
  mirrored: boolean;
}

/**
 * Place a wearable on the hero's current frame.
 * - `anchor` (e.g. "head") and the set has that point for this row and column (`set.anchors`): the overlay's `pivot`
 *   (its own pixels, default its centre) goes on the point, so the overlay follows the walk and the breath. A mirrored
 *   frame (facing left drawn from the right row) mirrors the point and the pivot.
 * - Facing "up" with a `back` picture: the back picture is used (its own pivot and scale).
 * - Otherwise the fixed `offset_x`/`offset_y` from the frame's top-left; with `anchor` and no offset, it is not drawn
 *   (a pose sheet with no head point: a hanging or crawling pose).
 */
export function placeWearable(o: WearableOverlay, set: SpriteSet | undefined, at: {
  row: number; column: number; facing: string; mirrored: boolean;
  frameLeft: number; frameTop: number; frameWidth: number; scale: number;
}): WearableBox | null {
  const pts = o.anchor ? set?.anchors?.[o.anchor] : undefined;
  const rowPts = pts?.length ? pts[Math.min(at.row, pts.length - 1)] : undefined;
  const pt = rowPts?.length ? rowPts[Math.min(at.column, rowPts.length - 1)] : undefined;
  if (o.anchor && !pt && o.offset_x === undefined && o.offset_y === undefined) return null;
  const pic = at.facing === 'up' && o.back ? o.back : o;
  const k = (pic.scale ?? 1) * at.scale;
  const width = pic.frame_width * k, height = pic.frame_height * k;
  if (pt) {
    const [px, py] = pic.pivot ?? [pic.frame_width / 2, pic.frame_height / 2];
    const ax = at.mirrored ? at.frameWidth - pt[0] : pt[0];
    return {
      file: pic.sprite_file, width, height, mirrored: at.mirrored,
      left: at.frameLeft + ax * at.scale - (at.mirrored ? pic.frame_width - px : px) * k,
      top: at.frameTop + pt[1] * at.scale - py * k,
    };
  }
  return {
    file: pic.sprite_file, width, height, mirrored: at.mirrored,
    left: at.frameLeft + (o.offset_x ?? 0) * at.scale, top: at.frameTop + (o.offset_y ?? 0) * at.scale,
  };
}
