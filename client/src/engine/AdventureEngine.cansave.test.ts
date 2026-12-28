import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const obj = (id: string, interactions: unknown[]) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions,
});
const flag = (f: string) => ({ type: 'set_flag', flag: f, value: 'true' });

/** A pickup whose item lands a beat after its line (the Tinker's lift; Halfmoon's oil tap), a climax said in locked
 *  lines that ends the game in a pose's `then`, a plain delay, and a conversation that comes back after its answer. */
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'save-test', title: 'Saves' }, setting: { initial_view: 'room' },
    flags: {}, items: [{ id: 'tick', name: 'Tick', description: '' }],
    character: { sprite_sets: { kneel: { columns: 1, frame_rate: 6 } } } as unknown as Adventure['character'],
    views: [{ id: 'room', background_key: 'room', objects: ['shelf', 'witch', 'kettle', 'owl', 'clock'] }],
    objects: [
      obj('shelf', [{ verb: 'hand', when: [], then: [{ type: 'sequence', beats: [
        { effects: [{ type: 'message', text: 'I lift it down.' }, { type: 'add_score', id: 'lift', points: 2 }] },
        { wait: 1.5, effects: [{ type: 'add_item', item: 'tick' }] },
      ] }] }]),
      obj('witch', [{ verb: 'talk', when: [], then: [{ type: 'sequence', beats: [
        { effects: [{ type: 'message', text: 'Give it back.', lock_input: true }] },
        { wait: 0.5, effects: [{ type: 'play_pose', steps: [{ sprite_set: 'kneel', seconds: 2 }], then: [flag('stood_down')] }] },
      ] }] }]),
      obj('kettle', [{ verb: 'look', when: [], then: [{ type: 'delay_then', seconds: 3, effects: [flag('boiled')] }] }]),
      obj('clock', [{ verb: 'look', when: [], then: [{ type: 'delay_then', seconds: 45, ambient: true, effects: [{ type: 'message', text: 'Tick tock.' }] }] }]),
      obj('owl', [{ verb: 'talk', when: [], then: [{ type: 'show_dialogue', prompt: 'Hoo?', return: true, choices: [
        { id: 'a', label: 'Who are you?', then: [{ type: 'message', text: 'An owl.' }] },
      ] }] }]),
    ],
  } as unknown as Adventure;
}
/** Run out every line, timer and pose. */
const settle = (e: AdventureEngine) => { for (let i = 0; i < 40 && !e.canSave(); i++) vi.advanceTimersByTime(500); };

describe('canSave: a saved game is never taken in the middle of a moment', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('waits for an item that lands a beat after the line, so a restore never loses it', () => {
    const e = new AdventureEngine(adventure());
    settle(e);
    expect(e.canSave()).toBe(true);
    e.interact('shelf', 'hand');
    expect(e.getScore()).toBe(2);               // the autosave is due (a score) ...
    expect(e.canSave()).toBe(false);            // ... but the Tick is still a beat away
    const early = e.snapshot();
    settle(e);
    expect(e.canSave()).toBe(true);
    expect(e.snapshot().inventory).toEqual(['tick']);
    // what the old autosave kept: restored, the beat that gave the Tick never comes
    const r = new AdventureEngine(adventure());
    r.restore(early);
    vi.advanceTimersByTime(5000);
    expect(r.getInventoryIds()).toEqual([]);
  });

  it('waits out a locked moment and the pose it starts, to the pose\'s `then`', () => {
    const e = new AdventureEngine(adventure());
    settle(e);
    e.interact('witch', 'talk');
    expect(e.isLockedMoment()).toBe(true);
    expect(e.canSave()).toBe(false);
    for (let i = 0; i < 40 && !e.isPosing(); i++) vi.advanceTimersByTime(100);
    expect(e.isPosing()).toBe(true);            // the line read, the pose begun
    expect(e.getFlags().stood_down).toBeUndefined();
    expect(e.canSave()).toBe(false);
    settle(e);
    expect(e.getFlags().stood_down).toBe('true');
    expect(e.canSave()).toBe(true);
  });

  it('never waits for an ambient delay (a nudge): it runs on, and nothing is busy meanwhile', () => {
    const e = new AdventureEngine(adventure());
    settle(e);
    e.interact('clock', 'look');
    expect(e.canSave()).toBe(true);
    expect(e.isBusy()).toBe(false);
    vi.advanceTimersByTime(45500);
    expect(e.getMessages()).toContain('Tick tock.');
  });

  it('waits for a plain delay still to run, and for a conversation still to come back', () => {
    const e = new AdventureEngine(adventure());
    settle(e);
    e.interact('kettle', 'look');
    expect(e.canSave()).toBe(false);
    vi.advanceTimersByTime(3500);
    expect(e.getFlags().boiled).toBe('true');
    settle(e);
    expect(e.canSave()).toBe(true);
    e.interact('owl', 'talk');
    expect(e.canSave()).toBe(false);            // a question on screen
    e.selectDialogueChoice(0);
    vi.advanceTimersByTime(300);
    expect(e.hasDialogueReturn()).toBe(true);
    expect(e.canSave()).toBe(false);            // the conversation comes back after the owl's words
  });

  it('never once the game is over', () => {
    const a = adventure();
    (a.objects[0].interactions as unknown[]).unshift({ verb: 'look', when: [], then: [{ type: 'game_over', reason: 'Done.', won: true }] });
    const e = new AdventureEngine(a);
    settle(e);
    e.interact('shelf', 'look');
    settle(e);
    expect(e.isGameOver()).toBe(true);
    expect(e.canSave()).toBe(false);
  });
});
