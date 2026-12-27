import type { SpriteSet, Tether, WearableOverlay } from './types';

/** The sprite set the hero is drawn from: a worn thing's `sprite_sets` maps the placed set to its carry set (the
 *  first worn thing that names one, and only when that set exists); otherwise the placed set. */
export function carrySet(name: string, worn: (WearableOverlay | undefined)[] | undefined,
  sets: Record<string, SpriteSet>, facing?: string): string {
  // a carry set draws only the facings in its `directions` (left from right, mirrored): facing another way she is
  // drawn from the placed set, so a carry sheet need hold only the rows that differ (Follow the Water's: side-on)
  const way = facing === 'left' ? 'right' : facing;
  for (const o of worn ?? []) {
    const to = o?.sprite_sets?.[name];
    if (to && sets[to] && (!way || ((sets[to].directions ?? ['down', 'left', 'right', 'up']) as string[]).includes(way))) return to;
  }
  return name;
}

/** Where an equipped wearable is drawn on the hero's current frame, in screen pixels (or null: not drawn). */
export interface WearableBox {
  file: string;
  left: number;
  top: number;
  width: number;
  height: number;
  mirrored: boolean;
  /** Drawn under the hero (a side picture with `behind: true`): only what pokes out past the body shows. */
  behind?: boolean;
}

/** A sprite set's named body point (`set.anchors[name]`) on a row and column, in the set's own frame pixels; a row or
 *  column past the end of the list reads its last entry (one row is enough for a set whose rows share points). */
export function anchorPoint(set: SpriteSet | undefined, name: string | undefined, row: number, column: number): [number, number] | undefined {
  const pts = name ? set?.anchors?.[name] : undefined;
  const rowPts = pts?.length ? pts[Math.min(row, pts.length - 1)] : undefined;
  return rowPts?.length ? rowPts[Math.min(column, rowPts.length - 1)] : undefined;
}

/**
 * Where a tether clips onto the hero's current frame, as fractions of the frame from its top-left (unmirrored:
 * TetherLine mirrors). With `tether.anchor` and a point for this frame in the set's `anchors`, that point (the set's
 * own frame pixels, so it holds at every drawn size); otherwise `attach` (default the waist, [0.5, 0.55]).
 */
export function tetherAttach(tether: Tether, set: SpriteSet | undefined, row: number, column: number,
  frameWidth: number, frameHeight: number, facesSource = false): [number, number] {
  const pt = (facesSource && anchorPoint(set, tether.front_anchor, row, column)) || anchorPoint(set, tether.anchor, row, column);
  if (pt && frameWidth > 0 && frameHeight > 0) return [pt[0] / frameWidth, pt[1] / frameHeight];
  return tether.attach ?? [0.5, 0.55];
}

/** Whether a side-on figure faces toward where its tether comes from: the last fixed point the line passes (a `via`
 *  point given as [x, y], those with `when` already resolved away) or else `from`, ahead of his feet on the side he
 *  faces. Up and down facings never do (no `front_anchor` then). */
export function tetherFacesSource(tether: Tether, x: number, facing: string | undefined): boolean {
  if (facing !== 'left' && facing !== 'right') return false;
  const fixed = (tether.via ?? []).filter((p): p is [number, number] => Array.isArray(p));
  const src = fixed.length ? fixed[fixed.length - 1] : tether.from;
  return facing === 'left' ? src[0] < x : src[0] > x;
}

/** Whether the tether is drawn on this frame: always, unless `only_with_anchor` asks for frames whose set gives the
 *  `anchor` point (a hand line held only while she lowers herself on it). */
export function tetherShown(tether: Tether, set: SpriteSet | undefined, row: number, column: number): boolean {
  return !tether.only_with_anchor || !!anchorPoint(set, tether.anchor, row, column);
}

/**
 * Place a wearable on the hero's current frame.
 * - `anchor` (e.g. "head") and the set has that point for this row and column (`set.anchors`): the overlay's `pivot`
 *   (its own pixels, default its centre) goes on the point, so the overlay follows the walk and the breath. A mirrored
 *   frame (facing left drawn from the right row) mirrors the point and the pivot.
 * - Facing "up" with a `back` picture: the back picture is used (its own pivot and scale); facing "left" or
 *   "right" with a `side` picture, the side one (drawn for facing right, mirrored with the frame for left).
 * - A set with `wear_pose` and this wearable has a `poses` picture of that name: that picture, whatever the facing.
 * - A picture with `behind: true` (the side one) is drawn under the hero rather than over her (`WearableBox.behind`).
 * - Otherwise the fixed `offset_x`/`offset_y` from the frame's top-left; with `anchor` and no offset, it is not drawn
 *   (a pose sheet with no head point: a hanging or crawling pose).
 */
export function placeWearable(o: WearableOverlay, set: SpriteSet | undefined, at: {
  row: number; column: number; facing: string; mirrored: boolean;
  frameLeft: number; frameTop: number; frameWidth: number; scale: number;
}): WearableBox | null {
  const pt = anchorPoint(set, o.anchor, at.row, at.column);
  if (o.anchor && !pt && o.offset_x === undefined && o.offset_y === undefined) return null;
  // a set's `wear_pose` picks a picture of its own (a side-on kneel), drawn for facing right like the side picture
  const posed = set?.wear_pose ? o.poses?.[set.wear_pose] : undefined;
  const pic = posed ?? (at.facing === 'up' && o.back ? o.back : (at.facing === 'left' || at.facing === 'right') && o.side ? o.side : o);
  const k = (pic.scale ?? 1) * at.scale;
  const width = pic.frame_width * k, height = pic.frame_height * k;
  const behind = 'behind' in pic && pic.behind ? { behind: true } : {};
  if (pt) {
    const [px, py] = pic.pivot ?? [pic.frame_width / 2, pic.frame_height / 2];
    const ax = at.mirrored ? at.frameWidth - pt[0] : pt[0];
    return {
      file: pic.sprite_file, width, height, mirrored: at.mirrored, ...behind,
      left: at.frameLeft + ax * at.scale - (at.mirrored ? pic.frame_width - px : px) * k,
      top: at.frameTop + pt[1] * at.scale - py * k,
    };
  }
  return {
    file: pic.sprite_file, width, height, mirrored: at.mirrored, ...behind,
    left: at.frameLeft + (o.offset_x ?? 0) * at.scale, top: at.frameTop + (o.offset_y ?? 0) * at.scale,
  };
}
