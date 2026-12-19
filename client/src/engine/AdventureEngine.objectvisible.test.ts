import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

/** object_visible / object_hidden: words about who is there follow what is shown (hide_object, visible_with,
 *  visible_when), never the time alone. Blackmarsh's door window names the face in it (Dec 2026). */
const obj = (id: string, extra: Record<string, unknown> = {}, interactions: unknown[] = []) => ({
  id, name: id, description: '', position: { x: 100, y: 100 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions, ...extra,
});
const look = (text: string, when: unknown[] = []) => ({ verb: 'look', when, then: [{ type: 'message', text }] });
const shown = (object: string) => ({ type: 'object_visible', object });
const make = () => new AdventureEngine({
  schema_version: '1.0', metadata: { id: 'ov', title: 'OV' },
  setting: { initial_view: 'cell' },
  character: { name: 'Gus', sprite_sets: {} },
  flags: { paid: 'false' }, items: [],
  views: [{ id: 'cell', name: 'Cell', background_key: 'cell', objects: ['window', 'shoes', 'guard', 'body', 'loop'], character: { x: 400, y: 600, facing: 'up', sprite_set: 'idle' } }],
  objects: [
    obj('window', {}, [
      look('The guard.', [shown('guard')]),
      look('Shoes.', [shown('shoes')]),
      look('The empty tier.'),
    ]),
    obj('shoes', { visible_when: [{ type: 'flag_is', flag: 'paid' }] }),
    obj('guard', { initially_visible: false }),
    obj('body', { visible_with: 'shoes' }, [
      { verb: 'hand', when: [{ type: 'object_hidden', object: 'shoes' }], then: [{ type: 'message', text: 'Gone.' }] },
      { verb: 'hand', when: [], then: [{ type: 'message', text: 'There.' }] },
    ]),
    // a visible_when that asks about itself is not shown (and never loops)
    obj('loop', { visible_when: [shown('loop')] }),
  ],
} as unknown as Adventure);
const says = (e: AdventureEngine, id: string, verb = 'look') => e.interact(id, verb).messages;

describe('object_visible / object_hidden', () => {
  it('reads visible_when, hide_object and show_object, first match', () => {
    const e = make();
    expect(says(e, 'window')).toEqual(['The empty tier.']);   // Shoes's visible_when doesn't hold
    e.runEffects([{ type: 'set_flag', flag: 'paid', value: 'true' }]);
    expect(says(e, 'window')).toEqual(['Shoes.']);
    e.runEffects([{ type: 'show_object', object: 'guard' }]);
    expect(says(e, 'window')).toEqual(['The guard.']);
    e.runEffects([{ type: 'hide_object', object: 'guard' }, { type: 'hide_object', object: 'shoes' }]);
    expect(says(e, 'window')).toEqual(['The empty tier.']);   // hidden, though his visible_when holds
  });
  it('follows a visible_with leader; object_hidden is the opposite', () => {
    const e = make();
    expect(e.conditionsHold([shown('body')])).toBe(false);
    expect(says(e, 'body', 'hand')).toEqual(['Gone.']);
    e.runEffects([{ type: 'set_flag', flag: 'paid', value: 'true' }]);
    expect(e.conditionsHold([shown('body')])).toBe(true);
    expect(e.conditionsHold([{ type: 'object_hidden', object: 'body' }])).toBe(false);
    expect(says(e, 'body', 'hand')).toEqual(['There.']);
  });
  it('a visible_when that asks about its own object is false, not a loop; no object is false both ways', () => {
    const e = make();
    expect(e.isObjectShown('loop')).toBe(false);
    expect(e.conditionsHold([{ type: 'object_visible' }])).toBe(false);
    expect(e.conditionsHold([{ type: 'object_hidden' }])).toBe(false);
  });
});
