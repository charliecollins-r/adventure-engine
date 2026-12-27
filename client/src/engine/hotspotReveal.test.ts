import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import { exitIsThing, hoverName, hoverable, revealMarkers } from './hotspotReveal';
import type { Adventure } from './types';

const obj = (id: string, x: number, y: number, w: number, h: number, extra: Record<string, unknown> = {}, interactions: unknown[] = []) => ({
  id, name: id, description: '', position: { x, y }, size: { width: w, height: h }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions, ...extra,
});

function adventure(setting: Record<string, unknown> = {}): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'reveal', title: 'Reveal' }, setting: { initial_view: 'lab', ...setting },
    flags: {}, items: [],
    views: [{ id: 'lab', background_key: 'lab', objects: ['scalpel', 'door', 'pose', 'secret', 'hidden', 'drone', 'backdrop'] }, { id: 'hall', background_key: 'hall', objects: [] }],
    objects: [
      obj('scalpel', 100, 200, 40, 20),
      obj('door', 800, 300, 100, 300, {}, [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'hall' }] }]),
      obj('pose', 400, 600, 10, 10, { sprite: { file: 'p.png', frame_width: 100, frame_height: 200, columns: 1, rows: 1, frame_rate: 0, scale: 0.5, pass_through: true } }),
      obj('secret', 10, 10, 10, 10, { reveal: false }),
      obj('hidden', 10, 10, 10, 10, { initially_visible: false }),
      obj('drone', 500, 600, 10, 10, { sprite: { file: 'd.png', frame_width: 100, frame_height: 300, columns: 1, rows: 1, frame_rate: 0, scale: 0.5 } }),
      obj('backdrop', 0, 0, 960, 720),
    ],
  } as unknown as Adventure;
}

describe('revealMarkers', () => {
  it('marks clickable things (middle of the box), exits as exits, and sprites by the middle of their picture', () => {
    const m = revealMarkers(new AdventureEngine(adventure()));
    expect(m.map((x) => x.id)).toEqual(['scalpel', 'door', 'drone']);
    expect(m[0]).toMatchObject({ x: 120, y: 210, exit: false });
    expect(m[1].exit).toBe(true);
    // 300 px tall at scale 0.5 = 150 screen px = 200 units; its middle is 100 units above the feet
    expect(m[2]).toMatchObject({ x: 500, y: 500 });
  });

  it('setting.hotspot_reveal false turns it off', () => {
    expect(revealMarkers(new AdventureEngine(adventure({ hotspot_reveal: false })))).toEqual([]);
  });
});

describe('hoverName (setting.hover_names)', () => {
  it('names a shown thing, a way out and a sprite', () => {
    const e = new AdventureEngine(adventure());
    expect(hoverName(e, 'scalpel')).toBe('scalpel');
    expect(hoverName(e, 'door')).toBe('door');
    expect(hoverName(e, 'drone')).toBe('drone');
  });
  it('never a hidden thing, a secret, a pass-through sprite, a backdrop, or nothing at all', () => {
    const e = new AdventureEngine(adventure());
    for (const id of ['hidden', 'secret', 'pose', 'backdrop', 'no_such_thing', null, undefined]) expect(hoverName(e, id)).toBeNull();
  });
  it('a thing shown later is named only once it shows, and not after it is hidden again', () => {
    const e = new AdventureEngine(adventure());
    expect(hoverName(e, 'hidden')).toBeNull();
    e.runEffects([{ type: 'show_object', object: 'hidden' }] as never);
    expect(hoverName(e, 'hidden')).toBe('hidden');
    e.runEffects([{ type: 'hide_object', object: 'scalpel' }] as never);
    expect(hoverName(e, 'scalpel')).toBeNull();
  });
  it('object.hover false keeps one thing quiet; setting.hover_names false all of them', () => {
    const a = adventure();
    (a.objects.find((o) => o.id === 'scalpel') as unknown as { hover: boolean }).hover = false;
    const e = new AdventureEngine(a);
    expect(hoverName(e, 'scalpel')).toBeNull();
    expect(hoverName(e, 'door')).toBe('door');
    const off = new AdventureEngine(adventure({ hover_names: false }));
    expect(hoverName(off, 'door')).toBeNull();
    expect(hoverable(off, off.getVisibleObjects()[0])).toBe(false);
  });
  it('changes nothing in the game: the state is the same after any number of hovers', () => {
    const e = new AdventureEngine(adventure());
    const before = JSON.stringify(e.snapshot());
    for (const id of ['scalpel', 'door', 'hidden', 'secret']) hoverName(e, id);
    expect(JSON.stringify(e.snapshot())).toBe(before);
  });
  it('a way out you talk at or use items on keeps its name beside the exit hint; a bare way through does not', () => {
    expect(exitIsThing({ interactions: [{ verb: 'move', then: [] }, { verb: 'talk', then: [] }] } as never)).toBe(true);
    expect(exitIsThing({ interactions: [{ verb: 'move', then: [] }, { verb: 'use_item', item: 'key', then: [] }] } as never)).toBe(true);
    expect(exitIsThing({ interactions: [{ verb: 'move', then: [] }, { verb: 'look', then: [] }, { verb: 'hand', then: [] }] } as never)).toBe(false);
    expect(exitIsThing(undefined)).toBe(false);
  });
});
