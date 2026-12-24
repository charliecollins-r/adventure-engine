import { describe, expect, it } from 'vitest';
import { stagedMoment } from './staged';

const eng = (posing = false, locked = false, over = false) => ({ isPosing: () => posing, isLockedMoment: () => locked, isGameOver: () => over });

describe('stagedMoment', () => {
  it('is quiet at rest', () => { expect(stagedMoment(eng())).toBe(false); });
  it('holds the HUD helpers back for a pose, a locked moment or a death card', () => {
    expect(stagedMoment(eng(true))).toBe(true);
    expect(stagedMoment(eng(false, true))).toBe(true);
    expect(stagedMoment(eng(false, false, true))).toBe(true);
  });
  it('holds them back for a scripted walk (a traverse), not for an ordinary click walk', () => {
    expect(stagedMoment(eng(), true)).toBe(true);
    expect(stagedMoment(eng(), false)).toBe(false);
  });
});
