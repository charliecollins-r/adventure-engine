import { describe, expect, it } from 'vitest';
import { inDeathHold, isTypingTarget, newWheelState, stepVerb, verbForKey, verbsLearnt, wheelVerbStep, WHEEL_GAP_MS } from './verbInput';

const ORDER = ['look', 'move', 'hand', 'talk'];
const SIMPLE = ['auto', 'look', 'move', 'hand', 'talk'];

describe('verbInput', () => {
  it('steps both ways round the cycle', () => {
    expect(stepVerb(ORDER, 'look', 1)).toBe('move');
    expect(stepVerb(ORDER, 'talk', 1)).toBe('look');
    expect(stepVerb(ORDER, 'look', -1)).toBe('talk');
    expect(stepVerb(ORDER, 'hand', -1)).toBe('move');
    expect(stepVerb(SIMPLE, 'auto', -1)).toBe('talk');
    expect(stepVerb(ORDER, 'nonsense', 1)).toBe('move');
  });

  it('keys 1-4 pick look, move, hand, talk (the cycle\'s order)', () => {
    expect(['1', '2', '3', '4'].map((k) => verbForKey(ORDER, k))).toEqual(ORDER);
    expect(verbForKey(ORDER, '5')).toBeNull();
    expect(verbForKey(SIMPLE, '5')).toBe('talk');
    expect(verbForKey(ORDER, 'a')).toBeNull();
    expect(verbForKey(ORDER, '0')).toBeNull();
    expect(verbForKey(ORDER, 'F1')).toBeNull();
    expect(verbForKey(ORDER, '12')).toBeNull();
  });

  it('reads the physical key first (a layout where digits need Shift, the number pad)', () => {
    expect(verbForKey(ORDER, '&', 'Digit1')).toBe('look');
    expect(verbForKey(ORDER, '"', 'Digit3')).toBe('hand');
    expect(verbForKey(ORDER, '2', 'Numpad2')).toBe('move');
    expect(verbForKey(ORDER, 'j', 'KeyJ')).toBeNull();
  });

  it('never takes keys from a text field', () => {
    expect(isTypingTarget({ tagName: 'INPUT' })).toBe(true);
    expect(isTypingTarget({ tagName: 'TEXTAREA' })).toBe(true);
    expect(isTypingTarget({ tagName: 'SELECT' })).toBe(true);
    expect(isTypingTarget({ tagName: 'DIV', isContentEditable: true })).toBe(true);
    expect(isTypingTarget({ tagName: 'DIV' })).toBe(false);
    expect(isTypingTarget({ tagName: 'BUTTON' })).toBe(false);
    expect(isTypingTarget(null)).toBe(false);
  });

  it('one wheel notch is one step, down for next and up for the one before', () => {
    const s = newWheelState();
    expect(wheelVerbStep(s, 100, 0, 1000)).toBe(1);
    expect(wheelVerbStep(s, -100, 0, 2000)).toBe(-1);
    expect(wheelVerbStep(s, 3, 1, 3000)).toBe(1);    // three lines (deltaMode 1)
    expect(wheelVerbStep(s, 0, 0, 4000)).toBe(0);
    // three quick notches are three steps
    expect([0, 80, 160].map((t) => wheelVerbStep(s, 120, 0, 4500 + t))).toEqual([1, 1, 1]);
    expect(wheelVerbStep(s, NaN, 0, 5000)).toBe(0);
  });

  it('a trackpad\'s small deltas add up, and never step faster than the gap', () => {
    const s = newWheelState();
    let steps = 0;
    // 60 events of 12 px, 16 ms apart: about a second of two-finger scrolling
    for (let i = 0; i < 60; i++) steps += wheelVerbStep(s, 12, 0, 1000 + i * 16);
    expect(steps).toBeGreaterThanOrEqual(3);
    expect(steps).toBeLessThanOrEqual(Math.ceil((60 * 16) / WHEEL_GAP_MS) + 1);
    // a turn the other way starts again from nothing
    const t = newWheelState();
    expect(wheelVerbStep(t, 30, 0, 0)).toBe(0);
    expect(wheelVerbStep(t, -30, 0, 10)).toBe(0);
    expect(wheelVerbStep(t, -30, 0, 20)).toBe(-1);
    // a rest forgets a half-turn
    const u = newWheelState();
    expect(wheelVerbStep(u, 30, 0, 0)).toBe(0);
    expect(wheelVerbStep(u, 30, 0, 1000)).toBe(0);
  });

  it('the badge retires after two different verbs, or three changes', () => {
    expect(verbsLearnt(0, 0)).toBe(false);
    expect(verbsLearnt(1, 2)).toBe(false);
    expect(verbsLearnt(2, 1)).toBe(true);
    expect(verbsLearnt(1, 3)).toBe(true);
    expect(verbsLearnt(0, 3)).toBe(true);
  });
});

describe('inDeathHold', () => {
  it('holds the HUD back while a death is staged and after the game ends, never otherwise', () => {
    const e = (over: boolean, staged: boolean) => ({ isGameOver: () => over, isDeathStaged: () => staged });
    expect(inDeathHold(e(false, false))).toBe(false);
    expect(inDeathHold(e(false, true))).toBe(true);
    expect(inDeathHold(e(true, false))).toBe(true);
  });
});
