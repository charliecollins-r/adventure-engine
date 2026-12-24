import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure, Effect } from './types';

const obj = (id: string, interactions: unknown[], visible = true) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: visible, interactions,
});

const KNEEL: Effect = { type: 'play_pose', steps: [
  { object: 'kneel', seconds: 1 },
  { object: 'reach', seconds: 2, at_frame: 6, effects: [{ type: 'set_flag', flag: 'deeds', add: 1 }] }],
  then: [{ type: 'set_flag', flag: 'ends', add: 1 }] } as unknown as Effect;

/** A well the hero kneels at (a two-step pose with an at_frame deed and a `then`), again and again. */
function adventure(setting: Record<string, unknown> = {}, extra: Record<string, unknown[]> = {}): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'posereplay-test', title: 'Pose replay' }, setting: { initial_view: 'yard', ...setting },
    flags: { deeds: '0', ends: '0' }, items: [],
    character: { frame_width: 40, frame_height: 80, scale: 1, sprite_sets: {
      idle: { file: 'idle.png', columns: 1, rows: 1 },
      sway: { file: 'sway.png', columns: 4, rows: 1, frame_rate: 4, loop: false } } },
    views: [{ id: 'yard', background_key: 'yard', objects: ['well', 'kneel', 'reach', 'bell', 'gate', 'seq', 'pump', 'bed', 'sit', 'lie', ...Object.keys(extra)],
      character: { x: 500, y: 650, facing: 'down', sprite_set: 'idle' } }],
    objects: [
      obj('well', [{ verb: 'hand', when: [], then: [KNEEL] }]),
      { ...obj('kneel', [], false), sprite: { file: 'k.png', frame_width: 10, frame_height: 10, columns: 4, rows: 1, frame_rate: 4, scale: 1 } },
      { ...obj('reach', [], false), sprite: { file: 'r.png', frame_width: 10, frame_height: 10, columns: 8, rows: 1, frame_rate: 4, scale: 1 } },
      obj('bell', [{ verb: 'hand', when: [], then: [{ type: 'play_pose', sprite_set: 'sway', seconds: 1, then: [{ type: 'set_flag', flag: 'ends', add: 1 }] }] }]),
      // staged against a timed effect: never faster
      obj('gate', [{ verb: 'hand', when: [], then: [KNEEL, { type: 'delay_then', seconds: 3.2, effects: [{ type: 'set_flag', flag: 'gate', value: 'true' }] }] }]),
      obj('seq', [{ verb: 'hand', when: [], then: [{ type: 'sequence', beats: [{ effects: [KNEEL] }, { wait: 3.5, effects: [{ type: 'set_flag', flag: 'beat', value: 'true' }] }] }] }]),
      obj('pump', [{ verb: 'hand', when: [], then: [{ ...KNEEL, replay_speed: 1 }] }]),
      obj('bed', [{ verb: 'hand', when: [], then: [{ type: 'start_hiding', object: 'lie', steps: [{ object: 'sit', seconds: 2 }],
        then: [{ type: 'set_flag', flag: 'ends', add: 1 }] }] }]),
      obj('sit', [], false), obj('lie', [], false),
      ...Object.entries(extra).map(([id, then]) => obj(id, [{ verb: 'hand', when: [], then }])),
    ],
  } as unknown as Adventure;
}

/** Run one pose to its end, returning the milliseconds it took (fake time, 50 ms steps) and what happened in order. */
function watch(e: AdventureEngine, object: string, done: () => boolean): { ms: number; order: string[] } {
  const order: string[] = [];
  let was = { ...e.getFlags() };
  let shown = '';
  const note = () => {
    const now = e.getFlags();
    for (const k of Object.keys(now)) if (now[k] !== was[k]) order.push(`${k}=${now[k]}`);
    was = { ...now };
    const s = e.getHeroPosesShown()[0] ?? e.getHeroPoseSet() ?? '';
    if (s !== shown) { shown = s; if (s) order.push(`show ${s}`); }
  };
  e.interact(object, 'hand');
  note();
  let ms = 0;
  while (!done() && ms < 20000) { vi.advanceTimersByTime(50); ms += 50; note(); }
  return { ms, order };
}

describe('poses seen before play faster (setting.pose_replay_speed)', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('the first showing is at full length; the second takes half the time with the same deeds in the same order', () => {
    const e = new AdventureEngine(adventure());
    const first = watch(e, 'well', () => e.getFlags().ends === '1');
    expect(first.ms).toBe(3000);
    expect(e.getPoseSpeed('kneel')).toBe(1);
    const snapAfterFirst = JSON.stringify(e.snapshot());

    e.interact('well', 'hand');
    expect(e.getPoseSpeed('kneel')).toBe(2);        // the player draws its frames twice as fast
    vi.advanceTimersByTime(500);
    expect(e.getHeroPosesShown()).toEqual(['reach']);
    expect(e.getPoseSpeed('reach')).toBe(2);
    expect(e.getFlags().deeds).toBe('1');
    vi.advanceTimersByTime(750);                    // at_frame 6 at 4 fps = 1.5 s in, halved
    expect(e.getFlags().deeds).toBe('2');
    expect(e.getFlags().ends).toBe('1');
    vi.advanceTimersByTime(250);
    expect(e.getFlags().ends).toBe('2');
    expect(e.getPoseSpeed('reach')).toBe(1);        // over: nothing left sped up
    expect(e.isHiding()).toBe(false);

    // same order of everything, both times
    const a = new AdventureEngine(adventure()), b = new AdventureEngine(adventure({ pose_replay_speed: 1 }));
    const runs = [a, b].map((g) => { watch(g, 'well', () => g.getFlags().ends === '1'); return watch(g, 'well', () => g.getFlags().ends === '2'); });
    expect(runs[0].order).toEqual(runs[1].order);
    expect(runs[0].ms).toBe(1500);
    expect(runs[1].ms).toBe(3000);                  // 1 turns it off
    expect(JSON.stringify(a.snapshot())).toBe(JSON.stringify(b.snapshot()));
    expect(snapAfterFirst).toContain('"deeds":"1"');
  });

  it('is not part of a snapshot: a restored game still knows the pose, and the state is the same either way', () => {
    const e = new AdventureEngine(adventure());
    const start = e.snapshot();
    watch(e, 'well', () => e.getFlags().ends === '1');
    const after = JSON.stringify(e.snapshot());
    expect(after).not.toMatch(/seenPoses|poseSpeeds|"speed"/);
    e.restore(start);                               // back before it (a death and an Undo)
    const again = watch(e, 'well', () => e.getFlags().ends === '1');
    expect(again.ms).toBe(1500);
    expect(JSON.stringify(e.snapshot())).toBe(after);
  });

  it('a set played on the hero is drawn faster too, and a speed is clamped to 1-4', () => {
    const e = new AdventureEngine(adventure({ pose_replay_speed: 99 }));
    expect(watch(e, 'bell', () => e.getFlags().ends === '1').ms).toBe(1000);
    e.interact('bell', 'hand');
    expect(e.getHeroPoseSet()).toBe('sway');
    expect(e.getPoseSpeed()).toBe(4);
    vi.advanceTimersByTime(250);
    expect(e.getFlags().ends).toBe('2');
    expect(e.getPoseSpeed()).toBe(1);
    const off = new AdventureEngine(adventure({ pose_replay_speed: 0.2 }));
    watch(off, 'bell', () => off.getFlags().ends === '1');
    expect(watch(off, 'bell', () => off.getFlags().ends === '2').ms).toBe(1000);
  });

  it('never beside a timed effect, inside a sequence, or with replay_speed 1', () => {
    for (const [id, flag] of [['gate', 'gate'], ['seq', 'beat']] as const) {
      const e = new AdventureEngine(adventure());
      watch(e, 'well', () => e.getFlags().ends === '1');           // seen
      const run = watch(e, id, () => e.getFlags()[flag] === 'true');
      expect(run.order.indexOf('ends=2')).toBeGreaterThan(-1);
      // the pose ended at its full 3 s, before the timed effect it is staged against
      expect(run.order.indexOf('ends=2')).toBeLessThan(run.order.indexOf(`${flag}=true`));
      expect(e.getFlags().deeds).toBe('2');
      const e2 = new AdventureEngine(adventure());
      watch(e2, 'well', () => e2.getFlags().ends === '1');
      e2.interact(id, 'hand');
      expect(e2.getPoseSpeed('kneel')).toBe(1);
      vi.advanceTimersByTime(2900);
      expect(e2.getFlags().ends).toBe('1');
    }
    const p = new AdventureEngine(adventure());
    watch(p, 'pump', () => p.getFlags().ends === '1');
    expect(watch(p, 'pump', () => p.getFlags().ends === '2').ms).toBe(3000);
  });

  it('never in a shared game, and never under the soft-lock search', () => {
    const host = new AdventureEngine(adventure());
    watch(host, 'well', () => host.getFlags().ends === '1');
    host.setTiming('lead', () => {});
    host.interact('well', 'hand');
    expect(host.getPoseSpeed('kneel')).toBe(1);
    vi.advanceTimersByTime(2900);
    expect(host.getFlags().ends).toBe('1');
    vi.advanceTimersByTime(200);
    expect(host.getFlags().ends).toBe('2');
  });

  it('a pose cut short is not counted as seen', () => {
    const e = new AdventureEngine(adventure());
    e.interact('well', 'hand');
    vi.advanceTimersByTime(400);
    e.stopHiding();                                  // he walked off
    vi.advanceTimersByTime(5000);
    expect(watch(e, 'well', () => e.getFlags().ends === '2').ms).toBe(3000);
  });

  it('a faster pose under a spoken line ends when the line does, at the latest at its full length', () => {
    const say = [{ type: 'message', text: 'Down I go, slowly, for the look of the thing, and up again with nothing.' }, KNEEL];
    const e = new AdventureEngine(adventure({}, { talker: say }));
    watch(e, 'talker', () => e.getFlags().ends === '1');
    vi.advanceTimersByTime(20000);
    e.interact('talker', 'hand');
    expect(e.isTalking()).toBe(true);
    expect(e.getPoseSpeed('kneel')).toBe(2);
    vi.advanceTimersByTime(1600);                    // the pose's own 1.5 s are over, the line is still up
    expect(e.isTalking()).toBe(true);
    expect(e.getFlags().deeds).toBe('2');           // deeds landed
    expect(e.getFlags().ends).toBe('1');            // `then` waits for the line (never longer than the full pose)
    e.skipLine();
    vi.advanceTimersByTime(150);
    expect(e.getFlags().ends).toBe('2');
  });

  it("start_hiding's way in is faster the second time", () => {
    const e = new AdventureEngine(adventure());
    expect(watch(e, 'bed', () => e.getFlags().ends === '1').ms).toBe(2000);
    expect(e.getHeroPosesShown()).toEqual(['lie']);
    e.stopHiding();
    expect(watch(e, 'bed', () => e.getFlags().ends === '2').ms).toBe(1000);
    expect(e.getHeroPosesShown()).toEqual(['lie']);
  });
});
