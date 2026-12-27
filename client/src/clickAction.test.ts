import { describe, it, expect } from 'vitest';
import { CHOICE_ACTION, clickActionKey, emptyClickWalks, isNextLineClick, moveOnThing } from './clickAction';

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
    expect(isNextLineClick(self, space, true, true)).toBe(false);
    // and Look at himself twice while his line is said is "next line"
    expect(isNextLineClick(self, self, true, true)).toBe(true);
  });
});

describe('isNextLineClick', () => {
  it('only while the last action is still talking', () => {
    const a = clickActionKey({ objectId: 'cat', verb: 'talk' });
    expect(isNextLineClick(a, a, true, true)).toBe(true);
    expect(isNextLineClick(a, a, false, true)).toBe(false);
    expect(isNextLineClick('', '', true, true)).toBe(false);
  });
  it('never when no line is showing, though the action still has work to do (a reaction, a chain\'s beats)', () => {
    const a = clickActionKey({ objectId: 'preacher_yard', verb: 'talk' });
    expect(isNextLineClick(a, a, true, false)).toBe(false);
  });
  it('after a dialogue choice, Talk on the same person again is a new conversation (Blackmarsh round 24)', () => {
    // Talk to Preacher, pick "Tell me about the camera", then Talk again while his answer is still said
    const talk = clickActionKey({ objectId: 'preacher_yard', verb: 'talk' });
    expect(isNextLineClick(talk, CHOICE_ACTION, true, true)).toBe(false);
    expect(clickActionKey({ objectId: CHOICE_ACTION, verb: '' })).not.toBe(CHOICE_ACTION);
  });
});

describe('emptyClickWalks: a click on no thing (setting.floor_click)', () => {
  const on = { hasItem: false, walkable: true, onFloor: true, talking: false, onSelf: false };
  it('open floor walks under every verb', () => {
    for (const verb of ['look', 'move', 'hand', 'talk', 'auto']) expect(emptyClickWalks({ ...on, verb })).toBe(true);
  });
  it('off the floor only Move walks (snapped onto it, as before); the others say their empty line', () => {
    expect(emptyClickWalks({ ...on, verb: 'move', onFloor: false })).toBe(true);
    expect(emptyClickWalks({ ...on, verb: 'auto', onFloor: false })).toBe(true);
    for (const verb of ['look', 'hand', 'talk']) expect(emptyClickWalks({ ...on, verb, onFloor: false })).toBe(false);
  });
  it('never in a room with no floor, nor with an item in hand', () => {
    for (const verb of ['look', 'move', 'hand', 'talk']) {
      expect(emptyClickWalks({ ...on, verb, walkable: false })).toBe(false);
      expect(emptyClickWalks({ ...on, verb, hasItem: true })).toBe(false);
    }
  });
  it('while a line is being said a Look, Hand or Talk click skips the line; Move walks off, as it always has', () => {
    expect(emptyClickWalks({ ...on, verb: 'look', talking: true })).toBe(false);
    expect(emptyClickWalks({ ...on, verb: 'hand', talking: true })).toBe(false);
    expect(emptyClickWalks({ ...on, verb: 'move', talking: true })).toBe(true);
  });
  it('a click on the hero himself is his own line, not a walk', () => {
    expect(emptyClickWalks({ ...on, verb: 'look', onSelf: true })).toBe(false);
    expect(emptyClickWalks({ ...on, verb: 'talk', onSelf: true })).toBe(false);
  });
  it('floor_click "verb" keeps the older rule: only Move walks', () => {
    expect(emptyClickWalks({ ...on, verb: 'look', floorClick: 'verb' })).toBe(false);
    expect(emptyClickWalks({ ...on, verb: 'move', floorClick: 'verb' })).toBe(true);
    expect(emptyClickWalks({ ...on, verb: 'look', floorClick: 'walk' })).toBe(true);
  });
});

describe('moveOnThing: Move on a thing in a walking view', () => {
  it('a way out or a carried route walks to it and runs its Move', () => {
    expect(moveOnThing({ isExit: true, movesAlong: false, ownMove: true })).toBe('route');
    expect(moveOnThing({ isExit: false, movesAlong: true, ownMove: true })).toBe('route');
  });
  it('a thing with its own Move answer walks him over, then says it (the oil butt that won\'t shift)', () => {
    expect(moveOnThing({ isExit: false, movesAlong: false, ownMove: true })).toBe('answer');
  });
  it('anything else only walks to the clicked spot, silently, as before', () => {
    expect(moveOnThing({ isExit: false, movesAlong: false, ownMove: false })).toBe('walk');
  });
});
