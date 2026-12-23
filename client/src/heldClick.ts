/**
 * A click held through a scripted walk (a `traverse`: the opening's walk out from under the wing, a gully crossing).
 * His hands are full until the route ends, so a click on a thing then used to be dropped without a word (Follow the
 * Water's panel round 20: a click on the machete as she got up from under the wing got nothing). Now the last such
 * click is held and played as the walk ends, as if it had been made then. Pure: the player asks.
 */

export interface HeldClick {
  objectId: string;
  /** The cursor's verb and the item in hand when the click was made (they may change before the walk ends). */
  verb: string;
  item?: string;
  /** The room it was made in. */
  viewId: string;
  /** When it was made (ms, performance.now()): a click held longer than HELD_CLICK_MS is let go. */
  at: number;
}

/** A held click waits at most this long (a long crossing, then a locked line) before it is let go. */
export const HELD_CLICK_MS = 8000;

/** What to do with a held click now that the walk has ended: `run` it; `wait` while the input is locked (a line said
 *  with `lock_input`) or another scripted walk follows; `drop` it in another room, after the end, with a dialogue or
 *  a puzzle open, in a shared game (a guest's clicks are the host's to order), once the player has started a walk of
 *  his own, or when it has waited too long. */
export function heldClickTurn(held: HeldClick | null | undefined, now: {
  viewId: string; gameOver: boolean; inputLocked: boolean; overlay: boolean; coop: boolean;
  walking: 'none' | 'scripted' | 'player'; ms: number;
}): 'run' | 'wait' | 'drop' {
  if (!held || held.viewId !== now.viewId || now.gameOver || now.overlay || now.coop || now.walking === 'player') return 'drop';
  if (now.ms - held.at > HELD_CLICK_MS) return 'drop';
  if (now.inputLocked || now.walking === 'scripted') return 'wait';
  return 'run';
}
