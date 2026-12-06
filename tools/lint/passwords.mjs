// Passwords (setting.passwords; SCENARIO_SCHEMA → Passwords): codes a player types to start a fresh game in a later
// state. errors(s) are the validator's errors (a code that can't be typed or matched, two codes the same, a
// from_dev_skip that names no shortcut, a password with no state); check(s) the warnings (a game with milestone
// shortcuts but no passwords, a password never shown, a shortcut's tester lines said to players, no set_view).
// The code rules match client/src/engine/passwords.ts: 4-12 of A-Z and 2-9 once spaces and hyphens are dropped.
// The validator checks the references in each password's effects and reveal_when like any other effects and conditions.
import { list } from './util.mjs';

export const CODE_MIN = 4;
export const CODE_MAX = 12;
export const normalizeCode = (code) => String(code ?? '').toUpperCase().replace(/[\s\-_.·]+/g, '');

/** What is wrong with a code as written (null when it is fine); the same rules as passwords.ts codeProblem. */
export function codeProblem(code) {
  if (typeof code !== 'string' || !code.trim()) return 'has no code';
  if (/[^A-Za-z0-9\s\-_.·]/.test(code)) return `code "${code}" may only use letters, digits, spaces and hyphens`;
  const n = normalizeCode(code);
  if (n.length < CODE_MIN || n.length > CODE_MAX) return `code "${code}" is ${n.length} characters without spaces and hyphens (${CODE_MIN} to ${CODE_MAX})`;
  if (!/^[A-Z2-9]+$/.test(n)) return `code "${code}" uses 0 or 1 (they read as O and I: use 2-9)`;
  return null;
}

const passwords = (s) => (Array.isArray(s.setting?.passwords) ? s.setting.passwords : []);
const skips = (s) => [].concat(s.setting?.dev_skip ?? []);
const effectsOf = (s, p) => [...(p.from_dev_skip != null ? skips(s)[p.from_dev_skip]?.effects ?? [] : []), ...(p.effects ?? [])];

export function errors(s) {
  const out = [];
  if (s.setting?.passwords != null && !Array.isArray(s.setting.passwords)) return ['setting.passwords must be a list'];
  const ids = new Map(), codes = new Map();
  passwords(s).forEach((p, i) => {
    const ctx = `setting.passwords[${i}]${p?.id ? ` "${p.id}"` : ''}`;
    if (!p || typeof p !== 'object') { out.push(`${ctx}: not an object`); return; }
    if (!p.id) out.push(`${ctx}: no "id"`);
    else if (ids.has(p.id)) out.push(`${ctx}: the id is used twice (also setting.passwords[${ids.get(p.id)}])`);
    else ids.set(p.id, i);
    if (!p.title || typeof p.title !== 'string') out.push(`${ctx}: no "title" (what the player sees: where the code takes him)`);
    const bad = codeProblem(p.code);
    if (bad) out.push(`${ctx}: ${bad}`);
    else {
      const n = normalizeCode(p.code);
      if (codes.has(n)) out.push(`${ctx}: code "${p.code}" is the same as setting.passwords[${codes.get(n)}]'s (codes match without case, spaces or hyphens)`);
      else codes.set(n, i);
    }
    if (p.from_dev_skip != null && !(Number.isInteger(p.from_dev_skip) && skips(s)[p.from_dev_skip]))
      out.push(`${ctx}: from_dev_skip ${JSON.stringify(p.from_dev_skip)} names no setting.dev_skip entry (there are ${skips(s).length})`);
    if (p.effects != null && !Array.isArray(p.effects)) out.push(`${ctx}: "effects" must be a list`);
    if (!effectsOf(s, p).length) out.push(`${ctx}: no state (give "effects", or "from_dev_skip" to start from a shortcut's)`);
    if (p.reveal_when != null && !Array.isArray(p.reveal_when)) out.push(`${ctx}: "reveal_when" must be a list of conditions`);
  });
  return out;
}

export function check(s) {
  const out = [];
  const ps = passwords(s);
  const milestones = skips(s).filter((d) => d?.effects?.length);
  if (milestones.length && !ps.length)
    out.push(`passwords: ${milestones.length} setting.dev_skip milestone(s) but no setting.passwords: give players a code at each milestone (a password can start from one: "from_dev_skip": N)`);
  const hidden = ps.filter((p) => p && !p.reveal_when?.length).map((p) => p.id);
  if (hidden.length) out.push(`passwords: ${hidden.length} password(s) with no "reveal_when", so the game never shows them to the player: ${list(hidden, 6)}`);
  const noView = ps.filter((p) => p && !effectsOf(s, p).some((e) => e?.type === 'set_view')).map((p) => p.id);
  if (noView.length) out.push(`passwords: ${noView.length} password(s) with no set_view, so they start in setting.initial_view: ${list(noView, 6)}`);
  const said = ps.filter((p) => p?.from_dev_skip != null && (skips(s)[p.from_dev_skip]?.effects ?? []).some((e) => e?.type === 'message')).map((p) => `${p.id} (dev_skip ${p.from_dev_skip})`);
  if (said.length) out.push(`passwords: ${said.length} password(s) start from a shortcut with message effects, so its tester lines are said to players: ${list(said, 6)} (copy the shortcut's effects without the messages instead)`);
  return out;
}
