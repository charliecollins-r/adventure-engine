import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

/**
 * A worn item through a real adventure.json: The Wreck of the Marguerite's electric lamp. Teo sends it down the
 * basket line and it goes on at once (`equip_item`); worn, it is drawn on her `chest` anchor, which every set she
 * walks or swims in carries, so the lamp rides her breastplate standing and prone.
 */
const root = resolve(__dirname, '../../../adventures/wreck-of-the-marguerite');
const adventure = JSON.parse(readFileSync(resolve(root, 'adventure.json'), 'utf8')) as Adventure;
const LAMP = 'lamp';

describe('The Wreck of the Marguerite: the worn lamp', () => {
  it('the basket line puts the lamp on her', () => {
    const line = adventure.objects.find((o) => o.id === 'basket_line')!;
    const gives = (line.interactions ?? []).filter((i) => JSON.stringify(i.then).includes(`"equip_item","item":"${LAMP}"`));
    expect(gives.length).toBeGreaterThan(0);
  });

  it('equipped, it is drawn on the chest anchor of every set she walks or swims in', () => {
    const e = new AdventureEngine(adventure);
    e.patrolsEnabled = false;
    e.immediateDelays = true;
    e.runEffects([{ type: 'add_item', item: LAMP }, { type: 'equip_item', item: LAMP }]);
    const worn = e.getEquippedOverlays().find((o) => o.itemId === LAMP);
    expect(worn?.overlay.anchor).toBe('chest');
    for (const set of ['idle', 'walk', 'float', 'swim']) expect(adventure.character!.sprite_sets[set].anchors?.chest?.length, set).toBeGreaterThan(0);
  });
});
