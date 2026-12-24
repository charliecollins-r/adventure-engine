import { createContext, useContext } from 'react';
import type { PixelArtSetting } from './engine/types';

/**
 * setting.pixel_art: the size of one game pixel in the 960x540 picture (CSS px at stage scale 1), or null for a
 * painted (non-pixel-art) adventure. Sprites read it to snap to the game-pixel grid, so they line up with the background.
 */
export const PixelGrid = createContext<number | null>(null);

export const pixelGridOf = (pa: PixelArtSetting | undefined): number | null => (pa && pa.width > 0 ? 960 / pa.width : null);

/** Snap a position (CSS px in the 960x540 picture) to the game-pixel grid. */
export function useGridSnap(): (v: number) => number {
  const g = useContext(PixelGrid);
  return g ? (v: number) => Math.round(v / g) * g : (v: number) => v;
}

/**
 * The full-screen stage scale for a pixel-art game: a whole number of device pixels per game pixel when that keeps the
 * picture at least 85% of the size the window allows ("auto"), always ("always") or never ("never", the default: the
 * picture fills the window like every other game).
 */
export function pixelStageScale(pa: PixelArtSetting, fitWidthCss: number, dpr: number): number {
  const fill = fitWidthCss / 960;
  const mode = pa.integer_scale ?? 'never';   // default: fill the window (nearest-neighbour keeps pixels hard); 'auto'/'always' snap to whole device pixels and leave bars
  if (mode === 'never') return fill;
  const n = Math.floor((fitWidthCss * dpr) / pa.width);
  if (n < 1) return fill;
  const snapped = (n * pa.width) / dpr / 960;
  return mode === 'always' || snapped >= fill * 0.85 ? snapped : fill;
}

/** Hard pixels everywhere in the game (backgrounds, close-ups, sprites, portraits, icons) while this attribute is on body. */
/** A camera_zoom push in a pixel-art game: from 2x up it lands on the nearest whole number (2.4 → 2, 2.6 → 3), so the
 *  settled picture draws every game pixel at one whole size (a fractional push left them uneven and soft); under 2x
 *  it is left as written (a gentle drift toward something). */
export function pixelPushZoom(z: number): number {
  return z >= 2 ? Math.round(z) : z;
}

export const PIXEL_ART_CSS = 'body[data-pixel-art] img, body[data-pixel-art] [data-game-view] *, body[data-pixel-art] [data-closeup] *, body[data-pixel-art] [data-portrait] * { image-rendering: pixelated !important; }';

/**
 * A pixel-art close-up's width in CSS px: a whole number of device pixels per game pixel (so no game pixel is dropped
 * or doubled and the words drawn on the grid stay sharp), as big as fits in about 75% of the window's width, 80% of
 * its height and 1100 CSS px; at least one device pixel per game pixel. Null when the game isn't pixel art.
 */
export function closeupPixelWidth(pa: PixelArtSetting | undefined, vw: number, vh: number, dpr: number): number | null {
  if (!pa || !(pa.width > 0) || !(pa.height > 0)) return null;
  const target = Math.min(vw * 0.75, (vh * 0.8 * pa.width) / pa.height, 1100);
  const n = Math.max(1, Math.floor((target * dpr) / pa.width));
  return (n * pa.width) / dpr;
}
