import type { SpriteGrain } from './engine/types';

/** setting.sprite_grain / view.sprite_grain: paper grain on sprites, so clean flat sprite art sits in a textured
 *  painted room. One SVG filter (fractal noise, soft-light over the sprite, kept inside its own outline) referenced
 *  from each sprite's CSS filter chain. */

export const GRAIN_ID = 'ae-sprite-grain';
export const GRAIN_URL = `url(#${GRAIN_ID})`;

export interface Grain { amount: number; scale: number }

/** The grain in force: the view's, else the game's; null when off (unset, 0, or a pixel-art game). */
export function grainOf(setting: { sprite_grain?: SpriteGrain; pixel_art?: unknown }, view?: { sprite_grain?: SpriteGrain } | null): Grain | null {
  if (setting.pixel_art) return null;
  const g = view?.sprite_grain ?? setting.sprite_grain;
  if (g === undefined || g === null) return null;
  const amount = typeof g === 'number' ? g : g.amount;
  const scale = typeof g === 'number' ? 1.5 : g.scale ?? 1.5;
  if (!(amount > 0)) return null;
  return { amount: Math.min(1, amount), scale: Math.max(0.25, scale) };
}

/** A sprite's CSS filter with the grain added (after the room's light, so the grain is lit too). `filter` "none" keeps
 *  the sprite as painted, grain and all. */
export function withGrain(filter: string | undefined, grain: boolean): string | undefined {
  if (filter === 'none') return undefined;
  if (!grain) return filter || undefined;
  return filter ? `${filter} ${GRAIN_URL}` : GRAIN_URL;
}

/** The filter itself, drawn once inside the game view. */
export function SpriteGrainDefs({ grain }: { grain: Grain }) {
  const { amount, scale } = grain;
  return (
    <svg width="0" height="0" aria-hidden style={{ position: 'absolute', width: 0, height: 0, pointerEvents: 'none' }} data-sprite-grain={amount}>
      <filter id={GRAIN_ID} x="0" y="0" width="100%" height="100%" colorInterpolationFilters="sRGB">
        {/* a fine paper tooth over a looser brush mottle */}
        <feTurbulence type="fractalNoise" baseFrequency={(0.65 / scale).toFixed(3)} numOctaves={3} seed={7} result="noise" />
        <feColorMatrix in="noise" type="matrix" values="0.33 0.33 0.33 0 0  0.33 0.33 0.33 0 0  0.33 0.33 0.33 0 0  0 0 0 0 1" result="grey" />
        <feComponentTransfer in="grey" result="tooth">
          <feFuncR type="linear" slope="2.6" intercept="-0.8" />
          <feFuncG type="linear" slope="2.6" intercept="-0.8" />
          <feFuncB type="linear" slope="2.6" intercept="-0.8" />
        </feComponentTransfer>
        <feBlend in="tooth" in2="SourceGraphic" mode="soft-light" result="tex" />
        <feComposite in="tex" in2="SourceGraphic" operator="arithmetic" k1="0" k2={amount} k3={1 - amount} k4="0" result="mix" />
        <feComposite in="mix" in2="SourceGraphic" operator="in" />
      </filter>
    </svg>
  );
}
