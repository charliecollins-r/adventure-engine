import { describe, expect, it } from 'vitest';
import { statusPx } from './hudType';
import { deathButtonPx, deathScorePx } from './components/EndScreen';

describe('HUD type sizes', () => {
  it('keep the old sizes on a small stage and grow at 1080p', () => {
    expect(statusPx(1)).toBe(13);
    expect(statusPx(0.88)).toBe(13);
    expect(statusPx(2)).toBe(15);
    expect(statusPx(4)).toBe(18);
    expect(deathButtonPx(1)).toBe(18);
    expect(deathButtonPx(2)).toBe(24);
    expect(deathButtonPx(4)).toBe(28);
    expect(deathScorePx(1)).toBe(15);
    expect(deathScorePx(2)).toBe(19);
  });
});
