import type { CharacterConfig, CharacterPlacement, CharacterShadow, HitBox, SpriteSet } from './types';

/** A box in the set's own frame pixels (top-left, width, height). */
export interface FrameBox { x: number; y: number; width: number; height: number }

type Dir = 'down' | 'left' | 'right' | 'up';

/** Which row of the set is drawn for this facing, which direction that row is, and whether it is drawn mirrored:
 *  the same choice CharacterSprite makes (a facing the set doesn't draw shows its first row; facing left without a
 *  left row mirrors its right row, else its first row; `flip_h` mirrors whatever is drawn). */
export function drawnRow(set: SpriteSet, facing: Dir | undefined, flipH = false): { row: number; dir: Dir; mirrored: boolean } {
  const directions = set.directions ?? ['down', 'left', 'right', 'up'];
  const f = facing ?? 'down';
  const row = Math.max(0, directions.indexOf(f === 'left' && !directions.includes('left') ? 'right' : f));
  const mirrored = flipH || (f === 'left' && !directions.includes('left'));
  return { row, dir: directions[row] ?? f, mirrored };
}

function isBox(h: unknown): h is HitBox {
  return !!h && typeof h === 'object' && typeof (h as HitBox).width === 'number' && typeof (h as HitBox).height === 'number';
}

/**
 * The set's click box for this facing, in its own frame pixels (mirrored when the frame is drawn mirrored), or null
 * when the set declares none (the caller keeps its whole-frame default). `hitbox` is one box for every row, or a box
 * per drawn row's direction (`{ "right": {...}, "down": {...} }`); a row with no entry has no box either.
 * `mirror: false` gives the box as the sheet draws it (for an element inside the frame, which the frame's own
 * mirroring flips).
 */
export function setHitbox(set: SpriteSet | undefined, facing: Dir | undefined, flipH = false, frameWidth?: number,
  mirror = true): FrameBox | null {
  const h = set?.hitbox;
  if (!set || !h) return null;
  const { dir, mirrored } = drawnRow(set, facing, flipH);
  const b = isBox(h) ? h : (h as Partial<Record<Dir, HitBox>>)[dir];
  if (!isBox(b)) return null;
  const fw = frameWidth ?? set.frame_width ?? 0;
  const x = b.x ?? 0, y = b.y ?? 0;
  return { x: mirror && mirrored && fw ? fw - x - b.width : x, y, width: b.width, height: b.height };
}

/** A box in the 960x720 world (top-left, width, height). */
export interface WorldBox { x: number; y: number; w: number; h: number }

/**
 * The hero's body as a click target, in 960x720 world units, with his feet at `feet` and `depth` the walk area's depth
 * scale there. With the current set's `hitbox`: that box, placed on the frame the way it is drawn (bottom-centre on
 * his feet, the frame's height drawn at 0.75). Without one: the old figure, the middle 64% of the frame's width from
 * his feet (plus 4 below) to 95% of its height, so every game without a `hitbox` clicks exactly as before.
 */
export function heroBodyBox(ch: CharacterConfig | undefined, pl: CharacterPlacement | null | undefined,
  depth = 1, feet?: { x: number; y: number }): WorldBox | null {
  if (!ch || !pl) return null;
  const set = ch.sprite_sets?.[pl.sprite_set ?? 'idle'] ?? ch.sprite_sets?.idle;
  const at = feet ?? pl;
  const fw = set?.frame_width ?? ch.frame_width, fh = set?.frame_height ?? ch.frame_height;
  const k = (set?.scale ?? ch.scale ?? 1) * (pl.scale ?? 1) * depth;
  const hb = setHitbox(set, pl.facing, pl.flip_h, fw);
  if (hb) {
    if (set?.anchor === 'top') return { x: at.x + (hb.x - fw / 2) * k, y: at.y + (hb.y * k) / 0.75, w: hb.width * k, h: (hb.height * k) / 0.75 };
    return { x: at.x + (hb.x - fw / 2) * k, y: at.y - ((fh - hb.y) * k) / 0.75, w: hb.width * k, h: (hb.height * k) / 0.75 };
  }
  const w = fw * k, h = (fh * k) / 0.75;
  return { x: at.x - w * 0.32, y: at.y - h * 0.95, w: w * 0.64, h: h * 0.95 + 4 };
}

/** The hero's whole drawn frame in world units (the portrait keeps off it), or with a `hitbox`, that box. */
export function heroFigureBox(ch: CharacterConfig | undefined, pl: CharacterPlacement | null | undefined,
  depth = 1, feet?: { x: number; y: number }): WorldBox | null {
  if (!ch || !pl) return null;
  const set = ch.sprite_sets?.[pl.sprite_set ?? 'idle'] ?? ch.sprite_sets?.idle;
  if (setHitbox(set, pl.facing, pl.flip_h)) return heroBodyBox(ch, pl, depth, feet);
  const at = feet ?? pl;
  const k = (set?.scale ?? ch.scale ?? 1) * (pl.scale ?? 1) * depth;
  const w = (set?.frame_width ?? ch.frame_width) * k, h = ((set?.frame_height ?? ch.frame_height) * k) / 0.75;
  return { x: at.x - w / 2, y: at.y - h, w, h };
}

/** Is the world point inside the box? */
export function inBox(b: WorldBox | null, pt: { x: number; y: number }): boolean {
  return !!b && pt.x >= b.x && pt.x <= b.x + b.w && pt.y >= b.y && pt.y <= b.y + b.h;
}

/**
 * The shadow drawn under him in this set: the set's own `shadow` (false: none) wins over the placement's and the
 * character's, since it describes the pose (a prone swimmer's shadow under her body, not under her feet point). A set
 * shadow's `offset_x` is mirrored with the frame (facing left drawn from the right row), so it stays under the body.
 * A view's placement `set_shadows[setName]` (a shape, or false) wins over the set's own: the prone swim's shadow, right
 * on the sand outside, hung on the painted wall inside.
 */
export function heroShadow(ch: CharacterConfig, pl: CharacterPlacement, set: SpriteSet | undefined, setName?: string): CharacterShadow | undefined {
  if (set?.anchor === 'top') return undefined;
  // the view's own word for this set (placement `set_shadows`) wins over the set's
  const own = setName !== undefined && pl.set_shadows && setName in pl.set_shadows ? pl.set_shadows[setName] : set?.shadow;
  if (own === false) return undefined;
  if (own) {
    const mirrored = !!set && drawnRow(set, pl.facing, pl.flip_h).mirrored;
    return mirrored && own.offset_x ? { ...own, offset_x: -own.offset_x } : own;
  }
  return pl.shadow ?? ch.shadow;
}
