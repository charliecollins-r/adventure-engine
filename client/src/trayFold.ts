/**
 * The item tray folds to its tab while a staged moment plays (a sequence that says `lock_input` lines: a climax, a
 * finale told on screen; engine.isLockedMoment()), so a strip the player left pinned open never covers the scene (the
 * Marguerite's round 18: the open tray hid Sully and the Corbetts' launch through the finale). It comes back pinned as
 * the moment ends if it was pinned when the moment began. Presentation only. Pure: the player asks on each render.
 */
export interface TrayFold {
  /** A moment was playing at the last look. */
  locked: boolean;
  /** The tray was pinned open when the moment began (re-pinned as it ends). */
  repin: boolean;
}

export const TRAY_FOLD_START: TrayFold = { locked: false, repin: false };

/** What to do now: `fold` (unpin and close the tray), `repin` (pin it open again), or nothing; and the next state. */
export function trayFoldTurn(prev: TrayFold, now: { locked: boolean; pinned: boolean }): { act: 'fold' | 'repin' | null; next: TrayFold } {
  if (now.locked && !prev.locked) return { act: 'fold', next: { locked: true, repin: now.pinned } };
  if (!now.locked && prev.locked) return { act: prev.repin ? 'repin' : null, next: TRAY_FOLD_START };
  return { act: null, next: prev };
}
