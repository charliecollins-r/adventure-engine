import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const sprite = { file: 'sprites/x.png', frame_width: 10, frame_height: 10, frames: 1, frame_rate: 0, pass_through: true };
const obj = (id: string, interactions: unknown[], visible = true, extra: Record<string, unknown> = {}) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: visible, interactions, ...extra,
});

const AT = { x: 300, y: 610, facing: 'down' };
/** A cell: a bunk he gets into (sit on the edge, swing his legs up, then lying; `then` shuts his eyes), each in-between
 *  pose declaring its own way out; a sleep that leads to the yard once he is lying; a crate he ducks behind (no steps,
 *  a `then`). */
function adventure(): Adventure {
  const lieDown = (then: unknown[]) => ({ type: 'start_hiding', object: 'lying', at: AT,
    steps: [{ object: 'sit', seconds: 0.6, sound: 'creak' }, { object: 'swing', seconds: 0.4, sound: 'audio/sfx/rustle.mp3' }], then });
  return {
    schema_version: '1.0', metadata: { id: 'enter-test', title: 'Enter' },
    setting: { initial_view: 'cell', sounds: { creak: 'audio/sfx/creak.mp3' } },
    flags: {}, items: [],
    views: [
      { id: 'cell', name: 'Cell', background_key: 'cell', objects: ['bunk', 'pillow', 'lying', 'sit', 'swing', 'crate', 'crouch', 'other_pose'],
        character: { x: 500, y: 650, facing: 'down', sprite_set: 'idle' } },
      { id: 'yard', name: 'Yard', background_key: 'yard', objects: [], character: { x: 500, y: 650, facing: 'down', sprite_set: 'idle' } },
    ],
    objects: [
      obj('bunk', [{ verb: 'hand', when: [], then: [lieDown([{ type: 'set_flag', flag: 'eyes_shut', value: 'true' },
        { type: 'message', text: 'Lights out.' }])] }]),
      // sleep through to the yard: a Move whose set_view is in the way-in's then
      obj('pillow', [{ verb: 'move', when: [], then: [lieDown([{ type: 'set_view', view: 'yard' }])] }]),
      obj('lying', [], false, { sprite }),
      obj('sit', [], false, { sprite, exit_steps: [{ object: 'sit', seconds: 0.3 }] }),
      obj('swing', [], false, { sprite }),
      obj('crate', [{ verb: 'hand', when: [], then: [{ type: 'start_hiding', object: 'crouch', then: [{ type: 'set_flag', flag: 'ducked', value: 'true' }] }] }]),
      obj('crouch', [], false, { sprite }),
      obj('other_pose', [], false, { sprite }),
    ],
  } as unknown as Adventure;
}
/** The engine's own condition check (private), for `is_hiding` with an object. */
const holds = (e: AdventureEngine, c: unknown) => (e as unknown as { evaluateConditions(c: unknown[]): boolean }).evaluateConditions([c]);

describe('start_hiding steps and then: the way into a hiding pose', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('hides him and stands him at `at` at once, shows each step in his place, then the pose and runs then', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bunk', 'hand');
    expect(e.isHiding()).toBe(true);
    expect(e.getCharacterPlacement()).toMatchObject({ x: 300, y: 610 });
    expect(e.getHeroPosesShown()).toEqual(['sit']);
    expect(e.getPendingSounds()).toEqual(['audio/sfx/creak.mp3']);   // a setting.sounds key, on its step
    vi.advanceTimersByTime(600);
    expect(e.getHeroPosesShown()).toEqual(['swing']);
    expect(e.getPendingSounds()).toContain('audio/sfx/rustle.mp3');   // a file path as is
    expect(e.getFlags().eyes_shut).not.toBe('true');
    vi.advanceTimersByTime(400);
    expect(e.getHeroPosesShown()).toEqual(['lying']);
    expect(e.isHiding()).toBe(true);
    expect(e.getFlags().eyes_shut).toBe('true');
    expect(holds(e, { type: 'is_hiding', object: 'lying' })).toBe(true);
  });

  it('a walk mid-way gets him up from the step he is in (its own exit_steps), and then never runs', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bunk', 'hand');
    expect(e.getHidingExit()?.steps.map((s) => s.object.id)).toEqual(['sit']);   // sitting on the edge: its way out
    e.stopHiding();
    vi.advanceTimersByTime(2000);
    expect(e.isHiding()).toBe(false);
    expect(e.getHeroPosesShown()).toEqual([]);
    expect(e.getFlags().eyes_shut).not.toBe('true');
  });

  it('a newer hiding takes over: the old way in stops and its then is dropped', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bunk', 'hand');
    vi.advanceTimersByTime(300);
    e.interact('crate', 'hand');
    expect(e.getFlags().ducked).toBe('true');                 // no steps: then at once
    vi.advanceTimersByTime(2000);
    expect(e.getHeroPosesShown()).toEqual(['crouch']);
    expect(e.getFlags().eyes_shut).not.toBe('true');
  });

  it('the same way in started again runs once, from the start', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bunk', 'hand');
    vi.advanceTimersByTime(300);
    e.stopHiding();
    e.interact('bunk', 'hand');
    vi.advanceTimersByTime(300);                               // the first run's sit timer would be due now
    expect(e.getHeroPosesShown()).toEqual(['sit']);
    vi.advanceTimersByTime(300);
    expect(e.getHeroPosesShown()).toEqual(['swing']);
  });

  it('immediate delays (the soft-lock search): he is lying and then has run at once', () => {
    const e = new AdventureEngine(adventure());
    e.immediateDelays = true;
    e.interact('bunk', 'hand');
    expect(e.getHeroPosesShown()).toEqual(['lying']);
    expect(e.isHiding()).toBe(true);
    expect(e.getFlags().eyes_shut).toBe('true');
  });

  it('a Move whose set_view is in start_hiding.then is an exit, with its exit hint', () => {
    const e = new AdventureEngine(adventure());
    expect(e.isExit('pillow')).toBe(true);
    expect(e.exitHint('pillow')).toBe('Yard');
    e.immediateDelays = true;
    e.interact('pillow', 'move');
    expect(e.getCurrentView().id).toBe('yard');
  });

  it('a show_object of another hero pose mid-way stops it (one hero at a time)', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bunk', 'hand');
    e.runEffects([{ type: 'start_hiding', object: 'other_pose' } as never]);
    vi.advanceTimersByTime(2000);
    expect(e.getHeroPosesShown()).toEqual(['other_pose']);
    expect(e.getFlags().eyes_shut).not.toBe('true');
  });
});
