import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const sprite = { file: 'sprites/x.png', frame_width: 10, frame_height: 10, frames: 1, frame_rate: 0, pass_through: true };
const obj = (id: string, interactions: unknown[], visible = true, extra: Record<string, unknown> = {}) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: visible, interactions, ...extra,
});

/** A bunk he lies in; its blanket asks its question in place while he lies there, and gets him up otherwise. */
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'inplace-test', title: 'In place' },
    setting: { initial_view: 'cell' }, flags: {}, items: [],
    views: [{ id: 'cell', background_key: 'cell', objects: ['bunk', 'lying', 'blanket'],
      character: { x: 500, y: 650, facing: 'down', sprite_set: 'idle' } }],
    objects: [
      obj('bunk', [{ verb: 'hand', when: [], then: [{ type: 'start_hiding', object: 'lying', at: { x: 300, y: 610, facing: 'down' } }] }]),
      obj('lying', [], false, { sprite }),
      obj('blanket', [
        { verb: 'hand', when: [{ type: 'is_hiding' }], in_place: true, then: [{ type: 'message', text: 'Sleep now?' }] },
        { verb: 'hand', when: [], then: [{ type: 'message', text: 'I fold the blanket.' }] },
      ]),
    ],
  } as unknown as Adventure;
}

describe('interaction.in_place: done where he lies', () => {
  it('keeps him hiding in his pose and says so to the player (no walk, no getting up)', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bunk', 'hand');
    expect(e.actsInPlace('blanket', 'hand')).toBe(true);
    const r = e.interact('blanket', 'hand');
    expect(r.messages).toEqual(['Sleep now?']);
    expect(e.isHiding()).toBe(true);
    expect(e.getVisibleObjects().some((o) => o.id === 'lying')).toBe(true);
  });

  it('is off when he is not hiding: the ordinary interaction runs', () => {
    const e = new AdventureEngine(adventure());
    expect(e.actsInPlace('blanket', 'hand')).toBe(false);
    expect(e.interact('blanket', 'hand').messages).toEqual(['I fold the blanket.']);
  });

  it('an interaction without it still gets him up', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bunk', 'hand');
    expect(e.actsInPlace('bunk', 'hand')).toBe(false);
    e.interact('bunk', 'hand');   // the bunk's own Hand: hiding ends first, then it lies him down again
    expect(e.isHiding()).toBe(true);
  });
});

describe('is_hiding with object: hiding in that pose', () => {
  it('holds only for the pose named', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bunk', 'hand');
    const c = (object: string) => (e as unknown as { evaluateConditions(c: unknown[]): boolean }).evaluateConditions([{ type: 'is_hiding', object }]);
    expect(c('lying')).toBe(true);
    expect(c('crouch')).toBe(false);
  });
});
