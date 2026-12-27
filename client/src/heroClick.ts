/**
 * Who a click on the hero is for (a playtester, Dec 27 2026: at the Falls Nell stood in front of the fruit, so a
 * click on it was a click on her and she had to be walked aside first). GameView sends a click on him to the room's
 * thing behind him, if there is one; he keeps it only for an item he answers himself (`use_item` on his placement's
 * object with that item: Follow the Water's boiled water drunk, the Marguerite's clamp on her own hose), since that is
 * a use the player can't mean for the thing behind. Pure, so it can be tested.
 */
import type { Adventure, FallbackPools, View } from './engine/types';

export function heroWins(adventure: Pick<Adventure, 'objects'>, heroObject: string, selectedItem: string | null): boolean {
  if (!selectedItem) return false;
  const hero = adventure.objects.find((o) => o.id === heroObject);
  return !!hero?.interactions?.some((i) => i.verb === 'use_item' && i.item === selectedItem);
}

/**
 * Does a click on the hero's own figure answer as him (`fallbacks.self`), whatever thing of the room is behind him?
 * Only in a view that writes its own `fallbacks.self` (the opt-in, as before), never under Move, and only for a verb
 * (or, with an item in hand, `use_item`) one of his `self` pools answers: the view's, else the adventure's. An item
 * the thing behind him takes itself (a `use_item` interaction with that item) still goes to the thing (Follow the
 * Water's Falls: the player can't mean the hero for it). The click (AdventurePlayer's clickPlan) and the hover name
 * (GameView) both ask this, so the name shown over him is what a click there reaches (Halfmoon's first-room panel
 * round 2: "Table" over Amos's coat, and the wet matches clicked on him went to the table).
 */
export function selfAnswers(adventure: Pick<Adventure, 'objects' | 'setting'>, view: Pick<View, 'fallbacks'> | undefined,
  verb: string, objectId: string | null, itemId: string | null | undefined): boolean {
  if (verb === 'move' || !view?.fallbacks?.self) return false;
  const v = itemId ? 'use_item' : verb;
  const has = (pools?: FallbackPools) => !!(pools?.[v as keyof FallbackPools] as unknown[] | undefined)?.length;
  if (!has(view.fallbacks.self) && !has(adventure.setting.fallbacks?.self)) return false;
  if (itemId && objectId) {
    const obj = adventure.objects.find((o) => o.id === objectId);
    if (obj?.interactions?.some((i) => i.verb === 'use_item' && i.item === itemId)) return false;
  }
  return true;
}
