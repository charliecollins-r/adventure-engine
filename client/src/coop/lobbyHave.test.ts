import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanTitle, everyoneHasPick, LOBBY_VERSION, LobbySession, parseLobby, type LobbyState } from './lobby';
import { checkHave, type MyHave } from './useLobby';
import { adventureHash } from './stateHash';
import type { Adventure } from '../engine/types';
import type { Transport } from './transport';
import type { WorkshopBridge, WorkshopFetch } from '../workshop';

/** In-memory transports: a message reaches its addressee at once. */
function bus() {
  const ends = new Map<string, Set<(from: string, data: string) => void>>();
  const sent: { from: string; to: string; data: string }[] = [];
  const make = (id: string): Transport => {
    ends.set(id, new Set());
    return {
      selfId: id,
      send: (to, data) => { sent.push({ from: id, to, data }); for (const l of ends.get(to) ?? []) l(id, data); },
      onMessage: (cb) => { ends.get(id)!.add(cb); return () => ends.get(id)!.delete(cb); },
      close: () => {},
    };
  };
  const inject = (from: string, to: string, data: string) => { for (const l of ends.get(to) ?? []) l(from, data); };
  return { make, inject, sent };
}

describe('who has the pick (milestone 8)', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('shares the pick with its version, and each guest’s report, stamped with its own seat', () => {
    const b = bus();
    let gs: LobbyState | null = null;
    const host = new LobbySession(b.make('h'), { role: 'host', name: 'H' });
    const g1 = new LobbySession(b.make('g1'), { role: 'guest', name: 'Bo', hostId: 'h' }, { state: (s) => { gs = s; } });
    const g2 = new LobbySession(b.make('g2'), { role: 'guest', name: 'Al', hostId: 'h' });
    host.choose('ws-4242', { hash: 'abc', title: 'A Lighthouse\u202e', updated: 1700000000 });
    expect(gs!.pickInfo).toEqual({ adventure: 'ws-4242', hash: 'abc', title: 'A Lighthouse', updated: 1700000000 });
    expect(everyoneHasPick(host.state)).toBe(false);
    g1.report({ adventure: 'ws-4242', state: 'getting', progress: 0.42 });
    expect(host.state.have).toEqual([{ slot: 1, adventure: 'ws-4242', state: 'getting', progress: 0.42 }]);
    expect(gs!.have).toEqual(host.state.have);
    g1.report({ adventure: 'ws-4242', state: 'ready' });
    expect(everyoneHasPick(host.state)).toBe(false);   // Al hasn't said
    g2.report({ adventure: 'ws-4242', state: 'ready' });
    expect(everyoneHasPick(host.state)).toBe(true);
    // a report about another adventure is never kept; a new pick forgets the old reports
    g1.report({ adventure: 'tilly', state: 'ready' });
    host.choose('tilly', { hash: 'def' });
    expect(host.state.have).toEqual([]);
    expect(everyoneHasPick(host.state)).toBe(false);
    // choosing the same pick at the same version again keeps them
    g1.report({ adventure: 'tilly', state: 'ready' });
    host.choose('tilly', { hash: 'def' });
    expect(host.state.have).toHaveLength(1);
    // a guest leaving takes its report along
    g1.close();
    expect(host.state.have).toEqual([]);
    g2.close(); host.close();
  });

  it('a guest can’t report for another seat, and a bad report is dropped', () => {
    const b = bus();
    const host = new LobbySession(b.make('h'), { role: 'host', name: 'H' });
    const g1 = new LobbySession(b.make('g1'), { role: 'guest', name: 'Bo', hostId: 'h' });
    host.choose('ws-1', { hash: 'abc' });
    b.inject('g1', 'h', JSON.stringify({ t: 'lhave', slot: 2, adventure: 'ws-1', state: 'ready' }));
    expect(host.state.have).toEqual([{ slot: 1, adventure: 'ws-1', state: 'ready' }]);   // its own seat, not the claimed one
    for (const bad of [
      { t: 'lhave', adventure: 'ws-1', state: 'done' },
      { t: 'lhave', adventure: '../x', state: 'ready' },
      { t: 'lhave', adventure: 'ws-1', state: 'ready', progress: 0.5 },
      { t: 'lhave', adventure: 'ws-1', state: 'getting', progress: 2 },
      { t: 'lhave', adventure: 'ws-1', state: 'failed', why: 'because I said so' },
      { t: 'lhave', adventure: 'ws-1', state: 'getting', why: 'missing' },
    ]) expect(parseLobby(JSON.stringify(bad))).toBeNull();
    // a stranger (not seated) is never heard
    b.make('x');
    b.inject('x', 'h', JSON.stringify({ t: 'lhave', adventure: 'ws-1', state: 'failed', why: 'missing' }));
    expect(host.state.have).toEqual([{ slot: 1, adventure: 'ws-1', state: 'ready' }]);
    g1.close(); host.close();
  });

  it('parses the pick’s version strictly: it must name the pick, a sane update time, a clean title', () => {
    const base = { t: 'lstate', v: LOBBY_VERSION, you: 1, players: [{ id: 'h', name: 'H', slot: 0 }, { id: 'g', name: 'G', slot: 1 }], game: null, suggestions: [], mode: 'driver' };
    const ok = parseLobby(JSON.stringify({ ...base, pick: 'ws-1', pickInfo: { adventure: 'ws-1', hash: 'abc', updated: 5 }, have: [{ slot: 1, adventure: 'ws-1', state: 'ready' }] }));
    expect(ok && ok.t === 'lstate' && ok.pickInfo?.updated).toBe(5);
    expect(parseLobby(JSON.stringify({ ...base, pick: 'ws-1', pickInfo: { adventure: 'ws-2', hash: 'abc' } }))).toBeNull();
    expect(parseLobby(JSON.stringify({ ...base, pick: null, pickInfo: { adventure: 'ws-2', hash: 'abc' } }))).toBeNull();
    expect(parseLobby(JSON.stringify({ ...base, pick: 'ws-1', pickInfo: { adventure: 'ws-1', hash: 'a/b' } }))).toBeNull();
    expect(parseLobby(JSON.stringify({ ...base, pick: 'ws-1', pickInfo: { adventure: 'ws-1', hash: 'abc', updated: -1 } }))).toBeNull();
    expect(parseLobby(JSON.stringify({ ...base, pick: 'ws-1', pickInfo: { adventure: 'ws-1', hash: 'abc' }, have: [{ slot: 0, adventure: 'ws-1', state: 'ready' }] }))).toBeNull();
    expect(parseLobby(JSON.stringify({ ...base, pick: 'ws-1', pickInfo: { adventure: 'ws-1', hash: 'abc' }, have: [{ slot: 1, adventure: 'ws-1', state: 'ready' }, { slot: 1, adventure: 'ws-1', state: 'ready' }] }))).toBeNull();
    expect(cleanTitle('  The \u0000Moon\u2066  ')).toBe('The Moon');
    expect(cleanTitle('x'.repeat(500))).toBeUndefined();
    expect(cleanTitle('\u200b')).toBeUndefined();
    expect(cleanTitle(5)).toBeUndefined();
  });

  it('says a report again when the host’s state doesn’t show it', () => {
    const b = bus();
    const host = new LobbySession(b.make('h'), { role: 'host', name: 'H' });
    const g1 = new LobbySession(b.make('g1'), { role: 'guest', name: 'Bo', hostId: 'h' });
    host.choose('ws-1', { hash: 'abc' });
    g1.report({ adventure: 'ws-1', state: 'ready' });
    // the host forgets it (as a re-pick does), then sends its heartbeat
    (host as unknown as { st: LobbyState }).st = { ...host.state, have: [] };
    const before = b.sent.filter((m) => m.from === 'g1' && m.data.includes('lhave')).length;
    vi.advanceTimersByTime(2100);
    expect(b.sent.filter((m) => m.from === 'g1' && m.data.includes('lhave')).length).toBe(before + 1);
    expect(host.state.have).toEqual([{ slot: 1, adventure: 'ws-1', state: 'ready' }]);
    g1.close(); host.close();
  });
});

describe('checkHave: a guest gets and checks the host’s pick', () => {
  const adventure = { metadata: { id: 'ws-77', title: 'T' }, views: [{ id: 'a' }] } as unknown as Adventure;
  const hash = adventureHash(adventure);
  const run = async (target: string, info: { hash: string; updated?: number }, answers: WorkshopFetch[], load: (id: string) => Promise<Adventure | null> = async () => adventure, opts: { noFetch?: boolean; clock?: number[] } = {}) => {
    const told: MyHave[] = [];
    let i = 0;
    const asked: string[] = [];
    const bridge = opts.noFetch ? null : {
      workshopList: async () => ({ ok: true, items: [] }), workshopUnsubscribe: async () => false, workshopOpen: async () => false,
      workshopFetch: async (item: string) => { asked.push(item); return answers[Math.min(i++, answers.length - 1)]; },
    } as WorkshopBridge;
    let t = 0;
    await checkHave(target, info, (h) => told.push(h), () => told.length < 500, { load, bridge, wait: async () => { t += 1500; }, now: () => (opts.clock ? opts.clock[Math.min(i, opts.clock.length - 1)] : t) });
    return { told, asked };
  };

  it('a shipped adventure: a version check only', async () => {
    expect((await run('tilly', { hash }, [])).told).toEqual([{ adventure: 'tilly', state: 'ready' }]);
    expect((await run('tilly', { hash: 'zzz' }, [])).told).toEqual([{ adventure: 'tilly', state: 'failed', why: 'different' }]);
    expect((await run('tilly', { hash }, [], async () => null)).told).toEqual([{ adventure: 'tilly', state: 'failed', why: 'missing' }]);
  });

  it('a Workshop pick: fetched, its progress told, then checked', async () => {
    const { told, asked } = await run('ws-77', { hash, updated: 10 }, [
      { ok: false, reason: 'not-named' },
      { ok: true, item: { item: '77', id: 'ws-77', state: 'queued' } },
      { ok: true, item: { item: '77', id: 'ws-77', state: 'downloading', progress: 0.5 } },
      { ok: true, item: { item: '77', id: 'ws-77', state: 'installed', updated: 10 } },
    ]);
    expect(asked.every((x) => x === '77')).toBe(true);
    expect(told.map((h) => `${h.state}${h.progress !== undefined ? ` ${h.progress}` : ''}`)).toEqual(['getting', 'getting', 'getting 0.5', 'ready']);
  });

  it('says why when it can’t: no Steam, a refused copy, a different or newer version, the lobby never naming it', async () => {
    expect((await run('ws-77', { hash }, [], undefined, { noFetch: true })).told.at(-1)).toEqual({ adventure: 'ws-77', state: 'failed', why: 'no-steam' });
    expect((await run('ws-77', { hash }, [{ ok: false, reason: 'no-steam' }])).told.at(-1)?.why).toBe('no-steam');
    expect((await run('ws-77', { hash }, [{ ok: false, reason: 'too-many' }])).told.at(-1)?.why).toBe('too-many');
    expect((await run('ws-77', { hash }, [{ ok: false, reason: 'subscribe-failed' }])).told.at(-1)?.why).toBe('failed');
    expect((await run('ws-77', { hash }, [{ ok: true, item: { item: '77', id: 'ws-77', state: 'invalid', reason: 'it holds a script' } }])).told.at(-1))
      .toEqual({ adventure: 'ws-77', state: 'failed', why: 'refused', detail: 'it holds a script' });
    expect((await run('ws-77', { hash: 'zzz' }, [{ ok: true, item: { item: '77', id: 'ws-77', state: 'installed' } }])).told.at(-1)?.why).toBe('different');
    expect((await run('ws-77', { hash, updated: 10 }, [{ ok: true, item: { item: '77', id: 'ws-77', state: 'installed', updated: 20 } }])).told.at(-1)?.why).toBe('newer-here');
    // older than the host's: waits for Steam's update, then gives up honestly
    const older = await run('ws-77', { hash, updated: 20 }, [{ ok: true, item: { item: '77', id: 'ws-77', state: 'installed', updated: 10 } }]);
    expect(older.told[0].state).toBe('getting');
    expect(older.told.at(-1)?.why).toBe('different');
    const never = await run('ws-77', { hash }, [{ ok: false, reason: 'not-named' }]);
    expect(never.told[0].state).toBe('getting');
    expect(never.told.at(-1)?.why).toBe('not-found');
    // installed but never served: missing after a few tries, never a hang
    expect((await run('ws-77', { hash }, [{ ok: true, item: { item: '77', id: 'ws-77', state: 'installed' } }], async () => null)).told.at(-1)?.why).toBe('missing');
  });

  it('stops when told to', async () => {
    let on = true;
    const told: MyHave[] = [];
    const bridge = { workshopList: async () => ({ ok: true, items: [] }), workshopUnsubscribe: async () => false, workshopOpen: async () => false,
      workshopFetch: async () => { on = false; return { ok: true, item: { item: '77', id: 'ws-77', state: 'downloading' } } as WorkshopFetch; } } as WorkshopBridge;
    await checkHave('ws-77', { hash }, (h) => told.push(h), () => on, { bridge, wait: async () => {} });
    expect(told).toEqual([]);
  });
});
