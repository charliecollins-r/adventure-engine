import { afterEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

/** Lines on screen: a delayed voiced line replaces what is still showing instead of stacking under it. */
const obj = (id: string, interactions: unknown[]) => ({ id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true, interactions });
const make = () => new AdventureEngine({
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
} as unknown as Adventure);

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

describe('events after the back button', () => {
  it('an event can notice the player stepping back out of a close-up', () => {
    const e = new AdventureEngine({
      schema_version: '1.0', metadata: { id: 'back', title: 'Back' }, setting: { initial_view: 'room' }, flags: {}, items: [],
      views: [{ id: 'room', name: 'Room', background_key: 'room', objects: ['chest'] }, { id: 'inside', name: 'Inside', background_key: 'i', back_label: 'Room', objects: [] }],
      objects: [obj('chest', [{ verb: 'look', when: [], then: [{ type: 'set_view', view: 'inside' }] }])],
      events: [{ id: 'missed', trigger: { type: 'all_of', conditions: [{ type: 'view_is', view: 'room' }, { type: 'flag_not', flag: 'seen' }] }, effects: [{ type: 'message', text: 'Wait, I missed something!' }] }],
    } as unknown as Adventure);
    e.interact('chest', 'look');
    e.navigateBack();
    expect(e.getMessages()).toEqual(['Wait, I missed something!']);
  });
});
