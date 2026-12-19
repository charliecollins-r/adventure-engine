import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const obj = (id: string, interactions: unknown[]) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions,
});

const room = (id: string, objects: string[]) => ({
  id, background_key: id, objects,
  walk_area: { floor: [[100, 500], [900, 500], [900, 700], [100, 700]] },
  character: { x: 200, y: 600, facing: 'down', sprite_set: 'idle' },
});

/** He goes out through a door (a traverse with hide_at_end) and the next room is set: by the traverse's own `then`,
 *  by a set_view after it, from inside a sequence beat, or by a delay that lands before the route ends. */
function adventure(): Adventure {
  const out = (then: unknown[] = []) => ({ type: 'traverse', path: [[200, 600], [880, 600]], seconds: 2, hide_at_end: true, then });
  return {
    schema_version: '1.0', metadata: { id: 'traverse-exit-test', title: 'Traverse exit' },
    setting: { initial_view: 'lane' }, flags: {}, items: [],
    character: { walk_speed: 100, frame_width: 10, frame_height: 10, sprite_sets: { idle: { file: 'x.png' }, walk: { file: 'y.png' } } },
    views: [room('lane', ['gate', 'gate2', 'gate3', 'gate4', 'locker']), room('field', ['back'])],
    objects: [
      // the route's own then changes the room, walk_in off (a cut, as As Big's ending once did)
      obj('gate', [{ verb: 'hand', when: [], then: [out([{ type: 'set_view', view: 'field', at: { x: 300, y: 600 }, walk_in: false }])] }]),
      // the room is changed later, by a delay after the route has ended
      obj('gate2', [{ verb: 'hand', when: [], then: [out(), { type: 'delay_then', seconds: 3, effects: [{ type: 'set_view', view: 'field', walk_in: false }] }] }]),
      // the climax shape: a sequence beat whose traverse changes the room in its then
      obj('gate3', [{ verb: 'hand', when: [], then: [{ type: 'sequence', in_view: true, beats: [
        { effects: [{ type: 'message', text: 'Off I go.' }] },
        { wait: 1, effects: [out([{ type: 'set_flag', flag: 'went' }, { type: 'set_view', view: 'field', at: { x: 300, y: 600 }, walk_in: false }])] },
        { wait: 3, effects: [{ type: 'set_flag', flag: 'after' }] },   // due after the route has ended
      ] }] }]),
      // the room changes before the route has ended: the late hide must not hide him in the new room
      obj('gate4', [{ verb: 'hand', when: [], then: [out(), { type: 'delay_then', seconds: 0.5, effects: [{ type: 'set_view', view: 'field', walk_in: false }] }] }]),
      // the hiding mechanic itself: a room change leaves it alone (a scripted carry while hidden)
      obj('locker', [{ verb: 'hand', when: [], then: [{ type: 'start_hiding' }, { type: 'set_view', view: 'field', walk_in: false }] }]),
      obj('back', [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'lane' }] }]),
    ],
  } as unknown as Adventure;
}

describe('traverse hide_at_end: the next room shows him again', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('he is hidden as the route ends, and shown again by a set_view in its then (walk_in false)', () => {
    const e = new AdventureEngine(adventure());
    e.interact('gate', 'hand');
    expect(e.isHiding()).toBe(false);
    vi.advanceTimersByTime(2100);
    expect(e.getCurrentView().id).toBe('field');
    expect(e.isHiding()).toBe(false);
    expect(e.getCharacterPlacement()).toMatchObject({ x: 300, y: 600 });
  });

  it('a set_view after the route has ended brings him back', () => {
    const e = new AdventureEngine(adventure());
    e.interact('gate2', 'hand');
    vi.advanceTimersByTime(2100);
    expect(e.isHiding()).toBe(true);   // gone out through the gate, still in the lane
    vi.advanceTimersByTime(1000);
    expect(e.getCurrentView().id).toBe('field');
    expect(e.isHiding()).toBe(false);
  });

  it('a room change before the route ends: its late hide does not hide him in the new room', () => {
    const e = new AdventureEngine(adventure());
    e.interact('gate4', 'hand');
    vi.advanceTimersByTime(600);
    expect(e.getCurrentView().id).toBe('field');
    vi.advanceTimersByTime(2000);
    expect(e.isHiding()).toBe(false);
  });

  it('undo after the room change restores him hidden at the gate', () => {
    const e = new AdventureEngine(adventure());
    e.interact('gate2', 'hand');
    vi.advanceTimersByTime(2100);
    const snap = e.snapshot();
    vi.advanceTimersByTime(1000);
    expect(e.isHiding()).toBe(false);
    e.restore(snap);
    expect(e.isHiding()).toBe(true);
  });

  it('start_hiding is left alone by a room change', () => {
    const e = new AdventureEngine(adventure());
    e.interact('locker', 'hand');
    expect(e.getCurrentView().id).toBe('field');
    expect(e.isHiding()).toBe(true);
  });
});

describe('a sequence beat whose traverse changes the room in its then', () => {
  afterEach(() => vi.useRealTimers());

  it('with fake timers: the room changes as the route ends, and the later beats stop (in_view)', () => {
    vi.useFakeTimers();
    const e = new AdventureEngine(adventure());
    e.interact('gate3', 'hand');
    vi.advanceTimersByTime(20000);
    expect(e.getFlags().went).toBe('true');
    expect(e.getCurrentView().id).toBe('field');
    expect(e.isHiding()).toBe(false);
    expect(e.getFlags().after).toBeUndefined();
  });

  it("in route-check's timing (delays applied at once): the room changes", () => {
    const e = new AdventureEngine(adventure(), { begin: false });
    e.immediateDelays = true; e.patrolsEnabled = false; e.autoCutscenes = true;
    e.beginGame();
    e.interact('gate3', 'hand');
    expect(e.getFlags().went).toBe('true');
    expect(e.getCurrentView().id).toBe('field');
    expect(e.isHiding()).toBe(false);
  });
});
