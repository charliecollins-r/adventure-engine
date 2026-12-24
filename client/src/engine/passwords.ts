/**
 * Passwords (setting.passwords), like an old console game's: a short code starts a fresh game in a fully realized
 * later state, and the game shows the player each code when he gets there. Pure helpers; the engine applies a code
 * (AdventureEngine.startFromPassword) and reveals them (checked after every move). See ADVENTURE_SCHEMA → Passwords.
 */
import type { DevSkip, Effect, Password, Adventure } from './types';

/** The letters and digits a code may use once spaces and hyphens are dropped: no 0 or 1 (they read as O and I). */
export const CODE_CHARS = /^[A-Z2-9]+$/;
export const CODE_MIN = 4;
export const CODE_MAX = 12;

/** A code as typed, for matching: upper case, with spaces, hyphens, dots and underscores dropped. */
export function normalizeCode(code: string): string {
  return String(code ?? '').toUpperCase().replace(/[\s\-_.·]+/g, '');
}

/** What is wrong with a code as written in an adventure (null when it is fine). */
export function codeProblem(code: unknown): string | null {
  if (typeof code !== 'string' || !code.trim()) return 'has no code';
  if (/[^A-Za-z0-9\s\-_.·]/.test(code)) return `code "${code}" may only use letters, digits, spaces and hyphens`;
  const n = normalizeCode(code);
  if (n.length < CODE_MIN || n.length > CODE_MAX) return `code "${code}" is ${n.length} characters without spaces and hyphens (${CODE_MIN} to ${CODE_MAX})`;
  if (!CODE_CHARS.test(n)) return `code "${code}" uses 0 or 1 (they read as O and I: use 2-9)`;
  return null;
}

export function passwordList(adventure: Adventure): Password[] {
  return Array.isArray(adventure.setting?.passwords) ? adventure.setting.passwords : [];
}

/** The password a typed code opens, or null. */
export function findPassword(adventure: Adventure, typed: string): Password | null {
  const n = normalizeCode(typed);
  if (!n) return null;
  return passwordList(adventure).find((p) => normalizeCode(p.code) === n) ?? null;
}

/** The effects that build a password's state: its dev_skip entry's (from_dev_skip), then its own. */
export function passwordEffects(adventure: Adventure, p: Password): Effect[] {
  const skips = ([] as DevSkip[]).concat(adventure.setting?.dev_skip ?? []);
  const base = p.from_dev_skip != null ? skips[p.from_dev_skip]?.effects ?? [] : [];
  return [...base, ...(p.effects ?? [])];
}

/** The rooms counted as visited after starting from a password: its dev_skip entry's `seen_views`, then its own. */
export function passwordSeenViews(adventure: Adventure, p: Password): string[] {
  const skips = ([] as DevSkip[]).concat(adventure.setting?.dev_skip ?? []);
  const base = p.from_dev_skip != null ? skips[p.from_dev_skip]?.seen_views ?? [] : [];
  return [...new Set([...base, ...(p.seen_views ?? [])])];
}

/** Where a game started with a start id begins: a setting.passwords id, or `dev_skip:N` (setting.dev_skip N's state, as
 *  a password with from_dev_skip N: tools/playthrough's route "start" step, ?devSkip=N). null when there is none. */
export function startingPassword(adventure: Adventure, id: string): Password | null {
  const m = /^dev_skip:(\d+)$/.exec(id);
  if (!m) return passwordList(adventure).find((p) => p.id === id) ?? null;
  const n = Number(m[1]);
  const skip = ([] as DevSkip[]).concat(adventure.setting?.dev_skip ?? [])[n];
  return skip ? { id, title: skip.label || `dev_skip ${n}`, code: '', from_dev_skip: n } : null;
}

/** The adventure with every from_dev_skip copied into its password's effects (a package leaves dev_skip out). */
export function inlinePasswords(adventure: Adventure): Password[] {
  return passwordList(adventure).map((p) => {
    const { from_dev_skip: _, ...rest } = p;
    if (p.from_dev_skip == null) return p;
    const seen = passwordSeenViews(adventure, p);
    return { ...rest, effects: passwordEffects(adventure, p), ...(seen.length ? { seen_views: seen } : {}) };
  });
}

// ---- the codes this player has reached, per adventure (a convenience: browser storage, may be missing) ----
const key = (adventureId: string) => `adventure-engine:codes:${adventureId}`;

export function loadReachedCodes(adventureId: string): string[] {
  try {
    const raw = globalThis.localStorage?.getItem(key(adventureId));
    const v = raw ? JSON.parse(raw) : [];
    return Array.isArray(v) ? v.filter((x) => typeof x === 'string') : [];
  } catch {
    return [];
  }
}

export function saveReachedCodes(adventureId: string, ids: string[]): void {
  try {
    const all = [...new Set([...loadReachedCodes(adventureId), ...ids])];
    globalThis.localStorage?.setItem(key(adventureId), JSON.stringify(all));
  } catch {
    /* no storage (a private window, blocked site data): this game only */
  }
}
