import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { LobbySession, parseLobby, type LobbyState } from './lobby';
import type { Transport } from './transport';

/** In-memory transports: a message reaches its addressee at once. */
function bus() {
  const ends = new Map<string, Set<(from: string, data: string) => void>>();
  const make = (id: string): Transport => {
    ends.set(id, new Set());
    return {
      selfId: id,
      send: (to, data) => { for (const l of ends.get(to) ?? []) l(id, data); },
      onMessage: (cb) => { ends.get(id)!.add(cb); return () => ends.get(id)!.delete(cb); },
      close: () => {},
    };
  };
  const inject = (from: string, to: string, data: string) => { for (const l of ends.get(to) ?? []) l(from, data); };
  return { make, inject };
}

describe('lobby', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('gathers players, starts a game for everyone, and returns to the lobby', () => {
    const b = bus();
    let guestState: LobbyState | null = null;
    const host = new LobbySession(b.make('h'), { role: 'host', name: 'Charlie' });
    const guest = new LobbySession(b.make('g'), { role: 'guest', name: 'Sam', hostId: 'h' }, { state: (s) => { guestState = s; } });
    expect(host.state.players.map((p) => p.name)).toEqual(['Charlie', 'Sam']);
    expect(guestState!.joined).toBe(true);
    expect(guestState!.slot).toBe(1);
    const g = host.startGame('tilly-and-the-attic-door', 'abc123');
    expect(guestState!.game).toEqual(g);
    host.endGame();
    expect(guestState!.game).toBeNull();
    guest.close();
    expect(host.state.players).toHaveLength(1);
    host.close();
  });

  it('refuses a fifth player and ignores strangers', () => {
    const b = bus();
    const host = new LobbySession(b.make('h'), { role: 'host', name: 'H' });
    const guests = [1, 2, 3].map((i) => new LobbySession(b.make(`g${i}`), { role: 'guest', name: `G${i}`, hostId: 'h' }));
    let ended = '';
    new LobbySession(b.make('g4'), { role: 'guest', name: 'G4', hostId: 'h' }, { ended: (r) => { ended = r; } });
    expect(host.state.players).toHaveLength(4);
    expect(ended).toMatch(/full/);
    // a stranger posing as the host is ignored by a guest
    let seen = 0;
    const g = new LobbySession(b.make('x'), { role: 'guest', name: 'X', hostId: 'nobody' }, { state: () => { seen++; } });
    b.inject('h', 'x', JSON.stringify({ t: 'lstate', v: 1, you: 1, players: [{ id: 'h', name: 'H', slot: 0 }, { id: 'x', name: 'X', slot: 1 }], game: null }));
    expect(seen).toBe(0);
    guests.forEach((s) => s.close()); g.close(); host.close();
  });

  it('a full lobby gives a silent seat to a player coming back, but never a live one', () => {
    const b = bus();
    const host = new LobbySession(b.make('h'), { role: 'host', name: 'H' });
    const live = [1, 2].map((i) => new LobbySession(b.make(`g${i}`), { role: 'guest', name: `G${i}`, hostId: 'h' }));
    b.inject('gone', 'h', JSON.stringify({ t: 'lhello', v: 1, name: 'Dev' }));   // a tab that then closes without a goodbye
    expect(host.state.players).toHaveLength(4);
    vi.advanceTimersByTime(2_000);
    // still fresh: a newcomer is refused
    let ended = '';
    new LobbySession(b.make('early'), { role: 'guest', name: 'Dev', hostId: 'h' }, { ended: (r) => { ended = r; } });
    expect(ended).toMatch(/full/);
    vi.advanceTimersByTime(4_000);
    // the closed tab has missed its pings: Dev's new tab takes the seat; the two live guests keep theirs
    let joined = false;
    const back = new LobbySession(b.make('back'), { role: 'guest', name: 'Dev', hostId: 'h' }, { state: (st) => { joined = st.joined; } });
    expect(joined).toBe(true);
    expect(host.state.players.map((p) => p.id).sort()).toEqual(['back', 'g1', 'g2', 'h']);
    // and with every seat live, a fifth is still refused however long they have all been there
    vi.advanceTimersByTime(10_000);
    let ended2 = '';
    new LobbySession(b.make('fifth'), { role: 'guest', name: 'E', hostId: 'h' }, { ended: (r) => { ended2 = r; } });
    expect(ended2).toMatch(/full/);
    expect(host.state.players).toHaveLength(4);
    live.forEach((g) => g.close()); back.close(); host.close();
  });

  it('drops a silent guest, and a guest leaves a silent host', () => {
    const b = bus();
    const host = new LobbySession(b.make('h'), { role: 'host', name: 'H' });
    const t = b.make('g');
    let ended = '';
    const guest = new LobbySession(t, { role: 'guest', name: 'G', hostId: 'h' }, { ended: (r) => { ended = r; } });
    host.close();   // the host vanishes (its bye ends the guest)
    expect(ended).toMatch(/closed/);
    guest.close();
    const host2 = new LobbySession(b.make('h2'), { role: 'host', name: 'H' });
    b.inject('q', 'h2', JSON.stringify({ t: 'lhello', v: 1, name: 'Q' }));
    expect(host2.state.players).toHaveLength(2);
    vi.advanceTimersByTime(17_000);
    expect(host2.state.players).toHaveLength(1);
    host2.close();
  });

  it('shares the host pick and the guests\' suggestions', () => {
    const b = bus();
    let g: LobbyState | null = null;
    const host = new LobbySession(b.make('h'), { role: 'host', name: 'H' });
    const guest = new LobbySession(b.make('g'), { role: 'guest', name: 'G', hostId: 'h' }, { state: (s) => { g = s; } });
    guest.suggest('the-harvest');
    expect(host.state.suggestions).toEqual([{ slot: 1, scenario: 'the-harvest' }]);
    expect(g!.suggestions).toEqual([{ slot: 1, scenario: 'the-harvest' }]);
    host.choose('tilly-and-the-attic-door');
    expect(g!.pick).toBe('tilly-and-the-attic-door');
    guest.suggest(null);
    expect(host.state.suggestions).toEqual([]);
    guest.suggest('../x');   // refused before it leaves
    b.inject('g', 'h', JSON.stringify({ t: 'lsuggest', scenario: '../x' }));
    expect(host.state.suggestions).toEqual([]);
    guest.suggest('blackmarsh');
    guest.close();           // a guest who leaves takes their suggestion along
    expect(host.state.suggestions).toEqual([]);
    host.close();
  });

  it('parses only well-formed lobby messages', () => {
    expect(parseLobby('{"t":"lping"}')).toEqual({ t: 'lping' });
    expect(parseLobby('{"t":"cmd"}')).toBeNull();
    expect(parseLobby('not json')).toBeNull();
    expect(parseLobby('x'.repeat(9000))).toBeNull();
    const bad = { t: 'lstate', v: 1, you: 0, players: [{ id: 'h', name: 'H', slot: 0 }], game: { scenario: '../etc', hash: 'a', n: 1 } };
    expect(parseLobby(JSON.stringify(bad))).toBeNull();
    const dup = { t: 'lstate', v: 1, you: 0, players: [{ id: 'a', name: 'A', slot: 0 }, { id: 'b', name: 'B', slot: 0 }], game: null };
    expect(parseLobby(JSON.stringify(dup))).toBeNull();
    expect((parseLobby(JSON.stringify({ t: 'lhello', v: 1, name: 'Sam‮\u0007' })) as { name: string }).name).toBe('Sam');
  });
});
