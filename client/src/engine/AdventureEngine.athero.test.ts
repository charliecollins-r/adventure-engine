import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const sprite = { file: 'sprites/boots.png', frame_width: 20, frame_height: 10, columns: 1, rows: 1, frame_rate: 0, scale: 2 };
const obj = (id: string, interactions: unknown[], extra: Record<string, unknown> = {}) => ({
  id, name: id, description: '', position: { x: 100, y: 600 }, size: { width: 40, height: 20 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions, ...extra,
});

/** She unclips her boots and leaves them where she stands; clipping back on takes them up again. */
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'athero-test', title: 'At hero' }, setting: { initial_view: 'sand' },
    character: { walk_speed: 100 },
    flags: {}, items: [],
    views: [{ id: 'sand', background_key: 'sand', objects: ['clip', 'boots', 'mark'],
      character: { x: 300, y: 640, facing: 'right' }, walk_area: { floor: [[0, 500], [960, 500], [960, 720], [0, 720]] } }],
    objects: [
      obj('clip', [{ verb: 'hand', when: [], then: [
        { type: 'show_object', object: 'boots', at_hero: true, hero_offset: [-6, 2] },
        { type: 'show_object', object: 'mark', at_hero: true },
      ] }]),
      obj('boots', [], { initially_visible: false, sprite }),
      obj('mark', [], { initially_visible: false }),
    ],
  } as unknown as Adventure;
}

describe('show_object at_hero (something put down where the hero stands)', () => {
  it("puts a sprite's feet at his feet plus the offset, and a plain hotspot's box centred on them", () => {
    const e = new AdventureEngine(adventure());
    e.setCharacterPosition({ x: 520, y: 610, facing: 'left' });
    e.interact('clip', 'hand');
    expect(e.getVisibleObjects().some((o) => o.id === 'boots')).toBe(true);
    expect(e.getObjectPosition('boots')).toEqual({ x: 514, y: 612 });
    expect(e.getObjectPosition('mark')).toEqual({ x: 500, y: 590 });     // 40x20 box, its foot at his feet
  });

  it("uses the view's own character spot before he has walked, and is kept by a snapshot", () => {
    const e = new AdventureEngine(adventure());
    e.interact('clip', 'hand');
    expect(e.getObjectPosition('boots')).toEqual({ x: 294, y: 642 });
    const snap = e.snapshot();
    const e2 = new AdventureEngine(adventure());
    e2.restore(snap);
    expect(e2.getObjectPosition('boots')).toEqual({ x: 294, y: 642 });
  });
});
