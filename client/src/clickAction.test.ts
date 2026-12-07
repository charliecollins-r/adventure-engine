import { describe, it, expect } from 'vitest';
import { clickActionKey, isNextLineClick } from './clickAction';

describe('clickActionKey: what counts as the same click (Skipping talk)', () => {
  it('the same thing, verb and item is the same click', () => {
    expect(clickActionKey({ objectId: 'sw_space', verb: 'look' })).toBe(clickActionKey({ objectId: 'sw_space', verb: 'look' }));
  });
  it('another verb or another item is a new action', () => {
    const look = clickActionKey({ objectId: 'door', verb: 'look' });
    expect(clickActionKey({ objectId: 'door', verb: 'hand' })).not.toBe(look);
    expect(clickActionKey({ objectId: 'door', verb: 'use_item', itemId: 'key' })).not.toBe(clickActionKey({ objectId: 'door', verb: 'use_item', itemId: 'card' }));
  });
  it('a click on the hero is not the hotspot behind him: Look at himself after a Look at open space is a new action', () => {
    const space = clickActionKey({ objectId: 'sw_space', verb: 'look' });
    const self = clickActionKey({ objectId: 'sw_space', verb: 'look', onSelf: true });
    expect(self).not.toBe(space);
    expect(isNextLineClick(self, space, true)).toBe(false);
    // and Look at himself twice while his line is said is "next line"
    expect(isNextLineClick(self, self, true)).toBe(true);
  });
});

describe('isNextLineClick', () => {
  it('only while the last action is still talking', () => {
    const a = clickActionKey({ objectId: 'cat', verb: 'talk' });
    expect(isNextLineClick(a, a, true)).toBe(true);
    expect(isNextLineClick(a, a, false)).toBe(false);
    expect(isNextLineClick('', '', true)).toBe(false);
  });
});
