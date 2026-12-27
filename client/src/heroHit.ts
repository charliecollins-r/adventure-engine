/**
 * The one test the click (AdventurePlayer's clickPlan) and the hover name (GameView) share for "does this click on a
 * thing answer as the hero?": heroClick.ts `heroClaims` on the live game, reading his sheet's pixels through
 * spriteAlpha.ts. Halfmoon's first-room panel round 3: the old body box named the cat's dish beside Amos "Amos".
 */
import type { AdventureEngine } from './engine/AdventureEngine';
import { resolveAsset } from './engine/assetResolver';
import { depthScaleAt } from './engine/walkable';
import { heroBodyBox, inBox } from './engine/hitbox';
import { alphaAt, preloadAlpha } from './spriteAlpha';
import { drawnInFront, heroClaims, heroPixelAt, heroWins, selfAnswers } from './heroClick';

/** pt: the point in 960x720 world units. */
export function heroOwnsClick(engine: AdventureEngine, adventureId: string, verb: string, objectId: string,
  itemId: string | null | undefined, pt: { x: number; y: number }): boolean {
  const adv = engine.getAdventure();
  const pl = engine.getCharacterPlacement();
  if (!pl) return false;
  const view = engine.getCurrentView();
  const answers = selfAnswers(adv, view, verb, objectId, itemId);
  if (!answers) return false;
  const area = engine.getWalkArea();
  const depth = area ? depthScaleAt(area, pl.y, pl.x) : 1;
  const obj = adv.objects.find((o) => o.id === objectId);
  return heroClaims({
    answers,
    inFront: drawnInFront(obj, pl.y, pt, engine.getForeground(view), !!area),
    pixel: heroPixelAt(adv.character, pl, depth, pt, (file, x, y) => alphaAt(resolveAsset(adventureId, file), x, y)),
    box: inBox(heroBodyBox(adv.character, pl, depth), pt),
  });
}

/** Start reading the hero's current sheet, so the first hover over him already has its pixels. */
export function preloadHeroSheet(engine: AdventureEngine, adventureId: string): void {
  const ch = engine.getAdventure().character;
  const set = ch?.sprite_sets?.[engine.getCharacterPlacement()?.sprite_set ?? 'idle'] ?? ch?.sprite_sets?.idle;
  if (set?.file) preloadAlpha(resolveAsset(adventureId, set.file));
}

/** Is a point (960x720) on the hero's drawn pixels (any frame of the row he is drawn in)? His body box until his sheet
 *  has been read. The test every click and hover on his figure starts from (first-room panels round 3: Follow the
 *  Water's empty frame corners around Nell, and the dish beside Amos, were "the hero"). */
export function onHeroPixels(engine: AdventureEngine, adventureId: string, pt: { x: number; y: number }): boolean {
  const adv = engine.getAdventure();
  const pl = engine.getCharacterPlacement();
  if (!pl) return false;
  const area = engine.getWalkArea();
  const depth = area ? depthScaleAt(area, pl.y, pl.x) : 1;
  const px = heroPixelAt(adv.character, pl, depth, pt, (file, x, y) => alphaAt(resolveAsset(adventureId, file), x, y));
  return px ?? inBox(heroBodyBox(adv.character, pl, depth), pt);
}

/** Who a click on a clickable hero's element is for, the one answer GameView's click and hover both use:
 *  'hero' (his placement's object), the thing behind him, or null (off his pixels with nothing behind: an empty
 *  click there). He keeps it on his pixels unless a thing is behind him and he doesn't take the held item himself
 *  (heroWins), and a puzzle target behind him wins over him even then. */
export function heroClickTarget(engine: AdventureEngine, adventureId: string, heroObject: string, behind: string | null,
  itemId: string | null, pt: { x: number; y: number } | null): 'hero' | string | null {
  if (pt && !onHeroPixels(engine, adventureId, pt)) return behind;
  if (behind && !heroWins(engine.getAdventure(), heroObject, itemId, behind)) return behind;
  return 'hero';
}
