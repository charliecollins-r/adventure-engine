import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { ScenarioEngine } from './ScenarioEngine';
import type { DevSkip, Scenario } from './types';

/**
 * The Harvest's emergency helmet, through the real scenario.json: the Keth-Vari drops it to you at the vent junction
 * if you were kind to it upstairs; without it the Gas Chamber is crossed holding your breath in a lull of the gas's
 * pulse (a surge is refused once, then kills); the Warren's membrane only tears off a helmet you have.
 */
const root = resolve(__dirname, '../../../scenarios/the-harvest');
const scenario = JSON.parse(readFileSync(resolve(root, 'scenario.json'), 'utf8')) as Scenario;
const HELMET = 'emergency_suit_helmet';
const GAS_WEST = 'nav_act1_vent_gas_to_act1_vent_fan_room';

function intoVents(kind: boolean): ScenarioEngine {
  const e = new ScenarioEngine(scenario);
  e.patrolsEnabled = false;
  e.immediateDelays = true;
  const skip = ([] as DevSkip[]).concat(scenario.setting.dev_skip!)[0].effects
    .filter((x) => kind || !(x.type === 'set_flag' && x.flag === 'promised_freedom'));
  e.runEffects(skip);
  expect(e.currentViewId).toBe('act1_ventilation_shaft');
  expect(e.getInventoryIds().includes(HELMET)).toBe(false);
  e.interact('nav_act1_vent_entry_to_act1_vent_junction', 'move');
  expect(e.currentViewId).toBe('act1_vent_junction');
  return e;
}

function toGasChamber(e: ScenarioEngine) {
  e.runEffects([{ type: 'set_flag', flag: 'lever_pulled', value: 'true' }, { type: 'set_view', view: 'act1_vent_gas_chamber' }]);
  expect(e.currentViewId).toBe('act1_vent_gas_chamber');
}

describe('The Harvest: the helmet is the Keth-Vari\'s gift', () => {
  it('a kind player is given the helmet at the junction', () => {
    const e = intoVents(true);
    expect(e.getInventoryIds().includes(HELMET)).toBe(true);
    expect(e.getFlags().keth_gave_helmet).toBe('true');
    // worn: the item's wearable, drawn on each frame's head anchor (no duplicate helmet sheets)
    const worn = e.getEquippedOverlays().find((o) => o.itemId === HELMET);
    expect(worn?.overlay.anchor).toBe('head');
    for (const set of ['idle', 'walk', 'talk']) expect(scenario.character!.sprite_sets[set].anchors?.head?.length).toBeGreaterThan(0);
    toGasChamber(e);
    e.interact(GAS_WEST, 'move');
    expect(e.isGameOver()).toBe(false);
    expect(e.currentViewId).toBe('act1_v6_0_2');
    // the membrane tears it off and keeps it
    e.interact('nav_v6_0_2_north', 'move');
    expect(e.currentViewId).toBe('act1_v6_warren_ledge');
    expect(e.getInventoryIds().includes(HELMET)).toBe(false);
    expect(e.getFlags().helmet_torn).toBe('true');
    expect(e.getEquippedOverlays()).toHaveLength(0);
  });

  it('an unkind player crosses the gas in a lull', () => {
    const e = intoVents(false);
    expect(e.getInventoryIds().includes(HELMET)).toBe(false);
    toGasChamber(e);
    for (let i = 0; i < 200 && e.getCyclePhase('v6_gas_pulse') !== 'lull'; i++) e.advanceClock(0.1);
    e.interact(GAS_WEST, 'move');
    expect(e.isGameOver()).toBe(false);
    expect(e.currentViewId).toBe('act1_v6_0_2');
    e.interact('nav_v6_0_2_north', 'move');
    expect(e.currentViewId).toBe('act1_v6_warren_ledge');
    expect(e.getFlags().helmet_torn).toBeUndefined();
  });

  it('a surge is refused once, then kills', () => {
    const e = intoVents(false);
    toGasChamber(e);
    for (let i = 0; i < 200 && e.getCyclePhase('v6_gas_pulse') !== 'surge'; i++) e.advanceClock(0.1);
    expect(e.getCyclePhase('v6_gas_pulse')).toBe('surge');
    e.interact(GAS_WEST, 'move');
    expect(e.isGameOver()).toBe(false);
    expect(e.currentViewId).toBe('act1_vent_gas_chamber');
    e.interact(GAS_WEST, 'move');
    expect(e.isGameOver()).toBe(true);
  });

  it('the Security Hub has no helmet and the override does not ask for one', () => {
    const hub = scenario.views.find((v) => v.id === 'act1_security_hub')!;
    expect(hub.objects).not.toContain('emergency_cabinet');
    const button = scenario.objects.find((o) => o.id === 'hub_override_button')!;
    expect(JSON.stringify(button)).not.toContain(HELMET);
  });
});
