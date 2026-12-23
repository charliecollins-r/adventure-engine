import { describe, expect, it } from 'vitest';
import { HELD_CLICK_MS, heldClickTurn } from './heldClick';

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
