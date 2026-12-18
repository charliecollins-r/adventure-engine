import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { LobbySession, type LobbyState } from './lobby';
import { SteamTransport, steamBridge, type SteamBridge } from './transport';

/**
 * A fake desktop bridge (desktop/preload.cjs): listeners, sends and leaves recorded. `net` links several bridges so a
 * send from one reaches the others' listeners, as Steam P2P would (and as the main process allows: only members).
 */
interface FakeBridge {
  bridge: SteamBridge;
  sent: { to: string; data: string; reliable: boolean }[];
  listeners: Set<(from: string, data: string) => void>;
  members: Set<(m: string[]) => void>;
  readonly leaves: number;
  deliver(from: string, data: string): void;
  pushMembers(m: string[]): void;
}

function fakeBridge(id: string, net?: Map<string, FakeBridge>): FakeBridge {
  const listeners = new Set<(from: string, data: string) => void>();
  const sent: { to: string; data: string; reliable: boolean }[] = [];
  let leaves = 0;
  const members = new Set<(m: string[]) => void>();
  const bridge: SteamBridge = {
    available: async () => ({ ok: true, id, name: id }),
    hostLobby: async () => ({ ok: true, lobby: '109775240917155841' }),
    setLobbyAdventure: async () => true,
    invite: async () => true,
    joinLobby: async () => ({ ok: true, host: 'h' }),
    leaveLobby: async () => { leaves++; },
    send: (to, data, reliable) => {
      if (!/^\d+$/.test(to) && !net) throw new TypeError('bad message');
      sent.push({ to, data, reliable });
      net?.get(to)?.deliver(id, data);
    },
    onMessage: (cb) => { listeners.add(cb); return () => { listeners.delete(cb); }; },
    onJoinRequest: () => () => {},
    onMembers: (cb) => { members.add(cb); return () => { members.delete(cb); }; },
  };
  const me: FakeBridge = {
    bridge, sent, listeners, members,
    get leaves() { return leaves; },
    deliver: (from: string, data: string) => { for (const l of [...listeners]) l(from, data); },
    pushMembers: (m: string[]) => { for (const l of [...members]) l(m); },
  };
  net?.set(id, me);
  return me;
}

describe('SteamTransport', () => {
  it('names the player by the Steam id it was given', () => {
    const b = fakeBridge('76561197960000001');
    expect(new SteamTransport(b.bridge, '76561197960000001').selfId).toBe('76561197960000001');
  });

  it('sends through the bridge, keeping reliable or not', () => {
    const b = fakeBridge('1');
    const t = new SteamTransport(b.bridge, '1');
    t.send('76561197960000002', 'cursor', false);
    t.send('76561197960000002', 'cmd', true);
    expect(b.sent).toEqual([{ to: '76561197960000002', data: 'cursor', reliable: false }, { to: '76561197960000002', data: 'cmd', reliable: true }]);
  });

  it("passes the bridge's refusal of a bad message on (the sessions catch it)", () => {
    const b = fakeBridge('1');
    const t = new SteamTransport(b.bridge, '1');
    expect(() => t.send('not-an-id', 'x', true)).toThrow(TypeError);
  });

  it('hands every message to its listeners, each until it unsubscribes', () => {
    const b = fakeBridge('1');
    const t = new SteamTransport(b.bridge, '1');
    const got: string[] = [];
    const offA = t.onMessage((f, d) => got.push(`a ${f} ${d}`));
    t.onMessage((f, d) => got.push(`b ${f} ${d}`));
    b.deliver('2', 'hi');
    offA();
    offA(); // twice is harmless
    b.deliver('2', 'again');
    expect(got).toEqual(['a 2 hi', 'b 2 hi', 'b 2 again']);
    expect(b.listeners.size).toBe(1);
  });

  it('close() unsubscribes everything it added, leaves the lobby once, and goes quiet', () => {
    const b = fakeBridge('1');
    const other: string[] = [];
    b.bridge.onMessage((_f, d) => other.push(d)); // someone else on the same bridge (another session)
    const t = new SteamTransport(b.bridge, '1');
    const got: string[] = [];
    t.onMessage((_f, d) => got.push(d));
    t.onMessage((_f, d) => got.push(d));
    expect(b.listeners.size).toBe(3);
    t.close();
    expect(b.listeners.size).toBe(1); // only the other listener stays
    expect(b.leaves).toBe(1);
    t.close();
    expect(b.leaves).toBe(1);
    b.deliver('2', 'after');
    expect(got).toEqual([]);
    expect(other).toEqual(['after']);
    t.send('2', 'x', true);
    expect(b.sent).toEqual([]);
    const late: string[] = [];
    const off = t.onMessage((_f, d) => late.push(d));
    b.deliver('2', 'later');
    expect(late).toEqual([]);
    expect(b.listeners.size).toBe(1);
    off();
  });

  it('a message already being delivered when close() runs is not handed on', () => {
    const b = fakeBridge('1');
    const t = new SteamTransport(b.bridge, '1');
    const got: string[] = [];
    t.onMessage(() => { t.close(); });
    t.onMessage((_f, d) => got.push(d));
    b.deliver('2', 'x'); // the bridge dispatches on a copy: the second listener is still called, but closed
    expect(got).toEqual([]);
  });

  it('close() never throws or leaves an unhandled rejection, whatever the bridge does', async () => {
    const rejections: unknown[] = [];
    const onRejection = (e: unknown) => { rejections.push(e); };
    process.on('unhandledRejection', onRejection);
    try {
      const rejecting = fakeBridge('1');
      rejecting.bridge.leaveLobby = () => Promise.reject(new Error('refused'));
      expect(() => new SteamTransport(rejecting.bridge, '1').close()).not.toThrow();
      const throwing = fakeBridge('1');
      throwing.bridge.leaveLobby = () => { throw new Error('gone'); };
      expect(() => new SteamTransport(throwing.bridge, '1').close()).not.toThrow();
      const badOff = fakeBridge('1');
      badOff.bridge.onMessage = () => () => { throw new Error('gone'); };
      const t = new SteamTransport(badOff.bridge, '1');
      t.onMessage(() => {});
      expect(() => t.close()).not.toThrow();
      await new Promise((r) => setTimeout(r, 0));
      expect(rejections).toEqual([]);
    } finally {
      process.off('unhandledRejection', onRejection);
    }
  });

  it('a listener unsubscribed before close() is not touched again by close()', () => {
    const b = fakeBridge('1');
    let offs = 0;
    const realOn = b.bridge.onMessage;
    b.bridge.onMessage = (cb) => { const off = realOn(cb); return () => { offs++; off(); }; };
    const t = new SteamTransport(b.bridge, '1');
    const off = t.onMessage(() => {});
    off();
    t.close();
    expect(offs).toBe(1);
  });
});

describe('steamBridge()', () => {
  afterEach(() => { delete (globalThis as { adventureSteam?: unknown }).adventureSteam; });
  it('is null in a browser and the bridge in the desktop app', () => {
    expect(steamBridge()).toBeNull();
    const b = fakeBridge('1');
    (globalThis as { adventureSteam?: unknown }).adventureSteam = b.bridge;
    expect(steamBridge()).toBe(b.bridge);
  });
});

describe('a lobby over SteamTransport', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('a host and a guest meet, a stranger is not heard, and closing goes quiet', () => {
    const net = new Map<string, FakeBridge>();
    const hb = fakeBridge('100', net);
    const gb = fakeBridge('200', net);
    const hostT = new SteamTransport(hb.bridge, '100');
    const guestT = new SteamTransport(gb.bridge, '200');
    let guestState: LobbyState | null = null;
    const host = new LobbySession(hostT, { role: 'host', name: 'Host' });
    const guest = new LobbySession(guestT, { role: 'guest', name: 'Guest', hostId: '100' }, { state: (s) => { guestState = s; } });
    expect(host.state.players.map((p) => p.id)).toEqual(['100', '200']);
    expect(guestState!.joined).toBe(true);
    // a stranger's lobby state is ignored by the guest (it listens to its host only)
    const before = JSON.stringify(guestState);
    gb.deliver('999', JSON.stringify({ t: 'lstate', v: 1, you: 1, players: [{ id: '999', name: 'X', slot: 0 }, { id: '200', name: 'Guest', slot: 1 }], game: null }));
    expect(JSON.stringify(guestState)).toBe(before);
    guest.close();
    guestT.close();
    expect(gb.leaves).toBe(1);
    expect(gb.listeners.size).toBe(0);
    expect(host.state.players).toHaveLength(1);
    host.close();
    hostT.close();
    expect(hb.listeners.size).toBe(0);
  });
});
