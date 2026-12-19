/**
 * The co-op lobby: players gather before any adventure is chosen, the host picks one, and everyone starts it together.
 * When the host's game ends (or the host leaves it), everyone is back here, ready for the next.
 *
 * It runs beside the game session on the same transport (its messages start with "l", which the game session's parser
 * refuses, and the other way round), so a friend can join the lobby while a game is on and be taken straight into it.
 *
 * Trust: as in the game session, the host decides. A guest listens only to its host; the host only answers lhello,
 * lping, lbye, lsuggest and lchat, from at most three other players, at a capped rate. What the host names as the game (an adventure
 * id and its adventureHash) is checked by the guest before anything loads (App.tsx): the id against a strict pattern,
 * the adventure against the guest's own copy.
 *
 * Chat (coop/chat.ts): a guest sends its text (lchat); the host stamps the sender's slot from the transport id (a
 * claimed slot is never read), cleans and caps the text, rate-limits each player, and relays the line to everyone
 * (lchatmsg), its own lines too. The last CHAT_KEEP lines are kept in memory, never saved.
 *
 * Who has the pick (docs/STEAM.md milestone 8): the host's pick comes with its version (pickInfo: the adventure hash,
 * and for a Workshop item when Steam last updated it, plus its title for guests who don't have it yet). Each guest
 * checks its own copy (or gets the Workshop item: useLobby.ts) and tells the host where it is (lhave: ready, getting
 * with a progress, or failed with a reason code, never text). The host stamps the slot from the transport id, keeps
 * only reports about its current pick, and shares them (LobbyState.have), so every seat shows its progress and Begin
 * waits until every guest is ready.
 *
 * The mode (LobbyState.mode, chosen by the host before Begin): 'driver', one player at the controls while the others
 * suggest, the wheel passed around (the default); or 'free', everyone's clicks play. The game's co-op session gets it.
 */
import { cleanName, MAX_PLAYERS, type Player } from './protocol';
import { ChatLimiter, cleanChat, CHAT_KEEP, MAX_CHAT_RAW, type ChatLine } from './chat';
import type { Transport } from './transport';

export const LOBBY_VERSION = 3;   // 2: the mode (lstate.mode) and chat (lchat, lchatmsg); 3: pickInfo, have (lhave)
const MAX_LOBBY_BYTES = 8_000;
const HELLO_MS = 1000;
const PING_MS = 2000;
const SILENT_MS = 15_000;
/** A seat whose player missed this many ms of pings (two and a half) is given to a newcomer when the lobby is full. */
const STALE_SEAT_MS = PING_MS * 2.5;
const JOIN_TIMEOUT_MS = 20_000;
const MAX_PER_SECOND = 10;
export const ADVENTURE_ID = /^[a-z0-9][a-z0-9_-]{0,63}$/i;
const HASH = /^[a-z0-9]{1,32}$/i;

/** The game the lobby is playing: an adventure and its version; `n` counts games, so a new start is never mistaken for the last. */
export interface LobbyGame { adventure: string; hash: string; n: number }
/** A guest's suggestion: which adventure the player in that slot would like. */
export interface LobbySuggestion { slot: number; adventure: string }
/** The host's pick with its version: what a guest checks its copy against (and the title, for a guest without it). */
export interface PickInfo { adventure: string; hash: string; title?: string; updated?: number }
/** Where a guest is with the host's pick. */
export type HaveState = 'ready' | 'getting' | 'failed';
/** Why a guest can't play the pick (a code; each screen words it itself). */
export type HaveWhy = 'no-steam' | 'missing' | 'different' | 'newer-here' | 'refused' | 'not-found' | 'too-many' | 'failed';
export const HAVE_WHYS: readonly HaveWhy[] = ['no-steam', 'missing', 'different', 'newer-here', 'refused', 'not-found', 'too-many', 'failed'];
export interface LobbyHave { slot: number; adventure: string; state: HaveState; progress?: number; why?: HaveWhy }
/** A guest's report, before the host stamps its slot. */
export type HaveReport = Omit<LobbyHave, 'slot'>;
const MAX_TITLE = 80;
const MAX_UPDATED = 2 ** 40;

/** How the group plays: one driver at a time (the default), or everyone's clicks play. */
export type LobbyMode = 'driver' | 'free';
export const LOBBY_MODES: readonly LobbyMode[] = ['driver', 'free'];
export interface LobbyState {
  joined: boolean; slot: number; players: Player[]; game: LobbyGame | null;
  /** The host's chosen adventure (before Begin), and the guests' suggestions. */
  pick: string | null; suggestions: LobbySuggestion[];
  /** How the group plays the next game (the host's choice). */
  mode: LobbyMode;
  /** The pick's version (null with no pick), and where each guest is with it. */
  pickInfo: PickInfo | null; have: LobbyHave[];
}

/** A title from the wire: control and direction characters removed, capped; undefined when nothing is left. */
export function cleanTitle(v: unknown): string | undefined {
  if (typeof v !== 'string' || v.length > 400) return undefined;
  // eslint-disable-next-line no-control-regex
  const t = v.replace(/[\u0000-\u001f\u007f-\u009f\u061c\u200b-\u200f\u2028-\u202e\u2066-\u2069\ufeff]/g, '').trim().slice(0, MAX_TITLE);
  return t || undefined;
}

function parsePickInfo(v: unknown): PickInfo | null | undefined {
  if (v === null || v === undefined) return null;
  if (!isObj(v) || typeof v.adventure !== 'string' || !ADVENTURE_ID.test(v.adventure) || typeof v.hash !== 'string' || !HASH.test(v.hash)) return undefined;
  const out: PickInfo = { adventure: v.adventure, hash: v.hash };
  if (v.title !== undefined) { const t = cleanTitle(v.title); if (t) out.title = t; }
  if (v.updated !== undefined) { if (!int(v.updated, 1, MAX_UPDATED)) return undefined; out.updated = v.updated; }
  return out;
}

/** A report's fields (adventure, state, progress, why), checked; null when anything is off. */
function parseReport(m: Record<string, unknown>): HaveReport | null {
  if (typeof m.adventure !== 'string' || !ADVENTURE_ID.test(m.adventure)) return null;
  if (m.state !== 'ready' && m.state !== 'getting' && m.state !== 'failed') return null;
  const out: HaveReport = { adventure: m.adventure, state: m.state };
  if (m.progress !== undefined) {
    if (m.state !== 'getting' || typeof m.progress !== 'number' || !(m.progress >= 0 && m.progress <= 1)) return null;
    out.progress = Math.round(m.progress * 1000) / 1000;
  }
  if (m.why !== undefined) {
    if (m.state !== 'failed' || !(HAVE_WHYS as readonly unknown[]).includes(m.why)) return null;
    out.why = m.why as HaveWhy;
  }
  return out;
}

/** Whether every guest in `st` is ready with the host's pick (true with no guests). */
export function everyoneHasPick(st: Pick<LobbyState, 'pick' | 'players' | 'have'>): boolean {
  if (!st.pick) return false;
  return st.players.filter((p) => p.slot !== 0).every((p) => st.have.some((h) => h.slot === p.slot && h.adventure === st.pick && h.state === 'ready'));
}

type LMsg =
  | { t: 'lhello'; v: number; name: string }
  | { t: 'lstate'; v: number; you: number; players: Player[]; game: LobbyGame | null; pick: string | null; suggestions: LobbySuggestion[]; mode: LobbyMode; pickInfo: PickInfo | null; have: LobbyHave[] }
  | ({ t: 'lhave' } & HaveReport)
  | { t: 'lsuggest'; adventure: string | null }
  | { t: 'lchat'; text: string }
  | { t: 'lchatmsg'; slot: number; name?: string; text: string; at: number }
  | { t: 'lrefuse'; reason: string }
  | { t: 'lping' }
  | { t: 'lbye' };

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v);
const int = (v: unknown, lo: number, hi: number): v is number => typeof v === 'number' && Number.isInteger(v) && v >= lo && v <= hi;
const idStr = (v: unknown): v is string => typeof v === 'string' && v.length >= 1 && v.length <= 64;

/** One lobby message from the wire, or null for anything else (a game message, junk, the wrong shape). */
export function parseLobby(raw: string): LMsg | null {
  if (typeof raw !== 'string' || raw.length > MAX_LOBBY_BYTES) return null;
  let m: unknown;
  try { m = JSON.parse(raw); } catch { return null; }
  if (!isObj(m) || typeof m.t !== 'string') return null;
  switch (m.t) {
    case 'lhello': return int(m.v, 0, 1000) && typeof m.name === 'string' && m.name.length <= 200 ? { t: 'lhello', v: m.v, name: cleanName(m.name) } : null;
    case 'lstate': {
      if (!int(m.v, 0, 1000) || !int(m.you, 0, MAX_PLAYERS - 1) || !Array.isArray(m.players) || m.players.length < 1 || m.players.length > MAX_PLAYERS) return null;
      const players: Player[] = [];
      const slots = new Set<number>();
      for (const p of m.players) {
        if (!isObj(p) || !idStr(p.id) || typeof p.name !== 'string' || p.name.length > 200 || !int(p.slot, 0, MAX_PLAYERS - 1) || slots.has(p.slot)) return null;
        slots.add(p.slot);
        players.push({ id: p.id, name: cleanName(p.name), slot: p.slot });
      }
      let game: LobbyGame | null = null;
      if (m.game !== null) {
        const g = m.game;
        if (!isObj(g) || typeof g.adventure !== 'string' || !ADVENTURE_ID.test(g.adventure) || typeof g.hash !== 'string' || !HASH.test(g.hash) || !int(g.n, 1, 2 ** 31)) return null;
        game = { adventure: g.adventure, hash: g.hash, n: g.n };
      }
      const pick = m.pick === null || m.pick === undefined ? null : typeof m.pick === 'string' && ADVENTURE_ID.test(m.pick) ? m.pick : undefined;
      if (pick === undefined) return null;
      const suggestions: LobbySuggestion[] = [];
      if (m.suggestions !== undefined) {
        if (!Array.isArray(m.suggestions) || m.suggestions.length > MAX_PLAYERS) return null;
        for (const x of m.suggestions) {
          if (!isObj(x) || !int(x.slot, 0, MAX_PLAYERS - 1) || typeof x.adventure !== 'string' || !ADVENTURE_ID.test(x.adventure)) return null;
          suggestions.push({ slot: x.slot, adventure: x.adventure });
        }
      }
      // the mode: absent is the default ('driver'); anything but the two names refuses the whole message
      const mode = m.mode === undefined ? 'driver' : (LOBBY_MODES as readonly unknown[]).includes(m.mode) ? m.mode as LobbyMode : null;
      if (!mode) return null;
      // the pick's version names the pick itself (or is absent with no pick)
      const pickInfo = parsePickInfo(m.pickInfo);
      if (pickInfo === undefined || (pickInfo && pickInfo.adventure !== pick) || (!pick && pickInfo)) return null;
      const have: LobbyHave[] = [];
      if (m.have !== undefined) {
        if (!Array.isArray(m.have) || m.have.length > MAX_PLAYERS) return null;
        const seen = new Set<number>();
        for (const x of m.have) {
          if (!isObj(x) || !int(x.slot, 1, MAX_PLAYERS - 1) || seen.has(x.slot)) return null;
          const r = parseReport(x);
          if (!r) return null;
          seen.add(x.slot);
          have.push({ slot: x.slot, ...r });
        }
      }
      return { t: 'lstate', v: m.v, you: m.you, players, game, pick, suggestions, mode, pickInfo, have };
    }
    case 'lhave': { const r = parseReport(m); return r ? { t: 'lhave', ...r } : null; }
    case 'lsuggest': return m.adventure === null || (typeof m.adventure === 'string' && ADVENTURE_ID.test(m.adventure)) ? { t: 'lsuggest', adventure: m.adventure as string | null } : null;
    case 'lchat': {
      if (typeof m.text !== 'string' || m.text.length > MAX_CHAT_RAW) return null;
      const text = cleanChat(m.text);
      return text ? { t: 'lchat', text } : null;
    }
    case 'lchatmsg': {
      if (!int(m.slot, 0, MAX_PLAYERS - 1) || typeof m.text !== 'string' || m.text.length > MAX_CHAT_RAW || !int(m.at, 0, 2 ** 53)) return null;
      if (m.name !== undefined && (typeof m.name !== 'string' || m.name.length > 200)) return null;
      const text = cleanChat(m.text);
      if (!text) return null;
      return { t: 'lchatmsg', slot: m.slot, ...(typeof m.name === 'string' ? { name: cleanName(m.name) } : {}), text, at: m.at };
    }
    case 'lrefuse': return typeof m.reason === 'string' ? { t: 'lrefuse', reason: m.reason.slice(0, 200) } : null;
    case 'lping': return { t: 'lping' };
    case 'lbye': return { t: 'lbye' };
    default: return null;
  }
}

interface Peer { id: string; name: string; slot: number; lastHeard: number; budget: number; budgetAt: number }

export interface LobbyEvents {
  /** The lobby changed: who is in it, my slot, the game being played. */
  state?(s: LobbyState): void;
  /** The lobby is over for this player (the host left, refused us, or went silent). */
  ended?(reason: string): void;
  /** A chat line arrived (the host's relay; on the host, as it relays). `all` is the kept history, oldest first. */
  chat?(line: ChatLine, all: readonly ChatLine[]): void;
}

export class LobbySession {
  readonly role: 'host' | 'guest';
  private hostId: string | null;
  private name: string;
  private peers = new Map<string, Peer>();
  private timers: ReturnType<typeof setInterval>[] = [];
  private stopListening: () => void;
  private closed = false;
  private hostHeard = 0;
  private gameCount = 0;
  private st: LobbyState;
  private lines: ChatLine[] = [];
  private lineId = 0;
  private limiter = new ChatLimiter();

  constructor(private transport: Transport, opts: { role: 'host' | 'guest'; name: string; hostId?: string }, private events: LobbyEvents = {}) {
    this.role = opts.role;
    this.name = cleanName(opts.name);
    this.hostId = opts.role === 'guest' ? opts.hostId ?? null : null;
    if (this.role === 'guest' && !this.hostId) throw new Error('a guest needs its host');
    this.st = this.role === 'host'
      ? { joined: true, slot: 0, players: [{ id: transport.selfId, name: this.name, slot: 0 }], game: null, pick: null, suggestions: [], mode: 'driver', pickInfo: null, have: [] }
      : { joined: false, slot: -1, players: [], game: null, pick: null, suggestions: [], mode: 'driver', pickInfo: null, have: [] };
    this.stopListening = transport.onMessage((from, data) => this.receive(from, data));
    if (this.role === 'host') {
      this.timers.push(setInterval(() => this.hostTick(), PING_MS));
    } else {
      const started = Date.now();
      // timers first: a fast transport may answer (or refuse) inside the first send
      this.timers.push(setInterval(() => {
        if (this.closed) return;
        if (!this.st.joined) {
          if (Date.now() - started > JOIN_TIMEOUT_MS) { this.end("The host's lobby did not answer."); return; }
          this.send(this.hostId!, { t: 'lhello', v: LOBBY_VERSION, name: this.name });
        }
      }, HELLO_MS));
      this.timers.push(setInterval(() => this.guestTick(), PING_MS));
      this.send(this.hostId!, { t: 'lhello', v: LOBBY_VERSION, name: this.name });
    }
  }

  get state(): LobbyState { return this.st; }
  get host(): string | null { return this.role === 'host' ? this.transport.selfId : this.hostId; }
  /** The chat kept so far (the last CHAT_KEEP lines, oldest first). */
  get chat(): readonly ChatLine[] { return this.lines; }

  /** Host: how the group plays the next game. */
  setMode(mode: LobbyMode): void {
    if (this.role !== 'host' || this.closed || !LOBBY_MODES.includes(mode) || this.st.mode === mode) return;
    this.update({ mode });
  }

  /**
   * Say something in the lobby's chat. A guest sends it to the host, and sees it when the host relays it back; the
   * host relays its own at once. False when there is nothing to say, the lobby is closed, or this player is over the
   * rate limit (the host would drop it anyway).
   */
  sendChat(raw: string): boolean {
    if (this.closed || !this.st.joined) return false;
    const text = cleanChat(raw);
    if (!text || !this.limiter.take(this.transport.selfId)) return false;
    if (this.role === 'host') this.relay(0, this.name, text);
    else this.send(this.hostId!, { t: 'lchat', text });
    return true;
  }

  /** Host: start an adventure for everyone (or switch to another). */
  startGame(adventure: string, hash: string): LobbyGame {
    if (this.role !== 'host' || this.closed) throw new Error('only the host starts a game');
    if (!ADVENTURE_ID.test(adventure) || !HASH.test(hash)) throw new Error('bad adventure');
    this.gameCount += 1;
    const game = { adventure, hash, n: this.gameCount };
    this.update({ game });
    return game;
  }

  /**
   * Host: the adventure chosen in the lobby (before Begin), or none, with its version (`info`: the host's copy). A new
   * pick forgets every guest's report; the same pick again keeps them.
   */
  choose(adventure: string | null, info?: Omit<PickInfo, 'adventure'>): void {
    if (this.role !== 'host' || this.closed) return;
    if (adventure !== null && !ADVENTURE_ID.test(adventure)) throw new Error('bad adventure');
    const pickInfo = adventure && info ? parsePickInfo({ ...info, adventure }) : null;
    if (pickInfo === undefined) throw new Error('bad adventure version');
    const same = adventure === this.st.pick && pickInfo?.hash === this.st.pickInfo?.hash && pickInfo?.updated === this.st.pickInfo?.updated;
    this.update({ pick: adventure, pickInfo, have: same ? this.st.have : [] });
  }

  /**
   * Guest: where this player is with the host's pick. Sent when it changes, and again whenever the host's state
   * doesn't show it (a new pick forgot it, or it crossed a heartbeat), so the host's seat bar never sticks.
   */
  private myHave: HaveReport | null = null;
  report(h: HaveReport): void {
    if (this.role !== 'guest' || this.closed || !this.hostId || !this.st.joined || h.adventure !== this.st.pick) return;
    const r = parseReport(h as unknown as Record<string, unknown>);
    if (!r) return;
    const same = this.myHave && JSON.stringify(this.myHave) === JSON.stringify(r);
    this.myHave = r;
    if (!same) this.send(this.hostId, { t: 'lhave', ...r });
  }

  /** Guest: suggest an adventure to the host (null: take it back). */
  suggest(adventure: string | null): void {
    if (this.role !== 'guest' || this.closed || !this.hostId) return;
    if (adventure !== null && !ADVENTURE_ID.test(adventure)) return;
    this.send(this.hostId, { t: 'lsuggest', adventure });
  }

  /** Host: the game is over; everyone back to the lobby. */
  endGame(): void {
    if (this.role !== 'host' || this.closed || !this.st.game) return;
    this.update({ game: null });
  }

  close(): void {
    if (this.closed) return;
    if (this.role === 'host') for (const p of this.peers.values()) this.send(p.id, { t: 'lbye' });
    else if (this.hostId) this.send(this.hostId, { t: 'lbye' });
    this.shutdown();
  }

  // ── internals ──────────────────────────────────────────────────────────────

  private send(to: string, m: LMsg) {
    try { this.transport.send(to, JSON.stringify(m), true); } catch { /* the transport refused (bad id): nothing to send */ }
  }

  private shutdown() {
    this.closed = true;
    for (const t of this.timers) clearInterval(t);
    this.timers = [];
    this.stopListening();
  }

  private end(reason: string) {
    if (this.closed) return;
    this.shutdown();
    this.events.ended?.(reason);
  }

  private update(patch: Partial<LobbyState>) {
    this.st = { ...this.st, ...patch };
    this.events.state?.(this.st);
    if (this.role === 'host') this.broadcast();
  }

  private broadcast() {
    for (const p of this.peers.values()) this.send(p.id, { t: 'lstate', v: LOBBY_VERSION, you: p.slot, players: this.st.players, game: this.st.game, pick: this.st.pick, suggestions: this.st.suggestions, mode: this.st.mode, pickInfo: this.st.pickInfo, have: this.st.have });
  }

  private hostPlayers(): Player[] {
    return [{ id: this.transport.selfId, name: this.name, slot: 0 }, ...[...this.peers.values()].sort((a, b) => a.slot - b.slot).map((p) => ({ id: p.id, name: p.name, slot: p.slot }))];
  }

  /** Host: a chat line from `slot`, kept and sent to everyone. */
  private relay(slot: number, name: string, text: string) {
    const at = Date.now();
    this.keep({ slot, name, text, at });
    for (const p of this.peers.values()) this.send(p.id, { t: 'lchatmsg', slot, name, text, at });
  }

  private keep(l: { slot: number; name: string; text: string; at: number }) {
    const line: ChatLine = { ...l, id: ++this.lineId, rx: Date.now() };
    this.lines = [...this.lines, line].slice(-CHAT_KEEP);
    this.events.chat?.(line, this.lines);
  }

  private hostTick() {
    const now = Date.now();
    let dropped = false;
    for (const p of [...this.peers.values()]) if (now - p.lastHeard > SILENT_MS) { this.peers.delete(p.id); dropped = true; }
    if (dropped) {
      const slots = new Set([0, ...[...this.peers.values()].map((p) => p.slot)]);
      this.update({ players: this.hostPlayers(), suggestions: this.st.suggestions.filter((x) => slots.has(x.slot)), have: this.st.have.filter((x) => slots.has(x.slot)) });
    }
    else this.broadcast();   // a heartbeat: guests know the host is still here
  }

  private guestTick() {
    if (!this.st.joined || !this.hostId) return;
    if (Date.now() - this.hostHeard > SILENT_MS) { this.end('Lost touch with the host.'); return; }
    this.send(this.hostId, { t: 'lping' });
  }

  private receive(from: string, raw: string) {
    if (this.closed) return;
    const m = parseLobby(raw);
    if (!m) return;
    if (this.role === 'guest') {
      if (from !== this.hostId) return;   // only the host speaks to a guest
      this.hostHeard = Date.now();
      if (m.t === 'lstate') {
        if (m.v !== LOBBY_VERSION) { this.end('Your friend has a different version of the app.'); return; }
        if (!m.players.some((p) => p.id === this.transport.selfId && p.slot === m.you)) return;
        if (!m.players.some((p) => p.id === from && p.slot === 0)) return;
        // a new pick (or a new version of it): the last report was about something else
        if (m.pick !== this.st.pick || m.pickInfo?.hash !== this.st.pickInfo?.hash || m.pickInfo?.updated !== this.st.pickInfo?.updated) this.myHave = null;
        // the host's state doesn't show this player's report (forgotten with a re-pick, or crossed in flight): again
        const mine = this.myHave;
        if (mine && mine.adventure === m.pick) {
          const shown = m.have.find((x) => x.slot === m.you);
          if (!shown || JSON.stringify({ slot: m.you, ...mine }) !== JSON.stringify(shown)) this.send(from, { t: 'lhave', ...mine });
        }
        this.st = { joined: true, slot: m.you, players: m.players, game: m.game, pick: m.pick, suggestions: m.suggestions, mode: m.mode, pickInfo: m.pickInfo, have: m.have };
        this.events.state?.(this.st);
      } else if (m.t === 'lchatmsg') {
        if (!this.st.joined) return;
        // the name as the host sent it, else the seat's name now
        const name = m.name ?? this.st.players.find((p) => p.slot === m.slot)?.name ?? `Player ${m.slot + 1}`;
        this.keep({ slot: m.slot, name, text: m.text, at: m.at });
      } else if (m.t === 'lrefuse') this.end(m.reason);
      else if (m.t === 'lbye') this.end('The host closed the lobby.');
      return;
    }
    // host
    if (from === this.transport.selfId) return;
    const now = Date.now();
    const peer = this.peers.get(from);
    if (peer) {
      if (now - peer.budgetAt >= 1000) { peer.budget = MAX_PER_SECOND; peer.budgetAt = now; }
      if (peer.budget <= 0) return;
      peer.budget -= 1;
      peer.lastHeard = now;
    }
    if (m.t === 'lhello') {
      if (m.v !== LOBBY_VERSION) { this.send(from, { t: 'lrefuse', reason: 'Your friend has a different version of the app.' }); return; }
      if (peer) { this.broadcast(); return; }   // a repeated hello: tell it the lobby again
      // a full lobby first frees any seat that has missed a few pings (a tab or app closed without a goodbye, a
      // crash): a player coming straight back takes their seat again instead of being told the lobby is full
      if (this.peers.size >= MAX_PLAYERS - 1) {
        const gone = [...this.peers.values()].filter((p) => now - p.lastHeard > STALE_SEAT_MS);
        for (const g of gone) this.peers.delete(g.id);
        if (gone.length) {
          const left = new Set(gone.map((g) => g.slot));
          this.st = { ...this.st, suggestions: this.st.suggestions.filter((x) => !left.has(x.slot)), have: this.st.have.filter((x) => !left.has(x.slot)) };
        }
      }
      const used = new Set([0, ...[...this.peers.values()].map((p) => p.slot)]);
      const slot = [1, 2, 3].find((s) => !used.has(s));
      if (slot === undefined) { this.send(from, { t: 'lrefuse', reason: 'The lobby is full (four players).' }); return; }
      this.peers.set(from, { id: from, name: m.name, slot, lastHeard: now, budget: MAX_PER_SECOND, budgetAt: now });
      this.update({ players: this.hostPlayers() });
    } else if (m.t === 'lbye' && peer) {
      this.peers.delete(from);
      this.limiter.forget(from);
      this.update({ players: this.hostPlayers(), suggestions: this.st.suggestions.filter((x) => x.slot !== peer.slot), have: this.st.have.filter((x) => x.slot !== peer.slot) });
    } else if (m.t === 'lsuggest' && peer) {
      const rest = this.st.suggestions.filter((x) => x.slot !== peer.slot);
      this.update({ suggestions: m.adventure ? [...rest, { slot: peer.slot, adventure: m.adventure }].sort((a, b) => a.slot - b.slot) : rest });
    } else if (m.t === 'lhave' && peer) {
      // only about the pick the host has now; the seat is the sender's own, never one it claims
      if (m.adventure !== this.st.pick) return;
      const { t: _t, ...r } = m;
      const mine = { slot: peer.slot, ...r };
      const old = this.st.have.find((x) => x.slot === peer.slot);
      if (old && JSON.stringify(old) === JSON.stringify(mine)) return;
      this.update({ have: [...this.st.have.filter((x) => x.slot !== peer.slot), mine].sort((a, b) => a.slot - b.slot) });
    } else if (m.t === 'lchat' && peer) {
      // the sender's seat is the one its transport id holds, never one it claims; over the limit, the line is dropped
      if (!this.limiter.take(from, now)) return;
      this.relay(peer.slot, peer.name, m.text);
    }
    // lping: lastHeard is already updated; lstate, lchatmsg and lrefuse from a guest mean nothing
  }
}
