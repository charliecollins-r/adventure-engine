/**
 * The host's "invited" seat, as a small state machine (pure, so it is tested without Steam).
 *
 * Steam's invite window (the overlay) tells the game nothing: not when it closes, not whether a friend was picked. So
 * the seat never promises more than it knows:
 *  - `choosing`: the window has just opened; the seat spins ("Choosing a friend…"). It stops spinning as soon as the
 *    player is back in the game (a click or key in the page after a short grace, since the overlay takes the input
 *    while it is open), or after CHOOSING_MAX_MS whatever happens.
 *  - `waiting`: a still seat ("Invited · waiting") with a ✕, for a friend who may be on the way. It clears itself
 *    after WAITING_MS, when the friend sits down, when the player presses ✕, or when the invite failed.
 * A cancelled invite window therefore spins for at most a moment after the player returns, never forever.
 */
export type InvitePhase = 'choosing' | 'waiting';
export interface InviteSeat { phase: InvitePhase; since: number; seatedAt: number }

export const RETURN_GRACE_MS = 800;
export const CHOOSING_MAX_MS = 60_000;
export const WAITING_MS = 180_000;

export type InviteEvent =
  | { t: 'opened'; now: number; seated: number }   // the invite window was asked for
  | { t: 'input'; now: number }                     // a click or key reached the page
  | { t: 'tick'; now: number }
  | { t: 'seated'; n: number }                      // the lobby's player count changed
  | { t: 'cancel' }                                 // ✕
  | { t: 'failed' };                                // Steam refused to open the window

export function inviteStep(s: InviteSeat | null, e: InviteEvent): InviteSeat | null {
  switch (e.t) {
    case 'opened': return { phase: 'choosing', since: e.now, seatedAt: e.seated };
    case 'cancel': case 'failed': return null;
    case 'seated': return s && e.n > s.seatedAt ? null : s;
    case 'input':
      return s && s.phase === 'choosing' && e.now - s.since >= RETURN_GRACE_MS ? { ...s, phase: 'waiting', since: e.now } : s;
    case 'tick':
      if (!s) return s;
      if (s.phase === 'choosing' && e.now - s.since >= CHOOSING_MAX_MS) return { ...s, phase: 'waiting', since: e.now };
      if (s.phase === 'waiting' && e.now - s.since >= WAITING_MS) return null;
      return s;
  }
}
