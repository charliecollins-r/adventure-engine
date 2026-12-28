/**
 * A click held through a scripted walk (a `traverse`: the opening's walk out from under the wing, a gully crossing).
 * His hands are full until the route ends, so a click on a thing then used to be dropped without a word (Follow the
 * Water's panel round 20: a click on the machete as she got up from under the wing got nothing). Now the last such
 * click is held and played as the walk ends, as if it had been made then. Pure: the player asks.
 *
 * A staged moment is held the same way (Follow the Water's panel round 21): a click that would move the hero while a
 * sequence that says a `lock_input` line still has beats to come (an opening's first lines said sitting under the
 * wing; engine.isLockedMoment()) used to walk her off in a pause between lines, and the scene's own pose then played
 * where she had gone. Now it waits for the whole moment (its lines, its pose, its walk), then plays. Since round 22 a
 * Look or a Talk answered where the hero is is held too: answered at once, its line came before the opening's own first
 * line (the panel: an early Look on the tin was said before her waking words). `holdsForMoment`.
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
  /** Held through a staged moment, not a walk: waits up to STAGED_CLICK_MS. */
  staged?: boolean;
  /** Made in the opening (no action of the player's yet, or a playable prologue still playing): a staged click also
   *  waits for the opening's own lines said after its locked ones (`heldClickTurn`'s `talking`). */
  opening?: boolean;
}

/** A click held through a staged moment waits at most this long (an opening's lines run to about 20 s). */
export const STAGED_CLICK_MS = 30000;

/** Is a click held for a staged moment now? Only while one plays (`locked`), never in a shared game (the host orders
 *  the clicks). Every verb is held, a Look or Talk answered where the hero stands too, so nothing the player clicks is
 *  said ahead of the moment's own lines (Follow the Water's round 22). */
export function holdsForMoment(now: { locked: boolean; coop: boolean; verb?: string; movesHero?: boolean }): boolean {
  return now.locked && !now.coop;
}

/** Does a staged moment hold a click that isn't on a thing (the floor, the water, the hero himself, an item's Look in
 *  the panel, a hint, a HUD action)? Then it only skips the line being said: it never walks him off and never answers
 *  with a line of its own between the moment's lines (the Marguerite's round 17: "Water, and the light moving in it."
 *  six times over a climax). A click on a thing is held and played after (`holdsForMoment`). Never in a shared game:
 *  the host orders the clicks. A locked moment holds every click, not only those that would move the hero. */
export function momentHoldsClick(now: { locked: boolean; coop: boolean }): boolean {
  return now.locked && !now.coop;
}

/** Is a click on the hero's own object (the view's `character.object_id`) made while a staged moment plays, or while a
 *  scripted walk carries him, an empty click? Then it only skips the line being said and is never held or replayed:
 *  her own Look ("Twenty-one years down, and I'm the first visitor") was held through the Marguerite's climax and said
 *  over "Teo, I'm coming up." as the moment ended (round 18). Clicking yourself mid-scene is a click on nothing.
 *  Never in a shared game: the host orders the clicks. */
export function heroClickIsEmpty(now: { objectId: string; heroObject?: string | null; locked: boolean; walkLocked?: boolean; coop: boolean }): boolean {
  return !now.coop && !!now.heroObject && now.objectId === now.heroObject && (now.locked || !!now.walkLocked);
}

/** Is a click on a thing (not the hero, not a way out) made while a staged moment plays an empty click? Then it only
 *  skips the line being said and is never held or replayed (the Marguerite's round 19: real clicks on the stern hull
 *  through the climax were held and the hull's Look said 0.5 s after "Teo, I'm coming up.", a line gone stale with
 *  the charge lifted). A way out (`exit`: a Move that leads out, clicked with any verb but Look or Talk) is still held
 *  and taken once the moment ends: that is a player who means to leave. The opening is the one moment that holds a
 *  thing's click too (`opening`: no action of the player's has run yet this game, or a playable prologue still
 *  plays): Follow the Water's round 22 held an early Look on the tin through her waking lines and answered it after,
 *  which a player who clicked before the game began expects. Never in a shared game: the host orders the clicks. */
export function thingClickIsEmpty(now: { locked: boolean; coop: boolean; exit: boolean; opening: boolean }): boolean {
  return now.locked && !now.coop && !now.exit && !now.opening;
}

/** Is a click on a thing made while a `lock_input` line is said (the picture's input lock takes the click) held too,
 *  besides skipping the line? Only in the opening (no action of the player's has run yet, or a playable prologue still
 *  plays), only on a thing of the room that isn't the hero himself, never in a shared game. Tilly's panel round 3
 *  (Dec 28 2026): a click on the shelf during "Grandpa turned the attic door into a puzzle!" skipped the line and was
 *  then lost for good, so a child's very first click did nothing; now it skips the line and is played once the opening's
 *  staged moment is over, as a click in a pause between the locked lines already was (`thingClickIsEmpty`). */
export function lockedLineHoldsClick(now: { objectId: string | null; heroObject?: string | null; opening: boolean; coop: boolean }): boolean {
  return !now.coop && now.opening && !!now.objectId && now.objectId !== now.heroObject;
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
  /** A staged moment still playing: its beats, a pose or a scripted walk (engine isLockedMoment() or isStaging()). */
  staged?: boolean;
  /** A line being said or waiting its turn (engine isTalking() or its line queue). An opening's click waits for it
   *  too: the moment ends with its last locked line, and the opening's closing line after it ("He hid clues all over
   *  the attic. Okay, Tilly. Think!", unlocked so play can start under it) was cut off by the held click's own answer
   *  and never heard (Tilly's independent panel, round 4, Dec 28 2026). */
  talking?: boolean;
}): 'run' | 'wait' | 'drop' {
  if (!held || held.viewId !== now.viewId || now.gameOver || now.overlay || now.coop || now.walking === 'player') return 'drop';
  if (now.ms - held.at > (held.staged ? STAGED_CLICK_MS : HELD_CLICK_MS)) return 'drop';
  if (now.inputLocked || now.walking === 'scripted' || (held.staged && now.staged)) return 'wait';
  if (held.staged && held.opening && now.talking) return 'wait';
  return 'run';
}
