import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';
import { leaveVerbs, leaveWith, LEAVE_MAX_WITH, runPoints, runSeconds, runSprite, RUN_MAX_POINTS, RUN_MAX_SECONDS } from './comings';
import { stateHash } from '../coop/stateHash';

const sprite = { file: 'sprites/toucan.png', frame_width: 40, frame_height: 30, columns: 2, rows: 1, frame_rate: 4, scale: 2 };
const fly = { file: 'sprites/toucan_fly.png', frame_width: 40, frame_height: 30, columns: 2, rows: 1, frame_rate: 6, scale: 2 };
const obj = (id: string, interactions: unknown[], extra: Record<string, unknown> = {}) => ({
  id, name: id, description: '', position: { x: 700, y: 400 }, size: { width: 40, height: 30 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions, sprite, ...extra,
});
const say = (text: string) => ({ type: 'message', text });

/** A toucan that hops in as the player arrives and flies off when she reaches for it; a door out and back. */
function adventure(extra: Record<string, unknown> = {}): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'comings-test', title: 'Comings' }, setting: { initial_view: 'yard' },
    character: { walk_speed: 100 },
    flags: {}, items: [],
    views: [
      { id: 'canopy', background_key: 'canopy', objects: ['toucan', 'to_yard'] },
      { id: 'yard', background_key: 'yard', objects: ['to_canopy'] },
    ],
    objects: [
      obj('toucan', [
        { verb: 'look', when: [], then: [say('A toucan.')] },
        { verb: 'hand', when: [], then: [say('It goes.')] },
        { verb: 'talk', when: [], response: 'It ignores me.' },
      ], {
        enter: { path: [[1000, 300]], seconds: 1.5, facing: 'left', sprite: fly },
        leave: { path: [[760, 360], [1040, 300]], seconds: 2, facing: 'right', sprite: fly, fade_out: 0.5 },
        ...extra,
      }),
      obj('to_canopy', [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'canopy' }] }], { sprite: undefined }),
      obj('to_yard', [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'yard' }] }], { sprite: undefined }),
    ],
  } as unknown as Adventure;
}
const shown = (e: AdventureEngine, id: string) => e.getVisibleObjects().find((o) => o.id === id);

describe('object.enter and object.leave (coming and going, presentation only)', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('comes in to its spot as the player enters its room, on its own sprite and facing, without moving its state', () => {
    const e = new AdventureEngine(adventure());
    const before = JSON.stringify(e.snapshot().objectPositions);
    e.interact('to_canopy', 'move');
    const [run] = e.getObjectMoves();
    expect(run.object.id).toBe('toucan');
    expect(run.path).toEqual([{ x: 1000, y: 300 }, { x: 700, y: 400 }]);
    expect(run.seconds).toBe(1.5);
    expect(run.hidden).toBe(false);
    expect(run.object.sprite?.file).toBe('sprites/toucan_fly.png');
    expect(run.object.sprite?.flip).toBe(true);
    expect(shown(e, 'toucan')?.position).toMatchObject({ x: 700, y: 400 });   // in the state it is already there
    expect(JSON.stringify(e.snapshot().objectPositions)).toBe(before);
    vi.advanceTimersByTime(1600);
    expect(e.getObjectMoves()).toHaveLength(0);
  });

  it('goes off on a Hand (after its own lines), is gone for the visit, and back the next time the player comes in', () => {
    const e = new AdventureEngine(adventure());
    e.interact('to_canopy', 'move');
    vi.advanceTimersByTime(2000);
    const hash = stateHash(e.snapshot());
    const res = e.interact('toucan', 'hand');
    expect(res.messages).toContain('It goes.');
    expect(shown(e, 'toucan')).toBeUndefined();
    expect(e.isAway('toucan')).toBe(true);
    const [run] = e.getObjectMoves();
    expect(run.path).toEqual([{ x: 700, y: 400 }, { x: 760, y: 360 }, { x: 1040, y: 300 }]);
    expect(run.hidden).toBe(true);
    expect(run.fadeOut).toBe(0.5);
    expect(run.object.sprite?.flip).toBe(false);
    // presentation only: the snapshot and the co-op fingerprint don't change, and the engine still calls it shown
    expect(stateHash(e.snapshot())).toBe(hash);
    expect(e.isObjectShown('toucan')).toBe(true);
    // a second Hand finds nothing to send off
    vi.advanceTimersByTime(2100);
    e.interact('to_yard', 'move');
    expect(e.isAway('toucan')).toBe(true);           // still this visit's until the player comes back
    e.interact('to_canopy', 'move');
    expect(e.isAway('toucan')).toBe(false);
    expect(shown(e, 'toucan')).toBeDefined();
  });

  it('only the verbs it names send it off (default Hand; Look and Talk keep it there)', () => {
    const e = new AdventureEngine(adventure());
    e.interact('to_canopy', 'move');
    e.interact('toucan', 'look');
    e.interact('toucan', 'talk');
    expect(e.isAway('toucan')).toBe(false);
    const t = new AdventureEngine(adventure({ leave: { path: [[900, 300]], seconds: 1, verbs: ['talk'] } }));
    t.interact('to_canopy', 'move');
    t.interact('toucan', 'hand');
    expect(t.isAway('toucan')).toBe(false);
    t.interact('toucan', 'talk');                     // a `response` answer sends it off too
    expect(t.isAway('toucan')).toBe(true);
  });

  it('is never away, and runs nothing, under immediateDelays (the soft-lock search sees it always there)', () => {
    const e = new AdventureEngine(adventure());
    e.immediateDelays = true;
    e.interact('to_canopy', 'move');
    expect(e.getObjectMoves()).toHaveLength(0);
    e.interact('toucan', 'hand');
    expect(e.isAway('toucan')).toBe(false);
    expect(shown(e, 'toucan')).toBeDefined();
  });

  it('enter.when gates the walk-in; a hidden object never comes in', () => {
    const e = new AdventureEngine(adventure({ enter: { path: [[1000, 300]], seconds: 1, when: [{ type: 'flag_is', flag: 'day' }] } }));
    e.interact('to_canopy', 'move');
    expect(e.getObjectMoves()).toHaveLength(0);
    const h = new AdventureEngine(adventure({ initially_visible: false }));
    h.interact('to_canopy', 'move');
    expect(h.getObjectMoves()).toHaveLength(0);
  });

  it('a restore into another room ends the visit (what went off is back); one in the same room keeps it gone', () => {
    const e = new AdventureEngine(adventure());
    const yard = e.snapshot();
    e.interact('to_canopy', 'move');
    const canopy = e.snapshot();
    e.interact('toucan', 'hand');
    e.restore(canopy);
    expect(e.isAway('toucan')).toBe(true);
    e.restore(yard);
    expect(e.isAway('toucan')).toBe(false);
  });

  it('leave.with sends a pair off together, each on its own path, and both are back the next visit', () => {
    const pair = (with_: unknown) => {
      const a = adventure({ leave: { path: [[900, 300]], seconds: 1, with: with_ } });
      a.views[0].objects.push('toucan2', 'perch');
      a.objects.push(obj('toucan2', [{ verb: 'look', when: [], then: [say('Another.')] }],
        { position: { x: 740, y: 410 }, leave: { path: [[960, 310]], seconds: 1.4, with: ['toucan'] } }) as never,
        obj('perch', [{ verb: 'look', when: [], then: [say('A perch.')] }]) as never);
      return new AdventureEngine(a);
    };
    const e = pair(['toucan2', 'toucan', 'toucan2', 'perch', 'nobody', 7]);
    e.interact('to_canopy', 'move');
    vi.advanceTimersByTime(2000);
    const hash = stateHash(e.snapshot());
    e.interact('toucan', 'hand');
    expect(e.isAway('toucan')).toBe(true);
    expect(e.isAway('toucan2')).toBe(true);
    expect(e.isAway('perch')).toBe(false);           // no leave of its own: it stays put
    const runs = e.getObjectMoves();
    expect(runs.map((r) => r.object.id).sort()).toEqual(['toucan', 'toucan2']);
    expect(runs.find((r) => r.object.id === 'toucan2')?.path).toEqual([{ x: 740, y: 410 }, { x: 960, y: 310 }]);
    expect(runs.find((r) => r.object.id === 'toucan2')?.seconds).toBe(1.4);
    expect(stateHash(e.snapshot())).toBe(hash);
    e.interact('to_yard', 'move');
    e.interact('to_canopy', 'move');
    expect(e.isAway('toucan')).toBe(false);
    expect(e.isAway('toucan2')).toBe(false);
    // an object in another room is never sent off from this one; nothing goes under immediateDelays
    expect(leaveWith({ with: ['b', 'a', 'b', '', 3 as unknown as string] }, 'a')).toEqual(['b']);
    expect(leaveWith({ with: 'b' as unknown as string[] }, 'a')).toEqual([]);
    expect(leaveWith({ with: Array.from({ length: 20 }, (_, i) => `o${i}`) }, 'a')).toHaveLength(LEAVE_MAX_WITH);
    const far = pair(['to_canopy']);
    far.interact('to_canopy', 'move');
    far.interact('toucan', 'hand');
    expect(far.isAway('to_canopy')).toBe(false);
    const s = pair(['toucan2']);
    s.immediateDelays = true;
    s.interact('to_canopy', 'move');
    s.interact('toucan', 'hand');
    expect(s.isAway('toucan2')).toBe(false);
  });

  it('reads every number defensively (a stranger\'s package): bad points dropped, far ones pulled in, times capped', () => {
    expect(runPoints([[1, 2], ['x', 3], [Number.NaN, 1], [1e9, -1e9], null, [5]])).toEqual([{ x: 1, y: 2 }, { x: 1440, y: -360 }]);
    expect(runPoints('nope')).toEqual([]);
    expect(runPoints(Array.from({ length: 100 }, (_, i) => [i, i]))).toHaveLength(RUN_MAX_POINTS);
    const path = [{ x: 0, y: 0 }, { x: 300, y: 400 }];
    expect(runSeconds({ seconds: 1e9 }, path)).toBe(RUN_MAX_SECONDS);
    expect(runSeconds({ seconds: -4 }, path)).toBe(0);
    expect(runSeconds({ speed: 250 }, path)).toBe(2);
    expect(runSeconds({ speed: Infinity }, path, 100)).toBe(5);
    expect(runSeconds({ speed: 0 }, path, 'fast')).toBeCloseTo(500 / 150);
    expect([...leaveVerbs({ verbs: ['eat', 7, 'talk'] as unknown as string[] })]).toEqual(['talk']);
    expect([...leaveVerbs({ verbs: 'hand' as unknown as string[] })]).toEqual(['hand']);
    expect(runSprite({ file: 'a.png', frame_width: -1, frame_height: 4 }, sprite)).toBe(sprite);
    expect(runSprite('x', sprite)).toBe(sprite);
    expect(runSprite(fly, sprite)).toBe(fly);
    // a leave with nothing usable in it sends nothing off and breaks nothing
    const e = new AdventureEngine(adventure({ leave: { path: [['a', 'b']] }, enter: { path: 'x' } }));
    e.interact('to_canopy', 'move');
    expect(e.getObjectMoves()).toHaveLength(0);
    e.interact('toucan', 'hand');
    expect(e.isAway('toucan')).toBe(false);
  });
});
