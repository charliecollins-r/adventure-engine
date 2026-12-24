import type { LightSource } from './types';

/** Where a light is drawn on the lighting canvas (px): its fixed spot (`x`, `y` as fractions of the canvas), or with
 *  `follow: "hero"` the hero's feet (canvas px) plus that offset; a following light with no hero on screen is not
 *  drawn (null). */
export function lightCentre(light: LightSource, width: number, height: number,
  hero: { x: number; y: number } | null): [number, number] | null {
  if (light.follow === 'hero') {
    if (!hero) return null;
    return [hero.x + light.x * width, hero.y + light.y * height];
  }
  return [light.x * width, light.y * height];
}
