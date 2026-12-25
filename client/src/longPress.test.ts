import { describe, expect, it } from 'vitest';
import { LONG_PRESS_MS, LONG_PRESS_SWALLOW_MS, newLongPress, pressEnd, pressFire, pressMove, pressStart, swallow } from './longPress';

describe('long press as the right-click', () => {
  it('a finger held still fires once', () => {
    const s = newLongPress();
    expect(pressStart(s, 'touch', 100, 100, 0)).toBe(true);
    expect(pressFire(s, LONG_PRESS_MS - 1)).toBe(false);
    expect(pressFire(s, LONG_PRESS_MS)).toBe(true);
    expect(pressFire(s, LONG_PRESS_MS + 50)).toBe(false);
  });
  it('a mouse or pen never starts one', () => {
    for (const t of ['mouse', 'pen']) {
      const s = newLongPress();
      expect(pressStart(s, t, 0, 0, 0)).toBe(false);
      expect(pressFire(s, 5000)).toBe(false);
    }
  });
  it('a drag or a lift before the time is not a press', () => {
    const a = newLongPress(); pressStart(a, 'touch', 0, 0, 0); pressMove(a, 5, 5); expect(pressFire(a, LONG_PRESS_MS)).toBe(true);
    const b = newLongPress(); pressStart(b, 'touch', 0, 0, 0); pressMove(b, 30, 0); expect(pressFire(b, LONG_PRESS_MS)).toBe(false);
    const c = newLongPress(); pressStart(c, 'touch', 0, 0, 0); pressEnd(c); expect(pressFire(c, LONG_PRESS_MS)).toBe(false);
  });
  it('the browser contextmenu and the click after a fired press are swallowed, later ones are not', () => {
    const s = newLongPress();
    expect(swallow(s, 0)).toBe(false);
    pressStart(s, 'touch', 0, 0, 0); pressFire(s, LONG_PRESS_MS);
    expect(swallow(s, LONG_PRESS_MS + 100)).toBe(true);
    expect(swallow(s, LONG_PRESS_MS + LONG_PRESS_SWALLOW_MS)).toBe(false);
  });
});
