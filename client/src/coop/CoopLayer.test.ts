import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { cursorAction, REMOTE_CURSOR_OPACITY, RemoteCursors, SuggestionMarks, type Thing } from './CoopLayer';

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

describe("how other players' cursors and suggestions are drawn", () => {
  const players = [{ id: 'a', name: 'Ann', slot: 0 }, { id: 'b', name: 'Bo', slot: 1 }];
  it('a cursor is drawn at half strength, keeping its outline and shadow', () => {
    const html = renderToStaticMarkup(createElement(RemoteCursors, { cursors: [{ slot: 1, x: 100, y: 100, verb: 'look', at: Date.now() }], players, itemName: (id: string) => id }));
    expect(REMOTE_CURSOR_OPACITY).toBe(0.5);
    expect(html).toMatch(/data-coop-cursor="1"[^>]*opacity:0\.5/);
    expect(html).toContain('drop-shadow');
  });
  it('a suggestion pin stays solid', () => {
    const html = renderToStaticMarkup(createElement(SuggestionMarks, { suggestions: [{ id: 1, by: 1, cmd: { k: 'click', obj: 'door', verb: 'hand' }, x: 100, y: 100, text: 'Use door', at: Date.now() }],
      players, canTake: true, onTake: () => {}, onDismiss: () => {} }));
    expect(html).toContain('data-coop-suggestion="1"');
    expect(html).not.toMatch(/data-coop-suggestion="1"[^>]*opacity/);
  });
});
