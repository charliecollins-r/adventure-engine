import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

/** A meter drained on a timer (a cycle phase firing a repeatable event) and shown draining (meter.alert_when). */
function adventure(): Adventure {
  const leak = { type: 'flag_is', flag: 'leak' };
  return {
    schema_version: '1.0', metadata: { id: 'drain-test', title: 'Drain' },
    setting: { initial_view: 'a' }, flags: {}, items: [],
    views: [{ id: 'a', background_key: 'a', objects: ['hose', 'clamp'] }],
    objects: ['hose', 'clamp'].map((id) => ({
      id, name: id, description: '', position: { x: 480, y: 600 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
      initial_state: 'default', initially_visible: true,
      interactions: [{ verb: 'hand', when: [], then: [{ type: 'set_flag', flag: 'leak', value: id === 'hose' ? 'true' : 'false' }] }],
    })),
    meters: [{ id: 'air', label: 'Air', max: 10, active_when: [leak], visible_when: [], alert_when: [leak],
      warnings: [{ at: 3, message: 'Short of breath.' }] }],
    cycles: [{ id: 'tick', when: [leak], phases: [{ id: 'hold', seconds: 19 }, { id: 'drip', seconds: 1 }] }],
    events: [{ id: 'drain', one_shot: false,
      trigger: { type: 'all_of', conditions: [{ type: 'cycle_is', cycle: 'tick', phase: 'drip' }, { type: 'time_after', seconds: 0 }] },
      effects: [{ type: 'meter_add', meter: 'air', amount: -1 }] }],
  } as unknown as Adventure;
}
const run = (e: AdventureEngine, s: number) => { for (let t = 0; t < s - 1e-9; t += 0.25) e.advanceClock(Math.min(0.25, s - t)); };

describe('a meter drained on a timer', () => {
  it('drains one a period while the cycle runs, and alerts the gauge', () => {
    const e = new AdventureEngine(adventure());
    run(e, 45);
    expect(e.getMeterValue('air')).toBe(10);
    expect(e.getMeters()[0].alert).toBeUndefined();
    e.interact('hose', 'hand');
    expect(e.getMeters()[0].alert).toBe(true);
    run(e, 60);
    expect(e.getMeterValue('air')).toBe(7);
    e.interact('clamp', 'hand');
    run(e, 60);
    expect(e.getMeterValue('air')).toBe(7);
    expect(e.getMeters()[0].alert).toBeUndefined();
  });

  it('passes pip_value on to the gauge, and leaves it off at 1', () => {
    const a = adventure();
    (a.meters as { pip_value?: number }[])[0].pip_value = 4;
    expect(new AdventureEngine(a).getMeters()[0].pipValue).toBe(4);
    expect(new AdventureEngine(adventure()).getMeters()[0].pipValue).toBeUndefined();
  });
});
