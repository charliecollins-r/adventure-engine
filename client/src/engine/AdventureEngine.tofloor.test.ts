import { describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import { floorPointAbove } from './walkable';
import type { Adventure, WalkArea } from './types';

/** traverse `to_floor`: a diver settles straight down onto the standing floor wherever she floats (the Marguerite). */
const standing: WalkArea = { floor: [[100, 600], [860, 600], [860, 680], [100, 680]] } as WalkArea;
const floating: WalkArea = { floor: [[100, 200], [860, 200], [860, 680], [100, 680]] } as WalkArea;

function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'tofloor-test', title: 'To floor' },
    setting: { initial_view: 'a' }, flags: { afloat: 'true' }, items: [],
    character: { sprite_sets: { idle: { file: 'x.png', frame_width: 10, frame_height: 10 } }, frame_width: 10, frame_height: 10 },
    views: [{ id: 'a', background_key: 'a', objects: ['boots'], walk_area: floating,
      walk_area_variants: [{ when: [{ type: 'flag_not', flag: 'afloat' }], walk_area: standing }],
      character: { x: 300, y: 300, facing: 'down' } }],
    objects: [{
      id: 'boots', name: 'boots', description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
      initial_state: 'default', initially_visible: true, walk_to: false,
      interactions: [{ verb: 'hand', when: [], in_place: true, then: [
        { type: 'set_flag', flag: 'afloat', value: 'false' },
        { type: 'traverse', to_floor: true, seconds: 1, then: [{ type: 'set_flag', flag: 'settled' }] }] }],
    }],
  } as unknown as Adventure;
}

describe('traverse to_floor', () => {
  it('finds the floor straight below or above, or the nearest point off its sides', () => {
    expect(floorPointAbove(standing, { x: 300, y: 300 })).toEqual({ x: 300, y: 600 });
    expect(floorPointAbove(standing, { x: 300, y: 650 })).toEqual({ x: 300, y: 650 });
    expect(floorPointAbove(standing, { x: 300, y: 700 })).toEqual({ x: 300, y: 680 });
    const off = floorPointAbove(standing, { x: 20, y: 640 });
    expect(off.x).toBe(100);
  });

  it('settles her straight down where she floats, then runs its then', () => {
    vi.useFakeTimers();
    const e = new AdventureEngine(adventure());
    e.setCharacterPosition({ x: 420, y: 320, facing: 'down' });
    e.interact('boots', 'hand');
    const t = e.takeTraverse();
    expect(t?.path[0]).toMatchObject({ x: 420, y: 320 });
    expect(t?.end).toMatchObject({ x: 420, y: 600 });
    expect(e.getCharacterPlacement()).toMatchObject({ x: 420, y: 600 });
    vi.advanceTimersByTime(1100);
    expect(e.getFlags().settled).toBe('true');
    vi.useRealTimers();
  });
});

describe('movesAlong', () => {
  it('is true for a Move that carries him along a route (a ladder), false for one that only says a line', () => {
    const adv = adventure();
    adv.objects.push({
      id: 'ladder', name: 'ladder', description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 },
      visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true,
      interactions: [
        { verb: 'move', when: [{ type: 'flag_is', flag: 'afloat' }], then: [{ type: 'message', text: 'Boots on first.' }] },
        { verb: 'move', when: [], then: [{ type: 'traverse', path: [[300, 640], [300, 320]], seconds: 1 }] }],
    } as unknown as Adventure['objects'][number]);
    adv.views[0].objects.push('ladder');
    const e = new AdventureEngine(adv);
    expect(e.movesAlong('ladder')).toBe(false);      // afloat: the first Move that holds only says a line
    (e as unknown as { applyEffects: (x: unknown[]) => void }).applyEffects([{ type: 'set_flag', flag: 'afloat', value: 'false' }]);
    expect(e.movesAlong('ladder')).toBe(true);
    expect(e.movesAlong('boots')).toBe(false);
  });
});
