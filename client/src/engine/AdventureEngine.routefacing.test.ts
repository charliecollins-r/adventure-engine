import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

/** traverse `route_facing`: he faces one way the whole route (backing down a bank on a rope), whatever way it runs. */
function adventure(routeFacing?: string): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'routefacing-test', title: 'Route facing' },
    setting: { initial_view: 'a' }, flags: {}, items: [],
    character: { sprite_sets: { idle: { file: 'x.png', frame_width: 10, frame_height: 10 } }, frame_width: 10, frame_height: 10 },
    views: [{ id: 'a', background_key: 'a', objects: ['bank'], walk_area: { floor: [[0, 400], [960, 400], [960, 700], [0, 700]] },
      character: { x: 300, y: 450, facing: 'right' } }],
    objects: [{
      id: 'bank', name: 'bank', description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
      initial_state: 'default', initially_visible: true, walk_to: false,
      interactions: [{ verb: 'hand', when: [], in_place: true, then: [
        { type: 'traverse', path: [[300, 450], [400, 550]], seconds: 1, facing: 'right', ...(routeFacing ? { route_facing: routeFacing } : {}) }] }],
    }],
  } as unknown as Adventure;
}

describe('traverse route_facing', () => {
  it('hands the route its facing; his facing at the end is still `facing`', () => {
    const e = new AdventureEngine(adventure('left'));
    e.interact('bank', 'hand');
    const t = e.takeTraverse();
    expect(t?.route_facing).toBe('left');
    expect(t?.end).toMatchObject({ x: 400, y: 550, facing: 'right' });
  });

  it('is left out when not given (each leg faces the way it runs)', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bank', 'hand');
    expect(e.takeTraverse()?.route_facing).toBeUndefined();
  });
});
