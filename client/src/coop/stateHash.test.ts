import { describe, expect, it } from 'vitest';
import type { EngineSnapshot } from '../engine/AdventureEngine';
import { adventureHash, stableStringify, stateHash } from './stateHash';

function snap(over: Partial<EngineSnapshot> = {}): EngineSnapshot {
  return {
    view: 'room', flags: { lamp: 'on', door: 'shut' }, objectStates: { chest: 'closed' }, objectVisibility: { key: true },
    objectAnimations: {}, inventory: ['magnet'], noise: 0, viewHistory: [], gameOver: null, phase: null, hiding: false,
    characterOverride: null, characterPos: { x: 100, y: 500 }, posHistory: [], eventsFired: [], eventsActive: [],
    widgetAttempts: {}, solvedWidgets: {}, equipped: [], score: 3, scoredIds: ['a'], clock: 12.5,
    ...over,
  };
}

describe('stableStringify', () => {
  it('sorts keys at every depth and leaves undefined keys out', () => {
    expect(stableStringify({ b: 1, a: { d: [3, { z: 1, y: 2 }], c: undefined } })).toBe('{"a":{"d":[3,{"y":2,"z":1}]},"b":1}');
    expect(stableStringify(null)).toBe('null');
    expect(stableStringify(undefined)).toBe('null');
    expect(stableStringify('x')).toBe('"x"');
  });
});

describe('stateHash', () => {
  it('is the same for the same snapshot whatever the key order', () => {
    const a = snap();
    const b = Object.fromEntries(Object.entries(snap()).reverse()) as unknown as EngineSnapshot;
    b.flags = { door: 'shut', lamp: 'on' };
    expect(Object.keys(b)[0]).not.toBe(Object.keys(a)[0]);
    expect(stateHash(b)).toBe(stateHash(a));
  });

  it('is a short string', () => {
    expect(stateHash(snap())).toMatch(/^[0-9a-z]{1,32}$/);
  });

  it('sees where he stands, to the unit, and which way he faces', () => {
    const base = stateHash(snap());
    expect(stateHash(snap({ characterPos: { x: 400, y: 600 } }))).not.toBe(base);
    expect(stateHash(snap({ characterPos: { x: 100.3, y: 499.8 } }))).toBe(base);
    expect(stateHash(snap({ characterPos: { x: 100, y: 500, facing: 'left' } }))).not.toBe(base);
  });

  it('ignores his trail, the clock, the journal, hints and noise', () => {
    const base = stateHash(snap());
    expect(stateHash(snap({ posHistory: [{ x: 1, y: 2 }] }))).toBe(base);
    expect(stateHash(snap({ clock: 999 }))).toBe(base);
    expect(stateHash(snap({ patrolStarted: { p: 3 }, patrolShift: { p: 1 } }))).toBe(base);
    expect(stateHash(snap({ journal: [{ id: 1, text: 'hi', view: 'room', clock: 1 }], journalPinned: [], journalSeq: 4 }))).toBe(base);
    expect(stateHash(snap({ hintsNudged: ['h1'] }))).toBe(base);
    expect(stateHash(snap({ noise: 40 }))).toBe(base);
  });

  it('ignores the timing inside a checkpoint\'s saved snapshot, never its state', () => {
    // the Marguerite's hold: arriving sets a checkpoint mid-walk-in, at a clock a few ms apart on each screen
    const cp = (over: Partial<EngineSnapshot>) => ({ id: 'hold', label: 'The hold', noUndo: false, snap: snap(over) });
    const base = stateHash(snap({ checkpoint: cp({}) } as Partial<EngineSnapshot>));
    const timing = cp({ clock: 263.98, characterPos: { x: 131.6, y: 402.2 }, posHistory: [{ x: 1, y: 2 }],
      journal: [{ id: 56, text: 'I lift the lid.', view: 'boiler', clock: 265.55 }], journalSeq: 60, hintsNudged: ['h'] });
    expect(stateHash(snap({ checkpoint: timing } as Partial<EngineSnapshot>))).toBe(base);
    expect(stateHash(snap({ checkpoint: cp({ flags: { lamp: 'off', door: 'shut' } }) } as Partial<EngineSnapshot>))).not.toBe(base);
    expect(stateHash(snap({ checkpoint: { ...cp({}), id: 'dusk' } } as Partial<EngineSnapshot>))).not.toBe(base);
    expect(stateHash(snap({ checkpoint: null } as Partial<EngineSnapshot>))).not.toBe(base);
  });

  it('differs on a real state change', () => {
    const base = stateHash(snap());
    const changes: Partial<EngineSnapshot>[] = [
      { view: 'hall' },
      { flags: { lamp: 'off', door: 'shut' } },
      { flags: { lamp: 'on', door: 'shut', new: 'true' } },
      { objectStates: { chest: 'open' } },
      { objectVisibility: { key: false } },
      { inventory: ['magnet', 'key'] },
      { inventory: [] },
      { score: 4 },
      { gameOver: { won: true, conditionId: 'w', text: 'Done' } as unknown as EngineSnapshot['gameOver'] },
      { viewHistory: ['hall'] },
      { eventsFired: ['e1'] },
      { solvedWidgets: { lock: true } },
    ];
    for (const c of changes) expect(stateHash(snap(c)), JSON.stringify(c)).not.toBe(base);
  });
});

describe('adventureHash', () => {
  it('is stable under key order and changes with the content', () => {
    expect(adventureHash({ a: 1, b: [1, 2] })).toBe(adventureHash({ b: [1, 2], a: 1 }));
    expect(adventureHash({ a: 1, b: [1, 2] })).not.toBe(adventureHash({ a: 1, b: [2, 1] }));
  });
});
