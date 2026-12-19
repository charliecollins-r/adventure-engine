import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const obj = (id: string, interactions: unknown[]) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions,
});
const say = (text: string) => ({ type: 'message', text });

/** A key that opens the chest once the lamp is lit; the bed answers it with words only; the bed has none at all. */
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'held-item', title: 'Held item' },
    setting: { initial_view: 'room' }, flags: { lamp: 'false' }, items: [{ id: 'key', name: 'key', description: '' }],
    views: [{ id: 'room', background_key: 'room', objects: ['chest', 'drawer', 'bed', 'door'] }],
    objects: [
      obj('chest', [
        { verb: 'use_item', item: 'key', when: [{ type: 'flag_is', flag: 'lamp' }], then: [say('Click.'), { type: 'set_state', object: 'chest', state: 'open' }] },
        { verb: 'use_item', item: 'key', when: [], then: [say("Too dark to find the keyhole.")] },
      ]),
      // words only, however nested: a try
      obj('drawer', [{ verb: 'use_item', item: 'key', when: [], then: [
        { type: 'conditional_effect', when: [{ type: 'flag_is', flag: 'lamp' }], then: [say('Wrong lock.')], else: [say('Not this.')] },
        { type: 'delay_then', seconds: 1, effects: [{ type: 'play_sound', sound: 'rattle' }] },
        { type: 'sequence', beats: [{ effects: [say('Hm.')] }] },
      ] }]),
      obj('bed', []),
      // something done in a delayed branch still counts
      obj('door', [{ verb: 'use_item', item: 'key', when: [], then: [say('Let me see.'), { type: 'delay_then', seconds: 1, effects: [{ type: 'set_flag', flag: 'door_open', value: 'true' }] }] }]),
    ],
  } as unknown as Adventure;
}

describe('itemUseActs: a try that only gets a line keeps the item in hand', () => {
  it('is false for a fallback, an answer-only line (nested too), and true once the use does something', () => {
    const e = new AdventureEngine(adventure());
    e.runEffects([{ type: 'add_item', item: 'key' }] as never);
    expect(e.itemUseActs('bed', 'key')).toBe(false);       // no interaction: the fallback line
    expect(e.itemUseActs('chest', 'key')).toBe(false);     // matched, but only "too dark"
    expect(e.itemUseActs('drawer', 'key')).toBe(false);
    expect(e.itemUseActs('door', 'key')).toBe(true);
    expect(e.itemUseActs('nothing', 'key')).toBe(false);
    e.runEffects([{ type: 'set_flag', flag: 'lamp', value: 'true' }] as never);
    expect(e.itemUseActs('chest', 'key')).toBe(true);      // now it opens
  });
});
