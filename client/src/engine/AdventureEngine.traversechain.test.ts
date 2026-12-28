import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const obj = (id: string, interactions: unknown[], extra: Record<string, unknown> = {}) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions, ...extra,
});
const POSE = { file: 'p.png', frame_width: 10, frame_height: 10, columns: 1, rows: 1, frame_rate: 0, scale: 1, pass_through: true };

/** Tilly's pet: a step up to the pouf (a traverse), then a kneel held for her line (ends_with_line) in its `then`. */
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'tc', title: 'Traverse chain' }, setting: { initial_view: 'room' },
    flags: {}, items: [],
    character: { walk_speed: 100 } as unknown as Adventure['character'],
    views: [{ id: 'room', background_key: 'room', objects: ['cat', 'chest', 'kneel'], character: { x: 100, y: 600 } }],
    objects: [
      obj('cat', [{ verb: 'hand', when: [], then: [
        { type: 'message', text: 'I scratch the cat behind the ears.', voice: 'audio/voice/x.mp3' },
        { type: 'traverse', path: [[150, 600]], from_here: true, then: [
          { type: 'play_pose', object: 'kneel', seconds: 6, ends_with_line: true, then: [
            { type: 'traverse', path: [[100, 600]], from_here: true },
          ] },
        ] },
      ] }]),
      obj('chest', [{ verb: 'look', when: [], then: [{ type: 'message', text: 'A toy chest.' }] }]),
      obj('kneel', [], { initially_visible: false, sprite: POSE }),
    ],
  } as unknown as Adventure;
}

describe("a traverse's then is still its action's", () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('a pose held for the line in it is put away by a new action', () => {
    const e = new AdventureEngine(adventure());
    e.interact('cat', 'hand');
    vi.advanceTimersByTime(800);                  // the step (50 units at 100 a second), then the kneel
    expect(e.getHeroPosesShown()).toEqual(['kneel']);
    e.cutTalk();                                  // the UI's new action
    e.interact('chest', 'look');
    expect(e.getHeroPosesShown()).toEqual([]);
  });

  it('without a new action the kneel plays out', () => {
    const e = new AdventureEngine(adventure());
    e.interact('cat', 'hand');
    vi.advanceTimersByTime(3000);
    expect(e.getHeroPosesShown()).toEqual(['kneel']);
  });

  it("cut by a new action, the pose's then never walks him back (the player clicked somewhere else)", () => {
    const e = new AdventureEngine(adventure());
    e.interact('cat', 'hand');
    expect(e.takeTraverse()).not.toBeNull();      // the step up to the cat (the UI takes it)
    vi.advanceTimersByTime(800);
    e.cutTalk();
    vi.advanceTimersByTime(50);
    expect(e.getHeroPosesShown()).toEqual([]);
    expect(e.takeTraverse()).toBeNull();
  });

  it('skipped (the same action), the walk back still comes', () => {
    const e = new AdventureEngine(adventure());
    e.interact('cat', 'hand');
    e.takeTraverse();
    vi.advanceTimersByTime(800);
    e.skipLine();
    vi.advanceTimersByTime(50);
    expect(e.getHeroPosesShown()).toEqual([]);
    expect(e.takeTraverse()).not.toBeNull();
  });
});
