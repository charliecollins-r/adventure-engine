import { describe, expect, it } from 'vitest';
import { MAX_MESSAGE_BYTES, PROTOCOL_VERSION, cleanName, encode, parse, parseCmd, type Msg } from './protocol';

const P = (o: unknown) => parse(JSON.stringify(o));
const players = [{ id: 'host', name: 'Ann', slot: 0 }, { id: 'g1', name: 'Bo', slot: 1 }];

describe('protocol.parse: every valid message', () => {
  const valid: Msg[] = [
    { t: 'hello', v: PROTOCOL_VERSION, name: 'Ann', adventure: 'tilly', hash: 'abc123' },
    { t: 'welcome', v: PROTOCOL_VERSION, you: 1, players, seq: 0, snap: { view: 'room' }, rng: 12345, started: false, ctl: { mode: 'driver', driver: 0 } },
    { t: 'welcome', v: PROTOCOL_VERSION, you: 3, players, seq: 7, snap: {}, rng: null, started: true, ctl: { mode: 'free', driver: 2 } },
    { t: 'refuse', reason: 'The game is full.' },
    { t: 'req', cmd: { k: 'click', obj: 'door', verb: 'hand' } },
    { t: 'cmd', seq: 1, by: 2, cmd: { k: 'walk', x: 100, y: 400 } },
    { t: 'sync', seq: 4, snap: { view: 'room' }, rng: 0 },
    { t: 'hash', seq: 4, h: 'zz9' },
    { t: 'needsync', seq: 4 },
    { t: 'players', players },
    { t: 'cursor', x: 10.5, y: 20, verb: 'look' },
    { t: 'cursor', x: 10, y: 20, verb: 'hand', item: 'key', slot: 2 },
    { t: 'ping', at: 1700000000000 },
    { t: 'bye' },
    { t: 'start' },
    { t: 'control', mode: 'driver', driver: 1 },
    { t: 'control', mode: 'free', driver: 0 },
    { t: 'suggestion', id: 3, by: 2, cmd: { k: 'click', obj: 'horse', verb: 'hand' }, x: 400, y: 300 },
    { t: 'suggestion', id: 4, by: 1, cmd: { k: 'wkey', i: 2 }, x: 10, y: 20 },
    { t: 'pass', to: 3 },
    { t: 'askdrive' },
    { t: 'asks', by: 1 },
  ];
  for (const m of valid) {
    it(`accepts ${m.t}${'cmd' in m ? ` (${m.cmd.k})` : ''}`, () => {
      expect(parse(encode(m))).toEqual(m);
    });
  }

  it('accepts every command kind', () => {
    const cmds = [
      { k: 'click', obj: 'door', verb: 'look' },
      { k: 'click', obj: 'door', verb: 'use_item', item: 'key', x: 5, y: 6 },
      { k: 'walk', x: 0, y: 0 },
      { k: 'combine', a: 'a', b: 'b' },
      { k: 'examine', item: 'key' },
      { k: 'choose', i: 0 },
      { k: 'wkey' },
      { k: 'wsubmit', entry: ['1', '2', '3'] },
      { k: 'wclose' },
      { k: 'intronext' },
      { k: 'introdone' },
      { k: 'cutend' },
      { k: 'rhythm', solved: true },
      { k: 'action', id: 'crawl' },
      { k: 'back' },
      { k: 'skip' },
      { k: 'closeup' },
    ];
    for (const c of cmds) expect(parseCmd(c)).toEqual(c);
  });

  it('drops unknown keys from a command', () => {
    expect(parseCmd({ k: 'back', evil: '<script>' })).toEqual({ k: 'back' });
    expect(parseCmd({ k: 'walk', x: 1, y: 2, extra: 1 })).toEqual({ k: 'walk', x: 1, y: 2 });
  });

  it('cleans names inside hello and players', () => {
    const h = P({ t: 'hello', v: 1, name: '‮Ann\u0007', adventure: 's', hash: 'h' });
    expect(h).toMatchObject({ name: 'Ann' });
    const p = P({ t: 'players', players: [{ id: 'x', name: '​​', slot: 0 }] });
    expect(p).toEqual({ t: 'players', players: [{ id: 'x', name: 'Player', slot: 0 }] });
  });
});

describe('protocol.parse: rejects', () => {
  it('things that are not messages', () => {
    for (const raw of ['', 'not json', 'null', '[]', '42', '"hello"', '{}', '{"t":5}', '{"t":"nope"}']) expect(parse(raw)).toBeNull();
    expect(parse(undefined as unknown as string)).toBeNull();
  });

  it('missing fields', () => {
    expect(P({ t: 'hello', v: 1, name: 'A', adventure: 's' })).toBeNull();
    expect(P({ t: 'hello', v: 1, adventure: 's', hash: 'h' })).toBeNull();
    expect(P({ t: 'welcome', v: 1, you: 1, players, seq: 0, rng: null })).toBeNull();          // no snap
    expect(P({ t: 'welcome', v: 1, you: 1, players, seq: 0, snap: {}, rng: null })).toBeNull(); // no started
    expect(P({ t: 'welcome', v: 1, you: 1, players, seq: 0, snap: {}, rng: null, started: 'yes' })).toBeNull();
    expect(P({ t: 'welcome', v: 1, you: 1, players, seq: 0, snap: {} })).toBeNull();          // rng undefined
    expect(P({ t: 'cmd', seq: 1, cmd: { k: 'back' } })).toBeNull();                           // no by
    expect(P({ t: 'req' })).toBeNull();
    expect(P({ t: 'sync', seq: 1, rng: null })).toBeNull();
    expect(P({ t: 'hash', seq: 1 })).toBeNull();
    expect(P({ t: 'needsync' })).toBeNull();
    expect(P({ t: 'refuse' })).toBeNull();
    expect(P({ t: 'cursor', x: 1, y: 2 })).toBeNull();
    expect(P({ t: 'ping' })).toBeNull();
  });

  it('wrong types', () => {
    expect(P({ t: 'hello', v: '1', name: 'A', adventure: 's', hash: 'h' })).toBeNull();
    expect(P({ t: 'hello', v: 1, name: 7, adventure: 's', hash: 'h' })).toBeNull();
    expect(P({ t: 'welcome', v: 1, you: 1, players, seq: 0, snap: [], rng: null })).toBeNull();      // snap an array
    expect(P({ t: 'welcome', v: 1, you: 1, players, seq: 0, snap: 'x', rng: null })).toBeNull();
    expect(P({ t: 'welcome', v: 1, you: 1, players: 'all', seq: 0, snap: {}, rng: null })).toBeNull();
    expect(P({ t: 'sync', seq: 1, snap: null, rng: null })).toBeNull();
    expect(P({ t: 'cursor', x: '1', y: 2, verb: 'look' })).toBeNull();
    expect(P({ t: 'cmd', seq: 1, by: 0, cmd: 'back' })).toBeNull();
    expect(P({ t: 'rhythm' })).toBeNull();
    expect(parseCmd({ k: 'rhythm', solved: 'yes' })).toBeNull();
    expect(parseCmd({ k: 'wsubmit', entry: [1, 2] })).toBeNull();
    expect(parseCmd({ k: 'wsubmit', entry: '12' })).toBeNull();
    expect(parseCmd({ k: 'click', obj: 'door', verb: 'kick' })).toBeNull();
    expect(parseCmd({ k: 'click', obj: 'door', verb: 'use_item' })).toBeNull();               // use_item needs an item
    expect(parseCmd({ k: 'click', obj: 'door', verb: 'look', item: 'key' })).toBeNull();      // and only use_item has one
    expect(parseCmd({ k: 'click', obj: 'door', verb: 'look', x: 5 })).toBeNull();             // a point needs both
    expect(parseCmd({ k: 'combine', a: 'key', b: 'key' })).toBeNull();
    expect(parseCmd(null)).toBeNull();
    expect(parseCmd([])).toBeNull();
    expect(parseCmd({ k: 7 })).toBeNull();
  });

  it('bad numbers: NaN, infinities, negatives, fractions, huge', () => {
    // JSON cannot carry NaN or Infinity (they become null), so hand-written text tests them
    expect(parse('{"t":"walk","x":NaN,"y":1}')).toBeNull();
    expect(P({ t: 'req', cmd: { k: 'walk', x: NaN, y: 1 } })).toBeNull();
    expect(P({ t: 'req', cmd: { k: 'walk', x: Infinity, y: 1 } })).toBeNull();
    expect(P({ t: 'req', cmd: { k: 'walk', x: 1e9, y: 1 } })).toBeNull();
    expect(P({ t: 'req', cmd: { k: 'walk', x: -500, y: 1 } })).toBeNull();
    expect(P({ t: 'req', cmd: { k: 'walk', x: 1, y: 901 } })).toBeNull();
    expect(P({ t: 'req', cmd: { k: 'choose', i: -1 } })).toBeNull();
    expect(P({ t: 'req', cmd: { k: 'choose', i: 1.5 } })).toBeNull();
    expect(P({ t: 'req', cmd: { k: 'choose', i: 64 } })).toBeNull();
    expect(P({ t: 'req', cmd: { k: 'choose', i: 0, q: '3t0r6jzosn' } })).toEqual({ t: 'req', cmd: { k: 'choose', i: 0, q: '3t0r6jzosn' } });
    for (const q of ['', 'UPPER', 'a'.repeat(17), 'a-b', 5, null]) expect(P({ t: 'req', cmd: { k: 'choose', i: 0, q } })).toBeNull();
    expect(P({ t: 'cmd', seq: 0, by: 0, cmd: { k: 'back' } })).toBeNull();                    // commands start at 1
    expect(P({ t: 'cmd', seq: 2 ** 40, by: 0, cmd: { k: 'back' } })).toBeNull();
    expect(P({ t: 'cmd', seq: 1, by: 4, cmd: { k: 'back' } })).toBeNull();                    // slots 0-3
    expect(P({ t: 'cmd', seq: 1, by: -1, cmd: { k: 'back' } })).toBeNull();
    expect(P({ t: 'welcome', v: 1, you: 4, players, seq: 0, snap: {}, rng: null })).toBeNull();
    expect(P({ t: 'welcome', v: 1, you: 1, players, seq: -1, snap: {}, rng: null })).toBeNull();
    expect(P({ t: 'welcome', v: 1, you: 1, players, seq: 0, snap: {}, rng: 2 ** 32 })).toBeNull();
    expect(P({ t: 'welcome', v: 1, you: 1, players, seq: 0, snap: {}, rng: -1 })).toBeNull();
    expect(P({ t: 'sync', seq: 1, snap: {}, rng: 0.5 })).toBeNull();
    expect(P({ t: 'hash', seq: -3, h: 'a' })).toBeNull();
    expect(P({ t: 'needsync', seq: 1.25 })).toBeNull();
    expect(P({ t: 'hello', v: 1001, name: 'A', adventure: 's', hash: 'h' })).toBeNull();
    expect(P({ t: 'ping', at: -1 })).toBeNull();
    expect(P({ t: 'ping', at: 2 ** 60 })).toBeNull();
    expect(P({ t: 'cursor', x: 2000, y: 2, verb: 'look' })).toBeNull();
    expect(P({ t: 'cursor', x: 1, y: 2, verb: 'look', slot: 4 })).toBeNull();
    expect(P({ t: 'players', players: [{ id: 'a', name: 'A', slot: 7 }] })).toBeNull();
  });

  it('over-long and empty strings', () => {
    const long = 'x'.repeat(129);
    expect(P({ t: 'hello', v: 1, name: 'A', adventure: long, hash: 'h' })).toBeNull();
    expect(P({ t: 'hello', v: 1, name: 'A', adventure: 's', hash: 'h'.repeat(65) })).toBeNull();
    expect(P({ t: 'hello', v: 1, name: 'A', adventure: '', hash: 'h' })).toBeNull();
    expect(P({ t: 'req', cmd: { k: 'click', obj: long, verb: 'look' } })).toBeNull();
    expect(P({ t: 'req', cmd: { k: 'click', obj: '', verb: 'look' } })).toBeNull();
    expect(P({ t: 'req', cmd: { k: 'action', id: long } })).toBeNull();
    expect(P({ t: 'req', cmd: { k: 'examine', item: long } })).toBeNull();
    expect(P({ t: 'req', cmd: { k: 'wsubmit', entry: ['x'.repeat(33)] } })).toBeNull();
    expect(P({ t: 'req', cmd: { k: 'wsubmit', entry: Array(33).fill('1') } })).toBeNull();
    expect(P({ t: 'hash', seq: 1, h: 'h'.repeat(33) })).toBeNull();
    expect(P({ t: 'cursor', x: 1, y: 2, verb: 'v'.repeat(17) })).toBeNull();
    expect(P({ t: 'cursor', x: 1, y: 2, verb: 'look', item: long })).toBeNull();
    expect(P({ t: 'players', players: [{ id: long, name: 'A', slot: 0 }] })).toBeNull();
  });

  it('caps a refusal reason and too many players', () => {
    expect(P({ t: 'refuse', reason: 'r'.repeat(5000) })).toEqual({ t: 'refuse', reason: 'r'.repeat(200) });
    const five = [0, 1, 2, 3, 3].map((slot, i) => ({ id: `p${i}`, name: 'A', slot }));
    expect(P({ t: 'players', players: five })).toBeNull();
    expect(P({ t: 'players', players: [] })).toBeNull();
  });

  it('a message bigger than the cap', () => {
    const snap = { pad: 'x'.repeat(MAX_MESSAGE_BYTES) };
    const raw = JSON.stringify({ t: 'sync', seq: 1, snap, rng: null });
    expect(raw.length).toBeGreaterThan(MAX_MESSAGE_BYTES);
    expect(parse(raw)).toBeNull();
    const fits = JSON.stringify({ t: 'sync', seq: 1, snap: { pad: 'x'.repeat(MAX_MESSAGE_BYTES - 100) }, rng: null });
    expect(fits.length).toBeLessThanOrEqual(MAX_MESSAGE_BYTES);
    expect(parse(fits)).not.toBeNull();
  });

  it('unknown command kinds', () => {
    for (const k of ['eval', 'teleport', 'set_flag', '__proto__', 'constructor', '']) {
      expect(P({ t: 'req', cmd: { k } })).toBeNull();
      expect(P({ t: 'cmd', seq: 1, by: 0, cmd: { k } })).toBeNull();
    }
  });
});

describe('cleanName', () => {
  it('strips control characters', () => {
    expect(cleanName('A\u0000n\u001fn\u007f\u0085\u009f')).toBe('Ann');
    expect(cleanName('Ann\nBo\tC\r')).toBe('AnnBoC');
  });
  it('strips zero-width and bidi characters', () => {
    expect(cleanName('​A‌‍n‎‏n')).toBe('Ann');
    expect(cleanName('‪A‫‬n‭‮n')).toBe('Ann');
    expect(cleanName('⁦A⁧⁨n⁩n')).toBe('Ann');
    expect(cleanName('evil‮gnp.exe')).toBe('evilgnp.exe');
  });
  it('keeps ordinary letters, accents and emoji-free punctuation', () => {
    expect(cleanName('Zoë O’Brien-Smith')).toBe('Zoë O’Brien-Smith');
    expect(cleanName('  spaced  ')).toBe('spaced');
  });
  it('limits the length to 32', () => {
    expect(cleanName('x'.repeat(100))).toHaveLength(32);
  });
  it('falls back to "Player" when nothing is left', () => {
    expect(cleanName('')).toBe('Player');
    expect(cleanName('   ')).toBe('Player');
    expect(cleanName('‮​\u0000')).toBe('Player');
  });
});

describe('protocol: cursor sets (cosmetic)', () => {
  const P = (o: unknown) => parse(JSON.stringify(o));
  it('keeps a cursor set id only when it is in the catalog, and the cursor either way', () => {
    expect(P({ t: 'cursor', x: 1, y: 2, verb: 'look', cs: 'moonsilver' })).toEqual({ t: 'cursor', x: 1, y: 2, verb: 'look', cs: 'moonsilver' });
    for (const cs of ['classic', 'golden', '', 'x'.repeat(500), 5, null, {}, ['moonsilver'], '__proto__', 'Moonsilver']) {
      expect(P({ t: 'cursor', x: 1, y: 2, verb: 'look', cs })).toEqual({ t: 'cursor', x: 1, y: 2, verb: 'look' });
    }
  });
});

describe('protocol: the shared keypad and action cursors (version 3)', () => {
  it('a key press carries its key index; Clear has no payload', () => {
    expect(parseCmd({ k: 'wkey', i: 3 })).toEqual({ k: 'wkey', i: 3 });
    expect(parseCmd({ k: 'wkey' })).toEqual({ k: 'wkey' });
    expect(parseCmd({ k: 'wclear', x: 1 })).toEqual({ k: 'wclear' });
  });
  it('rejects a bad key index', () => {
    for (const i of [-1, 64, 1.5, '2', null, NaN, Infinity]) expect(parseCmd({ k: 'wkey', i })).toBeNull();
  });
  it('a cursor may name the thing under it, as a short id', () => {
    const m = parse(encode({ t: 'cursor', x: 10, y: 20, verb: 'look', obj: 'toy_chest' } as Msg));
    expect(m).toMatchObject({ t: 'cursor', obj: 'toy_chest' });
    expect(parse(JSON.stringify({ t: 'cursor', x: 1, y: 1, verb: 'look', obj: 7 }))).toBeNull();
    expect(parse(JSON.stringify({ t: 'cursor', x: 1, y: 1, verb: 'look', obj: 'x'.repeat(500) }))).toBeNull();
  });
  it('a cursor may name the keypad key under it, by index', () => {
    expect(parse(encode({ t: 'cursor', x: 1, y: 1, verb: 'hand', key: 5 } as Msg))).toMatchObject({ key: 5 });
    for (const key of [-1, 64, 2.5, '1']) expect(parse(JSON.stringify({ t: 'cursor', x: 1, y: 1, verb: 'hand', key }))).toBeNull();
  });
  it('is version 6 (the game is named `adventure` on the wire), so an older build is refused rather than playing by other rules', () => {
    expect(PROTOCOL_VERSION).toBe(6);
  });
});

describe('protocol: the host keeps time (version 5)', () => {
  it('a command may carry how the host saw it: where he stood and whether it was "next line"', () => {
    const m = P({ t: 'cmd', seq: 3, by: 1, cmd: { k: 'walk', x: 1, y: 2 }, st: { at: { x: 401.25, y: 600, f: 'left' }, next: false } });
    expect(m).toEqual({ t: 'cmd', seq: 3, by: 1, cmd: { k: 'walk', x: 1, y: 2 }, st: { at: { x: 401.25, y: 600, f: 'left' }, next: false } });
    expect(P({ t: 'cmd', seq: 3, by: 1, cmd: { k: 'skip' }, st: {} })).toMatchObject({ st: {} });
    expect(P({ t: 'cmd', seq: 3, by: 1, cmd: { k: 'skip' }, st: { junk: 1 } })).toEqual({ t: 'cmd', seq: 3, by: 1, cmd: { k: 'skip' }, st: {} });
    for (const st of [5, 'x', [], { at: { x: 1 } }, { at: { x: 5000, y: 1 } }, { at: { x: 1, y: 1, f: 'sideways' } }, { at: { x: NaN, y: 1 } }, { next: 'yes' }]) {
      expect(P({ t: 'cmd', seq: 3, by: 1, cmd: { k: 'skip' }, st })).toBeNull();
    }
  });
  it('a beat names timed work by a short id and which way it went', () => {
    expect(P({ t: 'beat', seq: 4, id: 'abc123xyz', v: 1 })).toEqual({ t: 'beat', seq: 4, id: 'abc123xyz', v: 1 });
    for (const bad of [{ id: '' }, { id: 'A' }, { id: 'a'.repeat(17) }, { id: 'a/b' }, { id: 7 }, { v: 4 }, { v: -1 }, { v: 0.5 }, { seq: -1 }]) {
      expect(P({ t: 'beat', seq: 4, id: 'abc', v: 0, ...bad })).toBeNull();
    }
  });
  it('a tick carries the clock\'s steps, each a positive number no longer than a quarter second, 64 at most', () => {
    expect(P({ t: 'tick', seq: 0, d: [0.016, 0.25] })).toEqual({ t: 'tick', seq: 0, d: [0.016, 0.25] });
    for (const d of [[], [0], [-0.1], [0.26], ['0.1'], [null], new Array(65).fill(0.1), 'x', [1e308]]) {
      expect(P({ t: 'tick', seq: 0, d })).toBeNull();
    }
  });

  it("a tick may name the host's clock before its steps: a finite number from 0 to ten million seconds", () => {
    expect(P({ t: 'tick', seq: 0, d: [0.1], c: 70.30000000000001 })).toEqual({ t: 'tick', seq: 0, d: [0.1], c: 70.30000000000001 });
    for (const c of [-1, 1e8, Infinity, NaN, '70', null]) expect(P({ t: 'tick', seq: 0, d: [0.1], c })).toBeNull();
  });
});

describe('protocol.parse: the shared keypad entry sent with the state', () => {
  const pad = { wid: 'door_lock', entry: [{ i: 0, slot: 0 }, { i: 3, slot: 2 }] };
  it('carries it on welcome and sync', () => {
    const w = P({ t: 'welcome', v: 3, you: 1, players: [{ id: 'h', name: 'H', slot: 0 }], seq: 2, snap: {}, rng: null, started: true, ctl: { mode: 'driver', driver: 0 }, pad });
    expect(w).toMatchObject({ t: 'welcome', pad });
    expect(P({ t: 'sync', seq: 2, snap: {}, rng: null, pad })).toMatchObject({ t: 'sync', pad });
  });
  it('leaves it out when absent', () => {
    expect(P({ t: 'sync', seq: 2, snap: {}, rng: null })).not.toHaveProperty('pad');
  });
  it('drops unknown keys inside an entry', () => {
    const m = P({ t: 'sync', seq: 2, snap: {}, rng: null, pad: { wid: 'x', entry: [{ i: 1, slot: 1, evil: '<b>' }], more: 1 } });
    expect(m).toMatchObject({ pad: { wid: 'x', entry: [{ i: 1, slot: 1 }] } });
    expect(JSON.stringify(m)).not.toContain('evil');
  });
  it('rejects a bad entry: key or slot out of range, fractions, too long, no widget id', () => {
    const bad = [
      { wid: 'x', entry: [{ i: 64, slot: 0 }] }, { wid: 'x', entry: [{ i: 0, slot: 4 }] }, { wid: 'x', entry: [{ i: 0.5, slot: 0 }] },
      { wid: 'x', entry: Array.from({ length: 33 }, () => ({ i: 0, slot: 0 })) }, { entry: [] }, { wid: '', entry: [] },
      { wid: 'x', entry: 'abc' }, 'pad', null,
    ];
    for (const b of bad) expect(P({ t: 'sync', seq: 2, snap: {}, rng: null, pad: b })).toBeNull();
  });
});

describe('protocol.parse: what is open on the host screen, sent with the state', () => {
  it('carries widget, dialogue and close-up names and drops the rest', () => {
    const m = P({ t: 'sync', seq: 1, snap: {}, rng: null, open: { widget: 'lock', dialogue: 'Hoo?', closeup: 'c.webp', effects: [{ type: 'game_over' }] } });
    expect(m).toMatchObject({ open: { widget: 'lock', dialogue: 'Hoo?', closeup: 'c.webp' } });
    expect(JSON.stringify(m)).not.toContain('game_over');
  });
  it('rejects wrong types and huge texts', () => {
    for (const open of [{ widget: 3 }, { dialogue: 'x'.repeat(2001) }, { closeup: '' }, 'lock', [1]]) {
      expect(P({ t: 'sync', seq: 1, snap: {}, rng: null, open })).toBeNull();
    }
  });
});

describe('protocol.parse: driver mode messages are strict', () => {
  const bad: unknown[] = [
    { t: 'control', mode: 'chaos', driver: 0 },
    { t: 'control', mode: 'driver', driver: 4 },
    { t: 'control', mode: 'driver' },
    { t: 'suggestion', id: 1, by: 1, cmd: { k: 'skip' }, x: 1, y: 1 },          // not a suggestable command
    { t: 'suggestion', id: 0, by: 1, cmd: { k: 'walk', x: 1, y: 1 }, x: 1, y: 1 },
    { t: 'suggestion', id: 1, by: 9, cmd: { k: 'walk', x: 1, y: 1 }, x: 1, y: 1 },
    { t: 'suggestion', id: 1, by: 1, cmd: { k: 'walk', x: 1, y: 1 }, x: 5000, y: 1 },
    { t: 'suggestion', id: 1, by: 1, cmd: { k: 'click', obj: 'x', verb: 'eat' }, x: 1, y: 1 },
    { t: 'pass', to: -1 }, { t: 'pass', to: 'Sam' }, { t: 'asks' }, { t: 'asks', by: 7 },
  ];
  for (const m of bad) it(`rejects ${JSON.stringify(m)}`, () => expect(P(m)).toBeNull());
  it('a welcome without who drives is rejected', () => {
    expect(P({ t: 'welcome', v: PROTOCOL_VERSION, you: 1, players, seq: 0, snap: {}, rng: null, started: false })).toBeNull();
  });
});
