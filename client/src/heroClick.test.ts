import { describe, expect, it } from 'vitest';
import { heroWins } from './heroClick';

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
