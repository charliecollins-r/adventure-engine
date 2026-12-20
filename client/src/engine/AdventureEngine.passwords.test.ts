import { afterEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import { codeProblem, findPassword, inlinePasswords, loadReachedCodes, normalizeCode, passwordEffects, saveReachedCodes, startingPassword } from './passwords';
import type { Password, Adventure } from './types';

/** Passwords (setting.passwords): a code starts a fresh game in a later state; the game shows each code when he gets there. */
const obj = (id: string, interactions: unknown[], extra: object = {}) => ({ id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true, interactions, ...extra });
const PASSWORDS: Password[] = [
  { id: 'kite', title: 'Day 2: the kite is read', code: 'KITE-47', from_dev_skip: 0, effects: [{ type: 'add_score', points: 5 }],
    reveal_when: [{ type: 'flag_is', flag: 'kite_read' }] },
  { id: 'yard', title: 'Out in the yard', code: 'yard bird', effects: [{ type: 'add_item', item: 'spork' }, { type: 'set_view', view: 'yard' }],
    reveal_when: [{ type: 'view_is', view: 'yard' }] },
];
const adventure = (passwords: Password[] = PASSWORDS) => ({
  schema_version: '1.0', metadata: { id: 'pw-test', title: 'Passwords' },
  setting: {
    initial_view: 'cell', passwords,
    dev_skip: [{ label: 'Skip: kite read', effects: [{ type: 'set_flag', flag: 'kite_read', value: 'true' }, { type: 'add_item', item: 'kite' }, { type: 'hide_object', object: 'kite_on_floor' }] }],
  },
  phases: [{ id: 'p1', on_enter: [{ type: 'message', text: 'The opening line.' }] }],
  flags: {}, items: [{ id: 'kite', name: 'Kite' }, { id: 'spork', name: 'Spork' }],
  views: [
    { id: 'cell', name: 'The Cell', background_key: 'cell', objects: ['kite_on_floor', 'door'] },
    { id: 'yard', name: 'The Yard', background_key: 'yard', objects: [] },
  ],
  objects: [
    obj('kite_on_floor', [{ verb: 'hand', when: [], then: [{ type: 'set_flag', flag: 'kite_read', value: 'true' }, { type: 'add_item', item: 'kite' }, { type: 'hide_object', object: 'kite_on_floor' }, { type: 'message', text: 'A kite.' }] }]),
    obj('door', [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'yard' }] }]),
  ],
} as unknown as Adventure);

describe('password codes', () => {
  it('match without case, spaces or hyphens', () => {
    expect(normalizeCode(' kite-47 ')).toBe('KITE47');
    const s = adventure();
    expect(findPassword(s, 'Kite 47')?.id).toBe('kite');
    expect(findPassword(s, 'YARDBIRD')?.id).toBe('yard');
  });

  it('a wrong or empty code opens nothing', () => {
    const s = adventure();
    expect(findPassword(s, 'KITE48')).toBeNull();
    expect(findPassword(s, '')).toBeNull();
    expect(findPassword(adventure([]), 'KITE47')).toBeNull();
  });

  it('says what is wrong with a code as written', () => {
    expect(codeProblem('KITE-47')).toBeNull();
    expect(codeProblem('TEDDY')).toBeNull();
    expect(codeProblem('ABC')).toMatch(/4 to 12/);
    expect(codeProblem('CELL-D14')).toMatch(/0 or 1/);
    expect(codeProblem('KITE!')).toMatch(/letters, digits/);
    expect(codeProblem('')).toMatch(/no code/);
  });
});

describe('startFromPassword', () => {
  it('builds the state from its dev_skip entry and its own effects, past the opening', () => {
    const s = adventure();
    const e = new AdventureEngine(s, { begin: false });
    e.startFromPassword(findPassword(s, 'kite47')!);
    expect(e.getFlags().kite_read).toBe('true');
    expect(e.getInventoryIds()).toEqual(['kite']);
    expect(e.isObjectShown('kite_on_floor')).toBe(false);
    expect(e.getScore()).toBe(5);
    expect(e.getMessages()).not.toContain('The opening line.');
    expect(e.getJournal().recent.map((j) => j.text)).not.toContain('The opening line.');
  });

  it('is the same state as the shortcut a tester presses (runEffects)', () => {
    const s = adventure();
    const a = new AdventureEngine(s, { begin: false });
    a.startFromPassword(s.setting.passwords![0]);
    const b = new AdventureEngine(s, { begin: false });
    b.runEffects(passwordEffects(s, s.setting.passwords![0]));
    const pick = (x: AdventureEngine) => { const { journal: _j, journalPinned: _p, journalSeq: _q, ...rest } = x.snapshot() as unknown as Record<string, unknown>; return rest; };
    expect(pick(a)).toEqual(pick(b));
  });

  it('counts the codes already reached as shown, without revealing them again', () => {
    const s = adventure();
    const e = new AdventureEngine(s, { begin: false });
    e.startFromPassword(findPassword(s, 'yard bird')!);
    expect(e.currentViewId).toBe('yard');
    expect(e.getRevealedPasswords()).toContain('yard');
    expect(e.takePasswordReveals()).toEqual([]);
  });

  it('counts every earlier code as reached, so its banner never pops up later in the game', () => {
    // the yard code's state doesn't set kite_read: before, picking up the kite later revealed KITE-47 mid-game
    const s = adventure();
    const e = new AdventureEngine(s, { begin: false });
    e.startFromPassword(findPassword(s, 'yard bird')!);
    expect(e.getRevealedPasswords()).toEqual(expect.arrayContaining(['kite', 'yard']));
    e.interact('kite_on_floor', 'hand');
    expect(e.takePasswordReveals()).toEqual([]);
  });

  it('leaves later codes to be revealed when their moment comes', () => {
    const s = adventure();
    const e = new AdventureEngine(s, { begin: false });
    e.startFromPassword(findPassword(s, 'kite47')!);
    expect(e.getRevealedPasswords()).toEqual(['kite']);
    e.interact('door', 'move');
    expect(e.takePasswordReveals().map((p) => p.id)).toEqual(['yard']);
  });
});

describe('revealing a password', () => {
  it('shows each code once, when its reveal_when first holds, and pins it in the journal', () => {
    const e = new AdventureEngine(adventure());
    expect(e.takePasswordReveals()).toEqual([]);
    e.interact('kite_on_floor', 'hand');
    const r = e.takePasswordReveals();
    expect(r.map((p) => p.id)).toEqual(['kite']);
    expect(e.getJournal().pinned.map((j) => j.text)).toContain('Password for "Day 2: the kite is read": KITE-47');
    expect(e.takePasswordReveals()).toEqual([]);   // taken
    e.interact('door', 'move');
    expect(e.takePasswordReveals().map((p) => p.id)).toEqual(['yard']);
    expect(e.getRevealedPasswords().sort()).toEqual(['kite', 'yard']);
  });

  it('an Undo does not take a code back, and it is not revealed twice', () => {
    const e = new AdventureEngine(adventure());
    const snap = e.snapshot();
    e.interact('kite_on_floor', 'hand');
    expect(e.takePasswordReveals()).toHaveLength(1);
    e.restore(snap);
    e.interact('kite_on_floor', 'hand');
    expect(e.takePasswordReveals()).toEqual([]);
    expect(e.getRevealedPasswords()).toEqual(['kite']);
  });

  it('a password with no reveal_when is never shown', () => {
    const e = new AdventureEngine(adventure([{ id: 'secret', title: 'Secret', code: 'SECRET', effects: [] }]));
    e.interact('door', 'move');
    expect(e.takePasswordReveals()).toEqual([]);
  });
});

describe('isAtRest: when the player may show a reached code', () => {
  afterEach(() => { vi.useRealTimers(); });
  const staged = () => [...(adventure([]).objects as unknown[]),
    obj('crack', [{ verb: 'hand', when: [], then: [{ type: 'play_pose', object: 'kneel', seconds: 2 }, { type: 'set_flag', flag: 'caught', value: 'true' }] }]),
    obj('kneel', [], { initially_visible: false }),
    obj('clock', [{ verb: 'hand', when: [], then: [{ type: 'delay_then', seconds: 60, effects: [{ type: 'set_flag', flag: 'kettle', value: 'true' }] }] }]),
  ];
  const s2 = () => { const s = adventure([]); return { ...s, objects: staged(), views: [{ ...s.views[0], objects: ['kite_on_floor', 'door', 'crack', 'kneel', 'clock'] }, s.views[1]] } as unknown as Adventure; };

  it('is false while a pose plays, true once it ends', () => {
    vi.useFakeTimers();
    const e = new AdventureEngine(s2(), { begin: false });
    expect(e.isAtRest()).toBe(true);
    e.interact('crack', 'hand');
    expect(e.isAtRest()).toBe(false);
    vi.advanceTimersByTime(2100);
    expect(e.isAtRest()).toBe(true);
  });

  it('ignores a plain timer a long way off (unlike isBusy)', () => {
    vi.useFakeTimers();
    const e = new AdventureEngine(s2(), { begin: false });
    e.interact('clock', 'hand');
    expect(e.isBusy()).toBe(true);
    expect(e.isAtRest()).toBe(true);
  });

  it('waits out a staged pause outside any action (an opening sequence before its first line)', () => {
    vi.useFakeTimers();
    const base = s2();
    const e = new AdventureEngine({ ...base, phases: [{ id: 'p1', on_enter: [{ type: 'sequence', beats: [
      { effects: [{ type: 'message', text: 'First line.' }], wait: 2.2 }] }] }] } as unknown as Adventure);
    expect(e.isAtRest()).toBe(false);   // the pause before her first line is part of the moment
    vi.advanceTimersByTime(2300);
    expect(e.isAtRest()).toBe(false);   // now she is saying it
    vi.advanceTimersByTime(10000);
    expect(e.isAtRest()).toBe(true);
  });
});

describe('bonus points (add_score bonus: true)', () => {
  it('count apart from the score, once per id', () => {
    const s = adventure([]);
    const e = new AdventureEngine({ ...s, objects: [...s.objects, obj('giggle', [{ verb: 'hand', when: [], then: [{ type: 'add_score', id: 'g1', points: 1, bonus: true }, { type: 'add_score', id: 'main', points: 2 }] }])],
      views: [{ ...s.views[0], objects: ['kite_on_floor', 'door', 'giggle'] }, s.views[1]] } as unknown as Adventure, { begin: false });
    e.interact('giggle', 'hand');
    e.interact('giggle', 'hand');
    expect(e.getScore()).toBe(2);
    expect(e.getBonus()).toBe(1);
    const snap = e.snapshot();
    const f = new AdventureEngine(s, { begin: false });
    f.restore(snap);
    expect(f.getBonus()).toBe(1);
  });
});

describe('packing and storage', () => {
  it('inlines from_dev_skip, so a package without dev_skip keeps the state', () => {
    const s = adventure();
    const inl = inlinePasswords(s);
    expect(inl[0].from_dev_skip).toBeUndefined();
    expect(inl[0].effects?.map((x) => x.type)).toEqual(['set_flag', 'add_item', 'hide_object', 'add_score']);
    expect(inl[1]).toBe(s.setting.passwords![1]);
  });

  const store = new Map<string, string>();
  const fake = { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => { store.set(k, v); }, removeItem: (k: string) => { store.delete(k); } };
  afterEach(() => { store.clear(); delete (globalThis as { localStorage?: unknown }).localStorage; });

  it('remembers the codes reached, per adventure, adding to what was there', () => {
    (globalThis as { localStorage?: unknown }).localStorage = fake;
    expect(loadReachedCodes('pw-test')).toEqual([]);
    saveReachedCodes('pw-test', ['kite']);
    saveReachedCodes('pw-test', ['yard', 'kite']);
    expect(loadReachedCodes('pw-test')).toEqual(['kite', 'yard']);
    expect(loadReachedCodes('other')).toEqual([]);
  });

  it('works without storage (it throws, or is missing)', () => {
    (globalThis as { localStorage?: unknown }).localStorage = { getItem: () => { throw new Error('blocked'); }, setItem: () => { throw new Error('blocked'); } };
    expect(loadReachedCodes('pw-test')).toEqual([]);
    expect(() => saveReachedCodes('pw-test', ['kite'])).not.toThrow();
    delete (globalThis as { localStorage?: unknown }).localStorage;
    expect(loadReachedCodes('pw-test')).toEqual([]);
  });
});

describe('starting points (route start steps, ?password=, ?devSkip=)', () => {
  it('a password id, or dev_skip:N as a password from that milestone', () => {
    const s = adventure();
    expect(startingPassword(s, 'yard')?.code).toBe('yard bird');
    const d = startingPassword(s, 'dev_skip:0');
    expect(d).toMatchObject({ id: 'dev_skip:0', title: 'Skip: kite read', from_dev_skip: 0 });
    expect(startingPassword(s, 'dev_skip:3')).toBeNull();
    expect(startingPassword(s, 'nope')).toBeNull();
    const e = new AdventureEngine(s, { begin: false });
    e.startFromPassword(d!);
    expect(e.getInventoryIds()).toContain('kite');
  });
});
