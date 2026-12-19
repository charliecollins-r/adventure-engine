import { describe, it, expect } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import { shouldCelebrate } from '../components/EndScreen';
import type { Adventure } from './types';

function adventure(): Adventure {
  return {
    metadata: { id: 't', title: 'T' },
    setting: {},
    views: [{ id: 'room', name: 'Room', background: 'room', objects: [] }],
    objects: [], items: [], phases: [],
  } as unknown as Adventure;
}

describe('game_over celebrate (end-screen confetti)', () => {
  it('a win celebrates by default, a loss does not', () => {
    const e = new AdventureEngine(adventure());
    e.runEffects([{ type: 'game_over', result: 'win', reason: 'Home!', image: 'closeups/home.webp' }]);
    const r = e.getGameOverResult()!;
    expect(r.celebrate).toBeUndefined();
    expect(r.image).toBe('closeups/home.webp');
    expect(shouldCelebrate(r)).toBe(true);
    expect(shouldCelebrate({ won: false })).toBe(false);
  });
  it('celebrate: false turns it off for a win; true turns it on for a (joke) loss', () => {
    const e = new AdventureEngine(adventure());
    e.runEffects([{ type: 'game_over', result: 'win', reason: 'Quietly home.', celebrate: false }]);
    expect(shouldCelebrate(e.getGameOverResult()!)).toBe(false);
    const f = new AdventureEngine(adventure());
    f.runEffects([{ type: 'game_over', result: 'lose', reason: 'Raisin-ache!', celebrate: true }]);
    expect(shouldCelebrate(f.getGameOverResult()!)).toBe(true);
  });
});
