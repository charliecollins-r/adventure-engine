import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { cursorTagText, displayName, prettyId } from './labels';
import { cursorAction, RemoteCursors, suggestionText, type Thing } from './CoopLayer';

// What the Marguerite's ballroom filmed: "Leo · Use bartholomew" (the name lower-cased mid-sentence).
const objects: Record<string, { name?: string; name_in_line?: string }> = {
  bartholomew: { name: 'Bartholomew' },
  toy_chest: { name: 'Toy chest', name_in_line: 'the toy chest' },
  nameless_thing: {},
};
const items: Record<string, { name?: string; name_in_line?: string }> = { brass_spoon: { name: 'Brass Spoon' }, odd_bit: { name: '  ' } };
const thing = (id: string): Thing | null => (id in objects ? { name: displayName(id, objects[id]), smart: 'hand' } : null);
const itemName = (id: string) => displayName(id, items[id]);

describe('co-op labels name things as the hover name does, never by id', () => {
  it('a thing is its name as written', () => {
    expect(displayName('bartholomew', objects.bartholomew)).toBe('Bartholomew');
    expect(cursorAction({ verb: 'hand', obj: 'bartholomew' }, itemName, thing)).toBe('Use Bartholomew');
  });
  it("an author's name_in_line is kept", () => {
    expect(cursorAction({ verb: 'look', obj: 'toy_chest' }, itemName, thing)).toBe('Look at the toy chest');
  });
  it('an item is its item name', () => {
    expect(suggestionText({ k: 'click', verb: 'use_item', item: 'brass_spoon', obj: 'bartholomew' } as never, { itemName, thing }))
      .toBe('Use Brass Spoon on Bartholomew');
    expect(suggestionText({ k: 'examine', item: 'brass_spoon' } as never, { itemName, thing })).toBe('Look at Brass Spoon');
  });
  it('with no name, the id made readable', () => {
    expect(prettyId('bartholomew')).toBe('Bartholomew');
    expect(prettyId('toy_chest')).toBe('Toy chest');
    expect(prettyId('lamp-hook__2')).toBe('Lamp hook 2');
    expect(displayName('nameless_thing', objects.nameless_thing)).toBe('Nameless thing');
    expect(itemName('odd_bit')).toBe('Odd bit');
    expect(itemName('unknown_item')).toBe('Unknown item');
    expect(displayName('x_y', null)).toBe('X y');
  });
});

describe('one label at a time: a cursor tag and its own suggestion pill', () => {
  it('the tag drops the action while that player suggests', () => {
    expect(cursorTagText('Leo', 'Use Bartholomew', false)).toBe('Leo · Use Bartholomew');
    expect(cursorTagText('Leo', 'Use Bartholomew', true)).toBe('Leo');
    expect(cursorTagText('Leo', '', false)).toBe('Leo');
  });
  it('RemoteCursors shows the name alone for a suggesting slot, the action for the others', () => {
    const players = [{ id: 'a', name: 'Ann', slot: 0 }, { id: 'b', name: 'Leo', slot: 1 }, { id: 'c', name: 'Cy', slot: 2 }];
    const now = Date.now();
    const html = renderToStaticMarkup(createElement(RemoteCursors, {
      cursors: [{ slot: 1, x: 100, y: 100, verb: 'hand', obj: 'bartholomew', at: now }, { slot: 2, x: 300, y: 100, verb: 'hand', obj: 'bartholomew', at: now }],
      players, itemName, thing, suggesting: [1],
    }));
    expect(html).toMatch(/data-cursor-tag[^>]*>Leo</);
    expect(html).toContain('Cy · Use Bartholomew');
    expect(html).not.toContain('bartholomew<');
  });
});
