import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ScenarioEngine } from './ScenarioEngine';
import type { Scenario } from './types';

const obj = (id: string, interactions: unknown[], visible = true) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: visible, interactions,
});

/** An attic: a chair she climbs into, sits in and climbs out of (three poses); a horse whose ride also shows the
 *  empty floor; a cat that trots out in three sheets while she stays drawn; a door whose pose ends in a win. */
function scenario(): Scenario {
  return {
    schema_version: '1.0', metadata: { id: 'pose-test', title: 'Pose' }, setting: { initial_view: 'attic' },
    flags: {}, items: [],
    views: [{ id: 'attic', background_key: 'attic',
      objects: ['chair', 'climb', 'sit', 'down', 'horse', 'ride', 'floor', 'cat', 'trot_a', 'trot_b', 'door', 'step', 'ball'],
      character: { x: 500, y: 650, facing: 'down', sprite_set: 'idle' } }],
    objects: [
      obj('chair', [{ verb: 'hand', when: [], then: [{ type: 'play_pose', steps: [
        { object: 'climb', seconds: 0.75 }, { object: 'sit', seconds: 5 }, { object: 'down', seconds: 0.8 }],
        then: [{ type: 'set_flag', flag: 'sat', value: 'true' }] }] }]),
      obj('climb', [], false), obj('sit', [], false), obj('down', [], false),
      obj('horse', [{ verb: 'hand', when: [], then: [{ type: 'play_pose', object: 'ride', seconds: 6, also: ['floor'] }] }]),
      obj('ride', [], false), obj('floor', [], false),
      obj('cat', [{ verb: 'hand', when: [], then: [{ type: 'play_pose', hide_player: false, steps: [
        { object: 'trot_a', seconds: 1 }, { object: 'trot_b', seconds: 1 }] }] }]),
      obj('trot_a', [], false), obj('trot_b', [], false),
      obj('door', [{ verb: 'move', when: [], then: [{ type: 'play_pose', object: 'step', seconds: 1,
        then: [{ type: 'game_over', result: 'win', reason: 'Out!' }] }] }]),
      obj('step', [], false),
      obj('ball', [{ verb: 'hand', when: [], then: [{ type: 'message', text: 'A ball.' }] }]),
    ],
  } as unknown as Scenario;
}
const visible = (e: ScenarioEngine, id: string) => e.getVisibleObjects().some((o) => o.id === id);

describe('play_pose', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('plays the steps in turn in her place, then brings her back and runs then', () => {
    const e = new ScenarioEngine(scenario());
    e.interact('chair', 'hand');
    expect(e.isHiding()).toBe(true);
    expect(visible(e, 'climb')).toBe(true);
    vi.advanceTimersByTime(800);
    expect(visible(e, 'climb')).toBe(false);
    expect(visible(e, 'sit')).toBe(true);
    vi.advanceTimersByTime(5000);
    expect(visible(e, 'sit')).toBe(false);
    expect(visible(e, 'down')).toBe(true);
    expect(e.getFlags().sat).not.toBe('true');
    vi.advanceTimersByTime(800);
    expect(visible(e, 'down')).toBe(false);
    expect(e.isHiding()).toBe(false);
    expect(e.getFlags().sat).toBe('true');
  });

  it('getPoseFeet: where the pose figures being shown stand (the subtitles keep clear of them)', () => {
    const e = new ScenarioEngine(scenario());
    expect(e.getPoseFeet()).toEqual([]);
    e.interact('horse', 'hand');
    expect(e.getPoseFeet()).toEqual([{ x: 0, y: 0 }]);          // the ride only, not its `also` scenery
    vi.advanceTimersByTime(6000);
    expect(e.getPoseFeet()).toEqual([]);
    e.interact('chair', 'hand');
    vi.advanceTimersByTime(800);
    expect(e.getPoseFeet().length).toBe(1);                     // one step at a time
  });

  it('a single pose with also: both show, both go', () => {
    const e = new ScenarioEngine(scenario());
    e.interact('horse', 'hand');
    expect(visible(e, 'ride')).toBe(true);
    expect(visible(e, 'floor')).toBe(true);
    vi.advanceTimersByTime(6000);
    expect(visible(e, 'ride')).toBe(false);
    expect(visible(e, 'floor')).toBe(false);
    expect(e.isHiding()).toBe(false);
  });

  it('hide_player false: another character plays a sequence, the hero stays out', () => {
    const e = new ScenarioEngine(scenario());
    e.interact('cat', 'hand');
    expect(e.isHiding()).toBe(false);
    expect(visible(e, 'trot_a')).toBe(true);
    vi.advanceTimersByTime(1000);
    expect(visible(e, 'trot_a')).toBe(false);
    expect(visible(e, 'trot_b')).toBe(true);
    vi.advanceTimersByTime(1000);
    expect(visible(e, 'trot_b')).toBe(false);
  });

  it('walking off ends it: the pose goes, later steps are skipped, then still runs', () => {
    const e = new ScenarioEngine(scenario());
    e.interact('chair', 'hand');
    e.stopHiding();
    expect(visible(e, 'climb')).toBe(false);
    vi.advanceTimersByTime(10000);
    expect(visible(e, 'sit')).toBe(false);
    expect(visible(e, 'down')).toBe(false);
    expect(e.getFlags().sat).toBe('true');
  });

  it('undo cancels a pose in progress', () => {
    const e = new ScenarioEngine(scenario());
    const snap = e.snapshot();
    e.interact('chair', 'hand');
    e.restore(snap);
    vi.advanceTimersByTime(10000);
    expect(visible(e, 'sit')).toBe(false);
    expect(e.getFlags().sat).not.toBe('true');
  });

  it('immediateDelays (the soft-lock search) plays it all at once', () => {
    const e = new ScenarioEngine(scenario());
    e.immediateDelays = true;
    e.interact('chair', 'hand');
    expect(e.isHiding()).toBe(false);
    expect(['climb', 'sit', 'down'].some((id) => visible(e, id))).toBe(false);
    expect(e.getFlags().sat).toBe('true');
  });

  it('a pose that ends in a win: the door still counts as an exit', () => {
    const e = new ScenarioEngine(scenario());
    expect(e.isExit('door')).toBe(true);
    e.interact('door', 'move');
    vi.advanceTimersByTime(1000);
    expect(e.getGameOverResult()?.won).toBe(true);
  });
});
