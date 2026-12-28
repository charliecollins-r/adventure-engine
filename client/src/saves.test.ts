import { beforeEach, describe, expect, it } from 'vitest';
import { deleteSave, hasSave, lastFinish, recordFinish, recordSecrets, secretsEverFound, latestSave, listSaves, saveFits, saveReady, savedAgo, writeSave, type SaveEntry } from './saves';
import type { Adventure } from './engine/types';

const store = new Map<string, string>();
beforeEach(() => {
  store.clear();
  (globalThis as unknown as { window: unknown }).window = { localStorage: {
    getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => { store.set(k, v); }, removeItem: (k: string) => { store.delete(k); } } };
});
const snap = (view: string, inventory: string[] = []) => ({ view, inventory } as unknown as SaveEntry['snap']);
const entry = (slot: SaveEntry['slot'], at: string, view = 'attic'): SaveEntry => ({ slot, room: 'Attic', score: 3, at, snap: snap(view) });

describe('saves', () => {
  it('keeps slots and the autosave per adventure; Continue is the newest', () => {
    expect(hasSave('t')).toBe(false);
    writeSave('t', entry(2, '2026-12-11T10:00:00Z'));
    writeSave('t', entry('auto', '2026-12-11T11:00:00Z'));
    writeSave('other', entry(1, '2026-12-11T12:00:00Z'));
    expect(listSaves('t').map((e) => e.slot)).toEqual(['auto', 2]);
    expect(latestSave('t')?.slot).toBe('auto');
    writeSave('t', entry(2, '2026-12-11T13:00:00Z'));
    expect(latestSave('t')?.slot).toBe(2);
    deleteSave('t', 2);
    expect(listSaves('t').map((e) => e.slot)).toEqual(['auto']);
  });
  it('a broken file or no storage is no saves, never a crash', () => {
    store.set('ae.save.t', '{oops');
    expect(listSaves('t')).toEqual([]);
    (globalThis as unknown as { window: unknown }).window = { localStorage: { getItem: () => { throw new Error('off'); }, setItem: () => { throw new Error('off'); } } };
    expect(hasSave('t')).toBe(false);
    expect(writeSave('t', entry(1, '2026-12-11T10:00:00Z'))).toBe(false);
  });
  it('a save fits only while its room and items still exist', () => {
    const s = { views: [{ id: 'attic' }], items: [{ id: 'key' }] } as unknown as Adventure;
    expect(saveFits(s, { ...entry(1, ''), snap: snap('attic', ['key']) })).toBe(true);
    expect(saveFits(s, { ...entry(1, ''), snap: snap('cellar') })).toBe(false);
    expect(saveFits(s, { ...entry(1, ''), snap: snap('attic', ['gone']) })).toBe(false);
  });
  it('a win ends Continue: the autosave goes, older slots stay but are not continued, the best score is kept', () => {
    writeSave('t', entry('auto', '2026-12-11T10:00:00Z'));
    writeSave('t', entry(1, '2026-12-11T09:00:00Z'));
    recordFinish('t', 18, 20, '2026-12-11T11:00:00Z');
    expect(hasSave('t')).toBe(false);
    expect(listSaves('t').map((e) => e.slot)).toEqual([1]);
    expect(lastFinish('t')).toEqual({ at: '2026-12-11T11:00:00Z', score: 18, best: 18, max: 20 });
    recordFinish('t', 12, 20, '2026-12-11T12:00:00Z');
    expect(lastFinish('t')?.best).toBe(18);
    writeSave('t', entry('auto', '2026-12-11T13:00:00Z'));
    expect(hasSave('t')).toBe(true);
  });
  it('says when, in plain words', () => {
    const now = Date.parse('2026-12-11T12:00:00Z');
    expect(savedAgo('2026-12-11T11:59:30Z', now)).toBe('just now');
    expect(savedAgo('2026-12-11T11:40:00Z', now)).toBe('20 min ago');
    expect(savedAgo('2026-12-11T09:00:00Z', now)).toBe('3 h ago');
  });
});

describe('saveReady: a save waits until the moment has played out', () => {
  const engine = (ok: boolean) => ({ canSave: () => ok });
  it('needs the engine at rest and the screen idle', () => {
    expect(saveReady(engine(true), { busy: false, talking: false })).toBe(true);
    expect(saveReady(engine(false), { busy: false, talking: false })).toBe(false);   // a beat, pose or locked line to come
    expect(saveReady(engine(true), { busy: true, talking: false })).toBe(false);     // a walk, a room fade, a cinematic
    expect(saveReady(engine(true), { busy: false, talking: true })).toBe(false);     // a voice still playing
  });
});

describe('secrets ever found (setting.secrets, ae.secrets.<id>)', () => {
  it('keeps every secret found across plays, once each, in the order first found', () => {
    expect(secretsEverFound('t')).toEqual([]);
    recordSecrets('t', ['b']);
    recordSecrets('t', ['a', 'b']);
    expect(secretsEverFound('t')).toEqual(['b', 'a']);
    expect(secretsEverFound('other')).toEqual([]);
  });
  it('broken or blocked storage is none found, never a crash', () => {
    store.set('ae.secrets.t', '{oops');
    expect(secretsEverFound('t')).toEqual([]);
    (globalThis as unknown as { window: unknown }).window = { localStorage: { getItem: () => { throw new Error('off'); }, setItem: () => { throw new Error('off'); } } };
    expect(secretsEverFound('t')).toEqual([]);
    expect(() => recordSecrets('t', ['a'])).not.toThrow();
  });
});
