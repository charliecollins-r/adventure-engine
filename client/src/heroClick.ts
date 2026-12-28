/**
 * Who a click on the hero is for (a playtester, Dec 27 2026: at the Falls Nell stood in front of the fruit, so a
 * click on it was a click on her and she had to be walked aside first). GameView sends a click on him to the room's
 * thing behind him, if there is one; he keeps it only for an item he answers himself (`use_item` on his placement's
 * object with that item: Follow the Water's boiled water drunk, the Marguerite's clamp on her own hose; or the item's
 * own `on_self` lines), since that is a use the player can't mean for the thing behind. Pure, so it can be tested.
 */
import type { Adventure, AdventureObject, CharacterPlacement, FallbackPools, ForegroundMask, View } from './engine/types';
import { drawnRow, setHitbox } from './engine/hitbox';

export function heroWins(adventure: Pick<Adventure, 'objects'> & Partial<Pick<Adventure, 'items'>>, heroObject: string, selectedItem: string | null, behind?: string | null): boolean {
  if (!selectedItem) return false;
  const hero = adventure.objects.find((o) => o.id === heroObject);
  // he takes the item himself: a `use_item` on his own object, or the item's own `on_self` lines (Halfmoon's
  // first-room panel round 4: with the kipper in hand his coat read "Table" and its on_self take was never heard)
  if (!hero?.interactions?.some((i) => i.verb === 'use_item' && i.item === selectedItem) && !hasOnSelf(adventure, selectedItem)) return false;
  // a puzzle target behind him still wins: the thing does something with the item (more than a line), so it is the
  // use the player means (the shared rule since Halfmoon's first-room round 3: a target is never stolen by the hero)
  return !(behind && isPuzzleUse(adventure.objects.find((o) => o.id === behind), selectedItem));
}

const WORDS_ONLY = new Set(['message', 'random_message', 'play_sound', 'play_animation', 'visual_cue']);
/** Does this thing take the item as a deed (a `use_item` interaction for it whose effects do more than speak, sound
 *  or react)? Nested effects (a `conditional_effect`, a `sequence`, a `delay_then`) count as deeds. */
export function isPuzzleUse(obj: Pick<AdventureObject, 'interactions'> | undefined, itemId: string): boolean {
  return !!obj?.interactions?.some((i) => i.verb === 'use_item' && i.item === itemId
    && (i.then ?? []).some((e) => !WORDS_ONLY.has((e as { type: string }).type)));
}

/** A self pool a click on his figure with no thing behind would say (AdventurePlayer's empty click on him asks the
 *  engine's `fallbackEntry(verb, 'self', …)`): the view's or the adventure's `self` pool for the verb (`use_item` with
 *  an item), or the item's own `on_self` or `fallback` lines. The hover over bare floor names him exactly then. */
export function selfPoolFor(adventure: Pick<Adventure, 'setting'> & Partial<Pick<Adventure, 'items'>>, view: Pick<View, 'fallbacks'> | undefined,
  verb: string, itemId: string | null | undefined): boolean {
  if (verb === 'move' && !itemId) return false;
  const v = itemId ? 'use_item' : verb;
  const has = (pools?: FallbackPools) => !!(pools?.[v as keyof FallbackPools] as unknown[] | undefined)?.length;
  if (has(view?.fallbacks?.self) || has(adventure.setting.fallbacks?.self)) return true;
  const item = itemId ? adventure.items?.find((i) => i.id === itemId) : undefined;
  const plain = (l: unknown) => !/\{object\}/i.test(typeof l === 'string' ? l : (l as { text?: string })?.text ?? '');
  return !!item && (!!item.on_self?.length || !!item.fallback?.some(plain));
}

/**
 * Does a click on the hero's own figure answer as him (`fallbacks.self`), whatever thing of the room is behind him?
 * Only in a view that writes its own `fallbacks.self` (the opt-in, as before), never under Move, and only for a verb
 * (or, with an item in hand, `use_item`) one of his `self` pools answers: the view's, else the adventure's, or the
 * item's own `on_self`. An item the thing behind him takes itself (a `use_item` interaction with that item) still goes
 * to the thing (Follow the Water's Falls: the player can't mean the hero for it); for an item with `on_self` only a
 * puzzle use behind him (`isPuzzleUse`) does, a words-only answer never. The click (AdventurePlayer's clickPlan) and the hover name
 * (GameView) both ask this, so the name shown over him is what a click there reaches (Halfmoon's first-room panel
 * round 2: "Table" over Amos's coat, and the wet matches clicked on him went to the table).
 */
export function selfAnswers(adventure: Pick<Adventure, 'objects' | 'setting'> & Partial<Pick<Adventure, 'items'>>, view: Pick<View, 'fallbacks'> | undefined,
  verb: string, objectId: string | null, itemId: string | null | undefined): boolean {
  if (verb === 'move' || !view?.fallbacks?.self) return false;
  const v = itemId ? 'use_item' : verb;
  const has = (pools?: FallbackPools) => !!(pools?.[v as keyof FallbackPools] as unknown[] | undefined)?.length;
  const ownLines = !!itemId && hasOnSelf(adventure, itemId);   // the item's `on_self`
  if (!ownLines && !has(view.fallbacks.self) && !has(adventure.setting.fallbacks?.self)) return false;
  if (itemId && objectId) {
    const obj = adventure.objects.find((o) => o.id === objectId);
    // an item with its own `on_self` lines is his to take: only a real puzzle use behind him (`isPuzzleUse`, a deed
    // more than a line) wins over him; a words-only answer behind him never does (Halfmoon's first-room panel round 4:
    // the table's "Not near my letter" line for the matches took the click off Amos's coat). Without `on_self`, any
    // `use_item` for the item behind him still goes to that thing, as before.
    if (ownLines ? isPuzzleUse(obj, itemId) : obj?.interactions?.some((i) => i.verb === 'use_item' && i.item === itemId)) return false;
  }
  return true;
}

/** Does the item write its own `on_self` lines (what it says used on the hero)? */
function hasOnSelf(adventure: Partial<Pick<Adventure, 'items'>>, itemId: string): boolean {
  return !!adventure.items?.find((i) => i.id === itemId)?.on_self?.length;
}

/**
 * Is a picture point (960x720) on the hero's drawn pixels? His current set's sheet, read at the point through the
 * frame as CharacterSprite draws it (bottom-centre on his feet, or top for a hanging set; mirrored for a facing the
 * set draws mirrored), counts as him if any frame of the row he is drawn in is opaque there (alpha 128 or more): the
 * same answer on every screen in co-op, whatever frame of his idle each is on. A set's `hitbox`, if any, must hold
 * too. `alphaOf(file, x, y)` reads the sheet (0-255), or null while the sheet isn't read yet: then this says null and
 * the caller keeps the old body box. Halfmoon's first-room panel round 3: the body box (the middle of the frame) took
 * the cat's dish beside Amos's legs; his pixels never do.
 */
export function heroPixelAt(ch: Adventure['character'] | undefined, pl: CharacterPlacement | null | undefined, depth: number,
  pt: { x: number; y: number }, alphaOf: (file: string, x: number, y: number) => number | null): boolean | null {
  if (!ch || !pl) return false;
  const set = ch.sprite_sets?.[pl.sprite_set ?? 'idle'] ?? ch.sprite_sets?.idle;
  if (!set?.file) return null;
  const fw = set.frame_width ?? ch.frame_width, fh = set.frame_height ?? ch.frame_height;
  const k = (set.scale ?? ch.scale ?? 1) * (pl.scale ?? 1) * depth;
  if (!fw || !fh || !(k > 0)) return null;
  const w = fw * k, h = (fh * k) / 0.75;
  const left = pl.x - w / 2, top = set.anchor === 'top' ? pl.y : pl.y - h;
  let fx = (pt.x - left) / w;
  const fy = (pt.y - top) / h;
  if (fx < 0 || fx >= 1 || fy < 0 || fy >= 1) return false;
  const { row, mirrored } = drawnRow(set, pl.facing, pl.flip_h);
  const hb = setHitbox(set, pl.facing, pl.flip_h, fw);
  if (hb) {
    const hx = fx * fw, hy = fy * fh;
    if (hx < hb.x || hx >= hb.x + hb.width || hy < hb.y || hy >= hb.y + hb.height) return false;
  }
  if (mirrored) fx = 1 - fx;
  const sx = Math.min(fw - 1, Math.floor(fx * fw)), sy = row * fh + Math.min(fh - 1, Math.floor(fy * fh));
  const cols = pl.frame !== undefined ? [pl.frame] : Array.from({ length: Math.max(1, set.columns ?? 1) }, (_, c) => c);
  for (const c of cols) {
    const a = alphaOf(set.file, c * fw + sx, sy);
    if (a === null) return null;
    if (a >= 128) return true;
  }
  return false;
}

/** Is the point inside a polygon (960x720)? */
function inPolygon(poly: [number, number][], p: { x: number; y: number }): boolean {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > p.y) !== (yj > p.y) && p.x < ((xj - xi) * (p.y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

/**
 * Is the thing clicked drawn in front of the hero at this point, so the player sees it and not him? A sprite object
 * on the `front` layer, or (in a walking view, sorted by base) one whose base is nearer the camera than his feet; or
 * the point inside a `view.foreground` mask drawn over him (no baseline, or a baseline below his feet). A plain
 * hotspot is the painting, which he is drawn over, so it is never in front by itself.
 */
export function drawnInFront(obj: Pick<AdventureObject, 'sprite' | 'layer' | 'position'> | undefined, heroY: number,
  pt: { x: number; y: number }, foreground: Pick<ForegroundMask, 'polygon' | 'baseline'>[] = [], walking = true): boolean {
  if (foreground.some((m) => (m.baseline === undefined || m.baseline > heroY) && inPolygon(m.polygon, pt))) return true;
  if (!obj?.sprite) return false;
  if (obj.layer === 'front') return true;
  if (obj.layer === 'floor') return false;
  return walking && obj.position.y > heroY;
}

/**
 * Does a click on this thing, at this point, answer as the hero (Halfmoon's first-room panel round 3)? Only when his
 * `self` lines answer it (`selfAnswers`, which already leaves an item the thing takes itself to the thing: a puzzle
 * target is never his), the thing isn't drawn in front of him there (`drawnInFront`), and the point is on his drawn
 * pixels (`heroPixelAt`), or, while his sheet isn't read yet, inside his old body box.
 */
export function heroClaims(o: { answers: boolean; inFront: boolean; pixel: boolean | null; box: boolean }): boolean {
  return o.answers && !o.inFront && (o.pixel ?? o.box);
}
