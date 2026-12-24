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

/** The win card's secrets tally (setting.secrets): "Secrets: 2 of 5" (setting.secrets_label for the word), the points
 *  found (if any secret has points), and one entry a secret: its title once found, else "???" (with secrets_reveal
 *  "titles", the title shown as not found). Never what a secret needs. null: no secrets, or secrets_reveal "none". */
export interface SecretsTally { head: string; points: string | null; entries: { title: string; found: boolean }[] }

export function secretsTally(setting: Pick<Setting, 'secrets' | 'secrets_reveal' | 'secrets_label'>, found: string[]): SecretsTally | null {
  const all = setting.secrets ?? [];
  if (!all.length || setting.secrets_reveal === 'none') return null;
  const got = new Set(found);
  const n = all.filter((s) => got.has(s.id)).length;
  const label = setting.secrets_label || 'Secrets';
  const anyPoints = all.some((s) => (s.points ?? 0) > 0);
  const pts = all.reduce((t, s) => t + (got.has(s.id) ? s.points ?? 0 : 0), 0);
  const titles = setting.secrets_reveal === 'titles';
  return {
    head: `${label}: ${n} of ${all.length}`,
    points: anyPoints && pts > 0 ? `+${pts} ${pts === 1 ? 'point' : 'points'}` : null,
    // found ones first, in the file's order, then the rest
    entries: [...all.filter((s) => got.has(s.id)).map((s) => ({ title: s.title, found: true })),
      ...all.filter((s) => !got.has(s.id)).map((s) => ({ title: titles ? s.title : '???', found: false }))],
  };
}

/** The toast as a secret is found: "A secret: <title>" in the adventure's word ("Bush lore: <title>"). */
export function secretToast(setting: Pick<Setting, 'secrets_label'>, title: string, points?: number): string {
  const head = setting.secrets_label ? `${setting.secrets_label}: ` : 'A secret: ';
  return `${head}${title}${points ? ` (+${points})` : ''}`;
}
