/**
 * Who a click on the hero is for (a playtester, Dec 27 2026: at the Falls Nell stood in front of the fruit, so a
 * click on it was a click on her and she had to be walked aside first). GameView sends a click on him to the room's
 * thing behind him, if there is one; he keeps it only for an item he answers himself (`use_item` on his placement's
 * object with that item: Follow the Water's boiled water drunk, the Marguerite's clamp on her own hose), since that is
 * a use the player can't mean for the thing behind. Pure, so it can be tested.
 */
import type { Adventure } from './engine/types';

export function heroWins(adventure: Pick<Adventure, 'objects'>, heroObject: string, selectedItem: string | null): boolean {
  if (!selectedItem) return false;
  const hero = adventure.objects.find((o) => o.id === heroObject);
  return !!hero?.interactions?.some((i) => i.verb === 'use_item' && i.item === selectedItem);
}
