import type { TalkOverlay } from './engine/types';

export type Facing = 'down' | 'left' | 'right' | 'up';

/** The mouth shape (overlay row) for a voice openness 0..1: the same rounding as full `talk` sheets. */
export function talkShape(overlay: TalkOverlay, openness: number): number {
  const n = Math.max(1, overlay.shapes);
  return Math.round(Math.max(0, Math.min(1, openness)) * (n - 1));
}

/** Is the overlay drawn for this facing? Default every facing but "up". */
export function overlayFacesThisWay(overlay: TalkOverlay, facing: Facing | undefined): boolean {
  const f = facing ?? 'down';
  if (overlay.directions) return overlay.directions.includes(f) || (f === 'left' && overlay.directions.includes('right'));
  return f !== 'up';
}

/**
 * Which patch to draw, and where, for the base sheet's frame (column, row) at this openness. `null` when silent
 * (openness null) or when the overlay has no patch for that frame. sx/sy: the patch's top-left in the overlay sheet;
 * x/y: where it goes inside the base frame (frame pixels; the caller multiplies by its scale).
 */
export function talkOverlayPatch(overlay: TalkOverlay, baseColumns: number, baseRows: number,
  column: number, row: number, openness: number | null): { sx: number; sy: number; x: number; y: number } | null {
  if (openness === null || !overlay.anchor?.length) return null;
  const cols = Math.max(1, baseColumns), rows = Math.max(1, baseRows);
  const c = Math.max(0, Math.min(cols - 1, column)), r = Math.max(0, Math.min(rows - 1, row));
  const frameIndex = r * cols + c;
  const pick = (count: number) => (count >= cols * rows && rows > 1 ? frameIndex : count >= cols ? c : 0);
  const a = overlay.anchor[Math.min(pick(overlay.anchor.length), overlay.anchor.length - 1)];
  if (!a) return null;
  const oc = pick(overlay.columns ?? 1);
  return { sx: oc * overlay.frame_width, sy: talkShape(overlay, openness) * overlay.frame_height, x: a[0], y: a[1] };
}
