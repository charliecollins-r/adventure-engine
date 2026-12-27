import type { AmbientLighting, LightSource } from './types';

/** A box on the lighting canvas, in canvas px. */
export interface LightBox { x: number; y: number; w: number; h: number }

/** The most a light's drawn radius grows with its pulse (AmbientCanvas: radius × (1 + pulse × 0.08), |pulse| ≤ 1);
 *  past it the gradient is fully transparent. */
export const LIGHT_PULSE_GROWTH = 1.08;

/** A view.foreground polygon (960x720 world units) as a whole-pixel box on a width × height lighting canvas, rounded
 *  outward and clamped to the canvas; null if it covers no pixel. The lit copy over a mask is drawn on a canvas this
 *  size, so its fills cover the mask's area only, pixel for pixel the same as the room's full canvas there. */
export function maskBox(polygon: [number, number][], width: number, height: number): LightBox | null {
  const sx = width / 960, sy = height / 720;
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const p of polygon) {
    const x = Number(p?.[0]) * sx, y = Number(p?.[1]) * sy;
    if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
    x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y);
  }
  if (!Number.isFinite(x0)) return null;
  const bx = Math.max(0, Math.floor(x0)), by = Math.max(0, Math.floor(y0));
  const ex = Math.min(width, Math.ceil(x1)), ey = Math.min(height, Math.ceil(y1));
  if (ex <= bx || ey <= by) return null;
  return { x: bx, y: by, w: ex - bx, h: ey - by };
}

/** The polygon as a CSS clip-path in percent of its box (the canvas drawn over just that box). */
export function boxClipPath(polygon: [number, number][], box: LightBox, width: number, height: number): string {
  const sx = width / 960, sy = height / 720;
  return `polygon(${polygon.map(([x, y]) =>
    `${(((x * sx) - box.x) / box.w * 100).toFixed(3)}% ${(((y * sy) - box.y) / box.h * 100).toFixed(3)}%`).join(', ')})`;
}

/** Whether a circle (centre, radius in canvas px) touches a box. */
export function circleReachesBox(cx: number, cy: number, r: number, box: LightBox): boolean {
  const dx = Math.max(box.x - cx, 0, cx - (box.x + box.w));
  const dy = Math.max(box.y - cy, 0, cy - (box.y + box.h));
  return dx * dx + dy * dy <= r * r;
}

/** Whether a light can ever land on a box: at its largest pulse. A light that follows the hero moves, so it may. */
export function lightCanReach(light: LightSource, box: LightBox, width: number, height: number): boolean {
  if (light.follow === 'hero') return true;
  const r = Number(light.radius) * Math.max(width, height) * LIGHT_PULSE_GROWTH;
  if (!Number.isFinite(r)) return true;
  return circleReachesBox(light.x * width, light.y * height, r, box);
}

/** The room's lighting with only the lights that can land on the box (null when none can: no canvas is needed).
 *  `flicker` and `blend` are kept, so the copy flickers and blends as the room's canvas does. */
export function lightingForBox(lighting: AmbientLighting | undefined, box: LightBox, width: number,
  height: number): AmbientLighting | null {
  if (!lighting?.lights?.length) return null;
  const lights = lighting.lights.filter((l) => lightCanReach(l, box, width, height));
  if (!lights.length) return null;
  return lights.length === lighting.lights.length ? lighting : { ...lighting, lights };
}

/** The flicker multiplier at time t (seconds), the same on every lighting canvas: it used to count frames in each
 *  canvas, so two canvases drifted apart and ran faster on a faster screen (6 a second = 0.1 a frame at 60 fps). */
export function flickerAt(t: number): number {
  const seed = t * 6;
  return 0.92 + 0.08 * Math.sin(seed * 7.3) * Math.sin(seed * 13.1);
}
