/**
 * What a click on a thing is, for "the same click again" (ADVENTURE_SCHEMA → Skipping talk): the same thing, verb and
 * item while its lines are still being said is "next line"; anything else is a new action.
 *
 * A click on the hero himself is its own thing. Clicks pass through his figure to the hotspot behind him, and a view
 * with `fallbacks.self` answers them with his own line, so without this a Look at himself straight after a Look at the
 * hotspot behind him (the spacewalk's open space) read as the same click and only skipped the line being said.
 */
export interface ClickedThing {
  objectId: string;
  verb: string;
  itemId?: string;
  /** The click landed on the hero and the view answers it with his own `fallbacks.self` line. */
  onSelf?: boolean;
}

export const SELF_ACTION = '@self';

export function clickActionKey(c: ClickedThing): string {
  return `${c.onSelf ? SELF_ACTION : c.objectId}|${c.verb}|${c.itemId ?? ''}`;
}

/** A click that landed on no thing: does he walk to it?
 *
 *  Move (and the smart "auto" verb) walks to wherever was clicked, snapped onto the floor, as it always has. Under any
 *  other verb a click on open floor walks too (`setting.floor_click`, default "walk"): nothing can be looked at, taken
 *  or talked to on bare floor, so the verb only chose between walking and a throwaway line. It doesn't walk with an
 *  item in hand (that click says the item's own "nothing to use it on" line), while a line is being said (the click
 *  skips the line, as a click on nothing always has), on the hero himself (his own `fallbacks.self` line), or off the
 *  floor (sky, a wall, water: the verb's `empty` line, kept as flavour). */
export function emptyClickWalks(c: {
  verb: string; hasItem: boolean; walkable: boolean; onFloor: boolean; talking: boolean; onSelf: boolean;
  floorClick?: 'walk' | 'verb';
}): boolean {
  if (!c.walkable || c.hasItem) return false;
  if (c.verb === 'move' || c.verb === 'auto') return true;
  if (c.floorClick === 'verb') return false;
  return c.onFloor && !c.talking && !c.onSelf;
}

/** The same click again while the last action's lines are still being said: skip to its next line, don't run it again. */
export function isNextLineClick(action: string, lastAction: string, stillSaying: boolean): boolean {
  return stillSaying && action !== '' && action === lastAction;
}
