import { describe, expect, it } from 'vitest';
import type { Adventure } from './engine/types';
import { drawnInFront, heroClaims, heroPixelAt, heroWins, selfAnswers, isPuzzleUse, selfPoolFor } from './heroClick';

const adv = { objects: [{ id: 'nell', name: 'Nell', position: { x: 0, y: 0 }, size: { width: 1, height: 1 }, interactions: [
  { verb: 'look', then: [] }, { verb: 'use_item', item: 'tube_boiled', then: [] },
] }] } as never;

describe('heroWins: who a click on the hero is for', () => {
  it('goes to the thing behind him with no item in hand, whatever the verb', () => {
    expect(heroWins(adv, 'nell', null)).toBe(false);
  });
  it('stays with him for an item he answers himself', () => {
    expect(heroWins(adv, 'nell', 'tube_boiled')).toBe(true);
  });
  it('goes behind him for an item he has no answer of his own for', () => {
    expect(heroWins(adv, 'nell', 'bananas')).toBe(false);
    expect(heroWins(adv, 'nobody', 'tube_boiled')).toBe(false);
  });
});

describe('selfAnswers: a click (or hover) on the hero answers as him', () => {
  const game = { setting: { fallbacks: { self: { look: ['Me.'], hand: ['Still here.'] } } }, objects: [
    { id: 'table', name: 'Table', position: { x: 0, y: 0 }, size: { width: 1, height: 1 }, interactions: [] },
    { id: 'stove', name: 'Stove', position: { x: 0, y: 0 }, size: { width: 1, height: 1 },
      interactions: [{ verb: 'use_item', item: 'matches', then: [] }] },
  ] } as never;
  const optIn = { fallbacks: { self: { use_item: ['Not on myself.'] } } };
  it('only in a view that writes its own fallbacks.self', () => {
    expect(selfAnswers(game, { fallbacks: {} }, 'look', 'table', null)).toBe(false);
    expect(selfAnswers(game, undefined, 'look', 'table', null)).toBe(false);
    expect(selfAnswers(game, optIn, 'look', 'table', null)).toBe(true);   // the adventure's self.look
  });
  it('never under Move, nor for a verb no self pool answers', () => {
    expect(selfAnswers(game, optIn, 'move', 'table', null)).toBe(false);
    expect(selfAnswers(game, optIn, 'talk', 'table', null)).toBe(false);
  });
  it('takes an item on him, unless the thing behind him takes that item itself', () => {
    expect(selfAnswers(game, optIn, 'use_item', 'table', 'matches')).toBe(true);
    expect(selfAnswers(game, optIn, 'use_item', 'stove', 'matches')).toBe(false);
    expect(selfAnswers(game, { fallbacks: { self: { look: ['x'] } } }, 'use_item', 'table', 'matches')).toBe(false);
    // an item with its own on_self lines answers on him in a view that opts in, even with no self.use_item pool
    const withOwn = { ...(game as object), items: [{ id: 'key', on_self: ['No lock on me.'] }] } as never;
    expect(selfAnswers(withOwn, { fallbacks: { self: { look: ['x'] } } }, 'use_item', 'table', 'key')).toBe(true);
    expect(selfAnswers(withOwn, { fallbacks: {} }, 'use_item', 'table', 'key')).toBe(false);
  });
  // Halfmoon's first-room panel round 4: with the dry matches in hand Amos's coat read "Table", since the table has a
  // words-only line for the matches; an item with on_self is his, and only a real puzzle use behind him wins
  it('keeps an item with on_self on him over a words-only answer behind him, not over a puzzle use', () => {
    const room = { setting: {}, items: [{ id: 'matches', on_self: ['Not on me.'] }, { id: 'stick' }], objects: [
      { id: 'table', name: 'Table', position: { x: 0, y: 0 }, size: { width: 1, height: 1 }, interactions: [
        { verb: 'use_item', item: 'matches', then: [{ type: 'message', text: 'Not near my letter.' }] },
        { verb: 'use_item', item: 'stick', then: [{ type: 'message', text: 'No.' }] }] },
      { id: 'lamp', name: 'Lamp', position: { x: 0, y: 0 }, size: { width: 1, height: 1 }, interactions: [
        { verb: 'use_item', item: 'matches', then: [{ type: 'set_flag', flag: 'lit' }] }] },
    ] } as never;
    const view = { fallbacks: { self: { look: ['Me.'] } } };
    expect(selfAnswers(room, view, 'use_item', 'table', 'matches')).toBe(true);
    expect(selfAnswers(room, view, 'use_item', 'lamp', 'matches')).toBe(false);
    // no on_self: any use_item behind him still goes to the thing, as before
    expect(selfAnswers(room, { fallbacks: { self: { use_item: ['Not on me.'] } } }, 'use_item', 'table', 'stick')).toBe(false);
  });
});

describe('heroWins with an item that has on_self (first-room panels round 4)', () => {
  const game = { items: [{ id: 'kipper', on_self: ['It is his supper.'] }], objects: [
    { id: 'amos', name: 'Amos', position: { x: 0, y: 0 }, size: { width: 1, height: 1 }, interactions: [] },
    { id: 'table', name: 'Table', position: { x: 0, y: 0 }, size: { width: 1, height: 1 }, interactions: [
      { verb: 'use_item', item: 'kipper', then: [{ type: 'message', text: 'Back on the table...' }] }] },
    { id: 'dish', name: 'Dish', position: { x: 0, y: 0 }, size: { width: 1, height: 1 }, interactions: [
      { verb: 'use_item', item: 'kipper', then: [{ type: 'remove_item', item: 'kipper' }] }] },
  ] } as never;
  it('stays with him over a words-only answer, goes to a puzzle use behind him', () => {
    expect(heroWins(game, 'amos', 'kipper')).toBe(true);
    expect(heroWins(game, 'amos', 'kipper', 'table')).toBe(true);
    expect(heroWins(game, 'amos', 'kipper', 'dish')).toBe(false);
  });
});

// A 4x4-frame, two-column, one-row sheet: the figure is the middle two columns of each frame, frame 1 also its
// right edge (an arm out on one idle frame). Drawn at scale 10: a 40-wide, 53.3-tall box above his feet.
const ALPHA: Record<string, number> = {};
for (let y = 0; y < 4; y++) for (const x of [1, 2, 5, 6, 7]) ALPHA[`${x},${y}`] = 255;
const sheet = (_f: string, x: number, y: number) => ALPHA[`${x},${y}`] ?? 0;
const ch = { frame_width: 4, frame_height: 4, scale: 10, sprite_sets: { idle: { file: 'amos.png', frame_width: 4, frame_height: 4,
  columns: 2, rows: 1, directions: ['right'] } } } as never;
const at = (x: number, facing: 'right' | 'left' = 'right') => ({ x, y: 100, sprite_set: 'idle', facing }) as never;

describe('heroPixelAt: his drawn pixels, not his box (Halfmoon first room, round 3)', () => {
  it('hits where any frame of his row is opaque, misses the clear cells', () => {
    // frame left edge 80, each sheet column 10 world units wide; y 100 at his feet, 53.3 above
    expect(heroPixelAt(ch, at(100), 1, { x: 95, y: 80 }, sheet)).toBe(true);    // column 1: body
    expect(heroPixelAt(ch, at(100), 1, { x: 85, y: 80 }, sheet)).toBe(false);   // column 0: clear in both frames
    expect(heroPixelAt(ch, at(100), 1, { x: 115, y: 80 }, sheet)).toBe(true);   // column 3: frame 1's arm
    expect(heroPixelAt(ch, at(100), 1, { x: 125, y: 80 }, sheet)).toBe(false);  // past his frame
  });
  it('reads a mirrored facing mirrored', () => {
    expect(heroPixelAt(ch, at(100, 'left'), 1, { x: 85, y: 80 }, sheet)).toBe(true);    // the arm, now on his left
    expect(heroPixelAt(ch, at(100, 'left'), 1, { x: 115, y: 80 }, sheet)).toBe(false);
  });
  it('says null while the sheet is not read, so the caller keeps the box', () => {
    expect(heroPixelAt(ch, at(100), 1, { x: 95, y: 80 }, () => null)).toBe(null);
  });
});

describe('drawnInFront and heroClaims: a thing beside or in front of him is its own', () => {
  const dish = { position: { x: 280, y: 533 } } as never;
  const sprite = (y: number, layer?: string) => ({ sprite: { file: 'x.png' }, position: { x: 0, y }, layer }) as never;
  it('a plain hotspot is the painting he stands over: never in front', () => {
    expect(drawnInFront(dish, 600, { x: 300, y: 550 })).toBe(false);
  });
  it('a sprite nearer the camera, or on the front layer, is in front; the floor layer never', () => {
    expect(drawnInFront(sprite(650), 600, { x: 0, y: 0 })).toBe(true);
    expect(drawnInFront(sprite(500), 600, { x: 0, y: 0 })).toBe(false);
    expect(drawnInFront(sprite(500, 'front'), 600, { x: 0, y: 0 })).toBe(true);
    expect(drawnInFront(sprite(700, 'floor'), 600, { x: 0, y: 0 })).toBe(false);
  });
  it('a foreground mask over him hides him there', () => {
    const fg = [{ polygon: [[0, 0], [100, 0], [100, 100], [0, 100]] as [number, number][] }];
    expect(drawnInFront(dish, 600, { x: 50, y: 50 }, fg)).toBe(true);
    expect(drawnInFront(dish, 600, { x: 150, y: 50 }, fg)).toBe(false);
    expect(drawnInFront(dish, 600, { x: 50, y: 50 }, [{ ...fg[0], baseline: 500 }])).toBe(false);   // he is nearer
  });
  it('he claims a click only on his pixels, his self lines answering, nothing drawn over him', () => {
    expect(heroClaims({ answers: true, inFront: false, pixel: true, box: true })).toBe(true);
    // the dish beside his legs: inside the old body box, off his pixels
    expect(heroClaims({ answers: true, inFront: false, pixel: false, box: true })).toBe(false);
    expect(heroClaims({ answers: true, inFront: true, pixel: true, box: true })).toBe(false);
    expect(heroClaims({ answers: false, inFront: false, pixel: true, box: true })).toBe(false);
    expect(heroClaims({ answers: true, inFront: false, pixel: null, box: true })).toBe(true);   // sheet not read yet
  });
});

describe('isPuzzleUse and heroWins with a thing behind (first-room panels round 3)', () => {
  const adv = {
    objects: [
      { id: 'nell', interactions: [{ verb: 'use_item', item: 'lighter', then: [{ type: 'message', text: 'Out of fuel.' }] }] },
      { id: 'cub', interactions: [{ verb: 'use_item', item: 'lighter', then: [{ type: 'message', text: 'Not here.' }] }] },
      { id: 'tinder', interactions: [{ verb: 'use_item', item: 'lighter', then: [{ type: 'set_flag', flag: 'lit' }] }] },
    ],
  } as unknown as Adventure;
  it('counts only a deed as a puzzle use', () => {
    expect(isPuzzleUse(adv.objects[1], 'lighter')).toBe(false);
    expect(isPuzzleUse(adv.objects[2], 'lighter')).toBe(true);
    expect(isPuzzleUse(adv.objects[2], 'machete')).toBe(false);
  });
  it('keeps the hero for his own item over a thing that only answers with a line', () => {
    expect(heroWins(adv, 'nell', 'lighter', 'cub')).toBe(true);
  });
  it('gives a puzzle target behind him the click', () => {
    expect(heroWins(adv, 'nell', 'lighter', 'tinder')).toBe(false);
  });
});

describe('selfPoolFor (the hover over bare floor on him)', () => {
  const base = { setting: { fallbacks: { self: { look: ['Me.'] } } }, items: [{ id: 'lighter', name: 'Lighter', fallback: ['Not there.'] }, { id: 'map', name: 'Map', fallback: ['Not on {object}.'] }] } as unknown as Adventure;
  it('names him for a verb his self pool answers', () => {
    expect(selfPoolFor(base, { fallbacks: undefined } as never, 'look', null)).toBe(true);
    expect(selfPoolFor(base, { fallbacks: undefined } as never, 'talk', null)).toBe(false);
  });
  it('names him for an item whose own lines a self click would say', () => {
    expect(selfPoolFor(base, undefined, 'look', 'lighter')).toBe(true);
    expect(selfPoolFor(base, undefined, 'look', 'map')).toBe(false);
  });
});
