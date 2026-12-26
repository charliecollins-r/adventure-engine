import { describe, it, expect } from 'vitest';
import { tetherAttach, anchorPoint } from './wearables';
import type { SpriteSet, Tether } from './types';

// tether.anchor: the hero's line clips onto a named body point per frame (sprite set `anchors`), the shape a
// wearable's `anchor` reads; frames and sets without the point fall back to `attach`.
describe('tether.anchor', () => {
  const sink = {
    file: 'sink.png', columns: 3, rows: 1, frame_rate: 2, frame_width: 150, frame_height: 100,
    anchors: { hose: [[[75, 20], [100, 50], [120, 80]]] },
  } as unknown as SpriteSet;
  const tether: Tether = { from: [480, 0], attach: [0.5, 0.18], anchor: 'hose' };

  it('clips on at the frame\'s point, as fractions of the set\'s own frame', () => {
    expect(tetherAttach(tether, sink, 0, 0, 150, 100)).toEqual([0.5, 0.2]);
    expect(tetherAttach(tether, sink, 0, 2, 150, 100)).toEqual([0.8, 0.8]);
  });

  it('a row or column past the list reads its last entry, like a wearable\'s anchor', () => {
    expect(anchorPoint(sink, 'hose', 3, 9)).toEqual([120, 80]);
    expect(tetherAttach(tether, sink, 2, 5, 150, 100)).toEqual([0.8, 0.8]);
  });

  it('a set without the point, or a tether without anchor, uses attach (default the waist)', () => {
    const walk = { file: 'w.png', columns: 6, rows: 4, frame_rate: 8 } as unknown as SpriteSet;
    expect(tetherAttach(tether, walk, 1, 2, 150, 100)).toEqual([0.5, 0.18]);
    expect(tetherAttach({ from: [0, 0], anchor: 'hose' }, walk, 0, 0, 150, 100)).toEqual([0.5, 0.55]);
    expect(tetherAttach({ from: [0, 0], attach: [0.4, 0.3] }, sink, 0, 1, 150, 100)).toEqual([0.4, 0.3]);
    expect(tetherAttach(tether, undefined, 0, 0, 150, 100)).toEqual([0.5, 0.18]);
  });
});

// tether.via: fixed points the line passes through; a point with `when` is used only while its conditions hold
// (getCharacterPlacement drops it otherwise, so the player draws plain points only).
describe('tether.via', () => {
  const room = (via: unknown[]) => ({
    schema_version: '1.0', metadata: { id: 'via', title: 'Via' }, setting: { initial_view: 'room' },
    flags: { up: 'false' }, items: [], objects: [],
    character: { frame_width: 50, frame_height: 100, sprite_sets: { idle: { file: 'i.png', columns: 1, rows: 1 } } },
    views: [{ id: 'room', background_key: 'r', background_file: 'r.png', objects: [],
      character: { x: 400, y: 600, tether: { from: [0, 500], via, rest: true } } }],
  }) as unknown as import('./types').Adventure;

  it('keeps plain points and drops a conditional point until its conditions hold', async () => {
    const { AdventureEngine } = await import('./AdventureEngine');
    const e = new AdventureEngine(room([[100, 650], { at: [300, 300], when: [{ type: 'flag_is', flag: 'up' }] }]));
    expect(e.getCharacterPlacement()!.tether).toMatchObject({ via: [[100, 650]], rest: true });
    e.runEffects([{ type: 'set_flag', flag: 'up', value: 'true' }]);
    expect(e.getCharacterPlacement()!.tether!.via).toEqual([[100, 650], [300, 300]]);
  });

  it('resolves a pose sprite\'s copy of the tether the same way (resolveTether)', async () => {
    const { AdventureEngine } = await import('./AdventureEngine');
    const e = new AdventureEngine(room([]));
    const t = { from: [0, 500], via: [[100, 650], { at: [300, 300], when: [{ type: 'flag_is', flag: 'up' }] }],
      rest_floor: { y: 640, when: [{ type: 'flag_is', flag: 'up' }] } } as unknown as import('./types').Tether;
    expect(e.resolveTether(t)).toMatchObject({ via: [[100, 650]] });
    expect(e.resolveTether(t).rest_floor).toBeUndefined();
    e.runEffects([{ type: 'set_flag', flag: 'up', value: 'true' }]);
    expect(e.resolveTether(t)).toMatchObject({ via: [[100, 650], [300, 300]], rest_floor: 640 });
  });

  it('leaves a tether of plain points as declared', async () => {
    const { AdventureEngine } = await import('./AdventureEngine');
    const e = new AdventureEngine(room([[100, 650]]));
    expect(e.getCharacterPlacement()!.tether!.via).toEqual([[100, 650]]);
  });
});

// tether.rest_floor: a swimmer floating high trails her line down to the floor line, only while `when` holds
// (getCharacterPlacement resolves `{y, when}` to a number, or drops it)
describe('tether.rest_floor', () => {
  const room = (rest_floor: unknown) => ({
    schema_version: '1.0', metadata: { id: 'rf', title: 'Rest floor' }, setting: { initial_view: 'room' },
    flags: { afloat: 'false' }, items: [], objects: [],
    character: { frame_width: 50, frame_height: 100, sprite_sets: { idle: { file: 'i.png', columns: 1, rows: 1 } } },
    views: [{ id: 'room', background_key: 'r', background_file: 'r.png', objects: [],
      character: { x: 400, y: 400, tether: { from: [0, 500], rest: true, rest_floor } } }],
  }) as unknown as import('./types').Adventure;

  it('uses the floor line only while its conditions hold', async () => {
    const { AdventureEngine } = await import('./AdventureEngine');
    const e = new AdventureEngine(room({ y: 650, when: [{ type: 'flag_is', flag: 'afloat' }] }));
    expect(e.getCharacterPlacement()!.tether!.rest_floor).toBeUndefined();
    e.runEffects([{ type: 'set_flag', flag: 'afloat', value: 'true' }]);
    expect(e.getCharacterPlacement()!.tether!.rest_floor).toBe(650);
  });

  it('keeps a plain number as declared', async () => {
    const { AdventureEngine } = await import('./AdventureEngine');
    expect(new AdventureEngine(room(640)).getCharacterPlacement()!.tether!.rest_floor).toBe(640);
  });
});
