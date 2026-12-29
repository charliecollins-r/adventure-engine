import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

// play_pose.ends_with_line follows the line it is held for, whatever started it: a clock event or a delay as well as
// a player's action, and a pose that begins after its line was already skipped has nothing left to hold for.

const obj = (id: string, interactions: unknown[], visible = true) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: visible, interactions,
});
const VOICE = 'audio/voice/wave.mp3';
const PET = 'audio/voice/pet.mp3';

/** A clock event at 2 s: he waves for the whole of a voiced line (the pose padded to its clip), a key given two
 *  frames in and a flag in `then`. A cat petted after a step over (a traverse), the line said as the walk starts and
 *  the kneel held for it in the walk's `then`. A sign to click. */
function adventure(ends = true): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'posetie-test', title: 'Pose tie' }, setting: { initial_view: 'room', clock: {} },
    flags: {}, items: [{ id: 'key', name: 'Key', description: '' }],
    character: {
      frame_width: 40, frame_height: 80, scale: 1,
      sprite_sets: {
        idle: { file: 'idle.png', columns: 1, rows: 1 },
        wave: { file: 'wave.png', columns: 2, rows: 1, directions: ['right'], frame_rate: 1, loop: false },
        kneel: { file: 'kneel.png', columns: 1, rows: 1, directions: ['right'], frame_rate: 1, loop: false },
      },
    },
    views: [{ id: 'room', background_key: 'room', objects: ['cat', 'sign'], character: { x: 500, y: 650, facing: 'down', sprite_set: 'idle' } }],
    events: [{ id: 'gull', trigger: { type: 'time_after', seconds: 2 }, one_shot: true, effects: [
      { type: 'play_pose', facing: 'right', ...(ends ? { ends_with_line: true } : {}),
        steps: [{ sprite_set: 'wave', seconds: 12, at_frame: 2, effects: [{ type: 'add_item', item: 'key' }] }],
        then: [{ type: 'set_flag', flag: 'waved', value: 'true' }] },
      { type: 'message', text: 'A gull! I wave it off the rail.', voice: VOICE },
    ] }],
    objects: [
      obj('cat', [{ verb: 'hand', when: [], then: [
        { type: 'message', text: 'I scratch the cat behind the ears.', voice: PET },
        { type: 'traverse', path: [[520, 650]], seconds: 1, then: [
          { type: 'play_pose', sprite_set: 'kneel', seconds: 6, ends_with_line: true,
            then: [{ type: 'set_flag', flag: 'petted', value: 'true' }] },
        ] },
      ] }]),
      obj('sign', [{ verb: 'look', when: [], then: [{ type: 'message', text: 'A sign.' }] }]),
    ],
  } as unknown as Adventure;
}

const run = (e: AdventureEngine, seconds: number) => {
  for (let t = 0; t < seconds - 1e-9; t += 0.1) if (!e.isClockHeld()) e.advanceClock(Math.min(0.1, seconds - t));
};

describe('play_pose ends_with_line follows its line, whatever started it', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('a pose begun by a clock event ends when its line is skipped: deeds, then `then`, in order', () => {
    const e = new AdventureEngine(adventure());
    run(e, 2.2);
    expect(e.getHeroPoseSet()).toBe('wave');
    expect(e.getMessages()).toContain('A gull! I wave it off the rail.');
    vi.advanceTimersByTime(500);
    expect(e.getInventoryIds()).not.toContain('key');
    e.skipLine(VOICE);
    vi.advanceTimersByTime(0);
    expect(e.getHeroPoseSet()).toBe(null);
    expect(e.getInventoryIds()).toContain('key');
    vi.advanceTimersByTime(3000);
    expect(e.getFlags().waved).toBe('true');
    vi.advanceTimersByTime(20000);                    // its own timer is a no-op now
    expect(e.getInventoryIds().filter((i) => i === 'key')).toHaveLength(1);
  });

  it('a new action that clears its line ends it too', () => {
    const e = new AdventureEngine(adventure());
    run(e, 2.2);
    vi.advanceTimersByTime(500);
    e.cutTalk();
    e.interact('sign', 'look');
    vi.advanceTimersByTime(0);
    expect(e.getHeroPoseSet()).toBe(null);
    expect(e.getInventoryIds()).toContain('key');
  });

  it('without the field the event pose keeps its own time', () => {
    const e = new AdventureEngine(adventure(false));
    run(e, 2.2);
    vi.advanceTimersByTime(500);
    e.skipLine(VOICE);
    vi.advanceTimersByTime(0);
    expect(e.getHeroPoseSet()).toBe('wave');
    vi.advanceTimersByTime(12000);
    expect(e.getHeroPoseSet()).toBe(null);
  });

  it('a pose that begins after its line was skipped does not hold: it ends as it begins, `then` still runs', () => {
    const e = new AdventureEngine(adventure());
    e.interact('cat', 'hand');
    expect(e.getMessages()).toContain('I scratch the cat behind the ears.');
    e.skipLine(PET);                                   // skipped during the step over
    vi.advanceTimersByTime(1100);                      // the walk ends: the kneel would begin now
    expect(e.getHeroPoseSet()).toBe(null);
    vi.advanceTimersByTime(3000);
    expect(e.getFlags().petted).toBe('true');
  });

  it('left unskipped, the pose begun after its line still holds for it', () => {
    const e = new AdventureEngine(adventure());
    e.interact('cat', 'hand');
    vi.advanceTimersByTime(1100);
    expect(e.getHeroPoseSet()).toBe('kneel');
    e.skipLine(PET);                                   // and a skip now ends it
    vi.advanceTimersByTime(0);
    expect(e.getHeroPoseSet()).toBe(null);
    vi.advanceTimersByTime(3000);
    expect(e.getFlags().petted).toBe('true');
  });

  it("co-op: the host's skip ends a guest's event pose at the same point", () => {
    const host = new AdventureEngine(adventure()), guest = new AdventureEngine(adventure());
    const beats: { id: string; v: number }[] = [];
    host.setTiming('lead', (id, v) => beats.push({ id, v }));
    guest.setTiming('follow');
    let seq = 0;
    const both = (fn: (e: AdventureEngine) => void) => { seq++; for (const e of [host, guest]) e.withGateScope(`c${seq}`, () => fn(e)); };
    const deliver = () => { for (const b of beats.splice(0)) guest.hostRan(b.id, b.v); };
    for (let i = 0; i < 22; i++) { both((e) => e.advanceClock(0.1)); deliver(); }
    expect(host.getHeroPoseSet()).toBe('wave');
    expect(guest.getHeroPoseSet()).toBe('wave');
    vi.advanceTimersByTime(500);
    guest.skipLine(VOICE);                              // the guest's own skip waits for the host's word
    vi.advanceTimersByTime(0);
    expect(guest.getHeroPoseSet()).toBe('wave');
    both((e) => e.skipLine(VOICE));
    vi.advanceTimersByTime(0);
    expect(host.getHeroPoseSet()).toBe(null);
    deliver();
    expect(guest.getHeroPoseSet()).toBe(null);
    expect(guest.getInventoryIds()).toEqual(host.getInventoryIds());
    vi.advanceTimersByTime(20000);                     // the pose's own step timer still comes, a no-op
    deliver();
    vi.advanceTimersByTime(1000);
    deliver();
    expect(guest.getFlags()).toEqual(host.getFlags());
    expect(guest.getHeldWork().held).toBe(0);
  });
});
