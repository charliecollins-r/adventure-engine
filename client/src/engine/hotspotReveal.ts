/**
 * "Show me what I can click" (setting.hotspot_reveal): where to mark each thing the player can click in the current
 * room, in the 960x720 space. Pure: the UI draws the markers (GameView) while the player holds the key.
 */
import type { AdventureEngine } from './AdventureEngine';

export interface RevealMarker {
  id: string;
  /** Where to draw the marker (960x720): the middle of the hotspot, or of a sprite's picture. */
  x: number;
  y: number;
  /** A way out (Move on it leads to another room): drawn as an arrow instead of a dot. */
  exit: boolean;
  name: string;
}

/** Screen pixels per 960x720 unit vertically (the picture is 960x540). */
const SCALE_Y = 540 / 720;

/** Every visible object the player can click, except pass-through sprites (poses, patrols), backdrops that cover most
 *  of the picture (a close-up's "click to close" area) and objects marked `reveal: false`. */
export function revealMarkers(engine: AdventureEngine): RevealMarker[] {
  if (engine.getAdventure().setting.hotspot_reveal === false) return [];
  const out: RevealMarker[] = [];
  for (const o of engine.getVisibleObjects()) {
    if (o.reveal === false) continue;
    let x: number, y: number;
    if (o.sprite) {
      if (o.sprite.pass_through) continue;
      const h = (o.sprite.frame_height * o.sprite.scale) / SCALE_Y;   // the sprite's height in 960x720 units
      x = o.position.x;
      y = o.position.y - h / 2;
    } else {
      if (o.size.width * o.size.height > 960 * 720 * 0.5) continue;
      x = o.position.x + o.size.width / 2;
      y = o.position.y + o.size.height / 2;
    }
    out.push({ id: o.id, x: Math.max(12, Math.min(948, x)), y: Math.max(12, Math.min(708, y)), exit: engine.isExit(o.id), name: o.name });
  }
  return out;
}
