/**
 * A co-op session (docs/STEAM.md → Part 3): up to four players, one of them the host.
 *
 *  - The host's game decides. A guest's click goes to the host as a request; the host checks it against its own game
 *    (`validate`) and gives every player, itself included, the same numbered command, which each game plays as a click
 *    of its own (`apply`). Commands are played in number order; a guest that misses one asks for the whole state.
 *  - Every couple of seconds at rest the host sends a fingerprint of its state; a guest whose game differs at the same
 *    command number asks for the host's state and takes it (`restore`). So timing differences heal themselves.
 *  - The host's game keeps time for everyone. Its clock's steps (`tick`) and the timed work it runs (`beat`: a delay, a
 *    sequence beat, a walk arriving) go out in order between the commands, and a guest's game runs them exactly
 *    there, never on its own clock, so a patrol, a clock event or a beat lands at the same point in every game.
 *  - Cursors go to the host and back out to the others, unreliably, about fifteen times a second.
 *  - Nothing starts until everyone is here: a host told whom to expect (the lobby's players) starts the game, and
 *    with it the adventure's opening, only once every one of them has joined (or when the host chooses to go on
 *    without someone). Nobody's commands count before that. A player who joins after the start skips the opening.
 *
 * Security: every message is parsed by protocol.parse (shapes and bounds), only peers in this session are heard (a
 * guest hears only its host), requests are rate-limited, and the host checks each one against the game before anyone
 * plays it. A guest's state comes only from its host, the friend whose invitation it accepted.
 */
import { HOST_ONLY, MAX_PLAYERS, MAX_TICK_STEP, MAX_TICK_STEPS, OPENING, PROTOCOL_VERSION, SUGGESTABLE, encode, parse, type Cmd, type Control, type Mode, type Msg, type OpenState, type PadState, type Player, type Stamp } from './protocol';
import type { Transport } from './transport';
import { DEFAULT_CURSOR_SET, isCursorSetId } from '../cursorSets';

export interface GameHooks {
  adventureId: string;
  adventureHash: string;
  /** Host only: may this player do this now (an object in the room, an item they hold, a choice that is offered)? */
  validate(cmd: Cmd): boolean;
  /** Host only: how its game sees this command as it is given (where the hero stands, a click that is "next line"). */
  stamp?(cmd: Cmd): Stamp | undefined;
  /** Play one command, from whichever player (slot) did it: command number `seq`, as the host's game saw it (`st`). */
  apply(cmd: Cmd, slot: number, seq: number, st?: Stamp): void;
  /** Guest only: run the timed work the host's game just ran (false: this game has nothing by that id). */
  beat?(id: string, v: number): boolean;
  /** Guest only: move the game clock on by the host's steps, one by one, from the host's clock `from` (the
   *  guest's clock is set to it first: the host's game keeps time, so timed work is named the same on both).
   *  false: the steps changed nothing but the clock (anything else, or nothing returned: they may have). */
  clock?(steps: number[], from?: number): boolean | void;
  /** Host only: its game's clock now (sent with the steps, so a guest's clock is the host's to the bit). */
  clockNow?(): number;
  snapshot(): { snap: unknown; rng: number | null; pad?: PadState; open?: OpenState };
  /** Take the host's state; false when it doesn't fit this adventure (the guest then leaves). */
  restore(snap: unknown, rng: number | null, pad?: PadState, open?: OpenState): boolean;
  atRest(): boolean;
  /** Host only: no timed work is waiting at all (a delay, a beat, a walk): a state sent now carries everything the
   *  guest needs, since a guest that takes a state loses the timed work it was holding for the host's word. */
  idle?(): boolean;
  hash(): string;
}

export interface SessionEvents {
  players?(players: Player[]): void;
  /** cs: the cursor set that player wears (cursorSets.ts; only catalog ids reach here), undefined for the default */
  cursor?(slot: number, x: number, y: number, verb: string, item?: string, obj?: string, key?: number, cs?: string): void;
  status?(text: string, ok: boolean): void;
  /** The session is over for this player (refused, host gone, kicked off by a bad state). */
  ended?(reason: string): void;
  /** The game starts now, for everyone; `late`: this player joined a game that had already started. */
  started?(late: boolean): void;
  /** Who drives, and the mode (on joining and whenever either changes). */
  control?(c: Control): void;
  /** Driver mode: a player who isn't driving suggested something (at x, y in 960x720). Nobody has played it. */
  suggestion?(s: Suggestion): void;
  /** The driver: another player asks for the wheel. */
  asks?(slot: number): void;
}

export interface Suggestion { id: number; by: number; cmd: Cmd; x: number; y: number }

/** A player the host waits for before starting (from the lobby). */
export interface Expected { id: string; name: string }

const PING_MS = 2000;
const SILENT_MS = 15000;
const HASH_MS = 1500;
const CHECK_MS = 500;
/** The host repeats its fingerprint this often while its game stays at rest on the same command. */
const HASH_REPEAT_MS = 5000;
/** Two of the host's fingerprints in a row, the same and close enough together: it stayed at rest in between. */
const UNBROKEN_MS = HASH_REPEAT_MS + HASH_MS + CHECK_MS;
/** A guest compares its game with the host's fingerprint only once this long has passed since anything of the host's
 *  changed it (a command, a beat, a clock step that did something, a state): the player draws what a beat started (a
 *  walk, a pose) a moment after the engine runs it, and compared in that moment the two only seemed apart. */
const SETTLE_MS = 500;
/** The host holds a state a guest asked for until its own timed work is done, at most this long. */
const SYNC_HOLD_MS = 8000;
const REQ_PER_SEC = 20;
/** The host sends its clock's steps about ten times a second (and before anything else it sends). */
const TICK_MS = 100;
const CURSOR_PER_SEC = 30;
/** A suggestion at most every 2 s per player (the host drops the rest), an ask for the wheel every 5 s. */
export const SUGGEST_MS = 2000;
const ASK_MS = 5000;
/** Free mode: the same click from another player this soon after the one played (or while its answer still plays,
 * up to ECHO_BUSY_MS) is the same intent, dropped: four players clicking the horse take the yo-yo once and don't
 * then ride it three times. */
export const ECHO_MS = 1500;
const ECHO_BUSY_MS = 6000;

/** What a command means, for spotting the same click from two players (null: never the same, like walks and keys). */
function intent(c: Cmd): string | null {
  switch (c.k) {
    case 'click': return `click|${c.obj}|${c.verb}|${c.item ?? ''}`;
    case 'combine': return `combine|${[c.a, c.b].sort().join('|')}`;
    case 'examine': return `examine|${c.item}`;
    case 'choose': return `choose|${c.q ?? ''}|${c.i}`;   // the same answer to the same question
    case 'action': return `action|${c.id}`;
    default: return null;
  }
}

interface Peer { id: string; name: string; slot: number; heard: number; reqTimes: number[]; cursorTimes: number[]; lastSync: number; lastSuggest: number; lastAsk: number; owed: number }

export class CoopSession {
  readonly role: 'host' | 'guest';
  private seq = 0;
  private players: Player[] = [];
  private peers = new Map<string, Peer>();            // host: the guests
  private hostId: string | null;                      // guest: who it follows
  private hostHeard = Date.now();
  private mySlot = 0;
  private joined = false;
  private closed = false;
  private timers: ReturnType<typeof setInterval>[] = [];
  private stopListening: () => void;
  private lastHashSent = { seq: -1, at: 0, h: '' };
  // the host's last fingerprint (it sends one every HASH_MS while its game is at rest): `since` the host has been at
  // rest with it without a break, `at` when it last came
  private hostHash: { seq: number; h: string; since: number; at: number; n: number } | null = null;
  /** guest: when the host's stream (a command, beat, tick or state) last reached this game */
  private streamAt = 0;
  /** counts what of the host's has come that changes the game (commands, beats, clock steps that did, states): a
   *  fingerprint is good only while the count is what it was when the fingerprint came (time alone ties in the same ms) */
  private streamN = 0;
  private lastApplied = 0;
  private lastNeedSync = 0;
  private lastCursorSent = 0;
  private started = false;
  private expect: Expected[] = [];
  private mode: Mode = 'driver';
  private driverSlot = 0;
  private cursorAt = new Map<number, { x: number; y: number }>();   // host: each player's last pointer
  private hostLastSuggest = 0;
  private suggestionId = 0;
  private lastCommit: { intent: string | null; by: number; at: number } = { intent: null, by: -1, at: 0 };
  private ticks: number[] = [];                       // host: clock steps not sent yet
  private tickFrom: number | undefined;               // host: its clock before the first of them
  private tickTimer: ReturnType<typeof setTimeout> | null = null;

  constructor(
    private transport: Transport,
    private game: GameHooks,
    private events: SessionEvents,
    opts: { role: 'host' | 'guest'; name: string; hostId?: string; expect?: Expected[]; mode?: Mode },
  ) {
    this.role = opts.role;
    this.hostId = opts.role === 'guest' ? opts.hostId ?? null : null;
    this.stopListening = transport.onMessage((from, data) => this.receive(from, data));
    if (this.role === 'host') {
      this.joined = true;
      this.mode = opts.mode === 'free' ? 'free' : 'driver';
      this.players = [{ id: transport.selfId, name: opts.name, slot: 0 }];
      queueMicrotask(() => { if (!this.closed) this.events.control?.(this.control); });
      this.events.players?.(this.players);
      this.expect = (opts.expect ?? []).filter((e) => e.id !== transport.selfId).slice(0, MAX_PLAYERS - 1);
      // one timer: owed states every half second, the pings and fingerprints every 1.5 s
      let n = 0;
      const every = Math.round(Math.min(PING_MS, HASH_MS) / CHECK_MS);
      this.timers.push(setInterval(() => { if (++n % every === 0) this.hostTick(); else this.payOwed(); }, CHECK_MS));
      // with no one to wait for, the game starts now (the event after the constructor, so the caller has its session)
      if (!this.expect.length) {
        this.started = true;
        queueMicrotask(() => { if (!this.closed) this.events.started?.(false); });
      }
    } else {
      if (!this.hostId) throw new Error('a guest needs its host');
      const hello: Msg = { t: 'hello', v: PROTOCOL_VERSION, name: opts.name, adventure: game.adventureId, hash: game.adventureHash };
      const started = Date.now();
      const knock = () => {
        if (this.joined || this.closed) return;
        if (Date.now() - started > SILENT_MS) { this.end('The host did not answer.'); return; }
        this.sendTo(this.hostId!, hello, true);
      };
      // status and timers before the first knock: a transport that answers at once may join or refuse (and shut
      // the session down) inside it, and nothing may be started after that
      this.events.status?.('Joining…', true);
      this.timers.push(setInterval(knock, 1000));
      this.timers.push(setInterval(() => this.guestTick(), CHECK_MS));
      knock();
    }
  }

  get slot(): number { return this.mySlot; }
  get isJoined(): boolean { return this.joined; }
  get playerList(): Player[] { return this.players; }
  get commandNumber(): number { return this.seq; }
  get isStarted(): boolean { return this.started; }
  get control(): Control { return { mode: this.mode, driver: this.driverSlot }; }
  /** May this player's clicks play (free mode, or driving)? */
  get canDrive(): boolean { return this.mode === 'free' || this.driverSlot === this.mySlot; }
  /** Host, before the start: the expected players who haven't joined yet. */
  get waitingFor(): Expected[] {
    if (this.role !== 'host' || this.started) return [];
    return this.expect.filter((e) => !this.peers.has(e.id));
  }

  /** Host: start the game for everyone who is here (at once when all expected players have joined). */
  startNow(): void {
    if (this.closed || this.role !== 'host' || this.started) return;
    this.started = true;
    for (const p of this.peers.values()) this.sendTo(p.id, { t: 'start' }, true);
    this.events.started?.(false);
  }

  /** This player did something: the host plays it at once, a guest asks the host. Nothing counts before the start. */
  request(cmd: Cmd): void {
    if (this.closed || !this.joined || !this.started) return;
    if (this.role === 'host') {
      this.hostRequest(cmd, 0, null);
    } else {
      this.sendTo(this.hostId!, { t: 'req', cmd }, true);
    }
  }

  /** Where this player's pointer is (960x720), sent at most ~15 times a second, with the cursor set it wears (cs). */
  cursor(x: number, y: number, verb: string, item?: string, obj?: string, key?: number, cs?: string): void {
    if (this.closed || !this.joined) return;
    const now = Date.now();
    if (now - this.lastCursorSent < 66) return;
    this.lastCursorSent = now;
    const m: Msg = { t: 'cursor', x: Math.round(x), y: Math.round(y), verb, ...(item ? { item } : {}), ...(obj ? { obj } : {}), ...(key !== undefined ? { key } : {}), slot: this.mySlot, ...(cs && isCursorSetId(cs) && cs !== DEFAULT_CURSOR_SET ? { cs } : {}) };
    if (this.role === 'host') { this.cursorAt.set(0, { x, y }); for (const p of this.peers.values()) this.sendTo(p.id, m, false); }
    else this.sendTo(this.hostId!, m, false);
  }

  /** Pass the wheel to the player in `slot` (the driver may; so may the host, always). */
  passTo(slot: number): void {
    if (this.closed || !this.joined) return;
    if (this.role === 'host') this.hostPass(0, slot);
    else this.sendTo(this.hostId!, { t: 'pass', to: slot }, true);
  }

  /** A player who isn't driving asks the driver for the wheel. */
  askToDrive(): void {
    if (this.closed || !this.joined || this.canDrive) return;
    if (this.role === 'host') this.relayAsk(0);
    else this.sendTo(this.hostId!, { t: 'askdrive' }, true);
  }

  /** Host: change how the group plays. Going to driver mode, the host drives. */
  setMode(mode: Mode): void {
    if (this.closed || this.role !== 'host' || (mode !== 'driver' && mode !== 'free') || mode === this.mode) return;
    this.mode = mode;
    this.driverSlot = 0;
    this.publishControl();
  }

  /** Host: every player takes the host's whole state now (after an undo, a restart, a restore). */
  resyncAll(): void {
    if (this.closed || this.role !== 'host') return;
    for (const p of this.peers.values()) this.sendState(p, 'sync');
  }

  /** Host: its game's clock moved on by `seconds` (a step of at most a quarter of a second, as advanceClock takes
   *  them). Sent to the guests in order with everything else, about ten times a second. */
  clockStep(seconds: number): void {
    if (this.closed || this.role !== 'host' || !(seconds > 0)) return;
    if (!this.peers.size) return;
    if (!this.ticks.length) this.tickFrom = this.game.clockNow?.();
    for (let left = seconds; left > 1e-9; left -= MAX_TICK_STEP) this.ticks.push(Math.min(left, MAX_TICK_STEP));
    if (this.ticks.length >= MAX_TICK_STEPS / 2) this.flushTicks();
    else if (!this.tickTimer) this.tickTimer = setTimeout(() => { this.tickTimer = null; this.flushTicks(); }, TICK_MS);
  }

  /** Host: its game ran timed work `id` (AdventureEngine's gate), which way `v`: every guest's game runs it now too. */
  beat(id: string, v = 0): void {
    if (this.closed || this.role !== 'host' || !this.peers.size) return;
    this.flushTicks();
    const m: Msg = { t: 'beat', seq: this.seq, id, v };
    for (const p of this.peers.values()) this.sendTo(p.id, m, true);
  }

  /** Leave (or, for the host, end) the session. */
  close(): void {
    if (this.closed) return;
    const bye: Msg = { t: 'bye' };
    if (this.role === 'host') for (const p of this.peers.values()) this.sendTo(p.id, bye, true);
    else if (this.hostId) this.sendTo(this.hostId, bye, true);
    this.shutdown();
  }

  // ── internals ──────────────────────────────────────────────────────────────

  private flushTicks() {
    if (this.tickTimer) { clearTimeout(this.tickTimer); this.tickTimer = null; }
    while (this.ticks.length) {
      const from = this.tickFrom;
      const d = this.ticks.splice(0, MAX_TICK_STEPS);
      const m: Msg = { t: 'tick', seq: this.seq, d, ...(from !== undefined && Number.isFinite(from) ? { c: from } : {}) };
      // a long batch is sent in parts: the next part starts where this one ends
      this.tickFrom = from !== undefined ? d.reduce((t, x) => t + x, from) : undefined;
      for (const p of this.peers.values()) this.sendTo(p.id, m, true);
    }
  }

  private shutdown() {
    this.closed = true;
    if (this.tickTimer) { clearTimeout(this.tickTimer); this.tickTimer = null; }
    this.ticks = [];
    for (const t of this.timers) clearInterval(t);
    this.timers = [];
    this.stopListening();
  }

  private end(reason: string) {
    if (this.closed) return;
    this.shutdown();
    this.events.status?.(reason, false);
    this.events.ended?.(reason);
  }

  private sendTo(to: string, m: Msg, reliable: boolean) {
    try { this.transport.send(to, encode(m), reliable); } catch { /* a dropped peer: the timeouts notice */ }
  }

  /** Host: a player's command. Driver mode: a player not driving suggests (if it may be suggested, fits the game and
   * their last suggestion was 2 s ago) and the rest of their commands are dropped. Free mode: the same click as the one
   * just played, from another player, is dropped. Everything else that fits the game plays. */
  private hostRequest(cmd: Cmd, slot: number, peer: Peer | null) {
    if (this.mode === 'driver' && slot !== this.driverSlot && !OPENING.has(cmd.k)) {
      if (!SUGGESTABLE.has(cmd.k) || !this.game.validate(cmd)) return;
      const now = Date.now();
      const last = peer ? peer.lastSuggest : this.hostLastSuggest;
      if (now - last < SUGGEST_MS) return;
      if (peer) peer.lastSuggest = now; else this.hostLastSuggest = now;
      const at = cmd.k === 'click' && cmd.x !== undefined && cmd.y !== undefined ? { x: cmd.x, y: cmd.y }
        : cmd.k === 'walk' ? { x: cmd.x, y: cmd.y } : (this.cursorAt.get(slot) ?? { x: 480, y: 360 });
      this.suggestionId += 1;
      const sg: Suggestion = { id: this.suggestionId, by: slot, cmd, x: Math.round(at.x), y: Math.round(at.y) };
      for (const p of this.peers.values()) this.sendTo(p.id, { t: 'suggestion', ...sg }, true);
      this.events.suggestion?.(sg);
      return;
    }
    if (this.mode === 'free') {
      const key = intent(cmd), now = Date.now(), l = this.lastCommit;
      if (key && l.intent === key && l.by !== slot && (now - l.at < ECHO_MS || (now - l.at < ECHO_BUSY_MS && !this.game.atRest()))) return;
    }
    if (this.game.validate(cmd)) this.commit(cmd, slot);
  }

  private hostPass(from: number, to: number) {
    if (this.mode !== 'driver' || (from !== this.driverSlot && from !== 0) || to === this.driverSlot) return;
    if (!this.players.some((p) => p.slot === to)) return;
    this.driverSlot = to;
    this.publishControl();
  }

  private relayAsk(by: number) {
    if (this.mode !== 'driver' || by === this.driverSlot) return;
    if (this.driverSlot === 0) { this.events.asks?.(by); return; }
    const d = [...this.peers.values()].find((p) => p.slot === this.driverSlot);
    if (d) this.sendTo(d.id, { t: 'asks', by }, true);
  }

  private publishControl() {
    const m: Msg = { t: 'control', ...this.control };
    for (const p of this.peers.values()) this.sendTo(p.id, m, true);
    this.events.control?.(this.control);
  }

  private commit(cmd: Cmd, slot: number) {
    this.lastCommit = { intent: intent(cmd), by: slot, at: Date.now() };
    const st = this.game.stamp?.(cmd);
    this.flushTicks();
    this.seq += 1;
    const m: Msg = { t: 'cmd', seq: this.seq, by: slot, cmd, ...(st ? { st } : {}) };
    for (const p of this.peers.values()) this.sendTo(p.id, m, true);
    this.game.apply(cmd, slot, this.seq, st);
  }

  private publishPlayers() {
    this.players = [this.players[0], ...[...this.peers.values()].sort((a, b) => a.slot - b.slot).map((p) => ({ id: p.id, name: p.name, slot: p.slot }))];
    for (const p of this.peers.values()) this.sendTo(p.id, { t: 'players', players: this.players }, true);
    this.events.players?.(this.players);
  }

  private sendState(p: Peer, kind: 'welcome' | 'sync') {
    this.flushTicks();   // the steps so far are in the state: none may arrive after it
    const { snap, rng, pad, open } = this.game.snapshot();
    p.lastSync = Date.now();
    const extra = { ...(pad ? { pad } : {}), ...(open ? { open } : {}) };
    if (kind === 'welcome') this.sendTo(p.id, { t: 'welcome', v: PROTOCOL_VERSION, you: p.slot, players: this.players, seq: this.seq, snap, rng, started: this.started, ctl: this.control, ...extra }, true);
    else this.sendTo(p.id, { t: 'sync', seq: this.seq, snap, rng, ...extra }, true);
  }

  private within(times: number[], perSec: number): boolean {
    const now = Date.now();
    while (times.length && now - times[0] > 1000) times.shift();
    if (times.length >= perSec) return false;
    times.push(now);
    return true;
  }

  private receive(from: string, data: string) {
    if (this.closed || from === this.transport.selfId) return;
    const m = parse(data);
    if (!m) return;
    if (this.role === 'host') this.hostReceive(from, m);
    else if (from === this.hostId) this.guestReceive(m);
  }

  private hostReceive(from: string, m: Msg) {
    const peer = this.peers.get(from);
    if (!peer) {
      if (m.t !== 'hello') return;
      if (m.v !== PROTOCOL_VERSION) { this.sendTo(from, { t: 'refuse', reason: 'Different versions of Adventure Engine: both players need the latest.' }, true); return; }
      if (m.adventure !== this.game.adventureId || m.hash !== this.game.adventureHash) { this.sendTo(from, { t: 'refuse', reason: 'You have a different version of this adventure.' }, true); return; }
      const used = new Set([0, ...[...this.peers.values()].map((p) => p.slot)]);
      const slot = [1, 2, 3].find((s) => !used.has(s) && s < MAX_PLAYERS);
      if (slot === undefined) { this.sendTo(from, { t: 'refuse', reason: 'The game is full (four players).' }, true); return; }
      const p: Peer = { id: from, name: m.name, slot, heard: Date.now(), reqTimes: [], cursorTimes: [], lastSync: 0, lastSuggest: 0, lastAsk: 0, owed: 0 };
      this.peers.set(from, p);
      this.publishPlayers();
      this.sendState(p, 'welcome');
      this.events.status?.(`${m.name} joined.`, true);
      if (!this.started && this.expect.length && !this.waitingFor.length) this.startNow();
      return;
    }
    peer.heard = Date.now();
    switch (m.t) {
      case 'hello': if (Date.now() - peer.lastSync > 2000) this.sendState(peer, 'welcome'); return;   // a lost welcome
      case 'req':
        if (!this.started || HOST_ONLY.has(m.cmd.k)) return;
        if (this.within(peer.reqTimes, REQ_PER_SEC)) this.hostRequest(m.cmd, peer.slot, peer);
        return;
      case 'pass': this.hostPass(peer.slot, m.to); return;
      case 'askdrive': {
        const now = Date.now();
        if (now - peer.lastAsk < ASK_MS) return;
        peer.lastAsk = now;
        this.relayAsk(peer.slot);
        return;
      }
      case 'needsync':
        // held until the host's timed work is done: the state can't carry a delay or beat under way, and a guest
        // that took it mid-way would miss the rest of it (the sleep's wake-up beat, Dec 2026)
        if (Date.now() - peer.lastSync > 2000 && !peer.owed) { peer.owed = Date.now(); this.payOwed(); }
        return;
      case 'cursor': {
        if (!this.within(peer.cursorTimes, CURSOR_PER_SEC)) return;
        this.cursorAt.set(peer.slot, { x: m.x, y: m.y });
        const out: Msg = { ...m, slot: peer.slot };
        for (const p of this.peers.values()) if (p.id !== from) this.sendTo(p.id, out, false);
        this.events.cursor?.(peer.slot, m.x, m.y, m.verb, m.item, m.obj, m.key, m.cs);
        return;
      }
      case 'bye':
        this.peers.delete(from);
        this.publishPlayers();
        this.dropDriver(peer.slot);
        this.events.status?.(`${peer.name} left.`, true);
        return;
      default: return;   // ping and anything a guest may not send
    }
  }

  private guestReceive(m: Msg) {
    this.hostHeard = Date.now();
    switch (m.t) {
      case 'welcome':
        if (m.v !== PROTOCOL_VERSION) { this.end('Different versions of Adventure Engine.'); return; }
        if (this.joined) {
          // a second welcome: the hello was resent, or the host seated this player again (a bye and a hello crossed, as
          // a remount does). Its seat is the host's word now, whatever the first welcome said; its state is taken only
          // if it is ahead of this game (the commands since the first welcome are already applied)
          this.mySlot = m.you; this.players = m.players; this.takeControl(m.ctl);
          if (m.seq > this.seq) {
            if (!this.game.restore(m.snap, m.rng, m.pad, m.open)) { this.end("The host's game didn't fit this adventure."); return; }
            this.seq = m.seq;
          }
          this.events.players?.(this.players);
          return;
        }
        // a game already under way: the player hears it first (it skips the opening), then takes the host's state;
        // before the start, the state is the game's untouched beginning and only the seed matters
        if (m.started && !this.started) { this.started = true; this.events.started?.(true); }
        if (!this.game.restore(m.snap, m.rng, m.pad, m.open)) { this.end("The host's game didn't fit this adventure."); return; }
        this.seq = m.seq; this.mySlot = m.you; this.players = m.players; this.joined = true; this.lastApplied = Date.now();
        this.takeControl(m.ctl);
        this.events.players?.(this.players);
        this.events.status?.('Joined.', true);
        return;
      case 'start':
        if (this.joined && !this.started) { this.started = true; this.events.started?.(false); }
        return;
      case 'refuse': this.end(m.reason); return;
      case 'bye': this.end('The host ended the game.'); return;
      case 'players': if (this.joined) { this.players = m.players; this.events.players?.(m.players); } return;
      default: break;
    }
    if (!this.joined) return;
    switch (m.t) {
      case 'cmd':
        if (m.seq <= this.seq) return;
        if (m.seq !== this.seq + 1) { this.askSync('a command missed'); return; }
        this.seq = m.seq;
        this.lastApplied = this.streamAt = Date.now(); this.streamN++;
        this.game.apply(m.cmd, m.by, m.seq, m.st);
        return;
      case 'beat':
        // the host's timed work, between the same two commands as on the host (an unknown id is work this game
        // doesn't have: it took the host's state since, and the next state check settles any difference)
        if (m.seq > this.seq) { this.askSync('a beat ahead of the commands'); return; }
        if (m.seq === this.seq) {
          this.streamAt = Date.now(); this.streamN++;
          // work this game doesn't have (it took a state mid-way through it): it can't follow the host from here
          // on its own, so it asks for the state the host will send once that work is done
          if (this.game.beat && !this.game.beat(m.id, m.v)) this.askSync(`a beat this game doesn't hold (${m.id})`);
        }
        return;
      case 'tick':
        if (m.seq > this.seq) { this.askSync('a clock step ahead of the commands'); return; }
        if (m.seq === this.seq && this.game.clock?.(m.d, m.c) !== false) { this.streamAt = Date.now(); this.streamN++; }
        return;
      case 'sync':
        if (m.seq < this.seq) return;
        if (!this.game.restore(m.snap, m.rng, m.pad, m.open)) { this.end("The host's game didn't fit this adventure."); return; }
        this.seq = m.seq; this.lastApplied = this.streamAt = Date.now(); this.streamN++; this.hostHash = null;
        return;
      case 'hash': {
        const was = this.hostHash, now = Date.now();
        const unbroken = was && was.seq === m.seq && was.h === m.h && now - was.at < UNBROKEN_MS;
        this.hostHash = { seq: m.seq, h: m.h, since: unbroken ? was.since : now, at: now, n: this.streamN };
        return;
      }
      case 'control': this.takeControl(m); return;
      case 'suggestion': this.events.suggestion?.({ id: m.id, by: m.by, cmd: m.cmd, x: m.x, y: m.y }); return;
      case 'asks': if (this.canDrive) this.events.asks?.(m.by); return;
      case 'cursor': if (m.slot !== undefined && m.slot !== this.mySlot) this.events.cursor?.(m.slot, m.x, m.y, m.verb, m.item, m.obj, m.key, m.cs); return;
      default: return;
    }
  }

  /** Host: the driver left; the wheel comes back to the host. */
  private dropDriver(slot: number) {
    this.cursorAt.delete(slot);
    if (this.mode === 'driver' && this.driverSlot === slot) { this.driverSlot = 0; this.publishControl(); }
  }

  /** Guest: why it last asked for the host's state (shown by tools/playthrough/coop.cjs beside a heal). */
  asked = '';

  private askSync(why: string) {
    const now = Date.now();
    if (now - this.lastNeedSync < 3000) return;
    this.lastNeedSync = now;
    this.asked = why;
    this.sendTo(this.hostId!, { t: 'needsync', seq: this.seq }, true);
  }

  /** Host: send the states guests asked for, once its game has no timed work left (or has held one too long). */
  private payOwed() {
    const now = Date.now(), idle = this.game.idle ? this.game.idle() : true;
    for (const p of this.peers.values()) {
      if (!p.owed || (!idle && now - p.owed < SYNC_HOLD_MS)) continue;
      p.owed = 0;
      this.sendState(p, 'sync');
    }
  }

  private hostTick() {
    const now = Date.now();
    this.payOwed();
    for (const p of [...this.peers.values()]) {
      if (now - p.heard > SILENT_MS) {
        this.peers.delete(p.id);
        this.publishPlayers();
        this.dropDriver(p.slot);
        this.events.status?.(`${p.name} lost connection.`, false);
      } else this.sendTo(p.id, { t: 'ping', at: now }, true);
    }
    if (this.peers.size && this.game.atRest()) {
      // the clock steps so far go first: a guest compares the fingerprint with its game as it arrives, so it must
      // have played everything the host had (a clock event in steps not yet sent made a false difference)
      this.flushTicks();
      const h = this.game.hash();
      // sent when it changes too, not only on a new command: at rest between a moment's delays (asleep in the bunk,
      // waiting to wake) the state still moves, and a guest compared it with a fingerprint from before
      if (this.lastHashSent.seq !== this.seq || this.lastHashSent.h !== h || now - this.lastHashSent.at > HASH_REPEAT_MS) {
        this.lastHashSent = { seq: this.seq, at: now, h };
        for (const p of this.peers.values()) this.sendTo(p.id, { t: 'hash', seq: this.seq, h }, true);
      }
    }
  }

  private takeControl(c: Control) {
    this.mode = c.mode; this.driverSlot = c.driver;
    this.events.control?.({ mode: c.mode, driver: c.driver });
  }

  private guestTick() {
    const now = Date.now();
    if (this.joined) {
      if (now - this.hostHeard > SILENT_MS) { this.end('Lost the connection to the host.'); return; }
      // still alive: the host hears from us at least every couple of seconds
      if (now - this.lastCursorSent > PING_MS) { this.lastCursorSent = now; this.sendTo(this.hostId!, { t: 'ping', at: now }, true); }
      const hh = this.hostHash;
      // a guest at rest that differs has drifted. A fingerprint is the host's state at its point in the stream: it is only good while nothing of the host's that
      // changes the game has come since (a beat or a clock event moves the game past it: comparing then asked for
      // states mid-moment, and taking one dropped the moment's timed work), and once this game has drawn it all
      const fresh = !!hh && hh.n === this.streamN;
      // stuck: the host has said for a while that it is at rest on this command and nothing has come since, yet this
      // game is still busy (it waits for a beat it will never get). A beat after the last fingerprint is the host's
      // own delay running at last (Preacher's pipe goes quiet 20 s on): the next fingerprint says where it is now
      const stuck = fresh && hh!.at - hh!.since >= HASH_REPEAT_MS && now - hh!.at <= HASH_MS + CHECK_MS && this.lastApplied < hh!.since;
      const current = fresh && now - this.streamAt > SETTLE_MS;
      if (hh && hh.seq === this.seq && now - this.lastApplied > 1500 && ((current && this.game.atRest()) || stuck) && this.game.hash() !== hh.h) this.askSync(stuck && !(current && this.game.atRest()) ? 'still busy long after the host came to rest' : 'a different state at rest');
    }
  }
}
