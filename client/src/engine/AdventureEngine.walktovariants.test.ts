import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

// walk_to_variants (ADVENTURE_SCHEMA → Objects): the first variant whose `when` holds stands in for walk_to, so a
// thing reached from two floors has a stand spot on each (the Marguerite's crock: afloat above it, booted at its foot).

function adventure(): Adventure {
  return {
    schema_version: '1.0',
    metadata: { id: 'walk-to-variants', title: 'Walk-to variants' },
    setting: { initial_view: 'galley' },
    flags: { afloat: 'true' },
    items: [],
    character: { frame_width: 100, frame_height: 200, scale: 0.5, sprite_sets: { idle: { file: 'i.png', columns: 1, rows: 1, frame_rate: 0 } } },
    views: [{
      id: 'galley', background_key: 'g', objects: ['crock'],
      character: { x: 600, y: 650, facing: 'left', sprite_set: 'idle' },
      walk_area: { floor: [[100, 300], [900, 300], [900, 700], [100, 700]] },
      walk_area_variants: [{ when: [{ type: 'flag_not', flag: 'afloat' }], walk_area: { floor: [[100, 580], [900, 580], [900, 700], [100, 700]] } }],
    }],
    objects: [{
      id: 'crock', name: 'Crock', description: '', position: { x: 400, y: 400 }, size: { width: 80, height: 140 },
      visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true,
      walk_to: { x: 340, y: 390, facing: 'right' },
      walk_to_variants: [{ when: [{ type: 'flag_not', flag: 'afloat' }], walk_to: { x: 520, y: 600, facing: 'left' } }],
      interactions: [{ verb: 'hand', when: [], then: [{ type: 'message', text: 'Lard.' }] }],
    }],
  } as unknown as Adventure;
}

describe('walk_to_variants', () => {
  it('uses walk_to while no variant holds, and the first variant whose when holds once it does', () => {
    const e = new AdventureEngine(adventure());
    expect(e.getApproach('crock')).toEqual({ x: 340, y: 390, facing: 'right' });
    (e as unknown as { applyEffects: (x: unknown[]) => void }).applyEffects([{ type: 'set_flag', flag: 'afloat', value: 'false' }]);
    expect(e.getApproach('crock')).toEqual({ x: 520, y: 600, facing: 'left' });
  });
  it('pulls a variant spot onto the floor in force, like walk_to', () => {
    const a = adventure();
    a.objects[0].walk_to_variants![0].walk_to = { x: 520, y: 450, facing: 'left' };
    const e = new AdventureEngine(a);
    (e as unknown as { applyEffects: (x: unknown[]) => void }).applyEffects([{ type: 'set_flag', flag: 'afloat', value: 'false' }]);
    expect(e.getApproach('crock')).toEqual({ x: 520, y: 580, facing: 'left' });
  });
});
