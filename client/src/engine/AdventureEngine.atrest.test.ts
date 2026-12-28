import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const obj = (id: string, interactions: unknown[]) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions,
});

/** Tilly's sparkle nudge: a delay_then marked at_rest, due while the colour lock (a keypad widget) is open. */
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'rest-test', title: 'At rest' }, setting: { initial_view: 'room' },
    flags: {}, items: [],
    views: [{ id: 'room', background_key: 'room', objects: ['door', 'crack', 'clock'] }],
    puzzle_widgets: [{ id: 'lock', widget_type: 'keypad', config: { keys: ['1', '2'], solution: '12' }, on_solve: [] }],
    objects: [
      obj('door', [{ verb: 'look', when: [], then: [{ type: 'open_widget', widget: 'lock' }] }]),
      obj('clock', [{ verb: 'look', when: [], then: [{ type: 'delay_then', seconds: 2, ambient: true, effects: [{ type: 'set_flag', flag: 'plain', value: 'true' }] }] }]),
      obj('crack', [{ verb: 'look', when: [], then: [{ type: 'delay_then', seconds: 2, ambient: true, at_rest: true,
        effects: [{ type: 'set_flag', flag: 'nudged', value: 'true' }, { type: 'message', text: 'Something is sparkling.' }] }] }]),
    ],
  } as unknown as Adventure;
}

describe('delay_then at_rest: a nudge waits for the game at rest', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('waits while a puzzle widget is open, then runs once it is closed', () => {
    const e = new AdventureEngine(adventure());
    e.interact('crack', 'look');
    e.interact('door', 'look');
    expect(e.getActiveWidget()?.id).toBe('lock');
    vi.advanceTimersByTime(5000);
    expect(e.getFlags().nudged).toBeUndefined();
    e.closeWidget();
    vi.advanceTimersByTime(300);
    expect(e.getFlags().nudged).toBe('true');
  });

  it('runs when due if nothing is open, and a plain delay never waits', () => {
    const e = new AdventureEngine(adventure());
    e.interact('crack', 'look');
    vi.advanceTimersByTime(2100);
    expect(e.getFlags().nudged).toBe('true');
    const f = new AdventureEngine(adventure());
    f.interact('clock', 'look');
    f.interact('door', 'look');
    vi.advanceTimersByTime(2100);
    expect(f.getFlags().plain).toBe('true');
  });

  it('keeps nothing busy while it waits', () => {
    const e = new AdventureEngine(adventure());
    e.interact('crack', 'look');
    e.interact('door', 'look');
    vi.advanceTimersByTime(3000);
    expect(e.isBusy()).toBe(false);
  });
});
