// Passwords (setting.passwords; ADVENTURE_SCHEMA → Passwords): codes a player types to start a fresh game in a later
// state. errors(s) are the validator's errors (a code that can't be typed or matched, two codes the same, a
// from_dev_skip that names no shortcut, a password with no state); check(s) the warnings (a game with milestone
// shortcuts but no passwords in a game longer than a sitting, a password never shown, a shortcut's tester lines said
// to players, no set_view, and a reveal in the middle of a staged moment: the effect that makes reveal_when true sits
// in the same effect list as a play_pose, traverse or sequence, so the code is reached mid-moment).
// The code rules match client/src/engine/passwords.ts: 4-12 of A-Z and 2-9 once spaces and hyphens are dropped.
// The validator checks the references in each password's effects and reveal_when like any other effects and conditions.
import { condsDeep, list } from './util.mjs';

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

/** Does effect `e` make condition `c` true (a flag set to its value, a state, an item, a room)? */
function makesTrue(e, c) {
  if (!e || !c) return false;
  if (c.type === 'flag_is') return e.type === 'set_flag' && e.flag === c.flag && e.add == null && String(e.value ?? 'true') === String(c.value ?? 'true');
  if (c.type === 'object_state') return e.type === 'set_state' && e.object === c.object && e.state === c.state;
  if (c.type === 'has_item') return e.type === 'add_item' && e.item === c.item;
  if (c.type === 'view_is') return e.type === 'set_view' && e.view === c.view;
  return false;
}
// a staged moment: a pose, a traverse or a sequence of beats. A single line beside the setter is fine: the player
// holds the banner until the line has been said (AdventureEngine.isAtRest)
const STAGING = (e) => e && (e.type === 'play_pose' || e.type === 'traverse' || e.type === 'sequence');
const stagingName = (e) => `a ${e.type}`;

/** Every place a move runs effects: [effects, where]. */
function moveLists(s) {
  const out = [];
  for (const o of s.objects || []) for (const i of o.interactions || []) out.push([i.then, `${o.id} ${i.verb}${i.item ? ' ' + i.item : ''}`]);
  for (const v of s.views || []) out.push([v.on_enter, `${v.id} on_enter`]);
  for (const ev of s.events || []) out.push([ev.effects, `event ${ev.id}`]);
  for (const it of s.items || []) for (const x of it.examine || []) out.push([x.then, `item ${it.id}`]);
  for (const c of s.combinations || []) out.push([c.then, `combination ${(c.items || []).join('+')}`]);
  for (const w of s.puzzle_widgets || []) for (const k of ['on_solve', 'on_fail', 'on_max_fail']) out.push([w[k], `widget ${w.id} ${k}`]);
  for (const ph of s.phases || []) out.push([ph.on_enter, `phase ${ph.id}`]);
  return out;
}

/** Reveals mid-moment: the setter of a reveal_when condition beside staging that runs at the same moment (its own
 *  list, or a list it is in through conditional_effect branches). Lists that run later (a delay, a sequence beat, a
 *  pose's `then`, a dialogue choice) start afresh. */
export function midMoment(s) {
  const found = [];
  const ps = passwords(s).filter((p) => p?.reveal_when?.length);
  if (!ps.length) return found;
  const conds = ps.map((p) => [p, condsDeep(p.reveal_when).filter((c) => c.type !== 'all_of' && c.type !== 'any_of')]);
  const walk = (es, where, staged) => {
    if (!Array.isArray(es)) return;
    const here = [...staged, ...es.filter(STAGING)];
    for (const e of es) {
      if (!e || typeof e !== 'object') continue;
      for (const [p, cs] of conds) {
        if (!here.length || !cs.some((c) => makesTrue(e, c))) continue;
        found.push(`${p.id} (${where}: ${e.type}${e.flag ? ' ' + e.flag : e.object ? ' ' + e.object : e.item ? ' ' + e.item : ''} beside ${stagingName(here[0])})`);
      }
      if (e.type === 'conditional_effect') { walk(e.then, where, here); walk(e.else, where, here); }
      for (const k of ['effects', 'then']) if (e.type !== 'conditional_effect' && Array.isArray(e[k])) walk(e[k], where, []);
      for (const b of e.beats || []) walk(b.effects, where, []);
      for (const st of e.steps || []) walk(st?.effects, where, []);
      for (const c of e.choices || []) walk(c.then, where, []);
    }
  };
  for (const [es, where] of moveLists(s)) walk(es, where, []);
  return [...new Set(found)];
}

export function check(s) {
  const out = [];
  const ps = passwords(s);
  const milestones = skips(s).filter((d) => d?.effects?.length);
  // passwords are for games longer than a sitting: a short game, or one for young children, needs none
  const md = s.metadata || {};
  const short = md.audience === 'young' || (typeof md.estimated_minutes === 'number' && md.estimated_minutes < 20);
  if (milestones.length && !ps.length && !short)
    out.push(`passwords: ${milestones.length} setting.dev_skip milestone(s) but no setting.passwords: give players a code at each milestone (a password can start from one: "from_dev_skip": N)`);
  const hidden = ps.filter((p) => p && !p.reveal_when?.length).map((p) => p.id);
  if (hidden.length) out.push(`passwords: ${hidden.length} password(s) with no "reveal_when", so the game never shows them to the player: ${list(hidden, 6)}`);
  const noView = ps.filter((p) => p && !effectsOf(s, p).some((e) => e?.type === 'set_view')).map((p) => p.id);
  if (noView.length) out.push(`passwords: ${noView.length} password(s) with no set_view, so they start in setting.initial_view: ${list(noView, 6)}`);
  const said = ps.filter((p) => p?.from_dev_skip != null && (skips(s)[p.from_dev_skip]?.effects ?? []).some((e) => e?.type === 'message')).map((p) => `${p.id} (dev_skip ${p.from_dev_skip})`);
  const mid = midMoment(s);
  if (mid.length) out.push(`passwords: ${mid.length} reveal(s) in the middle of a staged moment: the effect that makes reveal_when true sits beside a play_pose, traverse or sequence, so the code is reached mid-moment: ${list(mid, 4)} (reveal on a flag set after the payoff's last line: the last beat of its sequence, or the pose's "then")`);
  if (said.length) out.push(`passwords: ${said.length} password(s) start from a shortcut with message effects, so its tester lines are said to players: ${list(said, 6)} (copy the shortcut's effects without the messages instead)`);
  return out;
}
