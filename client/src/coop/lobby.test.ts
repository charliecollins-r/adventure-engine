import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { LOBBY_VERSION, LobbySession, parseLobby, type LobbyState } from './lobby';
import { cleanChat, MAX_CHAT_CHARS, type ChatLine } from './chat';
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
    b.inject('h', 'x', JSON.stringify({ t: 'lstate', v: LOBBY_VERSION, you: 1, players: [{ id: 'h', name: 'H', slot: 0 }, { id: 'x', name: 'X', slot: 1 }], game: null }));
    expect(seen).toBe(0);
    guests.forEach((s) => s.close()); g.close(); host.close();
  });

  it('a full lobby gives a silent seat to a player coming back, but never a live one', () => {
    const b = bus();
    const host = new LobbySession(b.make('h'), { role: 'host', name: 'H' });
    const live = [1, 2].map((i) => new LobbySession(b.make(`g${i}`), { role: 'guest', name: `G${i}`, hostId: 'h' }));
    b.inject('gone', 'h', JSON.stringify({ t: 'lhello', v: LOBBY_VERSION, name: 'Dev' }));   // a tab that then closes without a goodbye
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
    b.inject('q', 'h2', JSON.stringify({ t: 'lhello', v: LOBBY_VERSION, name: 'Q' }));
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
    guest.suggest('halfmoon-ledge');
    expect(host.state.suggestions).toEqual([{ slot: 1, adventure: 'halfmoon-ledge' }]);
    expect(g!.suggestions).toEqual([{ slot: 1, adventure: 'halfmoon-ledge' }]);
    host.choose('tilly-and-the-attic-door');
    expect(g!.pick).toBe('tilly-and-the-attic-door');
    guest.suggest(null);
    expect(host.state.suggestions).toEqual([]);
    guest.suggest('../x');   // refused before it leaves
    b.inject('g', 'h', JSON.stringify({ t: 'lsuggest', adventure: '../x' }));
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
    const bad = { t: 'lstate', v: LOBBY_VERSION, you: 0, players: [{ id: 'h', name: 'H', slot: 0 }], game: { adventure: '../etc', hash: 'a', n: 1 } };
    expect(parseLobby(JSON.stringify(bad))).toBeNull();
    const dup = { t: 'lstate', v: LOBBY_VERSION, you: 0, players: [{ id: 'a', name: 'A', slot: 0 }, { id: 'b', name: 'B', slot: 0 }], game: null };
    expect(parseLobby(JSON.stringify(dup))).toBeNull();
    expect((parseLobby(JSON.stringify({ t: 'lhello', v: LOBBY_VERSION, name: 'Sam‮\u0007' })) as { name: string }).name).toBe('Sam');
  });
  it('shares the host\'s mode; only the host sets it, and a bad mode refuses the whole state', () => {
    const b = bus();
    let g: LobbyState | null = null;
    const host = new LobbySession(b.make('h'), { role: 'host', name: 'H' });
    const guest = new LobbySession(b.make('g'), { role: 'guest', name: 'G', hostId: 'h' }, { state: (s) => { g = s; } });
    expect(host.state.mode).toBe('driver');
    expect(g!.mode).toBe('driver');
    host.setMode('free');
    expect(g!.mode).toBe('free');
    host.setMode('chaos' as never);   // not a mode: nothing changes
    expect(host.state.mode).toBe('free');
    guest.setMode('driver');           // a guest can't
    expect(host.state.mode).toBe('free');
    const players = [{ id: 'h', name: 'H', slot: 0 }];
    const st = (mode: unknown) => JSON.stringify({ t: 'lstate', v: LOBBY_VERSION, you: 0, players, game: null, pick: null, suggestions: [], mode });
    expect((parseLobby(st('free')) as { mode: string }).mode).toBe('free');
    expect((parseLobby(JSON.stringify({ t: 'lstate', v: LOBBY_VERSION, you: 0, players, game: null })) as { mode: string }).mode).toBe('driver');
    for (const bad of ['chaos', '', 1, null, ['free'], { free: true }, 'Driver']) expect(parseLobby(st(bad))).toBeNull();
    // a forged state from the host's id with a bad mode leaves the guest as it was
    b.inject('h', 'g', st('chaos'));
    expect(g!.mode).toBe('free');
    guest.close(); host.close();
  });

  it('relays chat to everyone, stamping the sender\'s seat from its transport id', () => {
    const b = bus();
    const hostLines: ChatLine[] = [], g1: ChatLine[] = [], g2: ChatLine[] = [];
    const host = new LobbySession(b.make('h'), { role: 'host', name: 'Ann' }, { chat: (l) => { hostLines.push(l); } });
    const a = new LobbySession(b.make('g1'), { role: 'guest', name: 'Bo', hostId: 'h' }, { chat: (l) => { g1.push(l); } });
    const c = new LobbySession(b.make('g2'), { role: 'guest', name: 'Cy', hostId: 'h' }, { chat: (l) => { g2.push(l); } });
    expect(a.sendChat('  hello   there  ')).toBe(true);
    for (const list of [hostLines, g1, g2]) expect(list.map((l) => [l.slot, l.name, l.text])).toEqual([[1, 'Bo', 'hello there']]);
    host.sendChat('hi Bo');
    for (const list of [hostLines, g1, g2]) expect(list.at(-1)).toMatchObject({ slot: 0, name: 'Ann', text: 'hi Bo' });
    // a guest claiming another seat (or the host's) is stamped with its own
    b.inject('g2', 'h', JSON.stringify({ t: 'lchat', text: 'I am the host', slot: 0, name: 'Ann' }));
    expect(g1.at(-1)).toMatchObject({ slot: 2, name: 'Cy', text: 'I am the host' });
    // a guest's forged relay (lchatmsg sent to another guest) is ignored: only the host speaks to a guest
    const n = g1.length;
    b.inject('g2', 'g1', JSON.stringify({ t: 'lchatmsg', slot: 0, name: 'Ann', text: 'forged', at: 1 }));
    expect(g1.length).toBe(n);
    // a stranger (not seated) can't chat; and the host ignores an lchatmsg from a guest
    b.inject('zz', 'h', JSON.stringify({ t: 'lchat', text: 'spam' }));
    b.inject('g1', 'h', JSON.stringify({ t: 'lchatmsg', slot: 0, text: 'forged', at: 1 }));
    expect(hostLines.length).toBe(n);
    expect(host.chat.length).toBe(n);
    a.close(); c.close(); host.close();
  });

  it('cleans, caps and rate-limits chat; empty text is dropped', () => {
    const b = bus();
    const lines: ChatLine[] = [];
    const host = new LobbySession(b.make('h'), { role: 'host', name: 'H' }, { chat: (l) => { lines.push(l); } });
    const guest = new LobbySession(b.make('g'), { role: 'guest', name: 'G', hostId: 'h' });
    // control, bidi and zero-width characters go; line breaks become spaces; HTML stays as plain text
    expect(cleanChat('a‮b\u0007c​\nd<b>x</b>')).toBe('abc d<b>x</b>');
    expect(cleanChat('   ​\u0000  ')).toBe('');
    expect(Array.from(cleanChat('😀'.repeat(300))).length).toBe(MAX_CHAT_CHARS);   // capped by code points, pairs kept whole
    expect(guest.sendChat('   ')).toBe(false);
    b.inject('g', 'h', JSON.stringify({ t: 'lchat', text: '‮\u0000 ' }));
    expect(lines).toHaveLength(0);
    b.inject('g', 'h', JSON.stringify({ t: 'lchat', text: 'x'.repeat(500) }));
    expect(lines.at(-1)!.text.length).toBe(MAX_CHAT_CHARS);
    b.inject('g', 'h', JSON.stringify({ t: 'lchat', text: 'x'.repeat(1001) }));   // too long on the wire: refused
    expect(lines).toHaveLength(1);
    // five lines per ten seconds per player (one used above): the rest are dropped, the host's own still go
    vi.advanceTimersByTime(1100);
    for (let i = 0; i < 8; i++) b.inject('g', 'h', JSON.stringify({ t: 'lchat', text: `m${i}` }));
    expect(lines.map((l) => l.text).filter((t) => t.startsWith('m'))).toEqual(['m0', 'm1', 'm2', 'm3']);
    expect(host.sendChat('host still talks')).toBe(true);
    vi.advanceTimersByTime(10_000);
    b.inject('g', 'h', JSON.stringify({ t: 'lchat', text: 'later' }));
    expect(lines.at(-1)!.text).toBe('later');
    // the guest's own sendChat holds itself to the same limit
    for (let i = 0; i < 5; i++) expect(guest.sendChat(`n${i}`)).toBe(true);
    expect(guest.sendChat('one too many')).toBe(false);
    guest.close(); host.close();
  });

  it('keeps the last 50 lines', () => {
    const b = bus();
    const host = new LobbySession(b.make('h'), { role: 'host', name: 'H' });
    for (let i = 0; i < 60; i++) { host.sendChat(`l${i}`); vi.advanceTimersByTime(2100); }
    expect(host.chat).toHaveLength(50);
    expect(host.chat[0].text).toBe('l10');
    host.close();
  });

  it('parses chat messages strictly', () => {
    expect(parseLobby(JSON.stringify({ t: 'lchat', text: 'hi' }))).toEqual({ t: 'lchat', text: 'hi' });
    expect(parseLobby(JSON.stringify({ t: 'lchat', text: 3 }))).toBeNull();
    expect(parseLobby(JSON.stringify({ t: 'lchat' }))).toBeNull();
    expect(parseLobby(JSON.stringify({ t: 'lchat', text: ' \u0000 ' }))).toBeNull();
    const ok = { t: 'lchatmsg', slot: 2, name: 'Cy‮', text: 'yo', at: 5 };
    expect(parseLobby(JSON.stringify(ok))).toEqual({ t: 'lchatmsg', slot: 2, name: 'Cy', text: 'yo', at: 5 });
    for (const bad of [{ slot: 4 }, { slot: -1 }, { slot: 1.5 }, { at: -1 }, { at: 'now' }, { name: 7 }, { text: '' }, { text: null }, { name: 'x'.repeat(201) }])
      expect(parseLobby(JSON.stringify({ ...ok, ...bad }))).toBeNull();
  });
});
