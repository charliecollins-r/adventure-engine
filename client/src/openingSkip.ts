/**
 * Skip intro also skips the landing's locked lines (ADVENTURE_SCHEMA → Skipping talk).
 *
 * The opening is two locked stretches: the cinematic (the narrator) and the first room's lines the player must hear
 * (`lock_input`: the hero). Skip intro used to end only the first, so a player who asked to skip still sat through
 * 15-25 s of locked talk. After Skip intro the player now skips each locked line for him, the way his own click
 * would (engine.skipLine: a line is skipped, never an effect; a beat waiting on the voice goes on as if the clip had
 * ended), until the locked run is over. Pure: AdventurePlayer polls `openingSkipStep`.
 */

/** Never longer than this after Skip intro, whatever the opening does. */
export const OPENING_SKIP_MAX_MS = 45000;
/** Nothing said, nothing staged, nothing locked for this long: the landing is over. */
export const OPENING_SKIP_IDLE_MS = 600;

export interface OpeningSkip { until: number; idleSince: number | null }

export const startOpeningSkip = (now: number): OpeningSkip => ({ until: now + OPENING_SKIP_MAX_MS, idleSince: null });

export interface OpeningNow {
  /** A line is being said (its voice, its reading time, or more of its chain to come). */
  talking: boolean;
  /** The line on screen is one the player must hear (message `lock_input`). */
  lockedLine: boolean;
  /** Something staged is still going: a chain's beats, a pose, a walk, a wake-up, a held lock. */
  busy: boolean;
  /** A pose, traverse or walk is being shown right now. A locked line said under one is skipped when it ends, not
   *  before: what a line does to him (his `talk_facing` turn) depends on whether he is posed when it is said, so
   *  racing the words ahead of the staging would leave him facing another way than the played opening does. */
  staging: boolean;
  /** The game is over, or the player has taken over (a click, a key). */
  over: boolean;
}

/** What to do now: `skip` the locked line being said, `wait` for what is staged, or `done` (stop for good). A line
 *  that doesn't lock input is the player's own to hear or skip: the run ends there. */
export function openingSkipStep(s: OpeningSkip, now: number, o: OpeningNow): 'skip' | 'wait' | 'done' {
  if (o.over || now >= s.until) return 'done';
  if (o.talking && o.lockedLine) { s.idleSince = null; return o.staging ? 'wait' : 'skip'; }
  if (o.talking && !o.busy) return 'done';
  if (o.talking || o.busy) { s.idleSince = null; return 'wait'; }
  if (s.idleSince === null) { s.idleSince = now; return 'wait'; }
  return now - s.idleSince >= OPENING_SKIP_IDLE_MS ? 'done' : 'wait';
}
