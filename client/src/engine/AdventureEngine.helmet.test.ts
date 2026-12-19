import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { AdventureEngine } from './AdventureEngine';
import type { DevSkip, Adventure } from './types';

/**
 * The Harvest's emergency helmet, through the real adventure.json: the Keth-Vari drops it to you at the vent junction
 * if you were kind to it upstairs. In the helmet the Gas Chamber's seal is crossed any time; without it, holding your
 * breath in a lull of the gas's pulse (a surge is refused once, then kills). Either way it lands on the Gut's ledge.
 */
const root = resolve(__dirname, '../../../adventures/the-harvest');
const adventure = JSON.parse(readFileSync(resolve(root, 'adventure.json'), 'utf8')) as Adventure;
const HELMET = 'emergency_suit_helmet';
const SEAL = 'od_gas_seal';
const GUT = 'act1_gut_ledge';

function intoVents(kind: boolean): AdventureEngine {
  const e = new AdventureEngine(adventure);
  e.patrolsEnabled = false;
  e.immediateDelays = true;
  const skip = ([] as DevSkip[]).concat(adventure.setting.dev_skip!)[0].effects
    .filter((x) => kind || !(x.type === 'set_flag' && x.flag === 'promised_freedom'));
  e.runEffects(skip);
  expect(e.currentViewId).toBe('act1_ventilation_shaft');
  expect(e.getInventoryIds().includes(HELMET)).toBe(false);
  e.interact('nav_act1_vent_entry_to_act1_vent_junction', 'move');
  expect(e.currentViewId).toBe('act1_vent_junction');
  return e;
}

function toGasChamber(e: AdventureEngine) {
  e.runEffects([{ type: 'set_flag', flag: 'od_lever_pulled', value: 'true' }, { type: 'set_view', view: 'act1_vent_gas_chamber' }]);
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
    for (const set of ['idle', 'walk', 'talk']) expect(adventure.character!.sprite_sets[set].anchors?.head?.length).toBeGreaterThan(0);
    toGasChamber(e);
    // the helmet goes through even in a surge
    for (let i = 0; i < 200 && e.getCyclePhase('od_gas') !== 'surge'; i++) e.advanceClock(0.1);
    expect(e.getCyclePhase('od_gas')).toBe('surge');
    e.interact(SEAL, 'move');
    expect(e.isGameOver()).toBe(false);
    expect(e.currentViewId).toBe(GUT);
    expect(e.getFlags().od_done).toBe('true');
  });

  it('an unkind player crosses the gas in a lull', () => {
    const e = intoVents(false);
    expect(e.getInventoryIds().includes(HELMET)).toBe(false);
    toGasChamber(e);
    for (let i = 0; i < 200 && e.getCyclePhase('od_gas') !== 'lull'; i++) e.advanceClock(0.1);
    e.interact(SEAL, 'move');
    expect(e.isGameOver()).toBe(false);
    expect(e.currentViewId).toBe(GUT);
  });

  it('a surge is refused once, then kills', () => {
    const e = intoVents(false);
    toGasChamber(e);
    for (let i = 0; i < 200 && e.getCyclePhase('od_gas') !== 'surge'; i++) e.advanceClock(0.1);
    expect(e.getCyclePhase('od_gas')).toBe('surge');
    e.interact(SEAL, 'move');
    expect(e.isGameOver()).toBe(false);
    expect(e.currentViewId).toBe('act1_vent_gas_chamber');
    e.interact(SEAL, 'move');
    expect(e.isGameOver()).toBe(true);
  });

  it('the Security Hub has no helmet and the override does not ask for one', () => {
    const hub = adventure.views.find((v) => v.id === 'act1_security_hub')!;
    expect(hub.objects).not.toContain('emergency_cabinet');
    const button = adventure.objects.find((o) => o.id === 'hub_override_button')!;
    expect(JSON.stringify(button)).not.toContain(HELMET);
  });
});
