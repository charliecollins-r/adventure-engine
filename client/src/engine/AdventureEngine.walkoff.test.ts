import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine, dropHeroMoves } from './AdventureEngine';
import type { Adventure, Effect } from './types';

const obj = (id: string, interactions: unknown[], extra: Record<string, unknown> = {}) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions, ...extra,
});

/** Tilly's pet: walk to the pouf, kneel (a pose in her place), then step back to her spot and mark it done. */
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'walk-off-test', title: 'Walk off' },
    setting: { initial_view: 'attic' }, flags: {}, items: [],
    character: { walk_speed: 100, frame_width: 10, frame_height: 10, sprite_sets: { idle: { file: 'x.png' }, walk: { file: 'y.png' } } },
    views: [{ id: 'attic', background_key: 'attic', objects: ['cat', 'pet_pose'],
      walk_area: { floor: [[100, 500], [900, 500], [900, 700], [100, 700]] },
      character: { x: 200, y: 600, facing: 'down', sprite_set: 'idle' } }],
    objects: [
      obj('cat', [{ verb: 'hand', when: [], then: [
        { type: 'traverse', from_here: true, path: [[300, 600]], then: [
          { type: 'play_pose', object: 'pet_pose', seconds: 2, then: [
            { type: 'set_flag', flag: 'petted' },
            { type: 'traverse', from_here: true, path: [[260, 600]], then: [{ type: 'set_flag', flag: 'back' }] },
          ] },
        ] },
      ] }]),
      obj('pet_pose', [], { initially_visible: false, sprite: { file: 'p.png', frame_width: 10, frame_height: 10 } }),
    ],
  } as unknown as Adventure;
}

describe('an action the player walked away from never walks him back', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('played out: the pose\'s `then` walks him back as written', () => {
    const e = new AdventureEngine(adventure());
    e.interact('cat', 'hand');
    e.takeTraverse();
    vi.advanceTimersByTime(1500);   // the walk to the pouf ends, the pose shows
    vi.advanceTimersByTime(2500);   // the pose ends: back he goes
    expect(e.takeTraverse()?.end).toMatchObject({ x: 260, y: 600 });
    vi.advanceTimersByTime(2000);
    expect(e.getFlags()).toMatchObject({ petted: 'true', back: 'true' });
  });

  it('a walk of the player\'s during the pose: its `then` keeps its deeds, with no walk back over his walk', () => {
    const e = new AdventureEngine(adventure());
    e.interact('cat', 'hand');
    e.takeTraverse();
    vi.advanceTimersByTime(1500);
    // he clicks the shelf: the player starts a walk there (and ends hiding, as the player does)
    e.noteWalk();
    e.stopHiding();
    e.setCharacterPosition({ x: 800, y: 650, facing: 'right' });
    vi.advanceTimersByTime(5000);
    expect(e.takeTraverse()).toBeNull();
    expect(e.getCharacterPlacement()).toMatchObject({ x: 800, y: 650 });
    // the deeds of the cut-off `then` all ran, the traverse's own `then` included
    expect(e.getFlags()).toMatchObject({ petted: 'true', back: 'true' });
  });
});

describe('dropHeroMoves', () => {
  it('unwraps traverses and hero poses into their deeds, and keeps someone else\'s reaction', () => {
    const fx = [
      { type: 'traverse', path: [[1, 1]], then: [{ type: 'set_flag', flag: 'a' }] },
      { type: 'play_pose', steps: [{ object: 'p', seconds: 1, effects: [{ type: 'add_item', item: 'key' }] }], then: [{ type: 'set_flag', flag: 'b' }] },
      { type: 'play_pose', object: 'cat_peek', seconds: 1, hide_player: false },
      { type: 'message', text: 'Hi.' },
    ] as unknown as Effect[];
    expect(dropHeroMoves(fx).map((e) => e.type)).toEqual(['set_flag', 'add_item', 'set_flag', 'play_pose', 'message']);
  });
});
