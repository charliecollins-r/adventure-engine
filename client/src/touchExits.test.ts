import { describe, expect, it, beforeEach } from 'vitest';
import { plainWayOut, touchExitBox, touchExitBoxes, touchExitVerb, touchExitMarker, notePointer, lastPointerWasTouch, TOUCH_EXIT_MIN } from './touchExits';

const inside = (inner: { x: number; y: number; w: number; h: number }, outer: { x: number; y: number; w: number; h: number }) =>
  inner.x >= outer.x && inner.y >= outer.y && inner.x + inner.w <= outer.x + outer.w && inner.y + inner.h <= outer.y + outer.h;
const overlaps = (a: { x: number; y: number; w: number; h: number }, b: { x: number; y: number; w: number; h: number }) =>
  a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

describe('touchExitBox', () => {
  it('reaches a near edge and grows along it', () => {
    // Follow the Water's fig: the path back to the crash, on the left edge near the foot
    const g = touchExitBox({ x: 0, y: 470, w: 80, h: 230 }, []);
    expect(g.x).toBe(0);
    expect(g.y + g.h).toBe(720);           // down to the foot
    expect(g.y).toBe(470 - 60 - 16);       // up along the edge
    expect(g.w).toBe(80 + 60 + 16);     // near the foot too: it grows along that edge as well
  });

  it('snaps a box near the right edge out to it', () => {
    const g = touchExitBox({ x: 860, y: 300, w: 60, h: 100 }, []);
    expect(g.x + g.w).toBe(960);
    expect(g.x).toBeLessThanOrEqual(860);
  });

  it('gives a small door mid-room at least the minimum', () => {
    const g = touchExitBox({ x: 470, y: 300, w: 20, h: 30 }, []);
    expect(g.w).toBe(TOUCH_EXIT_MIN);
    expect(g.h).toBe(TOUCH_EXIT_MIN);
    expect(g.x + g.w / 2).toBe(480);       // about its middle
  });

  it('never takes a tap from another thing, and never shrinks inside its own box', () => {
    const exit = { x: 0, y: 470, w: 80, h: 230 };
    const vine = { x: 90, y: 100, w: 80, h: 340 };
    const g = touchExitBox(exit, [vine]);
    expect(overlaps(g, vine)).toBe(false);
    expect(inside(exit, g)).toBe(true);
  });

  it('cuts the side that keeps the most area', () => {
    const exit = { x: 0, y: 300, w: 40, h: 100 };
    const above = { x: 0, y: 200, w: 300, h: 60 };   // over the whole top of the grown box
    const g = touchExitBox(exit, [above]);
    expect(g.y).toBe(260);
    expect(overlaps(g, above)).toBe(false);
  });

  it('leaves a thing that already overlaps the exit to the drawing order', () => {
    const exit = { x: 0, y: 300, w: 80, h: 100 };
    const g = touchExitBox(exit, [{ x: 40, y: 320, w: 40, h: 40 }]);
    expect(g.x).toBe(0);
    expect(g.w).toBeGreaterThanOrEqual(80);
  });

  it('stays on the stage', () => {
    const g = touchExitBox({ x: 900, y: 680, w: 60, h: 40 }, []);
    expect(g.x + g.w).toBeLessThanOrEqual(960);
    expect(g.y + g.h).toBeLessThanOrEqual(720);
    expect(g.x).toBeGreaterThanOrEqual(0);
  });
});

describe('touchExitBoxes', () => {
  it('keeps two ways out clear of each other\'s own boxes', () => {
    const a = { id: 'a', box: { x: 0, y: 300, w: 60, h: 100 } };
    const b = { id: 'b', box: { x: 0, y: 420, w: 60, h: 100 } };
    const [ga, gb] = touchExitBoxes([a, b], []);
    expect(overlaps(ga.box, b.box)).toBe(false);
    expect(overlaps(gb.box, a.box)).toBe(false);
  });
  it('lets the first grown area win where two meet in a corner', () => {
    const a = { id: 'a', box: { x: 0, y: 560, w: 60, h: 120 } };       // the left edge, near the foot
    const b = { id: 'b', box: { x: 120, y: 660, w: 200, h: 60 } };     // the foot
    const [ga, gb] = touchExitBoxes([a, b], []);
    expect(overlaps(ga.box, gb.box)).toBe(false);
  });
});

type Obj = Parameters<typeof plainWayOut>[0];
const obj = (o: Partial<Obj> & { id: string }): Obj => ({
  name: o.id, description: '', position: { x: 0, y: 470 }, size: { width: 80, height: 230 }, visual: {},
  interactions: [
    { verb: 'look', when: [], then: [{ type: 'message', text: 'Back toward the Cub.' }] },
    { verb: 'move', when: [], then: [{ type: 'set_view', view: 'crash' }] },
  ], ...o,
} as unknown as Obj);

describe('plainWayOut', () => {
  it('takes an open path out at an edge', () => {
    expect(plainWayOut(obj({ id: 'fig_to_crash' }), true)).toBe(true);
    expect(plainWayOut(obj({ id: 'fig_to_crash' }), false)).toBe(false);
  });
  it('never a deadly way out, a sprite or a secret', () => {
    const river = obj({ id: 'river', interactions: [{ verb: 'move', when: [], then: [{ type: 'delay_then', effects: [{ type: 'game_over', reason: 'Swept away.' }] }] }] as Obj['interactions'] });
    expect(plainWayOut(river, true)).toBe(false);
    expect(plainWayOut(obj({ id: 'monkey', sprite: {} as Obj['sprite'] }), true)).toBe(false);
    expect(plainWayOut(obj({ id: 'secret', hover: false }), true)).toBe(false);
  });
  it('a mid-room thing with item answers is a thing first; a nav_ box always counts', () => {
    const tree = obj({ id: 'fig_tree', position: { x: 370, y: 0 }, size: { width: 300, height: 450 },
      interactions: [...obj({ id: 'x' }).interactions, { verb: 'use_item', item: 'machete', when: [], then: [] }] as Obj['interactions'] });
    expect(plainWayOut(tree, true)).toBe(false);
    expect(plainWayOut({ ...tree, id: 'nav_up' }, true)).toBe(true);
    expect(plainWayOut({ ...tree, interactions: obj({ id: 'x' }).interactions }, true)).toBe(true);   // a mid-room doorway
  });
});

describe('touchExitVerb', () => {
  const path = obj({ id: 'fig_to_crash' });
  it('turns Look and Talk on a plain way out into Move, for a finger only', () => {
    expect(touchExitVerb({ verb: 'look', touch: true, plain: true, hasItem: false, obj: path })).toBe('move');
    expect(touchExitVerb({ verb: 'talk', touch: true, plain: true, hasItem: false, obj: path })).toBe('move');
    expect(touchExitVerb({ verb: 'hand', touch: true, plain: true, hasItem: false, obj: path })).toBe('hand');
  });
  it('keeps the verb for a mouse, an item in hand, or a thing that is no plain way out', () => {
    expect(touchExitVerb({ verb: 'look', touch: false, plain: true, hasItem: false, obj: path })).toBe('look');
    expect(touchExitVerb({ verb: 'look', touch: true, plain: true, hasItem: true, obj: path })).toBe('look');
    expect(touchExitVerb({ verb: 'look', touch: true, plain: false, hasItem: false, obj: path })).toBe('look');
  });
  it('keeps a Look that does more than speak, and a Talk the way out answers', () => {
    const door = obj({ id: 'cell_door', interactions: [
      { verb: 'look', when: [], then: [{ type: 'message', text: 'A note under the door.' }, { type: 'set_flag', flag: 'saw_note' }] },
      { verb: 'talk', when: [], then: [{ type: 'message', text: 'Hello?' }] },
      { verb: 'move', when: [], then: [{ type: 'set_view', view: 'yard' }] },
    ] as Obj['interactions'] });
    expect(touchExitVerb({ verb: 'look', touch: true, plain: true, hasItem: false, obj: door, lookNow: door.interactions[0] })).toBe('look');
    expect(touchExitVerb({ verb: 'talk', touch: true, plain: true, hasItem: false, obj: door })).toBe('talk');
    // a Look that is only words leaves (Follow the Water's "Back toward the Cub.")
    expect(touchExitVerb({ verb: 'look', touch: true, plain: true, hasItem: false, obj: path, lookNow: path.interactions[0] })).toBe('move');
  });
});

describe('the pointer kind', () => {
  beforeEach(() => notePointer('mouse'));
  it('only a finger counts as touch', () => {
    expect(lastPointerWasTouch()).toBe(false);
    notePointer('touch');
    expect(lastPointerWasTouch()).toBe(true);
    notePointer('pen');
    expect(lastPointerWasTouch()).toBe(false);
  });
});

describe('touchExitMarker', () => {
  it('points toward the edge the area lies on', () => {
    expect(touchExitMarker({ x: 0, y: 400, w: 96, h: 320 }).dir).toBe('left');
    expect(touchExitMarker({ x: 864, y: 300, w: 96, h: 200 }).dir).toBe('right');
    expect(touchExitMarker({ x: 400, y: 620, w: 200, h: 100 }).dir).toBe('down');
    expect(touchExitMarker({ x: 400, y: 0, w: 200, h: 100 }).dir).toBe('up');
    expect(touchExitMarker({ x: 400, y: 300, w: 96, h: 96 }).dir).toBe(null);
  });
  it("takes the object's own exit_arrow for its direction, keeping its place", () => {
    // Halfmoon's keeper's room: the spiral stair on the right edge goes up to the watch room
    const box = { x: 864, y: 300, w: 96, h: 200 };
    const own = touchExitMarker(box, 'up');
    expect(own.dir).toBe('up');
    expect({ x: own.x, y: own.y }).toEqual({ x: touchExitMarker(box).x, y: touchExitMarker(box).y });
    expect(touchExitMarker({ x: 400, y: 300, w: 96, h: 96 }, 'down').dir).toBe('down');
    expect(touchExitMarker(box, null).dir).toBe('right');
    expect(touchExitMarker(box, 'sideways').dir).toBe('right');
  });
});
