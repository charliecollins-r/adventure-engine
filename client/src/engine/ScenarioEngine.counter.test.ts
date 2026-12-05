import { describe, expect, it } from 'vitest';
import { ScenarioEngine } from './ScenarioEngine';
import type { Scenario } from './types';

// set_flag with `add` (SCENARIO_SCHEMA → Effect Types): a counter, e.g. the day number in the status line.

function scenario(): Scenario {
  return {
    schema_version: '1.0',
    metadata: { id: 'counter-test', title: 'Counter test' },
    setting: { initial_view: 'cell', status_line: [{ when: [], text: 'Day {flag:day} · Morning' }] },
    flags: { day: '1' },
    items: [],
    views: [{ id: 'cell', background_key: 'cell', objects: [] }],
    objects: [],
  } as unknown as Scenario;
}

describe('set_flag add', () => {
  it('counts up from the flag\'s number, and the status line shows it', () => {
    const e = new ScenarioEngine(scenario());
    expect(e.getStatusLine()).toBe('Day 1 · Morning');
    e.runEffects([{ type: 'set_flag', flag: 'day', add: 1 }]);
    e.runEffects([{ type: 'set_flag', flag: 'day', add: 1 }]);
    expect(e.getFlags().day).toBe('3');
    expect(e.getStatusLine()).toBe('Day 3 · Morning');
  });

  it('an unset or non-numeric flag counts from 0', () => {
    const e = new ScenarioEngine(scenario());
    e.runEffects([{ type: 'set_flag', flag: 'visits', add: 2 }]);
    expect(e.getFlags().visits).toBe('2');
    e.runEffects([{ type: 'set_flag', flag: 'visits', value: 'lots' }, { type: 'set_flag', flag: 'visits', add: 1 }]);
    expect(e.getFlags().visits).toBe('1');
  });
});
