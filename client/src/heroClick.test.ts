import { describe, expect, it } from 'vitest';
import { heroWins, selfAnswers } from './heroClick';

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
  });
});
