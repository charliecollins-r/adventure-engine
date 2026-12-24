import { describe, it, expect } from 'vitest';
import { CODE_BANNER_MS, codeBannerClose, codeBannerMayShow } from './codeBanner';

const clear = { dialogue: false, widget: false, closeup: false, gameOver: false };
const watch = { shownAt: 1000, lines: ['"Getting warmer!"'] };
const now = (o: Partial<Parameters<typeof codeBannerClose>[1]> = {}) => ({ ...clear, now: 2000, lines: ['"Getting warmer!"'], acted: false, ...o });

describe('reached-code banner', () => {
  it('never shows over a conversation, a widget, a close-up or the end card', () => {
    expect(codeBannerMayShow(clear)).toBe(true);
    expect(codeBannerMayShow({ ...clear, widget: true })).toBe(false);   // Tilly's keypad
    expect(codeBannerMayShow({ ...clear, closeup: true })).toBe(false);
    expect(codeBannerMayShow({ ...clear, dialogue: true })).toBe(false);
    expect(codeBannerMayShow({ ...clear, gameOver: true })).toBe(false);
  });
  it('stays while the moment that earned it is still on screen', () => {
    expect(codeBannerClose(watch, now())).toBeNull();
    expect(codeBannerClose(watch, now({ lines: [] }))).toBeNull();   // its line fading is not a new line
  });
  it("goes on the player's next action", () => {
    expect(codeBannerClose(watch, now({ acted: true }))).toBe('action');
  });
  it("goes on a new line that isn't its own moment (Blackmarsh: unrelated lines played under it)", () => {
    expect(codeBannerClose(watch, now({ lines: ['Somewhere downstairs a kettle whistles.'] }))).toBe('line');
  });
  it('goes when a widget or close-up opens over the picture (Tilly: it sat over the keypad)', () => {
    expect(codeBannerClose(watch, now({ widget: true }))).toBe('covered');
    expect(codeBannerClose(watch, now({ closeup: true }))).toBe('covered');
  });
  it('goes after about 6 s at rest', () => {
    expect(CODE_BANNER_MS).toBe(6000);
    expect(codeBannerClose(watch, now({ now: watch.shownAt + CODE_BANNER_MS - 1 }))).toBeNull();
    expect(codeBannerClose(watch, now({ now: watch.shownAt + CODE_BANNER_MS }))).toBe('timeout');
  });
  it('waits out a staged moment and goes when one starts (Blackmarsh round 25: over the chase and deaths)', () => {
    expect(codeBannerClose(watch, now({ staged: true }))).toBe('covered');
  });
});
