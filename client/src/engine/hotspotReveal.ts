/**
 * "Show me what I can click" (setting.hotspot_reveal): where to mark each thing the player can click in the current
 * room, in the 960x720 space. Pure: the UI draws the markers (GameView) while the player holds the key.
 */
import type { AdventureEngine } from './AdventureEngine';
import type { AdventureObject } from './types';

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

/** setting.hover_names: may the mouse over this thing light the cursor and show its name? The same things the reveal
 *  marks, so hovering gives away nothing holding Tab doesn't: not a pass-through sprite (a pose, a patrol), not a
 *  backdrop over half the picture, not an object marked `reveal: false` or `hover: false`, not a thing with no name. */
export function hoverable(engine: AdventureEngine, o: AdventureObject): boolean {
  if (engine.getAdventure().setting.hover_names === false) return false;
  if (o.hover === false || o.reveal === false || !o.name?.trim()) return false;
  if (o.sprite) return !o.sprite.pass_through;
  return o.size.width * o.size.height <= 960 * 720 * 0.5;
}

/** Is this way out also a thing in the room, one you talk at or use an item on (a cell door, a gate, a valve), not a
 *  bare way through (a path, a "Back to the crash")? With setting.exit_hints such a thing keeps its own name beside
 *  the cursor as well as the hint naming where it leads (Blackmarsh's first-room panel: the Cell Door showed only
 *  "→ Yard Cage" in the corner, unlike every other hotspot). A bare way out shows only the hint, as before. */
export function exitIsThing(o: Pick<AdventureObject, 'interactions'> | null | undefined): boolean {
  return !!o && (o.interactions ?? []).some((i) => i.verb === 'talk' || i.verb === 'use_item');
}

/** The name to show beside the cursor over `objectId`, or null: only for a thing that is shown now (never a hidden or
 *  not-yet-visible one) and is `hoverable`. The name is the object's own `name`, as its lines already call it. */
export function hoverName(engine: AdventureEngine, objectId: string | null | undefined): string | null {
  if (!objectId) return null;
  const o = engine.getVisibleObjects().find((x) => x.id === objectId);
  return o && hoverable(engine, o) ? o.name.trim() : null;
}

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
