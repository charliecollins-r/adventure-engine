/** The end card's score and bonus lines (setting.score_format, setting.bonus_format, setting.bonus_none). */
import type { Adventure } from './engine/types';

type Setting = Adventure['setting'];

/** The bonus line under the score, or null when there is none. None found: `bonus_none` ({max_bonus} filled in), or no
 *  line at all when it is unset, so the card never reads "Secret giggles: 0 of 6". */
export function bonusLine(setting: Pick<Setting, 'max_bonus' | 'bonus_format' | 'bonus_none'>, bonus: number): string | null {
  const max = setting.max_bonus;
  if (bonus === 0) return setting.bonus_none && max ? setting.bonus_none.replace(/\{max_bonus\}/g, String(max)) : null;
  const fmt = setting.bonus_format ?? (max ? 'Bonus: {bonus} of {max_bonus}' : 'Bonus: {bonus}');
  return fmt.replace(/\{bonus\}/g, String(bonus)).replace(/\{max_bonus\}/g, String(max ?? ''));
}

/** The bonus line for an end card: the win card only. A death or a lose card never shows it (Tilly's "Secret giggles"
 *  line once sat under a game over). */
export function endBonusLine(setting: Pick<Setting, 'max_bonus' | 'bonus_format' | 'bonus_none'>, bonus: number, won: boolean): string | null {
  return won ? bonusLine(setting, bonus) : null;
}
