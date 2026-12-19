import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure, AdventureObject } from './types';

// Talk range (ADVENTURE_SCHEMA → Talk range): a Talk on someone too far away walks him up to them first.

const obj = (o: Partial<AdventureObject> & { id: string }): AdventureObject => ({
  name: o.id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 },
  visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true,
  interactions: [{ verb: 'talk', when: [], then: [{ type: 'message', text: `"Hi," says ${o.id}.` }] }], ...o,
});

function adventure(setting: Record<string, unknown> = {}): Adventure {
  return {
    schema_version: '1.0',
    metadata: { id: 'talk-range-test', title: 'Talk range test' },
    setting: { initial_view: 'hall', ...setting },
    flags: {}, items: [],
    character: { frame_width: 100, frame_height: 200, scale: 0.5, sprite_sets: { idle: { file: 'i.png', columns: 1, rows: 1, frame_rate: 0 } } },
    views: [{
      id: 'hall', background_key: 'hall', objects: ['cook', 'radio', 'guard'],
      character: { x: 100, y: 650, facing: 'right', sprite_set: 'idle' },
      walk_area: { floor: [[0, 500], [960, 500], [960, 720], [0, 720]] },
    }],
    objects: [
      obj({ id: 'cook', position: { x: 800, y: 600 }, size: { width: 40, height: 50 }, talk_range: 60 }),   // stand point (820, 650)
      obj({ id: 'radio', position: { x: 800, y: 300 }, size: { width: 40, height: 50 }, talk_range: false }),
      obj({ id: 'guard', position: { x: 800, y: 600 }, size: { width: 40, height: 50 } }),
    ],
  } as unknown as Adventure;
}

describe('talk range', () => {
  it('walks him up to a person before the talk, stopping within range', () => {
    const e = new AdventureEngine(adventure());
    expect(e.getTalkRange('cook')).toBe(60);
    const stop = e.getTalkApproach('cook')!;
    expect(stop.x).toBeCloseTo(760, 0);
    expect(stop.facing).toBe('right');
    e.setCharacterPosition(stop);
    expect(e.getTalkApproach('cook')).toBeNull();
  });

  it('is off by default, off with false, and the setting gives a default', () => {
    expect(new AdventureEngine(adventure()).getTalkApproach('guard')).toBeNull();
    const e = new AdventureEngine(adventure({ talk_range: 100 }));
    expect(e.getTalkRange('guard')).toBe(100);
    expect(e.getTalkRange('radio')).toBeNull();
    expect(e.getTalkRange('cook')).toBe(60);
  });

  it('never touches the look range', () => {
    const e = new AdventureEngine(adventure());
    expect(e.getLookRange('cook')).toBeNull();
    expect(e.getLookApproach('cook')).toBeNull();
  });
});
