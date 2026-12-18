import { describe, it, expect } from 'vitest';
import { endBonusLine, bonusLine } from './scoreLines';

const tilly = { max_bonus: 6, bonus_format: 'Secret giggles: {bonus} of {max_bonus}', bonus_none: 'Secret giggles: none yet. There are {max_bonus} hiding up here.' };

describe('the end card bonus line', () => {
  it('counts the bonus found', () => {
    expect(bonusLine(tilly, 2)).toBe('Secret giggles: 2 of 6');
    expect(bonusLine({ max_bonus: 3 }, 1)).toBe('Bonus: 1 of 3');
    expect(bonusLine({}, 4)).toBe('Bonus: 4');
  });
  it('never says "0 of 6": bonus_none when none were found, else no line', () => {
    expect(bonusLine(tilly, 0)).toBe('Secret giggles: none yet. There are 6 hiding up here.');
    expect(bonusLine({ max_bonus: 6, bonus_format: 'Secret giggles: {bonus} of {max_bonus}' }, 0)).toBeNull();
    expect(bonusLine({}, 0)).toBeNull();
  });
  it('shows on the win card only, never on a death or lose card', () => {
    expect(endBonusLine(tilly, 2, true)).toBe('Secret giggles: 2 of 6');
    expect(endBonusLine(tilly, 2, false)).toBeNull();
    expect(endBonusLine(tilly, 0, false)).toBeNull();
  });
});
