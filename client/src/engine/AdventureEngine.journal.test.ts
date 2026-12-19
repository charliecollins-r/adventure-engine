import { describe, expect, it } from 'vitest';
import { AdventureEngine, JOURNAL_MAX } from './AdventureEngine';
import type { Adventure } from './types';

/** The journal: every line shown this game, key lines pinned, rolled back by undo and checkpoints. */
const obj = (id: string, interactions: unknown[]) => ({ id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true, interactions });
const make = (setting: object = {}) => new AdventureEngine({
  schema_version: '1.0', metadata: { id: 'journal', title: 'Journal' }, setting: { initial_view: 'cell', ...setting },
  flags: {}, items: [],
  views: [
    { id: 'cell', name: 'The Cell', background_key: 'cell', objects: ['wall', 'neighbour', 'counter', 'door', 'radio'] },
    { id: 'yard', name: 'The Yard', background_key: 'yard', objects: ['back'] },
  ],
  objects: [
    obj('wall', [{ verb: 'look', when: [], then: [{ type: 'message', text: 'A damp wall.' }] }]),
    obj('neighbour', [{ verb: 'talk', when: [], then: [
      { type: 'message', text: 'Step one: the vent.', journal: true },
      { type: 'message', text: 'Step two: the guard.', journal: true },
    ] }]),
    obj('counter', [{ verb: 'hand', when: [], then: [{ type: 'set_flag', flag: 'n', value: 'x' }, { type: 'message', text: 'Tick.' }] }]),
    obj('door', [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'yard' }, { type: 'message', text: 'Out into the yard.' }, { type: 'set_checkpoint', id: 'yard', text: 'the yard' }] }]),
    obj('radio', [{ verb: 'talk', when: [], then: [{ type: 'message', text: 'Copy that.', style: 'radio' }] }]),
    obj('back', [{ verb: 'look', when: [], then: [{ type: 'message', text: 'Grey sky.' }] }]),
  ],
} as unknown as Adventure);

describe('journal', () => {
  it('logs every line shown, newest first, with its view, clock and style', () => {
    const e = make();
    e.interact('wall', 'look');
    e.advanceClock(12);
    e.interact('radio', 'talk');
    const j = e.getJournal();
    expect(j.recent.map((x) => x.text)).toEqual(['Copy that.', 'A damp wall.']);
    expect(j.recent[0]).toMatchObject({ view: 'cell', viewName: 'The Cell', clock: 12, style: 'radio' });
    expect(j.pinned).toEqual([]);
    expect(e.hasJournal()).toBe(true);
  });

  it('logs engine lines and showMessage too, and does not repeat a line clicked twice in a row', () => {
    const e = make();
    e.interact('wall', 'look'); e.interact('wall', 'look');
    e.showMessage('A thought.');
    const texts = e.getJournal().recent.map((x) => x.text);
    expect(texts.filter((t) => t === 'A damp wall.')).toHaveLength(1);
    expect(texts).toContain('A thought.');
    expect(texts).toEqual(['A thought.', 'A damp wall.']);
  });

  it('pins journal: true lines once, oldest first, and keeps them in the recent list too', () => {
    const e = make();
    e.interact('neighbour', 'talk');
    e.interact('wall', 'look');
    e.interact('neighbour', 'talk');
    const j = e.getJournal();
    expect(j.pinned.map((x) => x.text)).toEqual(['Step one: the vent.', 'Step two: the guard.']);
    expect(j.pinned.every((x) => x.pinned)).toBe(true);
    expect(j.recent[0].text).toBe('Step two: the guard.');
  });

  it('is capped: the oldest lines go first, pinned lines stay', () => {
    const e = make();
    e.interact('neighbour', 'talk');
    for (let i = 0; i < JOURNAL_MAX + 30; i++) { e.interact('counter', 'hand'); e.interact('wall', 'look'); }
    const j = e.getJournal();
    expect(j.recent).toHaveLength(JOURNAL_MAX);
    expect(j.recent.some((x) => x.text.startsWith('Step'))).toBe(false);
    expect(j.pinned).toHaveLength(2);
  });

  it('undo (restore) rolls the journal back to the snapshot', () => {
    const e = make();
    e.interact('wall', 'look');
    const snap = e.snapshot();
    e.interact('neighbour', 'talk');
    expect(e.getJournal().pinned).toHaveLength(2);
    e.restore(snap);
    expect(e.getJournal().recent.map((x) => x.text)).toEqual(['A damp wall.']);
    expect(e.getJournal().pinned).toEqual([]);
    e.interact('radio', 'talk');
    const ids = e.getJournal().recent.map((x) => x.id);
    expect(new Set(ids).size).toBe(ids.length);
  });

  it('restarting from a checkpoint brings back the journal as it was there', () => {
    const e = make();
    e.interact('door', 'move');
    expect(e.getCheckpoint()?.id).toBe('yard');
    e.interact('back', 'look');
    e.restoreCheckpoint();
    const texts = e.getJournal().recent.map((x) => x.text);
    expect(texts).toContain('Out into the yard.');
    expect(texts).not.toContain('Grey sky.');
    expect(e.getJournal().recent.find((x) => x.text === 'Out into the yard.')?.viewName).toBe('The Yard');
  });

  it('setting.journal: false turns it off', () => {
    expect(make({ journal: false }).hasJournal()).toBe(false);
  });
});
