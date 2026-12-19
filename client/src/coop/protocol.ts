/**
 * Co-op messages (docs/STEAM.md → Part 3). One player's game is the host: it decides. Every other player sends the
 * host what they clicked (`req`); the host checks it and sends every player the same numbered command (`cmd`), which
 * each game then plays exactly as a click of its own. A state check (`hash`) catches a game that drifted; the host
 * then sends its whole state (`sync`).
 *
 * Every message from another computer is untrusted: parse() accepts only the shapes below, with lengths and numbers
 * bounded, and drops anything else. The host also checks each command against the game (coop/validate.ts).
 */
import { DEFAULT_CURSOR_SET, isCursorSetId } from '../cursorSets';

export const PROTOCOL_VERSION = 6;   // 3: the keypad is shared (wkey carries the key, wclear); 4: driver mode;
// 5: the host's game keeps time for everyone (`beat`, `tick`, and the host's view of each command, `st`);
// 6: `hello` and the lobby's pick name the game `adventure` (was `scenario`)
export const MAX_PLAYERS = 4;
/** No message is bigger than this (a whole-game snapshot is the biggest; the showcases' are well under 200 KB). */
export const MAX_MESSAGE_BYTES = 900_000;
const MAX_ID = 128;
const MAX_NAME = 32;
const MAX_ENTRY = 32;

/** A shared keypad's entry so far (UI state, not the engine's): sent with the game's state, so a player who joins
 * or resyncs mid-entry sees the same keys. Each press is its key's index and the slot of the player who pressed it. */
export interface PadState { wid: string; entry: { i: number; slot: number }[] }

/** What is open on the host's screen (a widget's id, a dialogue's prompt, a close-up's picture; AdventureEngine.openState):
 * the joining game opens it only if its own adventure has it (AdventureEngine.restoreOpen). */
export interface OpenState { widget?: string; dialogue?: string; closeup?: string; choices?: string[] }
const MAX_OPEN_TEXT = 2000;

export type Verb = 'look' | 'move' | 'hand' | 'talk' | 'use_item';
const VERBS: readonly string[] = ['look', 'move', 'hand', 'talk', 'use_item'];

/** One thing a player did, in game terms. Points are in the adventure's 960x720 space. */
export type Cmd =
  | { k: 'click'; obj: string; verb: Verb; item?: string; x?: number; y?: number }
  | { k: 'walk'; x: number; y: number }
  | { k: 'combine'; a: string; b: string }
  | { k: 'examine'; item: string }
  | { k: 'choose'; i: number; q?: string }   // q: which question it answers (dialogueKey), so a stale answer is refused
  | { k: 'wkey'; i?: number }   // a keypad key (its index in config.keys): everyone's keypad shows it, in the host's order
  | { k: 'wclear' }
  | { k: 'wsubmit'; entry: string[] }
  | { k: 'wclose' }
  | { k: 'rhythm'; solved: boolean }
  | { k: 'action'; id: string }
  | { k: 'back' }
  | { k: 'skip' }
  | { k: 'closeup' }
  // the opening (an intro, a cutscene): every game shows it, and the host's says when each part has ended
  | { k: 'intronext' }
  | { k: 'introdone' }
  | { k: 'cutend' };

/** Commands only the host's own game may give: a guest asking for one is ignored. */
export const HOST_ONLY: ReadonlySet<Cmd['k']> = new Set(['introdone', 'cutend']);

export interface Player { id: string; name: string; slot: number }

/** How the host's game saw a command as it played it, so every game plays it the same way: where the hero was
 * standing (drawn mid-walk too) and whether the click was "next line" rather than a new action. */
export interface Stamp { at?: { x: number; y: number; f?: Facing }; next?: boolean }
export type Facing = 'down' | 'left' | 'right' | 'up';
const FACINGS: readonly string[] = ['down', 'left', 'right', 'up'];
/** The longest game clock a tick may name (a game played for a hundred days and more is not one). */
export const MAX_CLOCK = 1e7;
/** A clock tick carries at most this many steps (the host sends one about ten times a second). */
export const MAX_TICK_STEPS = 64;
/** The longest single clock step (AdventureEngine.advanceClock never counts more than this as one look). */
export const MAX_TICK_STEP = 0.25;

/** How the group plays: 'driver', one player at the controls and the others suggesting (the default), or 'free',
 * everyone's clicks play. */
export type Mode = 'driver' | 'free';
/** Who drives, and how: sent in the welcome and whenever it changes. */
export interface Control { mode: Mode; driver: number }

/** Commands a player who isn't driving may suggest (the driver takes one by doing it). The rest (skipping a line,
 * Clear, closing a panel, going back) are the driver's alone. */
export const SUGGESTABLE: ReadonlySet<Cmd['k']> = new Set(['click', 'walk', 'combine', 'examine', 'choose', 'wkey', 'action']);
/** The opening's steps: anyone's game may give them in either mode (the host's alone where HOST_ONLY says so). */
export const OPENING: ReadonlySet<Cmd['k']> = new Set(['intronext', 'introdone', 'cutend']);

export type Msg =
  | { t: 'hello'; v: number; name: string; adventure: string; hash: string }
  | { t: 'welcome'; v: number; you: number; players: Player[]; seq: number; snap: unknown; rng: number | null; started: boolean; ctl: Control; pad?: PadState; open?: OpenState }
  // the host: everyone is here, the game (and its opening) starts now
  | { t: 'start' }
  | { t: 'refuse'; reason: string }
  | { t: 'req'; cmd: Cmd }
  | { t: 'cmd'; seq: number; by: number; cmd: Cmd; st?: Stamp }
  // the host's game keeps time: timed work it ran (a delay, a sequence beat, a walk arriving: its id in
  // AdventureEngine's gate, and which way it went) and the game clock's steps, each in order between the commands
  | { t: 'beat'; seq: number; id: string; v: number }
  | { t: 'tick'; seq: number; d: number[]; c?: number }
  | { t: 'sync'; seq: number; snap: unknown; rng: number | null; pad?: PadState; open?: OpenState }
  | { t: 'hash'; seq: number; h: string }
  | { t: 'needsync'; seq: number }
  | { t: 'players'; players: Player[] }
  // cs: the cursor set the player wears (cursorSets.ts), cosmetic only: drawn on the others' screens, never played
  | { t: 'cursor'; x: number; y: number; verb: string; item?: string; obj?: string; key?: number; slot?: number; cs?: string }
  | { t: 'ping'; at: number }
  // driver mode: the host says who drives; a suggestion (a non-driver's click, played by no one) goes to everyone;
  // the driver (or the host) passes the wheel; a player asks the driver for it
  | { t: 'control'; mode: Mode; driver: number }
  | { t: 'suggestion'; id: number; by: number; cmd: Cmd; x: number; y: number }
  | { t: 'pass'; to: number }
  | { t: 'askdrive' }
  | { t: 'asks'; by: number }
  | { t: 'bye' };

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v);
const str = (v: unknown, max = MAX_ID): v is string => typeof v === 'string' && v.length > 0 && v.length <= max;
const int = (v: unknown, lo: number, hi: number): v is number => Number.isInteger(v) && (v as number) >= lo && (v as number) <= hi;
const num = (v: unknown, lo: number, hi: number): v is number => typeof v === 'number' && Number.isFinite(v) && v >= lo && v <= hi;
const pt = (x: unknown, y: unknown) => num(x, -100, 1100) && num(y, -100, 900);

/** A command, checked for shape only (the host also checks it against the game). Unknown keys are dropped. */
export function parseCmd(c: unknown): Cmd | null {
  if (!isObj(c) || typeof c.k !== 'string') return null;
  switch (c.k) {
    case 'click': {
      if (!str(c.obj) || typeof c.verb !== 'string' || !VERBS.includes(c.verb)) return null;
      if (c.item !== undefined && !str(c.item)) return null;
      if ((c.verb === 'use_item') !== (c.item !== undefined)) return null;
      const hasPt = c.x !== undefined || c.y !== undefined;
      if (hasPt && !pt(c.x, c.y)) return null;
      return { k: 'click', obj: c.obj, verb: c.verb as Verb, ...(c.item !== undefined ? { item: c.item as string } : {}), ...(hasPt ? { x: c.x as number, y: c.y as number } : {}) };
    }
    case 'walk': return pt(c.x, c.y) ? { k: 'walk', x: c.x as number, y: c.y as number } : null;
    case 'combine': return str(c.a) && str(c.b) && c.a !== c.b ? { k: 'combine', a: c.a, b: c.b } : null;
    case 'examine': return str(c.item) ? { k: 'examine', item: c.item } : null;
    case 'choose':
      if (c.q !== undefined && !(typeof c.q === 'string' && /^[0-9a-z]{1,16}$/.test(c.q))) return null;
      return int(c.i, 0, 63) ? { k: 'choose', i: c.i, ...(typeof c.q === 'string' ? { q: c.q } : {}) } : null;
    case 'wsubmit':
      return Array.isArray(c.entry) && c.entry.length <= MAX_ENTRY && c.entry.every((e) => typeof e === 'string' && e.length <= 32)
        ? { k: 'wsubmit', entry: [...c.entry] as string[] } : null;
    case 'rhythm': return typeof c.solved === 'boolean' ? { k: 'rhythm', solved: c.solved } : null;
    case 'action': return str(c.id) ? { k: 'action', id: c.id } : null;
    case 'wkey': return c.i === undefined ? { k: 'wkey' } : int(c.i, 0, 63) ? { k: 'wkey', i: c.i as number } : null;
    case 'wclear': case 'wclose': case 'back': case 'skip': case 'closeup': case 'intronext': case 'introdone': case 'cutend': return { k: c.k };
    default: return null;
  }
}

function parseStamp(v: unknown): Stamp | undefined | null {
  if (v === undefined) return undefined;
  if (!isObj(v)) return null;
  const out: Stamp = {};
  if (v.at !== undefined) {
    const a = v.at;
    if (!isObj(a) || !pt(a.x, a.y) || (a.f !== undefined && (typeof a.f !== 'string' || !FACINGS.includes(a.f)))) return null;
    out.at = { x: a.x as number, y: a.y as number, ...(a.f !== undefined ? { f: a.f as Facing } : {}) };
  }
  if (v.next !== undefined) {
    if (typeof v.next !== 'boolean') return null;
    out.next = v.next;
  }
  return out;
}

function parsePad(v: unknown): PadState | undefined | null {
  if (v === undefined) return undefined;
  if (!isObj(v) || !str(v.wid) || !Array.isArray(v.entry) || v.entry.length > MAX_ENTRY) return null;
  const entry: PadState['entry'] = [];
  for (const e of v.entry) {
    if (!isObj(e) || !int(e.i, 0, 63) || !int(e.slot, 0, MAX_PLAYERS - 1)) return null;
    entry.push({ i: e.i as number, slot: e.slot as number });
  }
  return { wid: v.wid as string, entry };
}

function parseOpen(v: unknown): OpenState | undefined | null {
  if (v === undefined) return undefined;
  if (!isObj(v)) return null;
  const out: OpenState = {};
  for (const k of ['widget', 'dialogue', 'closeup'] as const) {
    const x = v[k];
    if (x === undefined || x === null) continue;
    if (typeof x !== 'string' || x.length === 0 || x.length > MAX_OPEN_TEXT) return null;
    out[k] = x;
  }
  // the open question's answers, which tell two questions with one prompt apart
  if (v.choices !== undefined) {
    const c = v.choices;
    if (!Array.isArray(c) || c.length > 32 || !c.every((x) => typeof x === 'string' && x.length <= MAX_OPEN_TEXT)) return null;
    out.choices = [...c];
  }
  return out;
}

function parseControl(v: unknown): Control | null {
  if (!isObj(v) || (v.mode !== 'driver' && v.mode !== 'free') || !int(v.driver, 0, MAX_PLAYERS - 1)) return null;
  return { mode: v.mode, driver: v.driver };
}

function parsePlayers(v: unknown): Player[] | null {
  if (!Array.isArray(v) || v.length < 1 || v.length > MAX_PLAYERS) return null;
  const out: Player[] = [];
  for (const p of v) {
    if (!isObj(p) || !str(p.id) || typeof p.name !== 'string' || !int(p.slot, 0, MAX_PLAYERS - 1)) return null;
    out.push({ id: p.id, name: cleanName(p.name), slot: p.slot });
  }
  return out;
}

/** A display name with control characters removed and its length capped (React prints it as text, never HTML). */
export function cleanName(s: string): string {
  // eslint-disable-next-line no-control-regex
  const t = s.replace(/[\u0000-\u001f\u007f-\u009f\u061c\u200b-\u200f\u2028-\u202e\u2066-\u2069\ufeff]/g, '').trim().slice(0, MAX_NAME);
  return t || 'Player';
}

/** One message from the wire, or null when it is anything but a well-formed message. */
export function parse(raw: string): Msg | null {
  if (typeof raw !== 'string' || raw.length > MAX_MESSAGE_BYTES) return null;
  let m: unknown;
  try { m = JSON.parse(raw); } catch { return null; }
  if (!isObj(m) || typeof m.t !== 'string') return null;
  switch (m.t) {
    case 'hello':
      return int(m.v, 0, 1000) && typeof m.name === 'string' && str(m.adventure) && str(m.hash, 64)
        ? { t: 'hello', v: m.v, name: cleanName(m.name), adventure: m.adventure, hash: m.hash } : null;
    case 'welcome': {
      const players = parsePlayers(m.players);
      const pad = parsePad(m.pad), open = parseOpen(m.open), ctl = parseControl(m.ctl);
      if (pad === null || open === null || !ctl) return null;
      return int(m.v, 0, 1000) && int(m.you, 0, MAX_PLAYERS - 1) && players && int(m.seq, 0, 2 ** 31) && isObj(m.snap) && (m.rng === null || int(m.rng, 0, 2 ** 32 - 1))
        && typeof m.started === 'boolean'
        ? { t: 'welcome', v: m.v, you: m.you, players, seq: m.seq, snap: m.snap, rng: m.rng as number | null, started: m.started, ctl, ...(pad ? { pad } : {}), ...(open ? { open } : {}) } : null;
    }
    case 'start': return { t: 'start' };
    case 'refuse': return typeof m.reason === 'string' ? { t: 'refuse', reason: m.reason.slice(0, 200) } : null;
    case 'req': { const cmd = parseCmd(m.cmd); return cmd ? { t: 'req', cmd } : null; }
    case 'cmd': {
      const cmd = parseCmd(m.cmd), st = parseStamp(m.st);
      return cmd && st !== null && int(m.seq, 1, 2 ** 31) && int(m.by, 0, MAX_PLAYERS - 1) ? { t: 'cmd', seq: m.seq, by: m.by, cmd, ...(st ? { st } : {}) } : null;
    }
    case 'beat': return int(m.seq, 0, 2 ** 31) && typeof m.id === 'string' && /^[0-9a-z]{1,16}$/.test(m.id) && int(m.v, 0, 3) ? { t: 'beat', seq: m.seq, id: m.id, v: m.v } : null;
    case 'tick':
      return int(m.seq, 0, 2 ** 31) && Array.isArray(m.d) && m.d.length >= 1 && m.d.length <= MAX_TICK_STEPS && m.d.every((d) => num(d, 0, MAX_TICK_STEP) && d > 0)
        && (m.c === undefined || num(m.c, 0, MAX_CLOCK))
        ? { t: 'tick', seq: m.seq, d: [...m.d] as number[], ...(typeof m.c === 'number' ? { c: m.c } : {}) } : null;
    case 'sync': {
      const pad = parsePad(m.pad), open = parseOpen(m.open);
      return pad !== null && open !== null && int(m.seq, 0, 2 ** 31) && isObj(m.snap) && (m.rng === null || int(m.rng, 0, 2 ** 32 - 1))
        ? { t: 'sync', seq: m.seq, snap: m.snap, rng: m.rng as number | null, ...(pad ? { pad } : {}), ...(open ? { open } : {}) } : null;
    }
    case 'hash': return int(m.seq, 0, 2 ** 31) && str(m.h, 32) ? { t: 'hash', seq: m.seq, h: m.h } : null;
    case 'needsync': return int(m.seq, 0, 2 ** 31) ? { t: 'needsync', seq: m.seq } : null;
    case 'players': { const players = parsePlayers(m.players); return players ? { t: 'players', players } : null; }
    case 'cursor':
      if (!num(m.x, -100, 1100) || !num(m.y, -100, 900) || typeof m.verb !== 'string' || m.verb.length > 16) return null;
      if (m.item !== undefined && !str(m.item)) return null;
      if (m.obj !== undefined && !str(m.obj)) return null;
      if (m.key !== undefined && !int(m.key, 0, 63)) return null;
      if (m.slot !== undefined && !int(m.slot, 0, MAX_PLAYERS - 1)) return null;
      // a cursor set is kept only when it is one in the catalog (anything else is drawn as the default: the field is
      // dropped, the cursor kept). A peer's ownership can't be checked: showing a set it doesn't own is cosmetic.
      return { t: 'cursor', x: m.x, y: m.y, verb: m.verb, ...(m.item !== undefined ? { item: m.item as string } : {}), ...(m.obj !== undefined ? { obj: m.obj as string } : {}), ...(m.key !== undefined ? { key: m.key as number } : {}), ...(m.slot !== undefined ? { slot: m.slot as number } : {}), ...(isCursorSetId(m.cs) && m.cs !== DEFAULT_CURSOR_SET ? { cs: m.cs } : {}) };
    case 'ping': return num(m.at, 0, Number.MAX_SAFE_INTEGER) ? { t: 'ping', at: m.at } : null;
    case 'bye': return { t: 'bye' };
    case 'control': { const c = parseControl(m); return c ? { t: 'control', ...c } : null; }
    case 'suggestion': {
      const cmd = parseCmd(m.cmd);
      return cmd && SUGGESTABLE.has(cmd.k) && int(m.id, 1, 2 ** 31) && int(m.by, 0, MAX_PLAYERS - 1) && num(m.x, -100, 1100) && num(m.y, -100, 900)
        ? { t: 'suggestion', id: m.id, by: m.by, cmd, x: m.x, y: m.y } : null;
    }
    case 'pass': return int(m.to, 0, MAX_PLAYERS - 1) ? { t: 'pass', to: m.to } : null;
    case 'askdrive': return { t: 'askdrive' };
    case 'asks': return int(m.by, 0, MAX_PLAYERS - 1) ? { t: 'asks', by: m.by } : null;
    default: return null;
  }
}

export const encode = (m: Msg): string => JSON.stringify(m);

/** The colours players are drawn in, by slot (the host is slot 0). */
export const PLAYER_COLOURS = ['#ffd65a', '#6fd3ff', '#ff8fb8', '#9be37a'] as const;
