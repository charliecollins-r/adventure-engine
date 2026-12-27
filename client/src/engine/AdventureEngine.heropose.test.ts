import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const obj = (id: string, interactions: unknown[], visible = true) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: visible, interactions,
});

/** A ledge: a stumble and a fall on the hero himself (his own sprite sets, where he stands), ending in a death; a well
 *  he only sways at; a chair pose (an object) followed by a set; a door to another room. */
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'heropose-test', title: 'Hero pose' }, setting: { initial_view: 'cliff' },
    flags: {}, items: [],
    character: {
      frame_width: 40, frame_height: 80, scale: 1,
      sprite_sets: {
        idle: { file: 'idle.png', columns: 1, rows: 1 },
        walk: { file: 'walk.png', columns: 6, rows: 4 },
        stumble: { file: 'stumble.png', columns: 3, rows: 2, directions: ['right', 'left'], frame_rate: 6, loop: false },
        fall: { file: 'fall.png', columns: 4, rows: 2, directions: ['right', 'left'], frame_rate: 8, loop: false },
      },
    },
    views: [
      { id: 'cliff', background_key: 'cliff', objects: ['ledge', 'well', 'chair', 'sit', 'door', 'sign', 'bell', 'rail'],
        character: { x: 500, y: 650, facing: 'down', sprite_set: 'idle' } },
      { id: 'hut', background_key: 'hut', objects: [], character: { x: 300, y: 600, facing: 'down', sprite_set: 'idle' } },
    ],
    objects: [
      obj('ledge', [{ verb: 'move', when: [], then: [{ type: 'play_pose', facing: 'left', steps: [
        { sprite_set: 'stumble', seconds: 0.5 },
        { sprite_set: 'fall', seconds: 1, at_frame: 4, effects: [{ type: 'set_flag', flag: 'hit_water', value: 'true' }] }],
        then: [{ type: 'game_over', result: 'lose', reason: 'Down he goes.' }] }] }]),
      obj('well', [{ verb: 'hand', when: [], then: [{ type: 'play_pose', sprite_set: 'stumble', seconds: 0.5,
        then: [{ type: 'set_flag', flag: 'swayed', value: 'true' }] }] }]),
      obj('chair', [{ verb: 'hand', when: [], then: [{ type: 'play_pose', steps: [
        { object: 'sit', seconds: 1 }, { sprite_set: 'stumble', seconds: 0.5 }] }] }]),
      obj('sit', [], false),
      obj('door', [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'hut' }] }]),
      obj('sign', [{ verb: 'hand', when: [], then: [{ type: 'message', text: 'A sign.' }] }]),
      // a line said now and another a second later (a guard's aside after the door, Dunleavy's "Twenty minutes")
      obj('bell', [{ verb: 'hand', when: [], then: [{ type: 'message', text: 'Ding.' },
        { type: 'delay_then', seconds: 1, effects: [{ type: 'message', text: 'Later, the guard.' }] }] }]),
      // a death whose own pose says a line on its second step
      obj('rail', [{ verb: 'hand', when: [], then: [{ type: 'play_pose', steps: [
        { sprite_set: 'stumble', seconds: 0.5 }, { sprite_set: 'fall', seconds: 1, effects: [{ type: 'message', text: 'Whoa!' }] }],
        then: [{ type: 'game_over', result: 'lose', reason: 'Over the rail.' }] }] }]),
    ],
  } as unknown as Adventure;
}

describe('play_pose on the hero where he stands (sprite_set)', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  // Follow the Water's polish round 9: the verb chip came back while she lay still before the card
  it('says a death is staged from the pose that ends in game_over until the card, and not for a pose that does not', () => {
    const e = new AdventureEngine(adventure());
    expect(e.isDeathStaged()).toBe(false);
    e.interact('well', 'hand');
    expect(e.isDeathStaged()).toBe(false);
    vi.advanceTimersByTime(600);
    e.interact('ledge', 'move');
    expect(e.isDeathStaged()).toBe(true);
    vi.advanceTimersByTime(1400);
    expect(e.isGameOver()).toBe(false);
    expect(e.isDeathStaged()).toBe(true);
    vi.advanceTimersByTime(200);
    expect(e.isGameOver()).toBe(true);
    expect(e.isDeathStaged()).toBe(false);
  });
  // Blackmarsh's polish round 9: Dunleavy's timed aside came up over the Lights, Camera, Lockdown death
  it("keeps an earlier action's timed line off a death staged since, and says the death's own lines", () => {
    const e = new AdventureEngine(adventure());
    e.interact('bell', 'hand');
    expect(e.getMessages()).toContain('Ding.');
    vi.advanceTimersByTime(200);
    e.interact('rail', 'hand');
    vi.advanceTimersByTime(1000);                       // the bell's line is due now, under the death
    expect(e.getMessages()).not.toContain('Later, the guard.');
    expect(e.getJournal().recent.some((j) => j.text === 'Later, the guard.')).toBe(true);   // kept in the journal
    vi.advanceTimersByTime(600);
    expect(e.getMessages()).toContain('Whoa!');
    vi.advanceTimersByTime(2000);
    expect(e.isGameOver()).toBe(true);
  });
  it('says an earlier timed line when no death is staged', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bell', 'hand');
    vi.advanceTimersByTime(200);
    e.interact('well', 'hand');
    vi.advanceTimersByTime(3000);
    expect(e.getJournal().recent.map((j) => j.text)).toContain('Later, the guard.');
  });
  it('drops a staged death when the room changes under it', () => {
    const e = new AdventureEngine(adventure());
    e.interact('ledge', 'move');
    expect(e.isDeathStaged()).toBe(true);
    e.interact('door', 'move');
    expect(e.isDeathStaged()).toBe(false);
  });

  it('plays his own sets in turn at his spot, turned, then the death card holds the last frame', () => {
    const e = new AdventureEngine(adventure());
    e.setCharacterPosition({ x: 420, y: 600, facing: 'right' });
    e.interact('ledge', 'move');
    let p = e.getCharacterPlacement()!;
    expect(p.sprite_set).toBe('stumble');
    expect([p.x, p.y, p.facing]).toEqual([420, 600, 'left']);   // where he stands, turned by `facing`
    expect(e.isHiding()).toBe(false);                            // he is drawn: the pose is him
    vi.advanceTimersByTime(500);
    expect(e.getCharacterPlacement()!.sprite_set).toBe('fall');
    expect(e.getFlags().hit_water).not.toBe('true');
    vi.advanceTimersByTime(500);                                 // at_frame 4 at 8 fps
    expect(e.getFlags().hit_water).toBe('true');
    expect(e.isGameOver()).toBe(false);
    vi.advanceTimersByTime(500);
    expect(e.isGameOver()).toBe(true);
    p = e.getCharacterPlacement()!;
    expect(p.sprite_set).toBe('fall');                           // still down under the card
    expect(p.frame).toBe(3);                                     // on its last frame
    expect(e.snapshot().heroPose).toEqual({ set: 'fall', frame: 3 });
  });

  it('without an ending he is back in his own look, and then runs', () => {
    const e = new AdventureEngine(adventure());
    e.interact('well', 'hand');
    expect(e.getHeroPoseSet()).toBe('stumble');
    vi.advanceTimersByTime(500);
    expect(e.getHeroPoseSet()).toBe(null);
    expect(e.getCharacterPlacement()!.sprite_set).toBe('idle');
    expect(e.getFlags().swayed).toBe('true');
    expect(e.snapshot().heroPose).toBeUndefined();               // a pose under way is timed work, not state
  });

  it('a walk cuts it short (stopHiding); then still runs', () => {
    const e = new AdventureEngine(adventure());
    e.interact('well', 'hand');
    e.stopHiding();
    expect(e.getCharacterPlacement()!.sprite_set).toBe('idle');
    vi.advanceTimersByTime(500);
    expect(e.getFlags().swayed).toBe('true');
  });

  it('a room change ends it; a physical action does too', () => {
    const e = new AdventureEngine(adventure());
    e.interact('well', 'hand');
    e.interact('door', 'move');
    expect(e.getCharacterPlacement()!.sprite_set).toBe('idle');
    const f = new AdventureEngine(adventure());
    f.interact('well', 'hand');
    f.interact('sign', 'hand');
    expect(f.getHeroPoseSet()).toBe(null);
  });

  it('an object step then a set step: the object pose is put away and he is drawn in the set', () => {
    const e = new AdventureEngine(adventure());
    e.interact('chair', 'hand');
    expect(e.isHiding()).toBe(true);
    expect(e.getVisibleObjects().some((o) => o.id === 'sit')).toBe(true);
    vi.advanceTimersByTime(1000);
    expect(e.isHiding()).toBe(false);
    expect(e.getVisibleObjects().some((o) => o.id === 'sit')).toBe(false);
    expect(e.getHeroPoseSet()).toBe('stumble');
    vi.advanceTimersByTime(500);
    expect(e.getHeroPoseSet()).toBe(null);
  });

  it('Undo after the death brings him back up', () => {
    const e = new AdventureEngine(adventure());
    const before = e.snapshot();
    e.interact('ledge', 'move');
    vi.advanceTimersByTime(2000);
    expect(e.getHeroPoseSet()).toBe('fall');
    e.restore(before);
    expect(e.getHeroPoseSet()).toBe(null);
    expect(e.getCharacterPlacement()!.sprite_set).toBe('idle');
  });

  it('in the soft-lock search (delays at once) the pose and its ending happen at once', () => {
    const e = new AdventureEngine(adventure());
    (e as unknown as { immediateDelays: boolean }).immediateDelays = true;
    e.interact('ledge', 'move');
    expect(e.isGameOver()).toBe(true);
    expect(e.getFlags().hit_water).toBe('true');
  });
});
