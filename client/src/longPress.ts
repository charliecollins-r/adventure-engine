/**
 * A long press on a touch screen as the right-click: on a tablet or phone a finger held still on the picture for
 * LONG_PRESS_MS changes the verb, as a right-click does with a mouse (ADVENTURE_SCHEMA → Verbs). Chrome on Android
 * also sends a `contextmenu` event for a long press, and some browsers send none; this fires once either way: after it
 * fires, the browser's own `contextmenu` and the click that ends the press are swallowed (`swallow`). A mouse or pen
 * never starts one, so the mouse's behaviour is unchanged. Pure, so the rules are tested without a browser.
 */
export const LONG_PRESS_MS = 550;
/** A finger that drifts further than this (CSS px) is a drag, not a press. */
export const LONG_PRESS_SLOP_PX = 12;
/** After a long press fires, a contextmenu or click within this long belongs to it. */
export const LONG_PRESS_SWALLOW_MS = 900;

export interface LongPressState { down: { x: number; y: number; t: number } | null; firedAt: number }
export const newLongPress = (): LongPressState => ({ down: null, firedAt: -Infinity });

/** A pointer went down: only a finger starts a press. */
export function pressStart(s: LongPressState, pointerType: string, x: number, y: number, now: number): boolean {
  s.down = pointerType === 'touch' ? { x, y, t: now } : null;
  return !!s.down;
}

/** The finger moved: past the slop the press is off. */
export function pressMove(s: LongPressState, x: number, y: number): void {
  if (s.down && Math.hypot(x - s.down.x, y - s.down.y) > LONG_PRESS_SLOP_PX) s.down = null;
}

/** The finger lifted (or the browser took the gesture). */
export function pressEnd(s: LongPressState): void { s.down = null; }

/** The timer ran out: true if the press is still held and still (fire the verb change), once per press. */
export function pressFire(s: LongPressState, now: number): boolean {
  if (!s.down || now - s.down.t < LONG_PRESS_MS) return false;
  s.down = null;
  s.firedAt = now;
  return true;
}

/** Should this contextmenu or click be dropped because a long press just did its work? */
export function swallow(s: LongPressState, now: number): boolean {
  return now - s.firedAt < LONG_PRESS_SWALLOW_MS;
}
