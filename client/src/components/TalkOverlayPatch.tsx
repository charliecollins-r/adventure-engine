import type { TalkOverlay } from '../engine/types';
import { resolveAsset } from '../engine/assetResolver';
import { talkOverlayPatch } from '../talkOverlay';

/**
 * A sprite's `talk_overlay` patch over its current frame, as a child of the sprite's own box (so it follows its
 * flip, scale and filter). `scale` is screen px per frame px. Nothing while the voice is silent (openness null).
 */
export function TalkOverlayPatch({ overlay, adventureId, baseColumns, baseRows, column, row, openness, scale }: {
  overlay: TalkOverlay; adventureId: string; baseColumns: number; baseRows: number; column: number; row: number;
  openness: number | null; scale: number;
}) {
  const p = talkOverlayPatch(overlay, baseColumns, baseRows, column, row, openness);
  if (!p) return null;
  const oc = Math.max(1, overlay.columns ?? 1);
  return (
    <div data-talk-overlay={talkShapeOf(p.sy, overlay)} style={{
      position: 'absolute', left: p.x * scale, top: p.y * scale,
      width: overlay.frame_width * scale, height: overlay.frame_height * scale,
      backgroundImage: `url(${resolveAsset(adventureId, overlay.file)})`,
      backgroundPosition: `${-p.sx * scale}px ${-p.sy * scale}px`,
      backgroundSize: `${oc * overlay.frame_width * scale}px ${overlay.shapes * overlay.frame_height * scale}px`,
      backgroundRepeat: 'no-repeat', imageRendering: 'inherit', pointerEvents: 'none',
    }} />
  );
}

function talkShapeOf(sy: number, overlay: TalkOverlay) { return Math.round(sy / overlay.frame_height); }

/** Keep an overlay sheet decoded, so the first spoken line doesn't wait for it. */
const kept = new Map<string, HTMLImageElement>();
export function preloadOverlay(adventureId: string, overlay: TalkOverlay | undefined) {
  if (!overlay) return;
  const url = resolveAsset(adventureId, overlay.file);
  if (kept.has(url)) return;
  const img = new Image(); img.src = url; img.decode?.().catch(() => {});
  kept.set(url, img);
}
