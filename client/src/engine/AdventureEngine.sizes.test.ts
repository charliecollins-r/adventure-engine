import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import { pickSize, inRegion } from './sizes';
import type { Adventure } from './types';

const set = {
  file: 'sprites/dot.png', frame_width: 40, frame_height: 90, scale: 2,
  sizes: [
    { size: 0.5, file: 'sprites/dot_half.png', frame_width: 20, frame_height: 45 },
    { size: 0.125, file: 'sprites/dot_tiny.png', frame_width: 6, frame_height: 12 },
    { size: 2 },
  ],
};

describe('pickSize: the nearest size the art exists at', () => {
  it('pixel art: the sheet itself at its own scale, never in between', () => {
    expect(pickSize(set, 1, true)).toMatchObject({ file: 'sprites/dot.png', scale: 2, index: 0 });
    expect(pickSize(set, 0.9, true)).toMatchObject({ file: 'sprites/dot.png', scale: 2, index: 0 });
    expect(pickSize(set, 0.6, true)).toMatchObject({ file: 'sprites/dot_half.png', frame_width: 20, frame_height: 45, scale: 2, index: 1 });
    expect(pickSize(set, 0.2, true)).toMatchObject({ file: 'sprites/dot_tiny.png', scale: 2, index: 2 });
    expect(pickSize(set, 0.05, true)).toMatchObject({ file: 'sprites/dot_tiny.png', scale: 2 });
  });

  it('pixel art: a size without a file is the set\'s own sheet drawn that many times as big', () => {
    expect(pickSize(set, 1.8, true)).toMatchObject({ file: 'sprites/dot.png', frame_width: 40, scale: 4, index: 3, size: 2 });
  });

  it('nearest as a ratio: 0.7 is nearer 0.5 than 1, 0.71 nearer 1', () => {
    expect(pickSize(set, 0.7, true).size).toBe(0.5);
    expect(pickSize(set, 0.72, true).size).toBe(1);
  });

  it('pixel art without sizes: always the one size (no blurred in-between scale)', () => {
    expect(pickSize({ file: 'a.png', frame_width: 10, frame_height: 10, scale: 2 }, 0.4, true)).toMatchObject({ scale: 2, index: 0 });
  });

  it('painted games: the nearest sheet, then scaled smoothly the rest of the way', () => {
    const p = pickSize(set, 0.6, false);
    expect(p.file).toBe('sprites/dot_half.png');
    expect(p.scale).toBeCloseTo(2 * (0.6 / 0.5));
    expect(pickSize({ file: 'a.png', frame_width: 10, frame_height: 10, scale: 1 }, 0.4, false).scale).toBeCloseTo(0.4);
  });

  it('a bad multiplier falls back to the set itself', () => {
    expect(pickSize(set, 0, true).index).toBe(0);
    expect(pickSize(set, NaN, true).index).toBe(0);
  });
});

describe('inRegion', () => {
  it('even-odd point in polygon', () => {
    const sq: [number, number][] = [[0, 0], [10, 0], [10, 10], [0, 10]];
    expect(inRegion(sq, 5, 5)).toBe(true);
    expect(inRegion(sq, 15, 5)).toBe(false);
  });
});

const obj = (id: string, interactions: unknown[], extra: Record<string, unknown> = {}) => ({
  id, name: id, description: '', position: { x: 450, y: 100 }, size: { width: 60, height: 40 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions, ...extra,
});

/** A porch: the front of the floor (y > 500) is where she is big; the letterbox answers in place by size. */
function porch(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'zones-test', title: 'Zones' },
    setting: { initial_view: 'porch' }, flags: {}, items: [{ id: 'letter', name: 'Letter', description: '' }],
    character: { sprite_sets: { idle: { file: 'x.png', columns: 1, rows: 1 } }, frame_width: 10, frame_height: 10, scale: 1 },
    views: [{
      id: 'porch', background_key: 'porch', objects: ['letterbox', 'mat', 'step'],
      character: { x: 480, y: 400, facing: 'down', sprite_set: 'idle' },
      walk_area: {
        floor: [[100, 300], [860, 300], [860, 700], [100, 700]],
        depth_scale: { far: 1, near: 2, far_y: 300, near_y: 700 },
        zones: [{ flag: 'size', value: 'big', region: [[100, 520], [860, 520], [860, 700], [100, 700]] }],
      },
    }],
    objects: [
      obj('letterbox', [
        { verb: 'use_item', item: 'letter', in_place: true, when: [{ type: 'flag_is', flag: 'size', value: 'big' }],
          then: [{ type: 'message', text: 'From here it is right by my hand.' }, { type: 'set_flag', flag: 'posted' }] },
        { verb: 'use_item', item: 'letter', in_place: true, when: [], then: [{ type: 'message', text: 'Out of reach from here.' }] },
      ]),
      obj('mat', [{ verb: 'hand', when: [{ type: 'flag_is', flag: 'size', value: 'big' }], then: [{ type: 'message', text: 'big at the mat' }] },
                  { verb: 'hand', when: [], then: [{ type: 'message', text: 'small at the mat' }] }],
        { walk_to: { x: 480, y: 650 } }),
      obj('step', [{ verb: 'hand', when: [{ type: 'flag_is', flag: 'size', value: 'big' }], then: [{ type: 'message', text: 'big at the step' }] },
                   { verb: 'hand', when: [], then: [{ type: 'message', text: 'small at the step' }] }],
        { walk_to: { x: 480, y: 330 } }),
    ],
  } as unknown as Adventure;
}

describe('walk_area.zones: flags for where he stands', () => {
  it('starts from his placement, and follows each walk\'s end', () => {
    const e = new AdventureEngine(porch());
    expect(e.getFlags().size).toBe('false');
    e.setCharacterPosition({ x: 480, y: 600 });
    expect(e.getFlags().size).toBe('big');
    e.setCharacterPosition({ x: 480, y: 350 });
    expect(e.getFlags().size).toBe('false');
  });

  it('an in_place use answers from where he stands, without walking him', () => {
    const e = new AdventureEngine(porch());
    (e as unknown as { inventory: string[] }).inventory.push('letter');
    expect(e.actsInPlace('letterbox', 'use', 'letter')).toBe(true);
    expect(e.interact('letterbox', 'use', 'letter').messages).toEqual(['Out of reach from here.']);
    e.setCharacterPosition({ x: 300, y: 640 });
    expect(e.interact('letterbox', 'use', 'letter').messages).toEqual(['From here it is right by my hand.']);
    expect(e.getCharacterPosition()).toMatchObject({ x: 300, y: 640 });
  });

  it('a walk that changes a zone flag runs the events: a danger where he stops, not on his next click', () => {
    const adv = porch();
    (adv as unknown as { events: unknown[] }).events = [{
      id: 'edge', trigger: { type: 'flag_is', flag: 'size', value: 'big' },
      effects: [{ type: 'game_over', reason: 'Too close to the edge.' }],
    }];
    const e = new AdventureEngine(adv);
    e.setCharacterPosition({ x: 480, y: 350 });          // no zone change: nothing runs
    expect(e.isGameOver()).toBe(false);
    e.setCharacterPosition({ x: 480, y: 600 });          // onto the zone: the event runs as he arrives
    expect(e.isGameOver()).toBe(true);
  });

  it('a Hand is done from its stand spot: the zone flags are the ones he has there', () => {
    const e = new AdventureEngine(porch());
    expect(e.interact('mat', 'hand').messages).toEqual(['big at the mat']);
    expect(e.interact('step', 'hand').messages).toEqual(['small at the step']);
    expect(e.getFlags().size).toBe('false');
  });

  it('zoneSpots: one spot inside each zone value and one outside, each on the floor', () => {
    const e = new AdventureEngine(porch());
    const spots = e.zoneSpots();
    expect(spots.map((s) => s.label).sort()).toEqual(['size=big', 'size=false']);
    const big = spots.find((s) => s.label === 'size=big')!;
    e.setCharacterPosition(big);
    expect(e.getFlags().size).toBe('big');
  });
});
