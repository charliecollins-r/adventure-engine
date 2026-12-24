import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const obj = (id: string, interactions: unknown[], visible = true) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: visible, interactions,
});

/** A book he holds for the whole of a long voiced line (the pose padded to the clip, `ends_with_line`), with a key
 *  given two frames in and a flag in `then`; the same pose without the field; a sign to click next. */
function adventure(ends: boolean): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'poseskip-test', title: 'Pose skip' }, setting: { initial_view: 'room' },
    flags: {}, items: [{ id: 'key', name: 'Key', description: '' }],
    character: {
      frame_width: 40, frame_height: 80, scale: 1,
      sprite_sets: {
        idle: { file: 'idle.png', columns: 1, rows: 1 },
        book: { file: 'book.png', columns: 2, rows: 1, directions: ['right'], frame_rate: 1, loop: false },
      },
    },
    views: [{ id: 'room', background_key: 'room', objects: ['shelf', 'sign'], character: { x: 500, y: 650, facing: 'down', sprite_set: 'idle' } }],
    objects: [
      obj('shelf', [{ verb: 'hand', when: [], then: [
        { type: 'play_pose', facing: 'right', ...(ends ? { ends_with_line: true } : {}),
          steps: [{ sprite_set: 'book', seconds: 12, at_frame: 2, effects: [{ type: 'add_item', item: 'key' }] }],
          then: [{ type: 'set_flag', flag: 'thumbed', value: 'true' }] },
        { type: 'message', text: 'I take it down and thumb it.', voice: 'audio/voice/thumb.mp3' },
      ] }]),
      obj('sign', [{ verb: 'look', when: [], then: [{ type: 'message', text: 'A sign.' }] }]),
    ],
  } as unknown as Adventure;
}

describe('play_pose ends_with_line: a skipped line ends the padded pose', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('a skip puts the pose away and runs its deeds and then, in order', () => {
    const e = new AdventureEngine(adventure(true));
    e.interact('shelf', 'hand');
    expect(e.getHeroPoseSet()).toBe('book');
    vi.advanceTimersByTime(1000);
    expect(e.getHeroPoseSet()).toBe('book');
    expect(e.getInventoryIds()).not.toContain('key');
    e.skipLine('audio/voice/thumb.mp3');
    vi.advanceTimersByTime(0);
    expect(e.getHeroPoseSet()).toBe(null);
    expect(e.getInventoryIds()).toContain('key');                  // the deed still runs, at once
    vi.advanceTimersByTime(3000);                                // then waits for any line being said, then runs
    expect(e.getFlags().thumbed).toBe('true');
    vi.advanceTimersByTime(20000);                               // the pose's own timer is a no-op now
    expect(e.getInventoryIds().filter((i) => i === 'key')).toHaveLength(1);
  });

  it('a new action ends it too', () => {
    const e = new AdventureEngine(adventure(true));
    e.interact('shelf', 'hand');
    vi.advanceTimersByTime(500);
    e.cutTalk();
    e.interact('sign', 'look');
    vi.advanceTimersByTime(0);
    expect(e.getHeroPoseSet()).toBe(null);
    expect(e.getInventoryIds()).toContain('key');
  });

  it('without the field a skip leaves the pose to its own time', () => {
    const e = new AdventureEngine(adventure(false));
    e.interact('shelf', 'hand');
    vi.advanceTimersByTime(1000);
    e.skipLine('audio/voice/thumb.mp3');
    vi.advanceTimersByTime(0);
    expect(e.getHeroPoseSet()).toBe('book');
    vi.advanceTimersByTime(11500);
    expect(e.getHeroPoseSet()).toBe(null);
    expect(e.getInventoryIds()).toContain('key');
  });

  it('left alone it plays to its end and is not cut twice', () => {
    const e = new AdventureEngine(adventure(true));
    e.interact('shelf', 'hand');
    vi.advanceTimersByTime(12000);
    expect(e.getHeroPoseSet()).toBe(null);
    e.skipLine();
    vi.advanceTimersByTime(5000);
    expect(e.getFlags().thumbed).toBe('true');
    expect(e.getInventoryIds().filter((i) => i === 'key')).toHaveLength(1);
  });

  it("co-op: the host's skip ends the guest's pose at the same point, and a guest's own skip waits for it", () => {
    const host = new AdventureEngine(adventure(true)), guest = new AdventureEngine(adventure(true));
    const beats: { id: string; v: number }[] = [];
    host.setTiming('lead', (id, v) => beats.push({ id, v }));
    guest.setTiming('follow');
    for (const e of [host, guest]) e.withGateScope('c1', () => e.interact('shelf', 'hand'));
    vi.advanceTimersByTime(500);
    guest.skipLine('audio/voice/thumb.mp3');          // the guest's Esc: held until the host's word
    vi.advanceTimersByTime(0);
    expect(guest.getHeroPoseSet()).toBe('book');
    host.skipLine('audio/voice/thumb.mp3');
    vi.advanceTimersByTime(0);
    expect(host.getHeroPoseSet()).toBe(null);
    for (const b of beats.splice(0)) guest.hostRan(b.id, b.v);
    expect(guest.getHeroPoseSet()).toBe(null);
    expect(guest.getInventoryIds()).toEqual(host.getInventoryIds());
    vi.advanceTimersByTime(20000);
    for (const b of beats.splice(0)) guest.hostRan(b.id, b.v);
    vi.advanceTimersByTime(1000);
    for (const b of beats.splice(0)) guest.hostRan(b.id, b.v);
    expect(guest.getFlags()).toEqual(host.getFlags());
    expect(guest.getHeldWork().held).toBe(0);
  });
});
