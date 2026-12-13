import { describe, expect, it } from 'vitest';
import { cursorAction, type Thing } from './CoopLayer';

const names: Record<string, string> = { magnet: 'magnet', key: 'brass key' };
const things: Record<string, Thing> = { chest: { name: 'toy chest', smart: 'hand' }, door: { name: 'round door', smart: 'move' }, window: { name: 'round window', smart: 'look' } };
const act = (c: { verb: string; item?: string; obj?: string }) => cursorAction(c, (id) => names[id] ?? id, (id) => things[id] ?? null);

describe('what another player\'s cursor says they are about to do', () => {
  it('names the verb and the thing under it', () => {
    expect(act({ verb: 'look', obj: 'chest' })).toBe('Look at toy chest');
    expect(act({ verb: 'hand', obj: 'chest' })).toBe('Use toy chest');
    expect(act({ verb: 'talk', obj: 'chest' })).toBe('Talk to toy chest');
    expect(act({ verb: 'move', obj: 'door' })).toBe('Go to round door');
  });
  it('a held item is used on the thing', () => {
    expect(act({ verb: 'hand', item: 'magnet', obj: 'chest' })).toBe('Use magnet on toy chest');
    expect(act({ verb: 'look', item: 'key' })).toBe('Use brass key');
  });
  it('over nothing, just the verb (simple verbs: nothing)', () => {
    expect(act({ verb: 'look' })).toBe('Look');
    expect(act({ verb: 'auto' })).toBe('');
  });
  it('simple verbs say what the one smart click does there', () => {
    expect(act({ verb: 'auto', obj: 'door' })).toBe('Go to round door');
    expect(act({ verb: 'auto', obj: 'chest' })).toBe('Use toy chest');
    expect(act({ verb: 'auto', obj: 'window' })).toBe('Look at round window');
  });
  it('a thing this player can\'t see (gone on this screen) is left unnamed', () => {
    expect(act({ verb: 'look', obj: 'ghost' })).toBe('Look');
  });
});
