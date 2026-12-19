import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { PROTOCOL_VERSION, encode, parse, type Cmd, type Control, type Mode, type Msg, type Player, type Stamp } from './protocol';
import { CoopSession, ECHO_MS, SUGGEST_MS, type GameHooks, type SessionEvents, type Suggestion } from './session';
import { adventureHash } from './stateHash';
import type { Transport } from './transport';

// ── an in-memory network ────────────────────────────────────────────────────

interface Wire { from: string; to: string; data: string; reliable: boolean }

class Bus {
  /** true: a send is delivered before send() returns; false: queued until flush(). */
  sync = false;
  queue: Wire[] = [];
  log: Wire[] = [];
  drop: ((w: Wire) => boolean) | null = null;
  private ends = new Map<string, FakeTransport>();
  end(id: string): FakeTransport { const t = new FakeTransport(this, id); this.ends.set(id, t); return t; }
  post(w: Wire) {
    this.log.push(w);
    if (this.drop?.(w)) return;
    if (this.sync) this.deliver(w); else this.queue.push(w);
  }
  deliver(w: Wire) { this.ends.get(w.to)?.hear(w.from, w.data); }
  flush() {
    for (let n = 0; this.queue.length; n++) {
      if (n > 10000) throw new Error('message storm');
      this.deliver(this.queue.shift()!);
    }
  }
  /** Messages of type `t` (parsed), optionally only those to `to`. */
  sent(t: Msg['t'], to?: string): Msg[] {
    return this.log.filter((w) => !to || w.to === to).map((w) => parse(w.data)).filter((m): m is Msg => !!m && m.t === t);
  }
  /** A raw message from `from` to `to`, as an untrusted peer would send it. */
  inject(from: string, to: string, m: Msg | Record<string, unknown>, reliable = true) {
    this.post({ from, to, data: JSON.stringify(m), reliable });
  }
}

class FakeTransport implements Transport {
  private listeners = new Set<(from: string, data: string) => void>();
  closed = false;
  constructor(private bus: Bus, readonly selfId: string) {}
  send(to: string, data: string, reliable: boolean) { this.bus.post({ from: this.selfId, to, data, reliable }); }
  onMessage(cb: (from: string, data: string) => void) { this.listeners.add(cb); return () => { this.listeners.delete(cb); }; }
  hear(from: string, data: string) { for (const l of [...this.listeners]) l(from, data); }
  close() { this.closed = true; this.listeners.clear(); }
  get listening() { return this.listeners.size; }
}

// ── a tiny game: its state is the list of commands it has played ─────────────

const ADVENTURE = 'test-adventure';
const ADVENTURE_HASH = adventureHash({ id: ADVENTURE, v: 1 });

class FakeGame implements GameHooks {
  adventureId = ADVENTURE;
  adventureHash = ADVENTURE_HASH;
  log: string[] = [];
  applied: { cmd: Cmd; slot: number }[] = [];
  validated: Cmd[] = [];
  allow: (cmd: Cmd) => boolean = () => true;
  rng: number | null = 42;
  restores = 0;
  restoreOk = true;
  rest = true;
  validate(cmd: Cmd) { this.validated.push(cmd); return this.allow(cmd); }
  apply(cmd: Cmd, slot: number, _seq?: number, st?: Stamp) { this.applied.push({ cmd, slot }); this.stamps.push(st); this.log.push(`${slot}:${JSON.stringify(cmd)}`); }
  snapshot() { return { snap: { log: [...this.log] }, rng: this.rng }; }
  restore(snap: unknown, rng: number | null) {
    if (!this.restoreOk) return false;
    this.log = [...(snap as { log: string[] }).log];
    this.rng = rng;
    this.restores++;
    return true;
  }
  atRest() { return this.rest; }
  idle?: () => boolean;
  hash() { return adventureHash(this.log); }
  // the host keeps time: what this game was told, in order with its commands
  stampWith: Stamp | undefined = undefined;
  stamps: (Stamp | undefined)[] = [];
  stamp() { return this.stampWith; }
  beats: string[] = [];
  beat(id: string, v: number) { this.beats.push(`${id}:${v}`); this.log.push(`beat ${id}:${v}`); return true; }
  froms: (number | undefined)[] = [];
  clock(steps: number[], from?: number) { this.froms.push(from); this.log.push(`tick ${steps.join(',')}`); }
  clockNow?: () => number;
}

class Recorder implements SessionEvents {
  playerLists: Player[][] = [];
  cursors: { slot: number; x: number; y: number; verb: string; item?: string }[] = [];
  statuses: { text: string; ok: boolean }[] = [];
  endedWith: string[] = [];
  players(p: Player[]) { this.playerLists.push(p); }
  cursor(slot: number, x: number, y: number, verb: string, item?: string, _obj?: string, _key?: number, cs?: string) { this.cursors.push({ slot, x, y, verb, ...(item ? { item } : {}), ...(cs ? { cs } : {}) }); }
  status(text: string, ok: boolean) { this.statuses.push({ text, ok }); }
  ended(reason: string) { this.endedWith.push(reason); }
  startedWith: boolean[] = [];
  started(late: boolean) { this.startedWith.push(late); }
  controls: Control[] = [];
  control(c: Control) { this.controls.push(c); }
  suggestions: Suggestion[] = [];
  suggestion(sg: Suggestion) { this.suggestions.push(sg); }
  askedBy: number[] = [];
  asks(slot: number) { this.askedBy.push(slot); }
}

interface End { id: string; t: FakeTransport; game: FakeGame; ev: Recorder; s: CoopSession }

/** The tests before driver mode test everyone's clicks playing: free mode, unless a test asks for the driver. */
function hostOn(bus: Bus, id = 'H', mode: Mode = 'free'): End {
  const t = bus.end(id), game = new FakeGame(), ev = new Recorder();
  return { id, t, game, ev, s: new CoopSession(t, game, ev, { role: 'host', name: 'Ann', mode }) };
}
function guestOn(bus: Bus, id: string, hostId = 'H', tweak?: (g: FakeGame) => void): End {
  const t = bus.end(id), game = new FakeGame(), ev = new Recorder();
  tweak?.(game);
  return { id, t, game, ev, s: new CoopSession(t, game, ev, { role: 'guest', name: `Guest ${id}`, hostId }) };
}

/** Let time pass in small steps, delivering everything sent at each step. */
function advance(bus: Bus, ms: number, step = 100) {
  for (let t = 0; t < ms; t += step) { vi.advanceTimersByTime(step); bus.flush(); }
}

const CLICK: Cmd = { k: 'click', obj: 'door', verb: 'hand' };
const LOOK: Cmd = { k: 'click', obj: 'lamp', verb: 'look' };

beforeEach(() => { vi.useFakeTimers(); vi.setSystemTime(new Date('2026-12-13T12:00:00Z')); });
afterEach(() => { vi.clearAllTimers(); vi.useRealTimers(); });

// ── tests ───────────────────────────────────────────────────────────────────

describe('CoopSession: joining', () => {
  it('a guest joins a host and takes its state, seed and command number', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    h.s.request(LOOK); h.s.request(CLICK);          // the host plays alone first
    h.game.rng = 999;
    const g = guestOn(bus, 'G1');
    expect(g.s.isJoined).toBe(false);
    bus.flush();
    expect(g.s.isJoined).toBe(true);
    expect(g.s.slot).toBe(1);
    expect(g.s.commandNumber).toBe(2);
    expect(g.game.log).toEqual(h.game.log);
    expect(g.game.rng).toBe(999);
    expect(g.game.applied).toEqual([]);              // it took the state, it didn't replay the clicks
    expect(h.s.playerList.map((p) => [p.id, p.slot])).toEqual([['H', 0], ['G1', 1]]);
    expect(g.s.playerList).toEqual(h.s.playerList);
    expect(g.ev.playerLists.at(-1)).toEqual(h.s.playerList);
    const welcome = bus.sent('welcome', 'G1');
    expect(welcome).toHaveLength(1);
    expect(welcome[0]).toMatchObject({ v: PROTOCOL_VERSION, you: 1, seq: 2 });
  });

  it('a guest does nothing before it has joined', () => {
    const bus = new Bus();
    hostOn(bus);
    const g = guestOn(bus, 'G1');
    g.s.request(CLICK);
    g.s.cursor(1, 2, 'look');
    expect(bus.sent('req')).toHaveLength(0);
    expect(bus.sent('cursor')).toHaveLength(0);
  });

  it('a guest knocks again until the host answers, and gives up after 15 s', () => {
    const bus = new Bus();
    bus.drop = () => true;                           // nobody hears anything
    const g = guestOn(bus, 'G1');
    advance(bus, 5000);
    expect(bus.sent('hello').length).toBeGreaterThanOrEqual(5);
    expect(g.ev.endedWith).toEqual([]);
    advance(bus, 11000);
    expect(g.ev.endedWith).toEqual(['The host did not answer.']);
    expect(vi.getTimerCount()).toBe(0);
  });

  it('a lost welcome is sent again when the guest knocks again', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    let dropped = 0;
    bus.drop = (w) => { const m = parse(w.data); if (m?.t === 'welcome' && !dropped) { dropped++; return true; } return false; };
    const g = guestOn(bus, 'G1');
    bus.flush();
    expect(g.s.isJoined).toBe(false);
    advance(bus, 3000);
    expect(g.s.isJoined).toBe(true);
    expect(h.s.playerList).toHaveLength(2);           // still one guest, not two
  });

  it('a guest seated again (its bye and new hello crossed another join) takes the seat the host gave it last', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    const first = guestOn(bus, 'G1');
    first.s.close();                                  // a remount: hello, bye …
    guestOn(bus, 'G2');                               // … another player knocks in between …
    const game = new FakeGame(), ev = new Recorder();
    const again = new CoopSession(first.t, game, ev, { role: 'guest', name: 'Guest G1', hostId: 'H' });   // … and hello again
    bus.flush();
    const hostSays = h.s.playerList.find((p) => p.id === 'G1')!.slot;
    expect(again.isJoined).toBe(true);
    expect(again.slot).toBe(hostSays);
    expect(again.playerList).toEqual(h.s.playerList);
    expect(new Set(h.s.playerList.map((p) => p.slot)).size).toBe(3);
  });

  it('a guest constructed without a host throws', () => {
    const bus = new Bus();
    expect(() => new CoopSession(bus.end('G'), new FakeGame(), {}, { role: 'guest', name: 'x' })).toThrow();
  });

  it('the fifth player is refused (four at most), slots 1-3 go to the first three guests', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    const gs = ['G1', 'G2', 'G3'].map((id) => guestOn(bus, id));
    bus.flush();
    expect(gs.map((g) => g.s.slot)).toEqual([1, 2, 3]);
    const fifth = guestOn(bus, 'G4');
    bus.flush();
    expect(fifth.s.isJoined).toBe(false);
    expect(fifth.ev.endedWith).toHaveLength(1);
    expect(fifth.ev.endedWith[0]).toMatch(/full/);
    expect(h.s.playerList).toHaveLength(4);
    // a slot freed by a guest who leaves goes to the next one
    gs[1].s.close();
    bus.flush();
    const late = guestOn(bus, 'G5');
    bus.flush();
    expect(late.s.slot).toBe(2);
  });

  it('a guest with a different adventure (hash or id) is refused', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    const g1 = guestOn(bus, 'G1', 'H', (g) => { g.adventureHash = 'other'; });
    const g2 = guestOn(bus, 'G2', 'H', (g) => { g.adventureId = 'another-game'; });
    bus.flush();
    for (const g of [g1, g2]) {
      expect(g.s.isJoined).toBe(false);
      expect(g.ev.endedWith).toEqual(['You have a different version of this adventure.']);
    }
    expect(h.s.playerList).toHaveLength(1);
    expect(bus.sent('welcome')).toHaveLength(0);
  });

  it('a hello with another protocol version is refused by the host', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    bus.inject('R', 'H', { t: 'hello', v: PROTOCOL_VERSION + 1, name: 'R', adventure: ADVENTURE, hash: ADVENTURE_HASH });
    bus.flush();
    expect(bus.sent('refuse', 'R')[0]).toMatchObject({ reason: expect.stringMatching(/versions/) });
    expect(h.s.playerList).toHaveLength(1);
  });

  it('a guest leaves a host whose welcome has another protocol version', () => {
    const bus = new Bus();
    const g = guestOn(bus, 'G1');
    bus.queue = [];                                 // nobody is listening as H; we answer by hand
    bus.inject('H', 'G1', { t: 'welcome', v: PROTOCOL_VERSION + 1, you: 1, players: [{ id: 'H', name: 'H', slot: 0 }], seq: 0, snap: { log: [] }, rng: null, started: true, ctl: { mode: 'driver', driver: 0 } });
    bus.flush();
    expect(g.s.isJoined).toBe(false);
    expect(g.ev.endedWith[0]).toMatch(/versions/);
    expect(g.game.restores).toBe(0);
  });

  it("a guest leaves when the host's state doesn't fit", () => {
    const bus = new Bus();
    hostOn(bus);
    const g = guestOn(bus, 'G1', 'H', (gm) => { gm.restoreOk = false; });
    bus.flush();
    expect(g.s.isJoined).toBe(false);
    expect(g.ev.endedWith).toEqual(["The host's game didn't fit this adventure."]);
    expect(vi.getTimerCount()).toBe(1);             // only the host's tick is left
  });

  it('with a transport that delivers at once, a refused guest leaves no timers running', () => {
    const bus = new Bus();
    bus.sync = true;
    const h = hostOn(bus);
    const before = vi.getTimerCount();
    const g = guestOn(bus, 'G1', 'H', (gm) => { gm.adventureHash = 'other'; });
    expect(g.ev.endedWith).toHaveLength(1);
    expect(vi.getTimerCount()).toBe(before);
    h.s.close();
  });

  it('with a transport that delivers at once, the last status a joined guest shows is "Joined."', () => {
    const bus = new Bus();
    bus.sync = true;
    hostOn(bus);
    const g = guestOn(bus, 'G1');
    expect(g.s.isJoined).toBe(true);
    expect(g.ev.statuses.at(-1)).toEqual({ text: 'Joined.', ok: true });
  });
});

describe('CoopSession: commands', () => {
  function threeOf() {
    const bus = new Bus();
    const h = hostOn(bus);
    const g1 = guestOn(bus, 'G1');
    const g2 = guestOn(bus, 'G2');
    bus.flush();
    return { bus, h, g1, g2 };
  }

  it('a guest request is checked by the host and played everywhere as one numbered command', () => {
    const { bus, h, g1, g2 } = threeOf();
    g1.s.request(CLICK);
    bus.flush();
    expect(h.game.validated).toEqual([CLICK]);
    expect(g1.game.validated).toEqual([]);           // only the host checks
    for (const e of [h, g1, g2]) {
      expect(e.game.applied).toEqual([{ cmd: CLICK, slot: 1 }]);
      expect(e.s.commandNumber).toBe(1);
    }
    expect(bus.sent('cmd').map((m) => (m as { seq: number }).seq)).toEqual([1, 1]);
  });

  it('the host plays its own click at once and sends it to every guest', () => {
    const { bus, h, g1, g2 } = threeOf();
    h.s.request(LOOK);
    expect(h.game.applied).toEqual([{ cmd: LOOK, slot: 0 }]);
    bus.flush();
    expect(g1.game.applied).toEqual([{ cmd: LOOK, slot: 0 }]);
    expect(g2.game.applied).toEqual([{ cmd: LOOK, slot: 0 }]);
  });

  it('commands play in the same order on every game', () => {
    const { bus, h, g1, g2 } = threeOf();
    g2.s.request(LOOK); h.s.request(CLICK); g1.s.request({ k: 'back' });
    bus.flush();
    expect(g1.game.log).toEqual(h.game.log);
    expect(g2.game.log).toEqual(h.game.log);
    expect(h.game.log).toHaveLength(3);
  });

  it('a request the host refuses is played nowhere', () => {
    const { bus, h, g1, g2 } = threeOf();
    h.game.allow = (c) => c.k !== 'click' || c.obj !== 'door';
    g1.s.request(CLICK);
    h.s.request(CLICK);
    bus.flush();
    expect(h.game.validated).toHaveLength(2);
    for (const e of [h, g1, g2]) expect(e.game.applied).toEqual([]);
    expect(bus.sent('cmd')).toHaveLength(0);
    expect(h.s.commandNumber).toBe(0);
  });

  it('a guest ignores commands, states and hashes from anyone but its host', () => {
    const { bus, g1, g2 } = threeOf();
    const before = g1.game.restores;
    for (const from of ['G2', 'X']) {
      bus.inject(from, 'G1', { t: 'cmd', seq: 1, by: 0, cmd: CLICK });
      bus.inject(from, 'G1', { t: 'sync', seq: 9, snap: { log: ['evil'] }, rng: 1 });
      bus.inject(from, 'G1', { t: 'bye' });
      bus.inject(from, 'G1', { t: 'refuse', reason: 'go away' });
      bus.inject(from, 'G1', { t: 'players', players: [{ id: from, name: 'Evil', slot: 0 }] });
    }
    bus.flush();
    expect(g1.game.applied).toEqual([]);
    expect(g1.game.restores).toBe(before);
    expect(g1.s.commandNumber).toBe(0);
    expect(g1.ev.endedWith).toEqual([]);
    expect(g1.s.playerList.map((p) => p.id)).toEqual(['H', 'G1', 'G2']);
    expect(g2.game.applied).toEqual([]);
  });

  it('a guest drops malformed messages from its host', () => {
    const { bus, g1 } = threeOf();
    bus.post({ from: 'H', to: 'G1', data: '{"t":"cmd","seq":1,"by":0,"cmd":{"k":"rm -rf"}}', reliable: true });
    bus.post({ from: 'H', to: 'G1', data: 'garbage', reliable: true });
    bus.flush();
    expect(g1.game.applied).toEqual([]);
    expect(g1.s.isJoined).toBe(true);
  });

  it('the host ignores commands and states a guest sends it', () => {
    const { bus, h } = threeOf();
    bus.inject('G1', 'H', { t: 'cmd', seq: 1, by: 0, cmd: CLICK });
    bus.inject('G1', 'H', { t: 'sync', seq: 5, snap: { log: ['evil'] }, rng: 1 });
    bus.inject('G1', 'H', { t: 'welcome', v: 1, you: 0, players: [{ id: 'G1', name: 'x', slot: 0 }], seq: 0, snap: { log: [] }, rng: null, started: true, ctl: { mode: 'driver', driver: 0 } });
    bus.flush();
    expect(h.game.applied).toEqual([]);
    expect(h.game.restores).toBe(0);
    expect(h.s.commandNumber).toBe(0);
  });

  it('a peer that has not joined cannot send requests or cursors', () => {
    const { bus, h, g1 } = threeOf();
    bus.inject('R', 'H', { t: 'req', cmd: CLICK });
    bus.inject('R', 'H', { t: 'cursor', x: 1, y: 2, verb: 'look' });
    bus.inject('R', 'H', { t: 'needsync', seq: 0 });
    bus.flush();
    expect(h.game.validated).toEqual([]);
    expect(h.game.applied).toEqual([]);
    expect(h.ev.cursors).toEqual([]);
    expect(bus.sent('cursor', 'G1')).toHaveLength(0);
    expect(bus.sent('sync', 'R')).toHaveLength(0);
    expect(g1.game.applied).toEqual([]);
  });

  it('a duplicate or old command is not played twice', () => {
    const { bus, h, g1 } = threeOf();
    h.s.request(CLICK);
    bus.flush();
    bus.inject('H', 'G1', { t: 'cmd', seq: 1, by: 0, cmd: CLICK });
    bus.flush();
    expect(g1.game.applied).toHaveLength(1);
  });

  it('a guest that misses a command asks for the whole state and catches up', () => {
    const { bus, h, g1, g2 } = threeOf();
    advance(bus, 2100);                              // past the host's 2 s between states to one guest
    let lost = false;
    bus.drop = (w) => { if (!lost && w.to === 'G1' && parse(w.data)?.t === 'cmd') { lost = true; return true; } return false; };
    h.s.request(CLICK);                              // seq 1: lost on its way to G1
    h.s.request(LOOK);                               // seq 2: G1 sees a gap
    bus.flush();
    expect(g1.game.applied).toEqual([]);
    expect(bus.sent('needsync', 'H')).toEqual([{ t: 'needsync', seq: 0 }]);
    expect(g1.s.commandNumber).toBe(2);
    expect(g1.game.log).toEqual(h.game.log);
    expect(g2.game.log).toEqual(h.game.log);
  });

  it('rate-limits requests to 20 a second per player', () => {
    const { bus, h } = threeOf();
    for (let i = 0; i < 25; i++) bus.inject('G1', 'H', { t: 'req', cmd: { k: 'choose', i } });
    bus.flush();
    expect(h.game.applied).toHaveLength(20);
    expect(h.game.validated).toHaveLength(20);       // the rest never reach the game
    // another player has their own allowance
    for (let i = 0; i < 5; i++) bus.inject('G2', 'H', { t: 'req', cmd: { k: 'choose', i } });
    bus.flush();
    expect(h.game.applied).toHaveLength(25);
    vi.advanceTimersByTime(1001);
    bus.inject('G1', 'H', { t: 'req', cmd: { k: 'skip' } });
    bus.flush();
    expect(h.game.applied).toHaveLength(26);
  });
});

describe('CoopSession: cursors', () => {
  it('a guest cursor reaches the host and the other guests, with its sender\'s own slot', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    const g1 = guestOn(bus, 'G1');
    const g2 = guestOn(bus, 'G2');
    bus.flush();
    g1.s.cursor(100.4, 200.6, 'hand', 'key');
    bus.flush();
    expect(h.ev.cursors).toEqual([{ slot: 1, x: 100, y: 201, verb: 'hand', item: 'key' }]);
    expect(g2.ev.cursors).toEqual([{ slot: 1, x: 100, y: 201, verb: 'hand', item: 'key' }]);
    expect(g1.ev.cursors).toEqual([]);
    expect(bus.log.filter((w) => parse(w.data)?.t === 'cursor').every((w) => !w.reliable)).toBe(true);
    // a slot a guest claims is replaced by its real one
    bus.inject('G2', 'H', { t: 'cursor', x: 5, y: 5, verb: 'look', slot: 0 }, false);
    bus.flush();
    expect(h.ev.cursors.at(-1)).toMatchObject({ slot: 2 });
    expect(g1.ev.cursors.at(-1)).toMatchObject({ slot: 2 });
  });

  it('a cursor carries the set its player wears to everyone, and nothing that isn\'t in the catalog', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    const g1 = guestOn(bus, 'G1');
    const g2 = guestOn(bus, 'G2');
    bus.flush();
    g1.s.cursor(10, 10, 'look', undefined, undefined, undefined, 'moonsilver');
    bus.flush();
    expect(h.ev.cursors.at(-1)).toMatchObject({ slot: 1, cs: 'moonsilver' });
    expect(g2.ev.cursors.at(-1)).toMatchObject({ slot: 1, cs: 'moonsilver' });
    vi.advanceTimersByTime(70);
    h.s.cursor(20, 20, 'hand', undefined, undefined, undefined, 'moonsilver');
    bus.flush();
    expect(g1.ev.cursors.at(-1)).toMatchObject({ slot: 0, cs: 'moonsilver' });
    // the default and unknown sets are never sent; a peer naming one is drawn as the default
    vi.advanceTimersByTime(70);
    g1.s.cursor(11, 11, 'look', undefined, undefined, undefined, 'classic');
    bus.flush();
    expect(h.ev.cursors.at(-1)).not.toHaveProperty('cs');
    bus.inject('G2', 'H', { t: 'cursor', x: 5, y: 5, verb: 'look', cs: 'golden-hacks' }, false);
    bus.flush();
    expect(h.ev.cursors.at(-1)).toMatchObject({ slot: 2 });
    expect(h.ev.cursors.at(-1)).not.toHaveProperty('cs');
    expect(g1.ev.cursors.at(-1)).not.toHaveProperty('cs');
  });

  it('a player\'s own cursor is sent at most ~15 times a second', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    guestOn(bus, 'G1');
    bus.flush();
    for (let i = 0; i < 10; i++) h.s.cursor(i, i, 'look');
    expect(bus.sent('cursor', 'G1')).toHaveLength(1);
    vi.advanceTimersByTime(70);
    h.s.cursor(1, 1, 'look');
    expect(bus.sent('cursor', 'G1')).toHaveLength(2);
  });

  it('the host relays at most 30 cursors a second from one guest', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    guestOn(bus, 'G1');
    guestOn(bus, 'G2');
    bus.flush();
    for (let i = 0; i < 40; i++) bus.inject('G1', 'H', { t: 'cursor', x: i, y: i, verb: 'look' }, false);
    bus.flush();
    expect(h.ev.cursors).toHaveLength(30);
    expect(bus.sent('cursor', 'G2')).toHaveLength(30);
  });
});

describe('CoopSession: drift healing', () => {
  it('equal games send no state requests', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    guestOn(bus, 'G1');
    bus.flush();
    h.s.request(CLICK);
    advance(bus, 8000);
    expect(bus.sent('hash', 'G1').length).toBeGreaterThan(0);
    expect(bus.sent('needsync')).toHaveLength(0);
    expect(bus.sent('sync')).toHaveLength(0);
  });

  it('a guest whose game drifted asks for the host state and takes it', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    const g = guestOn(bus, 'G1');
    bus.flush();
    h.s.request(CLICK);
    bus.flush();
    g.game.log.push('a timing difference');          // the guest's game drifts
    expect(g.game.hash()).not.toBe(h.game.hash());
    const restores = g.game.restores;
    advance(bus, 6000);
    expect(bus.sent('hash', 'G1').length).toBeGreaterThan(0);
    expect(bus.sent('needsync', 'H').length).toBeGreaterThanOrEqual(1);
    expect(bus.sent('sync', 'G1').length).toBeGreaterThanOrEqual(1);
    expect(g.game.restores).toBeGreaterThan(restores);
    expect(g.game.hash()).toBe(h.game.hash());
    // and once healed it stays quiet
    const asked = bus.sent('needsync').length;
    advance(bus, 8000);
    expect(bus.sent('needsync').length).toBe(asked);
  });

  it('no state check while a game is busy (not at rest)', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    const g = guestOn(bus, 'G1');
    bus.flush();
    g.game.log.push('drift');
    g.game.rest = false;
    advance(bus, 6000);
    expect(bus.sent('needsync')).toHaveLength(0);
    h.game.rest = false;
    g.game.rest = true;
    const hashes = bus.sent('hash').length;
    advance(bus, 6000);
    expect(bus.sent('hash').length).toBe(hashes);    // the host sends no fingerprint while it is busy
  });

  it('a guest still busy long after the host came to rest on the same command is stuck: it takes the state', () => {
    // the guest waits for a beat it will never get (its timed work was named differently): it never comes to
    // rest, so the at-rest check alone would leave the two games apart for good
    const bus = new Bus();
    const h = hostOn(bus);
    const g = guestOn(bus, 'G1');
    bus.flush();
    g.game.log.push('a held delay that never runs');
    g.game.rest = false;
    advance(bus, 5000);
    expect(bus.sent('needsync')).toHaveLength(0);    // busy, not yet stuck
    advance(bus, 4000);
    expect(bus.sent('needsync', 'H')).toHaveLength(1);
    expect(g.game.hash()).toBe(h.game.hash());
  });

  it("a guest waiting out the host's long delay is not stuck when the delay's beat comes after the last fingerprint", () => {
    // Preacher's pipe: the host rests 20 s with its delay held, sending the same fingerprint; then the delay runs and
    // its beat reaches the guest just before the guest's check. The old fingerprint is stale, not proof of drift
    const bus = new Bus();
    const h = hostOn(bus);
    const g = guestOn(bus, 'G1');
    bus.flush();
    h.s.request(CLICK);
    g.game.rest = false;                             // the guest holds the same delay
    advance(bus, 7500);                              // the host has said for 6 s that it rests on this command
    h.game.log.push('beat quiet:0'); h.s.beat('quiet');
    bus.flush();
    g.game.rest = true;
    vi.advanceTimersByTime(260);                     // the guest's check, before the host's next fingerprint
    expect(bus.sent('needsync')).toHaveLength(0);
    advance(bus, 6000);
    expect(bus.sent('needsync')).toHaveLength(0);
    expect(g.game.hash()).toBe(h.game.hash());
  });

  it('a guest busy with the host (a clock event both are playing out) is not stuck, however long it takes', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    const g = guestOn(bus, 'G1');
    advance(bus, 2000);                              // the host has said once that it is at rest
    h.game.log.push('the yard call'); g.game.log.push('the yard call, a beat behind');
    h.game.rest = false; g.game.rest = false;        // then both are busy with the same long moment
    advance(bus, 30000);
    expect(bus.sent('needsync')).toHaveLength(0);
  });

  it("a moment's beat after the host's fingerprint is no drift: the guest compares a fingerprint as it arrives", () => {
    // asleep in the bunk: the host comes to rest between the sleep's delays and sends its fingerprint, then its next
    // delay runs (his eyes shut) and reaches the guest too. The guest used to compare its newer game with the older
    // fingerprint, ask for a state mid-moment and, taking it, lose the wake-up still to come
    const bus = new Bus();
    const h = hostOn(bus);
    const g = guestOn(bus, 'G1');
    bus.flush();
    h.s.request(CLICK);
    advance(bus, 2000);                              // the fingerprint at rest
    expect(bus.sent('hash', 'G1').length).toBeGreaterThan(0);
    h.game.log.push('beat eyes:0'); h.s.beat('eyes');
    bus.flush();
    expect(g.game.hash()).toBe(h.game.hash());
    advance(bus, 600);
    expect(bus.sent('needsync')).toHaveLength(0);
    advance(bus, 6000);
    expect(bus.sent('needsync')).toHaveLength(0);
  });

  it('the host sends its fingerprint again as soon as its state changes at rest, not only on a new command', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    guestOn(bus, 'G1');
    bus.flush();
    h.s.request(CLICK);
    advance(bus, 2000);
    const before = bus.sent('hash', 'G1').length;
    h.game.log.push('a delay ran');                 // no beat sent: the guest now differs
    advance(bus, 1600);
    const hs = bus.sent('hash', 'G1') as Extract<Msg, { t: 'hash' }>[];
    expect(hs.length).toBe(before + 1);
    expect(hs[hs.length - 1].h).toBe(h.game.hash());
    advance(bus, 3000);
    expect(bus.sent('sync', 'G1').length).toBeGreaterThanOrEqual(1);
  });

  it("the clock steps so far go out before a fingerprint, so the guest has played them when it compares", () => {
    const bus = new Bus();
    const h = hostOn(bus);
    guestOn(bus, 'G1');
    bus.flush();
    advance(bus, 1300);
    h.s.clockStep(0.05);
    h.game.log.push('tick 0.05');                    // a clock step the host played (a clock event in it, say)
    vi.advanceTimersByTime(250);                     // the fingerprint goes before the tick timer would
    bus.flush();
    const kinds = bus.log.filter((w) => w.to === 'G1').map((w) => parse(w.data)?.t).filter((t) => t === 'tick' || t === 'hash');
    expect(kinds.indexOf('tick')).toBeGreaterThanOrEqual(0);
    expect(kinds.indexOf('tick')).toBeLessThan(kinds.lastIndexOf('hash'));
    advance(bus, 3000);
    expect(bus.sent('needsync')).toHaveLength(0);
  });

  it('a state a guest asks for waits until the host has no timed work left (at most 8 s)', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    let idle = false;
    h.game.idle = () => idle;
    guestOn(bus, 'G1');
    bus.flush();
    vi.advanceTimersByTime(2100);
    bus.inject('G1', 'H', { t: 'needsync', seq: 0 });
    advance(bus, 3000);
    expect(bus.sent('sync', 'G1')).toHaveLength(0);
    idle = true;
    advance(bus, 600);
    expect(bus.sent('sync', 'G1')).toHaveLength(1);
    idle = false;
    vi.advanceTimersByTime(2100);
    bus.inject('G1', 'H', { t: 'needsync', seq: 0 });
    advance(bus, 7000);
    expect(bus.sent('sync', 'G1')).toHaveLength(1);
    advance(bus, 1600);
    expect(bus.sent('sync', 'G1')).toHaveLength(2);   // held too long: sent anyway
  });

  it("a guest given a beat it doesn't have (it took a state mid-moment) asks for the state", () => {
    const bus = new Bus();
    const h = hostOn(bus);
    guestOn(bus, 'G1', 'H', (g) => { g.beat = () => false; });
    bus.flush();
    vi.advanceTimersByTime(3100);
    h.s.beat('wake');
    bus.flush();
    expect(bus.sent('needsync', 'H')).toHaveLength(1);
  });

  it('a guest compares only once it has drawn what the host sent; idle clock steps never hold the check back', () => {
    // the player draws a beat's walk or pose a moment after the engine runs it: right then the two only seem apart
    const bus = new Bus();
    const h = hostOn(bus);
    let quietClock = true;
    const g = guestOn(bus, 'G1', 'H', (x) => { x.clock = function (steps: number[]) { if (!quietClock) this.log.push(`tick ${steps.join(',')}`); return quietClock ? false : undefined; }; });
    bus.flush();
    h.s.request(CLICK);
    advance(bus, 2000);
    g.game.log.push('drift');                        // a real difference
    for (let i = 0; i < 40; i++) { h.s.clockStep(0.1); advance(bus, 100); }   // the clock runs on, changing nothing
    expect(bus.sent('needsync', 'H').length).toBeGreaterThanOrEqual(1);
    expect(g.game.hash()).toBe(h.game.hash());
    quietClock = false;
  });

  it('the host answers state requests at most every 2 s per guest', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    guestOn(bus, 'G1');
    bus.flush();
    bus.inject('G1', 'H', { t: 'needsync', seq: 0 });
    bus.flush();
    expect(bus.sent('sync', 'G1')).toHaveLength(0);  // the welcome was just sent
    vi.advanceTimersByTime(2100);
    bus.inject('G1', 'H', { t: 'needsync', seq: 0 });
    bus.inject('G1', 'H', { t: 'needsync', seq: 0 });
    bus.flush();
    expect(bus.sent('sync', 'G1')).toHaveLength(1);
    expect(h.s.playerList).toHaveLength(2);
  });

  it('resyncAll sends every guest the host state', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    const g1 = guestOn(bus, 'G1');
    const g2 = guestOn(bus, 'G2');
    bus.flush();
    h.game.log = ['after an undo'];
    h.s.resyncAll();
    bus.flush();
    expect(g1.game.log).toEqual(['after an undo']);
    expect(g2.game.log).toEqual(['after an undo']);
  });

  it('a guest ignores a state older than its command number', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    const g = guestOn(bus, 'G1');
    bus.flush();
    h.s.request(CLICK); h.s.request(LOOK);
    bus.flush();
    const restores = g.game.restores;
    bus.inject('H', 'G1', { t: 'sync', seq: 1, snap: { log: [] }, rng: null });
    bus.flush();
    expect(g.game.restores).toBe(restores);
    expect(g.game.log).toHaveLength(2);
  });
});

describe('CoopSession: leaving', () => {
  it('the host closing says bye to every guest and stops its timers', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    const g1 = guestOn(bus, 'G1');
    const g2 = guestOn(bus, 'G2');
    bus.flush();
    expect(vi.getTimerCount()).toBeGreaterThan(0);
    h.s.close();
    expect(bus.sent('bye').map(() => 1)).toHaveLength(2);
    expect(h.t.listening).toBe(0);
    bus.flush();
    for (const g of [g1, g2]) {
      expect(g.ev.endedWith).toEqual(['The host ended the game.']);
      expect(g.t.listening).toBe(0);
    }
    expect(vi.getTimerCount()).toBe(0);
    // closed sessions do nothing
    h.s.request(CLICK); h.s.close();
    expect(h.game.applied).toEqual([]);
    expect(bus.sent('bye')).toHaveLength(2);
  });

  it('a guest closing says bye and the host lets it go', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    const g1 = guestOn(bus, 'G1');
    const g2 = guestOn(bus, 'G2');
    bus.flush();
    g1.s.close();
    expect(bus.sent('bye', 'H')).toHaveLength(1);
    bus.flush();
    expect(h.s.playerList.map((p) => p.id)).toEqual(['H', 'G2']);
    expect(g2.s.playerList.map((p) => p.id)).toEqual(['H', 'G2']);
    expect(h.ev.statuses.at(-1)?.text).toMatch(/left/);
    // its requests are no longer heard
    bus.inject('G1', 'H', { t: 'req', cmd: CLICK });
    bus.flush();
    expect(h.game.applied).toEqual([]);
  });

  it('the host drops a guest it has not heard from in 15 s', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    guestOn(bus, 'G1');
    bus.flush();
    bus.drop = (w) => w.from === 'G1';               // G1's messages stop arriving
    advance(bus, 14000, 500);
    expect(h.s.playerList).toHaveLength(2);
    advance(bus, 4000, 500);
    expect(h.s.playerList.map((p) => p.id)).toEqual(['H']);
    expect(h.ev.statuses.some((s) => /lost connection/.test(s.text) && !s.ok)).toBe(true);
  });

  it('a guest leaves when its host has been silent for 15 s', () => {
    const bus = new Bus();
    hostOn(bus);
    const g = guestOn(bus, 'G1');
    bus.flush();
    advance(bus, 5000, 500);
    expect(g.ev.endedWith).toEqual([]);              // pings keep it alive
    bus.drop = (w) => w.from === 'H';
    advance(bus, 16000, 500);
    expect(g.ev.endedWith).toEqual(['Lost the connection to the host.']);
  });
});

describe('CoopSession: nothing starts until everyone is here', () => {
  function waitingHost(bus: Bus, expect = [{ id: 'G1', name: 'Bo' }, { id: 'G2', name: 'Cy' }]): End {
    const t = bus.end('H'), game = new FakeGame(), ev = new Recorder();
    return { id: 'H', t, game, ev, s: new CoopSession(t, game, ev, { role: 'host', name: 'Ann', expect, mode: 'free' }) };
  }

  it('a host with no one to wait for starts at once', async () => {
    const bus = new Bus();
    const h = hostOn(bus);
    expect(h.s.isStarted).toBe(true);
    await Promise.resolve();
    expect(h.ev.startedWith).toEqual([false]);
  });

  it('the host starts once every expected player has joined, and tells them all', async () => {
    const bus = new Bus();
    const h = waitingHost(bus);
    await Promise.resolve();
    expect(h.s.isStarted).toBe(false);
    expect(h.ev.startedWith).toEqual([]);
    expect(h.s.waitingFor.map((e) => e.name)).toEqual(['Bo', 'Cy']);
    h.s.request(CLICK);                                   // nobody plays before the start
    expect(h.game.applied).toEqual([]);
    const g1 = guestOn(bus, 'G1');
    bus.flush();
    expect(g1.s.isJoined).toBe(true);
    expect(g1.s.isStarted).toBe(false);
    expect(h.s.waitingFor.map((e) => e.name)).toEqual(['Cy']);
    g1.s.request(LOOK);                                   // a guest's requests don't count yet either
    bus.inject('G1', 'H', { t: 'req', cmd: LOOK });       // nor one sent by hand
    bus.flush();
    expect(h.game.applied).toEqual([]);
    const g2 = guestOn(bus, 'G2');
    bus.flush();
    expect(h.s.isStarted).toBe(true);
    expect(g1.s.isStarted && g2.s.isStarted).toBe(true);
    expect(h.ev.startedWith).toEqual([false]);
    expect(g1.ev.startedWith).toEqual([false]);           // on time: they play the opening
    expect(g2.ev.startedWith).toEqual([false]);
    expect(bus.sent('start', 'G1')).toHaveLength(1);
    expect(bus.sent('start', 'G2')).toHaveLength(1);
    g1.s.request(LOOK);
    bus.flush();
    expect(h.game.applied.map((a) => a.cmd)).toEqual([LOOK]);
  });

  it('the host can start without someone, and a player who comes later joins late', () => {
    const bus = new Bus();
    const h = waitingHost(bus);
    const g1 = guestOn(bus, 'G1');
    bus.flush();
    h.s.startNow();
    bus.flush();
    expect(g1.ev.startedWith).toEqual([false]);
    expect(h.s.waitingFor).toEqual([]);
    const g2 = guestOn(bus, 'G2');
    bus.flush();
    expect(g2.s.isStarted).toBe(true);
    expect(g2.ev.startedWith).toEqual([true]);            // late: skips the opening
    expect(bus.sent('start', 'G2')).toHaveLength(0);
  });

  it('a guest cannot start the game, end the opening or a cutscene', () => {
    const bus = new Bus();
    const h = waitingHost(bus, [{ id: 'G1', name: 'Bo' }, { id: 'G2', name: 'Cy' }]);
    const g1 = guestOn(bus, 'G1');
    bus.flush();
    bus.inject('G1', 'G1', { t: 'start' });               // only the host's start counts
    bus.inject('X', 'G1', { t: 'start' });
    bus.flush();
    expect(g1.s.isStarted).toBe(false);
    h.s.startNow();
    bus.flush();
    for (const cmd of [{ k: 'introdone' }, { k: 'cutend' }] as Cmd[]) bus.inject('G1', 'H', { t: 'req', cmd });
    bus.inject('G1', 'H', { t: 'req', cmd: { k: 'intronext' } });
    bus.flush();
    expect(h.game.applied.map((a) => a.cmd.k)).toEqual(['intronext']);
    h.s.request({ k: 'cutend' });                         // the host's own counts
    bus.flush();
    expect(g1.game.applied.map((a) => a.cmd.k)).toEqual(['intronext', 'cutend']);
  });

  it('the player the host waits for is never the host itself', () => {
    const bus = new Bus();
    const h = waitingHost(bus, [{ id: 'H', name: 'Ann' }]);
    expect(h.s.isStarted).toBe(true);
  });
});

describe('encode/parse round trip of what a session sends', () => {
  it('every message a session sends parses', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    const g = guestOn(bus, 'G1');
    bus.flush();
    g.s.request(CLICK); h.s.cursor(3, 4, 'look'); g.game.log.push('x');
    advance(bus, 6000);
    h.s.close();
    for (const w of bus.log) expect(parse(w.data), w.data).not.toBeNull();
    expect(parse(encode({ t: 'bye' }))).toEqual({ t: 'bye' });
  });
});

describe('CoopSession: driver mode (the default)', () => {
  const twoGuests = () => {
    const bus = new Bus();
    const h = hostOn(bus, 'H', 'driver');
    const g1 = guestOn(bus, 'G1'), g2 = guestOn(bus, 'G2');
    bus.flush();
    return { bus, h, g1, g2 };
  };

  it('is the default, the host drives, and every player is told so on joining', () => {
    const bus = new Bus();
    const t = bus.end('H'), game = new FakeGame(), ev = new Recorder();
    const h = new CoopSession(t, game, ev, { role: 'host', name: 'Ann' });
    const g = guestOn(bus, 'G1');
    bus.flush();
    expect(h.control).toEqual({ mode: 'driver', driver: 0 });
    expect(g.s.control).toEqual({ mode: 'driver', driver: 0 });
    expect(g.ev.controls.at(-1)).toEqual({ mode: 'driver', driver: 0 });
    expect(h.canDrive).toBe(true);
    expect(g.s.canDrive).toBe(false);
  });

  it("a guest's click becomes a suggestion everyone sees, and nobody plays it", () => {
    const { bus, h, g1, g2 } = twoGuests();
    g1.s.cursor(300, 200, 'hand', undefined, 'horse');
    bus.flush();
    g1.s.request(CLICK);
    bus.flush();
    expect(h.game.applied).toEqual([]);
    expect(g1.game.applied).toEqual([]);
    expect(h.s.commandNumber).toBe(0);
    for (const e of [h, g1, g2]) expect(e.ev.suggestions).toEqual([{ id: 1, by: 1, cmd: CLICK, x: 300, y: 200 }]);
  });

  it('a click with its own point is suggested there; a walk at the spot walked to', () => {
    const { bus, h, g1 } = twoGuests();
    g1.s.request({ k: 'click', obj: 'door', verb: 'look', x: 111, y: 222 });
    bus.flush();
    advance(bus, SUGGEST_MS);
    g1.s.request({ k: 'walk', x: 500, y: 600 });
    bus.flush();
    expect(h.ev.suggestions.map((x) => [x.x, x.y])).toEqual([[111, 222], [500, 600]]);
  });

  it('one suggestion every 2 s per player: the rest are dropped, other players are not held back', () => {
    const { bus, h, g1, g2 } = twoGuests();
    for (let i = 0; i < 10; i++) g1.s.request(LOOK);
    g2.s.request(CLICK);
    bus.flush();
    expect(h.ev.suggestions.map((x) => x.by)).toEqual([1, 2]);
    advance(bus, SUGGEST_MS - 200);
    g1.s.request(LOOK); bus.flush();
    expect(h.ev.suggestions).toHaveLength(2);
    advance(bus, 300);
    g1.s.request(LOOK); bus.flush();
    expect(h.ev.suggestions).toHaveLength(3);
  });

  it('a suggestion that does not fit the game, or is not a suggestion (skip, Clear, close), goes nowhere', () => {
    const { bus, h, g1 } = twoGuests();
    h.game.allow = (c) => !(c.k === 'click' && c.obj === 'ghost');
    g1.s.request({ k: 'click', obj: 'ghost', verb: 'look' }); bus.flush();
    for (const c of [{ k: 'skip' }, { k: 'wclear' }, { k: 'wclose' }, { k: 'back' }, { k: 'closeup' }, { k: 'wsubmit', entry: [] }] as Cmd[]) {
      advance(bus, SUGGEST_MS); g1.s.request(c); bus.flush();
    }
    expect(h.ev.suggestions).toEqual([]);
    expect(h.game.applied).toEqual([]);
  });

  it("the driver's clicks play; the opening's steps play from anyone", () => {
    const { bus, h, g1, g2 } = twoGuests();
    h.s.request(CLICK); bus.flush();
    g1.s.request({ k: 'intronext' }); bus.flush();
    for (const e of [h, g1, g2]) expect(e.game.applied.map((a) => [a.cmd.k, a.slot])).toEqual([['click', 0], ['intronext', 1]]);
  });

  it('the driver passes the wheel; then only the new driver plays, and the host suggests', () => {
    const { bus, h, g1, g2 } = twoGuests();
    h.s.passTo(2); bus.flush();
    for (const e of [h, g1, g2]) expect(e.s.control).toEqual({ mode: 'driver', driver: 2 });
    expect(g2.s.canDrive).toBe(true);
    g2.s.request(CLICK); bus.flush();
    g1.s.request(LOOK); bus.flush();
    h.s.request(LOOK); bus.flush();
    expect(h.game.applied.map((a) => a.slot)).toEqual([2]);
    expect(g1.game.applied.map((a) => a.slot)).toEqual([2]);
    expect(h.ev.suggestions.map((x) => x.by)).toEqual([1, 0]);
    // the driver passes it on; a player who isn't driving can't take it
    g1.s.passTo(1); bus.flush();
    expect(h.s.control.driver).toBe(2);
    g2.s.passTo(1); bus.flush();
    expect(g1.s.control.driver).toBe(1);
    // the host can always move it (take it back from a player who has gone quiet)
    h.s.passTo(0); bus.flush();
    expect(g2.s.control.driver).toBe(0);
  });

  it('the wheel only goes to a seated player', () => {
    const { bus, h, g1 } = twoGuests();
    h.s.passTo(3); bus.flush();
    expect(g1.s.control.driver).toBe(0);
  });

  it('asking to drive reaches the driver alone, at most every 5 s', () => {
    const { bus, h, g1, g2 } = twoGuests();
    h.s.passTo(2); bus.flush();
    g1.s.askToDrive(); g1.s.askToDrive(); bus.flush();
    expect(g2.ev.askedBy).toEqual([1]);
    expect(h.ev.askedBy).toEqual([]);
    advance(bus, 5100);
    g1.s.askToDrive(); bus.flush();
    expect(g2.ev.askedBy).toEqual([1, 1]);
    g2.s.askToDrive(); bus.flush();   // the driver doesn't ask itself
    expect(g2.ev.askedBy).toEqual([1, 1]);
  });

  it('a driver who leaves gives the wheel back to the host', () => {
    const { bus, h, g1, g2 } = twoGuests();
    h.s.passTo(1); bus.flush();
    g1.s.close(); bus.flush();
    expect(h.s.control.driver).toBe(0);
    expect(g2.s.control.driver).toBe(0);
  });

  it('a driver who goes silent gives the wheel back too', () => {
    const { bus, h, g2 } = twoGuests();
    h.s.passTo(1); bus.flush();
    bus.drop = (w) => w.from === 'G1';
    advance(bus, 17000);
    expect(h.s.control.driver).toBe(0);
    expect(g2.s.control.driver).toBe(0);
  });

  it('the host switches to free mode and back; everyone follows, and back in driver mode the host drives', () => {
    const { bus, h, g1, g2 } = twoGuests();
    h.s.passTo(1); bus.flush();
    h.s.setMode('free'); bus.flush();
    expect(g2.s.control).toEqual({ mode: 'free', driver: 0 });
    expect(g2.s.canDrive).toBe(true);
    g2.s.request(CLICK); bus.flush();
    expect(h.game.applied.map((a) => a.slot)).toEqual([2]);
    h.s.setMode('driver'); bus.flush();
    expect(g1.s.control).toEqual({ mode: 'driver', driver: 0 });
  });

  it('a guest cannot change the mode, and a junk mode is ignored', () => {
    const { bus, h, g1 } = twoGuests();
    g1.s.setMode('free'); bus.flush();
    expect(h.s.control.mode).toBe('driver');
    h.s.setMode('chaos' as Mode); bus.flush();
    expect(g1.s.control.mode).toBe('driver');
  });

  it('a player who joins late is told who drives', () => {
    const { bus, h } = twoGuests();
    h.s.passTo(2); bus.flush();
    const g3 = guestOn(bus, 'G3'); bus.flush();
    expect(g3.s.control).toEqual({ mode: 'driver', driver: 2 });
  });

  it("a forged pass or suggestion from a guest is not believed (only the host's word counts)", () => {
    const { bus, h, g1, g2 } = twoGuests();
    bus.inject('G1', 'G2', { t: 'control', mode: 'driver', driver: 1 });
    bus.inject('G1', 'G2', { t: 'suggestion', id: 9, by: 0, cmd: CLICK, x: 1, y: 1 });
    bus.flush();
    expect(g2.s.control.driver).toBe(0);
    expect(g2.ev.suggestions).toEqual([]);
    expect(h.s.control.driver).toBe(0);
    void g1;
  });
});

describe('CoopSession: free mode drops the same click from another player', () => {
  const four = () => {
    const bus = new Bus();
    const h = hostOn(bus, 'H', 'free');
    const gs = ['G1', 'G2', 'G3'].map((id) => guestOn(bus, id));
    bus.flush();
    return { bus, h, gs };
  };

  it('four players click the horse at once: it plays once', () => {
    const { bus, h, gs } = four();
    h.s.request(CLICK);
    for (const g of gs) g.s.request(CLICK);
    bus.flush();
    expect(h.game.applied).toHaveLength(1);
  });

  it('after the echo window, the same click plays again (a deliberate second try)', () => {
    const { bus, h, gs } = four();
    gs[0].s.request(CLICK); bus.flush();
    advance(bus, ECHO_MS + 100);
    gs[1].s.request(CLICK); bus.flush();
    expect(h.game.applied).toHaveLength(2);
  });

  it('while its answer still plays, a late echo is dropped too (up to 6 s)', () => {
    const { bus, h, gs } = four();
    h.game.rest = false;
    gs[0].s.request(CLICK); bus.flush();
    advance(bus, 3000);
    gs[1].s.request(CLICK); bus.flush();
    expect(h.game.applied).toHaveLength(1);
    advance(bus, 3200);
    gs[2].s.request(CLICK); bus.flush();
    expect(h.game.applied).toHaveLength(2);
  });

  it('two players answering two questions in a row with the same-numbered answer: both play', () => {
    // one picks the first answer, the next question comes up, the other picks its first answer at once: that is not
    // an echo (it used to be dropped as one, and the conversation stuck on the second question)
    const { bus, h, gs } = four();
    gs[0].s.request({ k: 'choose', i: 0, q: 'formside' }); bus.flush();
    gs[1].s.request({ k: 'choose', i: 0, q: 'formwhat' }); bus.flush();
    expect(h.game.applied.map((a) => a.cmd)).toEqual([{ k: 'choose', i: 0, q: 'formside' }, { k: 'choose', i: 0, q: 'formwhat' }]);
    gs[2].s.request({ k: 'choose', i: 0, q: 'formwhat' }); bus.flush();   // the same answer to the same question
    expect(h.game.applied).toHaveLength(2);
  });

  it('the same player clicking twice, and different clicks, all play', () => {
    const { bus, h, gs } = four();
    gs[0].s.request(CLICK); gs[0].s.request(CLICK); gs[1].s.request(LOOK); bus.flush();
    expect(h.game.applied).toHaveLength(3);
  });

  it('combining the same two items in either order is the same intent; keypad keys and walks never are', () => {
    const { bus, h, gs } = four();
    gs[0].s.request({ k: 'combine', a: 'x', b: 'y' }); gs[1].s.request({ k: 'combine', a: 'y', b: 'x' });
    gs[0].s.request({ k: 'wkey', i: 1 }); gs[1].s.request({ k: 'wkey', i: 1 });
    gs[0].s.request({ k: 'walk', x: 1, y: 1 }); gs[1].s.request({ k: 'walk', x: 1, y: 1 });
    bus.flush();
    expect(h.game.applied.map((a) => a.cmd.k)).toEqual(['combine', 'wkey', 'wkey', 'walk', 'walk']);
  });
});

describe('CoopSession: the host keeps time', () => {
  function pair() {
    const bus = new Bus();
    const h = hostOn(bus);
    const g = guestOn(bus, 'G1');
    bus.flush();
    return { bus, h, g };
  }

  it("the host's clock steps reach the guest about ten times a second, in order with its commands", () => {
    const { bus, h, g } = pair();
    h.s.clockStep(0.1); h.s.clockStep(0.1);
    h.s.request(CLICK);                              // the steps so far go first
    h.s.clockStep(0.05);
    expect(g.game.log).toEqual([]);
    bus.flush();
    expect(g.game.log).toEqual(['tick 0.1,0.1', `0:${JSON.stringify(CLICK)}`]);
    advance(bus, 200);
    expect(g.game.log.at(-1)).toBe('tick 0.05');
    expect(h.game.log).toEqual([`0:${JSON.stringify(CLICK)}`]);   // the host's own game moved its own clock
  });

  it('a long step is sent as quarter-second steps (as advanceClock counts them)', () => {
    const { bus, h, g } = pair();
    h.s.clockStep(0.6);
    advance(bus, 200);
    const steps = g.game.log.at(-1)!.slice(5).split(',').map(Number);
    expect(steps).toHaveLength(3);
    expect(steps.every((d) => d > 0 && d <= 0.25)).toBe(true);
    expect(steps.reduce((a, b) => a + b, 0)).toBeCloseTo(0.6);
  });

  it("the host's timed work reaches the guest between the same commands, after any clock steps before it", () => {
    const { bus, h, g } = pair();
    h.s.request(CLICK);
    h.s.clockStep(0.2);
    h.s.beat('abc', 1);
    h.s.request(LOOK);
    bus.flush();
    expect(g.game.log).toEqual([`0:${JSON.stringify(CLICK)}`, 'tick 0.2', 'beat abc:1', `0:${JSON.stringify(LOOK)}`]);
  });

  it('a command carries how the host saw it, and every game plays it with that', () => {
    const { bus, h, g } = pair();
    h.game.stampWith = { at: { x: 400, y: 600, f: 'left' }, next: true };
    h.s.request(CLICK);
    bus.flush();
    expect(h.game.stamps).toEqual([{ at: { x: 400, y: 600, f: 'left' }, next: true }]);
    expect(g.game.stamps).toEqual([{ at: { x: 400, y: 600, f: 'left' }, next: true }]);
    expect(bus.sent('cmd', 'G1')[0]).toMatchObject({ st: { next: true } });
  });

  it('a guest asks for the state when a beat or tick is ahead of its commands, and ignores old ones', () => {
    const { bus, g } = pair();
    bus.inject('H', 'G1', { t: 'beat', seq: 0, id: 'old', v: 0 });
    bus.inject('H', 'G1', { t: 'tick', seq: 0, d: [0.1] });
    bus.flush();
    expect(g.game.log).toEqual(['beat old:0', 'tick 0.1']);
    bus.inject('H', 'G1', { t: 'beat', seq: 5, id: 'ahead', v: 0 });
    bus.flush();
    expect(g.game.beats).toEqual(['old:0']);
    expect(bus.sent('needsync', 'H')).toHaveLength(1);
  });

  it('a guest never hears time from anyone but its host, and the host never takes it from a guest', () => {
    const { bus, h, g } = pair();
    const g2 = guestOn(bus, 'G2');
    bus.flush();
    bus.inject('G2', 'G1', { t: 'beat', seq: 0, id: 'evil', v: 0 });
    bus.inject('G2', 'G1', { t: 'tick', seq: 0, d: [0.25] });
    bus.inject('G1', 'H', { t: 'beat', seq: 0, id: 'evil', v: 0 });
    bus.inject('G1', 'H', { t: 'tick', seq: 0, d: [0.25] });
    bus.flush();
    expect(g.game.log).toEqual([]);
    expect(h.game.log).toEqual([]);
    expect(g2.game.log).toEqual([]);
  });

  it("each tick names the host's clock before its steps, so the guest's clock is the host's to the bit", () => {
    const { bus, h, g } = pair();
    let clock = 70.1 + 0.2;                          // a sum with a rounding tail
    h.game.clockNow = () => clock;
    const step = (d: number) => { h.s.clockStep(d); clock += d; };
    step(0.1); step(0.05);
    advance(bus, 200);
    step(0.2);
    advance(bus, 200);
    expect(g.game.froms).toEqual([70.1 + 0.2, 70.1 + 0.2 + 0.1 + 0.05]);
    // a long batch goes in parts, each from where the last one ends
    for (let i = 0; i < 70; i++) step(0.01);
    advance(bus, 200);
    const sent = bus.sent('tick', 'G1').map((m) => m as { d: number[]; c?: number });
    for (let i = 1; i < sent.length; i++) expect(sent[i].c).toBe(sent[i - 1].d.reduce((t, x) => t + x, sent[i - 1].c!));
    expect(sent.at(-1)!.d.reduce((t, x) => t + x, sent.at(-1)!.c!)).toBe(clock);
  });

  it('a state sent to a guest carries the clock steps so far: none are sent after it', () => {
    const { bus, h } = pair();
    h.s.clockStep(0.1);
    h.s.resyncAll();
    const kinds = bus.queue.map((w) => parse(w.data)?.t);
    expect(kinds.indexOf('tick')).toBeLessThan(kinds.indexOf('sync'));
    bus.flush();
    advance(bus, 300);
    expect(bus.sent('tick', 'G1')).toHaveLength(1);
  });

  it('a host alone sends nothing, and a closed session keeps no tick timer', () => {
    const bus = new Bus();
    const h = hostOn(bus);
    h.s.clockStep(0.1); h.s.beat('x');
    bus.flush();
    expect(bus.log).toHaveLength(0);
    h.s.close();
    const p = pair();
    p.h.s.clockStep(0.1);
    p.h.s.close();
    p.g.s.close();
    expect(vi.getTimerCount()).toBe(0);
  });
});
