import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const obj = (id: string, interactions: unknown[], visible = true) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: visible, interactions,
});

/** A cell: a bunk to lie in (start_hiding with a lying pose and a spot beside it), a lying pose, a chair to touch. */
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'hide-test', title: 'Hide' }, setting: { initial_view: 'cell' },
    flags: {}, items: [],
    views: [{ id: 'cell', background_key: 'cell', objects: ['bunk', 'lying', 'chair'],
      character: { x: 500, y: 650, facing: 'down', sprite_set: 'idle' } }],
    objects: [
      obj('bunk', [{ verb: 'hand', when: [], then: [{ type: 'start_hiding', object: 'lying', at: { x: 300, y: 610, facing: 'left' } }] }]),
      obj('lying', [], false),
      obj('chair', [{ verb: 'hand', when: [], then: [{ type: 'message', text: 'A chair.' }] }]),
    ],
  } as unknown as Adventure;
}
const visible = (e: AdventureEngine, id: string) => e.getVisibleObjects().some((o) => o.id === id);

describe('start_hiding with a pose (object) and a spot (at)', () => {
  it('shows the pose and puts him beside the bunk while he hides', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bunk', 'hand');
    expect(e.isHiding()).toBe(true);
    expect(visible(e, 'lying')).toBe(true);
    expect(e.getCharacterPlacement()).toMatchObject({ x: 300, y: 610, facing: 'left' });
  });
  it('walking gets him up: the pose goes away', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bunk', 'hand');
    e.stopHiding();
    expect(e.isHiding()).toBe(false);
    expect(visible(e, 'lying')).toBe(false);
  });
  it('a physical action ends it too; looking does not', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bunk', 'hand');
    e.interact('chair', 'look');
    expect(visible(e, 'lying')).toBe(true);
    e.interact('chair', 'hand');
    expect(e.isHiding()).toBe(false);
    expect(visible(e, 'lying')).toBe(false);
  });
  it('undo brings the pose back with the hiding', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bunk', 'hand');
    const snap = e.snapshot();
    e.stopHiding();
    e.restore(snap);
    expect(e.isHiding()).toBe(true);
    expect(visible(e, 'lying')).toBe(true);
    e.stopHiding();
    expect(visible(e, 'lying')).toBe(false);
  });
});

describe('visual_cue fade_to_black', () => {
  it('queues a full fade: down, hold, back up', () => {
    const s = adventure();
    (s.objects[2] as unknown as { interactions: unknown[] }).interactions = [{ verb: 'hand', when: [],
      then: [{ type: 'visual_cue', cue: 'fade_to_black', seconds: 2, hold: 1, fade_back: 1.5 }] }];
    const e = new AdventureEngine(s);
    e.interact('chair', 'hand');
    const cue = e.takeScreenCue();
    expect(cue?.fade).toEqual({ down: 2, hold: 1, up: 1.5 });
    expect(cue?.seconds).toBeCloseTo(4.5);
    expect(cue?.shake).toBe(0);
  });
});

describe('getHidePoseFeet (setting.subtitle_avoid reads it while he hides)', () => {
  it('is the hiding pose\'s anchor while he hides in it, null otherwise', () => {
    const a = adventure();
    (a.objects as unknown as { id: string; position: { x: number; y: number } }[]).find((o) => o.id === 'lying')!.position = { x: 310, y: 640 };
    const e = new AdventureEngine(a);
    expect(e.getHidePoseFeet()).toBeNull();
    e.interact('bunk', 'hand');
    expect(e.getHidePoseFeet()).toEqual({ x: 310, y: 640 });
    e.stopHiding();
    expect(e.getHidePoseFeet()).toBeNull();
  });
});
