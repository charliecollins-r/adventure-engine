/**
 * Travel rules (ADVENTURE_SCHEMA → Quick exits): a double-click on a way out leaves at once, and a room fades up
 * from black in under a second unless its view says otherwise. Pure: the player (AdventurePlayer, GameView) asks.
 */

/** Seconds a room takes to fade up from black on arrival when its view sets no `enter_fade`. It was 1.8 s: with a
 *  walk to the door before it and a walk in after it, every room change felt slow. */
export const ROOM_FADE_SECONDS = 0.9;

export function roomFadeSeconds(view: { enter_fade?: number } | null | undefined): number {
  const s = view?.enter_fade;
  return typeof s === 'number' && Number.isFinite(s) && s >= 0 ? s : ROOM_FADE_SECONDS;
}

export interface QuickExitAsk {
  /** setting.quick_exit and the view's own (a view's `false` wins: a corridor where the walk is the tension). */
  setting?: boolean;
  view?: boolean;
  /** Move on the thing leads out of the room (engine.isExit). */
  isExit: boolean;
  /** An item is in hand: the click was a use of it. */
  hasItem: boolean;
  /** He is hiding, a patrol is near or here, he is mid-crossing (a locked walk), or the game is over. */
  hiding: boolean;
  patrolNear: boolean;
  locked: boolean;
  gameOver: boolean;
  /** A shared game: the walk's end is the host's to time, so nobody skips it on their own screen. */
  coop: boolean;
  /** The verb the first click of the double used ("move", "look", …; the smart verb resolved). */
  verb: string;
  /** The first click's walk to this same thing is still under way (its interaction has not run yet). */
  pendingHere: boolean;
}

/** Does a double-click on this thing leave now? Only the approach is skipped: the same Move interaction runs, once,
 *  from the spot the walk would have ended on. With Move up, that needs the first click's walk still to be under way
 *  (if it already arrived, or the room has no floor, the first click already went through: never twice). */
export function quickExitAllowed(a: QuickExitAsk): boolean {
  if (a.setting === false || a.view === false) return false;
  if (!a.isExit || a.hasItem || a.coop || a.hiding || a.patrolNear || a.locked || a.gameOver) return false;
  if (a.verb === 'move') return a.pendingHere;
  return true;
}
