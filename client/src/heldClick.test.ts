import { describe, expect, it } from 'vitest';
import { HELD_CLICK_MS, STAGED_CLICK_MS, heldClickTurn, heroClickIsEmpty, holdsForMoment, lockedLineHoldsClick, momentHoldsClick, thingClickIsEmpty } from './heldClick';

const held = { objectId: 'machete_tin', verb: 'hand', viewId: 'crash', at: 1000 };
const now = { viewId: 'crash', gameOver: false, inputLocked: false, overlay: false, coop: false, walking: 'none' as const, ms: 2000 };

describe('a click held through a scripted walk', () => {
  it('plays when the walk ends in the same room at rest', () => {
    expect(heldClickTurn(held, now)).toBe('run');
  });
  it('waits out a locked line or another scripted walk', () => {
    expect(heldClickTurn(held, { ...now, inputLocked: true })).toBe('wait');
    expect(heldClickTurn(held, { ...now, walking: 'scripted' })).toBe('wait');
  });
  it('is let go when nothing was held, in another room, after the end or in a shared game', () => {
    expect(heldClickTurn(null, now)).toBe('drop');
    expect(heldClickTurn(undefined, now)).toBe('drop');
    expect(heldClickTurn(held, { ...now, viewId: 'creek' })).toBe('drop');
    expect(heldClickTurn(held, { ...now, gameOver: true })).toBe('drop');
    expect(heldClickTurn(held, { ...now, coop: true })).toBe('drop');
  });
  it('is let go behind a dialogue or puzzle, a walk of the player\'s own, or after waiting too long', () => {
    expect(heldClickTurn(held, { ...now, overlay: true })).toBe('drop');
    expect(heldClickTurn(held, { ...now, walking: 'player' })).toBe('drop');
    expect(heldClickTurn(held, { ...now, inputLocked: true, ms: held.at + HELD_CLICK_MS + 1 })).toBe('drop');
  });
});

describe('a click held through a staged moment (an opening said sitting down)', () => {
  const staged = { ...held, staged: true };
  it('waits while the moment plays (its beats, its pose, its walk), then plays', () => {
    expect(heldClickTurn(staged, { ...now, staged: true })).toBe('wait');
    expect(heldClickTurn(staged, now)).toBe('run');
  });
  it("an opening's click also waits for the opening's unlocked closing line (Tilly's round 4: \"Think!\" was cut off)", () => {
    const opening = { ...staged, opening: true };
    expect(heldClickTurn(opening, { ...now, talking: true })).toBe('wait');
    expect(heldClickTurn(opening, now)).toBe('run');
    // a staged click mid-game (a climax) doesn't wait for a line said after its moment
    expect(heldClickTurn(staged, { ...now, talking: true })).toBe('run');
    expect(heldClickTurn(opening, { ...now, talking: true, ms: held.at + STAGED_CLICK_MS + 1 })).toBe('drop');
  });
  it('a walk\'s held click does not wait for staging, a staged one waits longer', () => {
    expect(heldClickTurn(held, { ...now, staged: true })).toBe('run');
    expect(heldClickTurn(staged, { ...now, staged: true, ms: held.at + HELD_CLICK_MS + 1 })).toBe('wait');
    expect(heldClickTurn(staged, { ...now, staged: true, ms: held.at + STAGED_CLICK_MS + 1 })).toBe('drop');
  });
  it('holds every click while the moment plays, a Look or Talk answered where he is too, never in a shared game', () => {
    const base = { locked: true, coop: false, verb: 'hand', movesHero: true };
    expect(holdsForMoment(base)).toBe(true);
    expect(holdsForMoment({ ...base, verb: 'move' })).toBe(true);
    expect(holdsForMoment({ ...base, verb: 'use_item', movesHero: false })).toBe(true);
    // round 22: an early Look answered in place used to be said before the opening's own first line
    expect(holdsForMoment({ ...base, verb: 'look', movesHero: false })).toBe(true);
    expect(holdsForMoment({ ...base, verb: 'talk', movesHero: false })).toBe(true);
    expect(holdsForMoment({ ...base, verb: 'look', movesHero: true })).toBe(true);
    expect(holdsForMoment({ ...base, locked: false })).toBe(false);
    expect(holdsForMoment({ ...base, coop: true })).toBe(false);
  });
});

describe('a click on no thing during a staged moment (the floor, the water, the hero, a hint)', () => {
  it('only skips the line while the moment plays, never in a shared game', () => {
    // the Marguerite's round 17: a click on the water answered "Water, and the light moving in it." over the climax
    expect(momentHoldsClick({ locked: true, coop: false })).toBe(true);
    expect(momentHoldsClick({ locked: false, coop: false })).toBe(false);
    expect(momentHoldsClick({ locked: true, coop: true })).toBe(false);
  });
});

describe('a click on the hero himself during a staged moment or a scripted walk', () => {
  it('is an empty click: never held, never replayed; outside a moment it is a click like any other', () => {
    // the Marguerite's round 18: a real mouse click on Ida over the climax was held, and her own Look said over
    // "Teo, I'm coming up." as the moment ended
    const base = { objectId: 'ida', heroObject: 'ida', locked: true, coop: false };
    expect(heroClickIsEmpty(base)).toBe(true);
    expect(heroClickIsEmpty({ ...base, locked: false, walkLocked: true })).toBe(true);
    expect(heroClickIsEmpty({ ...base, locked: false })).toBe(false);
    expect(heroClickIsEmpty({ ...base, objectId: 'hull' })).toBe(false);     // a thing is still held (holdsForMoment)
    expect(heroClickIsEmpty({ ...base, heroObject: undefined })).toBe(false);
    expect(heroClickIsEmpty({ ...base, coop: true })).toBe(false);
  });
});

// round 19: real clicks on the stern hull through the climax were held and its Look said after "Teo, I'm coming up."
describe('thingClickIsEmpty', () => {
  const base = { locked: true, coop: false, exit: false, opening: false };
  it('a thing clicked mid-moment only skips the line (never held, never answered after)', () => {
    expect(thingClickIsEmpty(base)).toBe(true);
  });
  it('a way out is still held and taken once the moment ends', () => {
    expect(thingClickIsEmpty({ ...base, exit: true })).toBe(false);
  });
  it("the opening still holds a thing's click and answers it after (Follow the Water's round 22: the tin)", () => {
    expect(thingClickIsEmpty({ ...base, opening: true })).toBe(false);
  });
  it('not outside a moment, never in a shared game', () => {
    expect(thingClickIsEmpty({ ...base, locked: false })).toBe(false);
    expect(thingClickIsEmpty({ ...base, coop: true })).toBe(false);
  });
});

describe('lockedLineHoldsClick', () => {
  // Tilly's round 3 (Dec 28 2026): a click on the shelf while a lock_input line of the opening was said skipped the line
  // and was lost; in the opening it is held as well, and played once the staged moment is over
  it('holds a click on a thing in the opening', () => {
    expect(lockedLineHoldsClick({ objectId: 'toy_shelf', heroObject: null, opening: true, coop: false })).toBe(true);
  });
  it('only skips the line once the player has acted (a locked line mid-game)', () => {
    expect(lockedLineHoldsClick({ objectId: 'toy_shelf', heroObject: null, opening: false, coop: false })).toBe(false);
  });
  it('never holds a click on nothing or on the hero himself', () => {
    expect(lockedLineHoldsClick({ objectId: null, opening: true, coop: false })).toBe(false);
    expect(lockedLineHoldsClick({ objectId: 'nell', heroObject: 'nell', opening: true, coop: false })).toBe(false);
  });
  it('never in a shared game: the host orders the clicks', () => {
    expect(lockedLineHoldsClick({ objectId: 'toy_shelf', opening: true, coop: true })).toBe(false);
  });
});
