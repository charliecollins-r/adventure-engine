import { describe, expect, it } from 'vitest';
import { quickExitAllowed, roomFadeSeconds, ROOM_FADE_SECONDS, type QuickExitAsk } from './quickExit';

const ask = (over: Partial<QuickExitAsk> = {}): QuickExitAsk => ({
  isExit: true, hasItem: false, hiding: false, patrolNear: false, locked: false, gameOver: false, coop: false,
  verb: 'move', pendingHere: true, ...over,
});

describe('roomFadeSeconds', () => {
  it('is under a second by default and the view\'s own enter_fade when set', () => {
    expect(ROOM_FADE_SECONDS).toBeLessThan(1);
    expect(roomFadeSeconds({})).toBe(ROOM_FADE_SECONDS);
    expect(roomFadeSeconds(null)).toBe(ROOM_FADE_SECONDS);
    expect(roomFadeSeconds({ enter_fade: 2.5 })).toBe(2.5);
    expect(roomFadeSeconds({ enter_fade: 0 })).toBe(0);
  });
  it('never trusts a number that is not one', () => {
    expect(roomFadeSeconds({ enter_fade: NaN })).toBe(ROOM_FADE_SECONDS);
    expect(roomFadeSeconds({ enter_fade: -1 })).toBe(ROOM_FADE_SECONDS);
    expect(roomFadeSeconds({ enter_fade: '3' as unknown as number })).toBe(ROOM_FADE_SECONDS);
  });
});

describe('quickExitAllowed: a double-click on a way out', () => {
  it('leaves at once while the first click\'s walk to it is under way', () => {
    expect(quickExitAllowed(ask())).toBe(true);
  });
  it('never runs Move twice: with Move up and no walk pending the first click already went through', () => {
    expect(quickExitAllowed(ask({ pendingHere: false }))).toBe(false);
  });
  it('with Look, Hand or Talk up it leaves too (the first click only looked)', () => {
    for (const verb of ['look', 'hand', 'talk']) expect(quickExitAllowed(ask({ verb, pendingHere: false }))).toBe(true);
  });
  it('only on a way out, never with an item in hand', () => {
    expect(quickExitAllowed(ask({ isExit: false }))).toBe(false);
    expect(quickExitAllowed(ask({ hasItem: true }))).toBe(false);
  });
  it('danger keeps its walk: not while hiding, with a patrol near, mid-crossing or once the game is over', () => {
    for (const k of ['hiding', 'patrolNear', 'locked', 'gameOver'] as const) expect(quickExitAllowed(ask({ [k]: true }))).toBe(false);
  });
  it('never in a shared game: the walk\'s end is the host\'s to time', () => {
    expect(quickExitAllowed(ask({ coop: true }))).toBe(false);
  });
  it('setting.quick_exit false turns it off; a view\'s false turns it off there', () => {
    expect(quickExitAllowed(ask({ setting: false }))).toBe(false);
    expect(quickExitAllowed(ask({ view: false }))).toBe(false);
    expect(quickExitAllowed(ask({ setting: true, view: true }))).toBe(true);
  });
});
