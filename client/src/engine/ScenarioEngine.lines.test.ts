import { afterEach, describe, expect, it, vi } from 'vitest';
import { ScenarioEngine } from './ScenarioEngine';
import type { Scenario } from './types';

/** Lines on screen: a delayed voiced line replaces what is still showing instead of stacking under it. */
const obj = (id: string, interactions: unknown[]) => ({ id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true, interactions });
const make = () => new ScenarioEngine({
  schema_version: '1.0', metadata: { id: 'lines', title: 'Lines' }, setting: { initial_view: 'room' },
  flags: {}, items: [],
  views: [{ id: 'room', name: 'Room', background_key: 'room', objects: ['story', 'quiet'] }],
  objects: [
    obj('story', [{ verb: 'talk', when: [], then: [
      { type: 'message', text: 'One.', voice: 'a.mp3' },
      { type: 'delay_then', seconds: 2, effects: [{ type: 'message', text: 'Two.', voice: 'b.mp3' }] },
    ] }]),
    obj('quiet', [{ verb: 'talk', when: [], then: [
      { type: 'message', text: 'First.' },
      { type: 'delay_then', seconds: 2, effects: [{ type: 'message', text: 'And then.' }] },
    ] }]),
  ],
} as unknown as Scenario);

afterEach(() => { vi.useRealTimers(); });

describe('delayed lines', () => {
  it('a delayed voiced line replaces the line before it', () => {
    vi.useFakeTimers();
    const e = make();
    e.interact('story', 'talk');
    expect(e.getMessages()).toEqual(['One.']);
    vi.advanceTimersByTime(2100);
    expect(e.getMessages()).toEqual(['Two.']);
  });
  it('an unvoiced delayed line still adds to what is shown', () => {
    vi.useFakeTimers();
    const e = make();
    e.interact('quiet', 'talk');
    vi.advanceTimersByTime(2100);
    expect(e.getMessages()).toEqual(['First.', 'And then.']);
  });
});
