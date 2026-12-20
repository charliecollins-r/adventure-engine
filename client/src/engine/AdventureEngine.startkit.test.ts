import { describe, it, expect } from 'vitest';
import { AdventureEngine } from './AdventureEngine';

const adv = {
  metadata: { title: 'Kit' },
  setting: { start_view: 'a' },
  views: [{ id: 'a', name: 'A', background_file: 'a.png', objects: [] }],
  objects: [],
  items: [{ id: 'lighter', name: 'Lighter', description: 'A lighter.' }],
  phases: [{ id: 'p1', on_enter: [{ type: 'add_item', item: 'lighter' }] }],
} as never;

describe('isGameBegun', () => {
  it('is false until beginGame, and the first phase hands over its kit as it turns true', () => {
    const e = new AdventureEngine(adv, { begin: false });   // held back while an opening plays, as the player does
    expect(e.isGameBegun()).toBe(false);
    expect(e.getInventory().length).toBe(0);
    e.beginGame();
    expect(e.isGameBegun()).toBe(true);
    expect(e.getInventory().map((i) => i.id)).toEqual(['lighter']);
  });
});
