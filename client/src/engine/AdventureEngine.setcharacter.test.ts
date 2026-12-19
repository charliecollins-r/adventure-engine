import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

/** set_character where he stands: a facing (or a frame) takes effect at once, without moving him, even after a walk
 *  has recorded where he stands and which way he faced, and holds until his next walk sets it again. */
const make = () => new AdventureEngine({
  schema_version: '1.0', metadata: { id: 'sc', title: 'SC' }, setting: { initial_view: 'cell' },
  character: { sprite_sets: {}, walk_speed: 100 },
  flags: {}, items: [],
  views: [{ id: 'cell', name: 'Cell', background_key: 'cell', objects: ['tray'], character: { x: 400, y: 600, facing: 'left', sprite_set: 'idle' } }],
  objects: [{ id: 'tray', name: 'tray', description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
    initial_state: 'default', initially_visible: true,
    interactions: [{ verb: 'hand', when: [], then: [{ type: 'set_character', facing: 'down' }] }] }],
} as unknown as Adventure);

describe('set_character where he stands', () => {
  it('turns him at once after a walk, without moving him', () => {
    const e = make();
    e.setCharacterPosition({ x: 760, y: 650, facing: 'right' });   // a walk ended here, side-on
    e.interact('tray', 'hand');
    expect(e.getCharacterPlacement()).toMatchObject({ x: 760, y: 650, facing: 'down' });
  });

  it('holds until his next walk sets a facing', () => {
    const e = make();
    e.setCharacterPosition({ x: 760, y: 650, facing: 'right' });
    e.interact('tray', 'hand');
    e.setCharacterPosition({ x: 500, y: 640, facing: 'left' });
    expect(e.getCharacterPlacement()).toMatchObject({ x: 500, y: 640, facing: 'left' });
  });

  it('before any walk it overrides the view placement; x/y and frame apply too', () => {
    const e = make();
    e.interact('tray', 'hand');
    expect(e.getCharacterPlacement()).toMatchObject({ x: 400, y: 600, facing: 'down' });
    e.setCharacterPosition({ x: 760, y: 650, facing: 'right' });
    e.runEffects([{ type: 'set_character', x: 300, y: 610, frame: 2 }]);
    expect(e.getCharacterPlacement()).toMatchObject({ x: 300, y: 610, facing: 'right', frame: 2 });
  });
});
