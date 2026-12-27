import { describe, expect, it } from 'vitest';
import { statusPx } from './hudType';
import { deathButtonPx, deathScorePx, deathTitlePx } from './components/EndScreen';

describe('HUD type sizes', () => {
  it('keep the old sizes on a small stage and grow at 1080p', () => {
    expect(statusPx(1)).toBe(13);
    expect(statusPx(0.88)).toBe(13);
    expect(statusPx(1366 / 960)).toBe(14);   // a laptop
    expect(statusPx(2)).toBe(15);
    expect(statusPx(4)).toBe(18);
    expect(deathButtonPx(1)).toBe(18);
    expect(deathButtonPx(2)).toBe(24);
    expect(deathButtonPx(4)).toBe(28);
    expect(deathScorePx(1)).toBe(15);
    expect(deathScorePx(2)).toBe(19);
  });
  it('fit the death title inside the picture on a phone, 56 px at 1080p', () => {
    expect(deathTitlePx(2, 'REGULATION FIFTEEN')).toBe(56);
    const phone = deathTitlePx(693 / 960, 'REGULATION FIFTEEN');
    expect(phone).toBeLessThan(56);
    expect(18 * (0.6 * phone + 6)).toBeLessThanOrEqual(0.88 * 693);
    expect(deathTitlePx(0.5, 'A VERY LONG TITLE THAT MUST WRAP AT ITS SPACES')).toBe(26);
  });
});
