import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';
import { pointAlong, runnerAt } from '../components/ObjectRunner';

const sprite = { file: 'sprites/cat.png', frame_width: 40, frame_height: 30, columns: 4, rows: 1, frame_rate: 8, scale: 1 };
const obj = (id: string, interactions: unknown[], extra: Record<string, unknown> = {}) => ({
  id, name: id, description: '', position: { x: 700, y: 620 }, size: { width: 40, height: 30 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions, sprite, ...extra,
});
const flag = (f: string) => ({ type: 'set_flag', flag: f, value: 'true' });

/** A cat that is petted and runs off through a doorway: the sitting sprite hides, the running one is shown, runs along
 *  a path into the door and is gone; a flag comes when it arrives. */
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'move-test', title: 'Move' }, setting: { initial_view: 'hall' },
    character: { walk_speed: 100 },
    flags: {}, items: [],
    views: [
      { id: 'hall', background_key: 'hall', objects: ['cat', 'cat_run', 'door'] },
      { id: 'yard', background_key: 'yard', objects: ['dog'] },
    ],
    objects: [
      obj('cat', [{ verb: 'hand', when: [], then: [
        { type: 'hide_object', object: 'cat' },
        { type: 'show_object', object: 'cat_run' },
        { type: 'move_object', object: 'cat_run', path: [[740, 610], [780, 560]], seconds: 2, facing: 'right', hide_at_end: true,
          then: [flag('cat_gone')] },
      ] }]),
      obj('cat_run', [], { initially_visible: false }),
      obj('door', [{ verb: 'hand', when: [], then: [
        { type: 'move_object', object: 'door', path: [[600, 620]], speed: 50 },
      ] }]),
      obj('dog', [], { position: { x: 100, y: 600 } }),
    ],
  } as unknown as Adventure;
}
const f = (e: AdventureEngine, k: string) => e.getFlags()[k] === 'true';
const shown = (e: AdventureEngine, id: string) => e.getVisibleObjects().find((o) => o.id === id);

describe('move_object (a sprite object runs along a path)', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('puts the object at the end at once, hidden with hide_at_end, and hands the UI the run', () => {
    const e = new AdventureEngine(adventure());
    e.interact('cat', 'hand');
    expect(shown(e, 'cat')).toBeUndefined();
    expect(shown(e, 'cat_run')).toBeUndefined();               // hide_at_end: gone in the state at once
    expect(e.getObjectPosition('cat_run')).toEqual({ x: 780, y: 560 });
    const [run] = e.getObjectMoves();
    expect(run.object.id).toBe('cat_run');
    expect(run.path).toEqual([{ x: 700, y: 620 }, { x: 740, y: 610 }, { x: 780, y: 560 }]);   // from where it stood
    expect(run.seconds).toBe(2);
    expect(run.hidden).toBe(true);
    expect(run.object.sprite?.flip).toBe(false);                // facing right: the sheet as drawn
    expect(e.isBusy()).toBe(true);
  });

  it('runs `then` when it arrives, and the run is over after its seconds', () => {
    const e = new AdventureEngine(adventure());
    e.interact('cat', 'hand');
    vi.advanceTimersByTime(1900);
    expect(f(e, 'cat_gone')).toBe(false);
    expect(e.getObjectMoves()).toHaveLength(1);
    vi.advanceTimersByTime(200);
    expect(f(e, 'cat_gone')).toBe(true);
    expect(e.getObjectMoves()).toHaveLength(0);
    expect(e.isBusy({ lines: false })).toBe(false);
  });

  it('without hide_at_end it stays where it ran to (and is clicked and walked to there), timed by speed', () => {
    const e = new AdventureEngine(adventure());
    e.interact('door', 'hand');
    const d = shown(e, 'door')!;
    expect(d.position).toMatchObject({ x: 600, y: 620 });
    expect(e.getObjectFocus('door')?.x).toBe(600);
    expect(e.getObjectMoves()[0].seconds).toBe(2);              // 100 units at 50 a second
  });

  it('facing left mirrors the sheet and keeps it mirrored', () => {
    const e = new AdventureEngine(adventure());
    e.runEffects([{ type: 'move_object', object: 'door', path: [[650, 620]], seconds: 1, facing: 'left' }]);
    expect(shown(e, 'door')!.sprite?.flip).toBe(true);
    vi.advanceTimersByTime(1500);
    expect(shown(e, 'door')!.sprite?.flip).toBe(true);
  });

  it('applies everything at once under immediateDelays (the soft-lock search), with no run to draw', () => {
    const e = new AdventureEngine(adventure());
    e.immediateDelays = true;
    e.interact('cat', 'hand');
    expect(f(e, 'cat_gone')).toBe(true);
    expect(shown(e, 'cat_run')).toBeUndefined();
    expect(e.getObjectMoves()).toHaveLength(0);
  });

  it('an object in another room moves there, its run listed for that room', () => {
    const e = new AdventureEngine(adventure());
    e.runEffects([{ type: 'move_object', object: 'dog', path: [[300, 600]], seconds: 1 }]);
    expect(e.getObjectMoves()).toHaveLength(0);                 // not in this room
    expect(e.getObjectMoves('yard')).toHaveLength(1);
    expect(e.getVisibleObjects('yard')[0].position).toMatchObject({ x: 300, y: 600 });
  });

  it('undo puts the object back where it was', () => {
    const e = new AdventureEngine(adventure());
    const snap = e.snapshot();
    e.interact('door', 'hand');
    e.restore(snap);
    expect(shown(e, 'door')!.position).toMatchObject({ x: 700, y: 620 });
    expect(e.getObjectMoves()).toHaveLength(0);
  });
});

describe('ObjectRunner geometry', () => {
  it('pointAlong goes at a steady speed over the whole route', () => {
    const path = [{ x: 0, y: 0 }, { x: 100, y: 0 }, { x: 100, y: 100 }];
    expect(pointAlong(path, 0)).toEqual({ x: 0, y: 0 });
    expect(pointAlong(path, 0.25)).toEqual({ x: 50, y: 0 });
    expect(pointAlong(path, 0.75)).toEqual({ x: 100, y: 50 });
    expect(pointAlong(path, 1)).toEqual({ x: 100, y: 100 });
  });

  it('runnerAt fades over the last fade_out seconds and ends after its seconds', () => {
    const move = { object: {} as never, view: 'v', path: [{ x: 0, y: 0 }, { x: 100, y: 0 }], seconds: 2, fadeOut: 1, hidden: true, startedAt: 0 };
    expect(runnerAt(move, 500)).toEqual({ x: 25, y: 0, opacity: 1, size: 1 });
    expect(runnerAt(move, 1500)?.opacity).toBeCloseTo(0.5);
    expect(runnerAt(move, 2000)).toBeNull();
  });

  it('runnerAt grows a run with a size from its start to its end, evenly by ratio', () => {
    const move = { object: {} as never, view: 'v', path: [{ x: 0, y: 0 }, { x: 100, y: 0 }], seconds: 2, fadeOut: 0, hidden: false,
      startedAt: 0, size: [0.25, 1] as [number, number] };
    expect(runnerAt(move, 0)?.size).toBeCloseTo(0.25);
    expect(runnerAt(move, 1000)?.size).toBeCloseTo(0.5);   // half way by ratio: the geometric middle
    expect(runnerAt(move, 1999)?.size).toBeCloseTo(1, 2);
  });
});
