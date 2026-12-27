/**
 * Choosing a verb (ADVENTURE_SCHEMA → Verbs): right-click cycles look → move → hand → talk, and the same choice can
 * be made with the mouse wheel (both ways), the number keys (1-4, in the cycle's order) or a click on the verb chip.
 * All of it is this player's own screen: a verb is never a game command (co-op cursors show it, nothing more).
 * Pure helpers, so the rules can be tested without a browser.
 */

/** The verb `steps` along the cycle from `current` (negative: backwards). An unknown verb starts from the first. */
export function stepVerb(order: readonly string[], current: string, steps: number): string {
  if (!order.length) return current;
  const i = Math.max(0, order.indexOf(current));
  return order[(((i + steps) % order.length) + order.length) % order.length];
}

/** The verb a number key picks: 1 is the first in the cycle's order. `code` (KeyboardEvent.code) is read first, so
 *  the top row works on layouts where a digit needs Shift; null for any other key. */
export function verbForKey(order: readonly string[], key: string, code = ''): string | null {
  const m = /^(?:Digit|Numpad)([1-9])$/.exec(code) ?? /^([1-9])$/.exec(key);
  if (!m) return null;
  return order[Number(m[1]) - 1] ?? null;
}

/** May a key or wheel turn mean "change verb" right now? Never while the player is typing or a control has the keys. */
export function isTypingTarget(t: { tagName?: string; isContentEditable?: boolean } | null | undefined): boolean {
  if (!t) return false;
  return /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName ?? '') || t.isContentEditable === true;
}

/** Mouse wheel → verb steps. A mouse's notch (one big delta) is one step; a trackpad's stream of small deltas adds
 *  up to a step at a time, never faster than one every WHEEL_GAP_MS, so a swipe doesn't spin through the verbs. A
 *  pause, or a turn the other way, starts a new gesture. */
export interface WheelState { acc: number; lastEvent: number; lastStep: number }
export const WHEEL_STEP_PX = 50;
export const WHEEL_NOTCH_PX = 80;
export const WHEEL_NOTCH_GAP_MS = 60;
export const WHEEL_GAP_MS = 300;
export const WHEEL_REST_MS = 250;
export function newWheelState(): WheelState { return { acc: 0, lastEvent: -Infinity, lastStep: -Infinity }; }
/** +1 (wheel down: the next verb, as a right-click), -1 (wheel up: the one before) or 0. `deltaMode`: WheelEvent's
 *  (0 pixels, 1 lines, 2 pages). */
export function wheelVerbStep(s: WheelState, deltaY: number, deltaMode: number, now: number): -1 | 0 | 1 {
  if (!Number.isFinite(deltaY) || deltaY === 0) return 0;
  const px = deltaY * (deltaMode === 1 ? 40 : deltaMode === 2 ? 400 : 1);
  if (now - s.lastEvent > WHEEL_REST_MS || Math.sign(px) !== Math.sign(s.acc)) s.acc = 0;
  s.lastEvent = now;
  s.acc += px;
  const gap = Math.abs(px) >= WHEEL_NOTCH_PX ? WHEEL_NOTCH_GAP_MS : WHEEL_GAP_MS;
  if (Math.abs(s.acc) < WHEEL_STEP_PX || now - s.lastStep < gap) return 0;
  const step = s.acc > 0 ? 1 : -1;
  s.acc = 0;
  s.lastStep = now;
  return step;
}

/** The right-click badge has done its job once the player has plainly learnt to change verbs: he has acted with two
 *  different verbs, or changed verb three times (by any means). */
export function verbsLearnt(verbsUsed: number, verbChanges: number): boolean {
  return verbsUsed >= 2 || verbChanges >= 3;
}

/** A death is on screen (the game is over, or a death is being staged before its card): the verb chip, the item
 *  column and the right-click tutorial badge all stay hidden, so no HUD comes back over her lying still (Follow the
 *  Water's polish round 10: the badge alone ignored the hold and cycled its icons through the crocodile death). */
export function inDeathHold(engine: { isGameOver(): boolean; isDeathStaged(): boolean }): boolean {
  return engine.isGameOver() || engine.isDeathStaged();
}
