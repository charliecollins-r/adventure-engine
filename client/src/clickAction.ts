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

/** The same click again while the last action's lines are still being said: skip to its next line, don't run it again. */
export function isNextLineClick(action: string, lastAction: string, stillSaying: boolean): boolean {
  return stillSaying && action !== '' && action === lastAction;
}
