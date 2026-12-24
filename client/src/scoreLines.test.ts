import { describe, it, expect } from 'vitest';
import { endBonusLine, bonusLine, secretsTally, secretToast } from './scoreLines';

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

describe('the secrets tally (setting.secrets)', () => {
  const secrets = [
    { id: 'a', title: 'Ate everything', when: [{ type: 'flag_is', flag: 'x' }], points: 2 },
    { id: 'b', title: 'Heard every story', when: [{ type: 'flag_is', flag: 'y' }], points: 1 },
    { id: 'c', title: 'Fed the cat', when: [{ type: 'flag_is', flag: 'z' }] },
  ];
  it('counts the found, names them, and keeps the rest a mystery', () => {
    const t = secretsTally({ secrets }, ['b'])!;
    expect(t.head).toBe('Secrets: 1 of 3');
    expect(t.points).toBe('+1 point');
    expect(t.entries).toEqual([{ title: 'Heard every story', found: true }, { title: '???', found: false }, { title: '???', found: false }]);
  });
  it('the adventure word, the titles mode, none found', () => {
    const t = secretsTally({ secrets, secrets_label: 'Bush lore', secrets_reveal: 'titles' }, [])!;
    expect(t.head).toBe('Bush lore: 0 of 3');
    expect(t.points).toBeNull();
    expect(t.entries.map((e) => e.title)).toEqual(['Ate everything', 'Heard every story', 'Fed the cat']);
  });
  it('no tally with "none" or without secrets', () => {
    expect(secretsTally({ secrets, secrets_reveal: 'none' }, ['a'])).toBeNull();
    expect(secretsTally({}, [])).toBeNull();
  });
  it('the toast', () => {
    expect(secretToast({}, 'Fed the cat')).toBe('A secret: Fed the cat');
    expect(secretToast({ secrets_label: 'Bush lore' }, 'Ate everything', 2)).toBe('Bush lore: Ate everything (+2)');
  });
});
