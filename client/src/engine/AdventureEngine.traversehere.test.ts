import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const obj = (id: string, interactions: unknown[]) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions,
});

/** An L-shaped floor (the corner at top right is not floor), and a door he is walked to: from_here, or a fixed
 *  route from the spot he is already on. */
function adventure(): Adventure {
  const walk = (extra: Record<string, unknown>) => ({ type: 'traverse', sprite_set: 'walk', facing: 'right', then: [{ type: 'set_flag', flag: 'arrived' }], ...extra });
  return {
    schema_version: '1.0', metadata: { id: 'traverse-here-test', title: 'Traverse from here' },
    setting: { initial_view: 'cell' }, flags: {}, items: [],
    character: { walk_speed: 100, frame_width: 10, frame_height: 10, sprite_sets: { idle: { file: 'x.png' }, walk: { file: 'y.png' } } },
    views: [{ id: 'cell', background_key: 'cell', objects: ['door', 'stuck'],
      walk_area: { floor: [[100, 500], [500, 500], [500, 600], [900, 600], [900, 700], [100, 700]] },
      character: { x: 200, y: 520, facing: 'down', sprite_set: 'idle' } }],
    objects: [
      obj('door', [{ verb: 'hand', when: [], then: [walk({ from_here: true, path: [[850, 650]] })] }]),
      obj('stuck', [{ verb: 'hand', when: [], then: [walk({ path: [[850, 650], [850, 650]], seconds: 0.5 })] }]),
    ],
  } as unknown as Adventure;
}

describe('traverse.from_here and still routes', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('walks from where he stands by the floor path, at the walk speed, then runs `then` on arrival', () => {
    const e = new AdventureEngine(adventure());
    e.interact('door', 'hand');
    const route = e.takeTraverse()!;
    expect(route.path[0]).toEqual({ x: 200, y: 520 });
    expect(route.path[route.path.length - 1]).toEqual({ x: 850, y: 650 });
    // round the missing corner, not through it
    expect(route.path.length).toBeGreaterThan(2);
    expect(e.getCharacterPlacement()).toMatchObject({ x: 850, y: 650, facing: 'right' });
    expect(e.getFlags().arrived).toBeUndefined();
    vi.advanceTimersByTime(12000);
    expect(e.getFlags().arrived).toBe('true');
  });

  it('already at the spot: no walk (a one-point route), he turns to face, and `then` comes at once', () => {
    const e = new AdventureEngine(adventure());
    e.setCharacterPosition({ x: 850, y: 650, facing: 'down' });
    e.interact('door', 'hand');
    expect(e.takeTraverse()!.path).toHaveLength(1);
    expect(e.getCharacterPlacement()).toMatchObject({ facing: 'right' });
    vi.advanceTimersByTime(0);
    expect(e.getFlags().arrived).toBe('true');
  });

  it('a fixed route of no length (a walk to the spot he is on) is not drawn as a walk in place', () => {
    const e = new AdventureEngine(adventure());
    e.setCharacterPosition({ x: 850, y: 650, facing: 'down' });
    e.interact('stuck', 'hand');
    expect(e.takeTraverse()!.path).toHaveLength(1);
    vi.advanceTimersByTime(0);
    expect(e.getFlags().arrived).toBe('true');
  });
});
