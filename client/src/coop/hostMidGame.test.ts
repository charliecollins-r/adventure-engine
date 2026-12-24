import { describe, expect, it } from 'vitest';
import { servedCopyMatches, whenSettled } from './hostMidGame';
import { LobbySession, type LobbyState } from './lobby';
import { CoopSession, type GameHooks } from './session';
import { adventureHash } from './stateHash';
import type { Transport } from './transport';
import type { Adventure } from '../engine/types';

const adv = (id: string, extra: Record<string, unknown> = {}) => ({ metadata: { id, title: 'T' }, setting: {}, views: {}, ...extra }) as unknown as Adventure;

describe('servedCopyMatches: Play together only for an adventure a friend can load', () => {
  it('the served copy at the same version', async () => {
    const a = adv('tilly');
    expect(await servedCopyMatches(a, async (id) => (id === 'tilly' ? adv('tilly') : null))).toBe(true);
  });
  it('not a package nobody else has, a different version, or a bad id', async () => {
    expect(await servedCopyMatches(adv('pkg'), async () => null)).toBe(false);
    expect(await servedCopyMatches(adv('tilly'), async () => adv('tilly', { items: [] }))).toBe(false);
    let asked = false;
    expect(await servedCopyMatches(adv('../etc'), async () => { asked = true; return adv('../etc'); })).toBe(false);
    expect(asked).toBe(false);
  });
});

describe('whenSettled: the switch waits for the game to have no timed work', () => {
  const clock = () => { let t = 0; return { now: () => t, wait: async (ms: number) => { t += ms; } }; };
  it('at once when settled, later when it settles, false when it never does', async () => {
    expect(await whenSettled(() => true, clock())).toBe(true);
    let n = 0;
    expect(await whenSettled(() => ++n > 3, clock())).toBe(true);
    expect(n).toBe(4);
    expect(await whenSettled(() => false, { ...clock(), timeoutMs: 1000, everyMs: 100 })).toBe(false);
  });
});

/** In-memory transports: a message reaches its addressee at once. */
function bus() {
  const ends = new Map<string, Set<(from: string, data: string) => void>>();
  return (id: string): Transport => {
    ends.set(id, new Set());
    return {
      selfId: id,
      send: (to, data) => { for (const l of [...(ends.get(to) ?? [])]) l(id, data); },
      onMessage: (cb) => { ends.get(id)!.add(cb); return () => ends.get(id)!.delete(cb); },
      close: () => {},
    };
  };
}

/** A game whose state is the list of things done in it. */
function game(log: string[]): GameHooks & { log: string[]; restored: number } {
  const g = {
    adventureId: 'tilly', adventureHash: adventureHash({ id: 'tilly' }), log, restored: 0,
    validate: () => true, apply: (cmd: unknown) => { g.log.push(JSON.stringify(cmd)); },
    snapshot: () => ({ snap: { log: [...g.log] }, rng: 7 }),
    restore: (snap: unknown) => { g.log = [...(snap as { log: string[] }).log]; g.restored++; return true; },
    atRest: () => true, idle: () => true, hash: () => adventureHash(g.log),
  };
  return g;
}

describe('a game played alone, opened to friends mid-game', () => {
  it('the lobby names the game on before anyone has joined; a friend who comes later is told it, with its version', () => {
    const make = bus();
    const host = new LobbySession(make('h'), { role: 'host', name: 'Ann' });
    // hostGame: the pick and the game, at once, with nobody else here
    host.choose('tilly', { hash: 'abc123', title: 'Tilly' });
    const g = host.startGame('tilly', 'abc123');
    let seen: LobbyState | null = null;
    const guest = new LobbySession(make('g'), { role: 'guest', name: 'Sam', hostId: 'h' }, { state: (s) => { seen = s; } });
    expect(seen!.game).toEqual(g);
    expect(seen!.pickInfo).toMatchObject({ adventure: 'tilly', hash: 'abc123' });
    // End co-op on the host's chip: the friends' game ends, the lobby stays
    host.endGame();
    expect(seen!.game).toBeNull();
    expect(host.state.players).toHaveLength(2);
    guest.close(); host.close();
  });

  it("the host's co-op session, made over a game already played, welcomes a friend into that state, late", async () => {
    const make = bus();
    const hostGame = game(['walked', 'took the magnet', 'score 4']);
    const started: boolean[] = [];
    const host = new CoopSession(make('H'), hostGame, { started: (l) => started.push(l) }, { role: 'host', name: 'Ann' });
    await Promise.resolve();
    expect(host.isStarted).toBe(true);
    expect(started).toEqual([false]);   // no start gate for a game already on screen
    const guestGame = game([]);
    const late: boolean[] = [];
    const guest = new CoopSession(make('G'), guestGame, { started: (l) => late.push(l) }, { role: 'guest', name: 'Sam', hostId: 'H' });
    expect(late).toEqual([true]);       // the opening is skipped: straight into the game as it stands
    expect(guestGame.log).toEqual(['walked', 'took the magnet', 'score 4']);
    expect(guestGame.restored).toBe(1);
    host.request({ k: 'click', obj: 'door', verb: 'hand' });
    expect(guestGame.log).toEqual(hostGame.log);
    guest.close(); host.close();
  });
});
