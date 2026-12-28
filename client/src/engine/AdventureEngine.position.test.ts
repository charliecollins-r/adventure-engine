import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

/** message.position: a line's subtitle can sit at the top of the picture. */
const obj = (id: string, interactions: unknown[]) => ({ id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true, interactions });
const make = () => new AdventureEngine({
  schema_version: '1.0', metadata: { id: 'pos', title: 'Pos' }, setting: { initial_view: 'attic' },
  flags: {}, items: [],
  views: [{ id: 'attic', name: 'Attic', background_key: 'attic', objects: ['crack', 'shelf', 'jar'] }],
  objects: [
    obj('crack', [
      { verb: 'hand', when: [], then: [{ type: 'message', text: 'Fishing!', position: 'top' }] },
      { verb: 'look', when: [], then: [{ type: 'message', text: 'Fishing!' }] },
    ]),
    obj('shelf', [
      { verb: 'hand', when: [], then: [{ type: 'message', text: 'A shelf.', about: ['shelf', 'crack'] }] },
      { verb: 'look', when: [], then: [{ type: 'message', text: 'A shelf.' }] },
    ]),
    obj('jar', [{ verb: 'look', when: [], then: [{ type: 'message', text: 'A jar.', about: 'jar' }] }]),
  ],
} as unknown as Adventure);

describe('message.position', () => {
  it('defaults to bottom and remembers top per line', () => {
    const e = make();
    e.interact('shelf', 'look');
    expect(e.getLinePosition('A shelf.')).toBe('bottom');
    e.interact('crack', 'hand');
    expect(e.getMessages()).toEqual(['Fishing!']);
    expect(e.getLinePosition('Fishing!')).toBe('top');
  });

  it('the same words shown without a position go back to the bottom', () => {
    const e = make();
    e.interact('crack', 'hand');
    e.interact('crack', 'look');
    expect(e.getLinePosition('Fishing!')).toBe('bottom');
  });
});

describe('message.about', () => {
  it('remembers the objects a line is about, and forgets them when the words come back without', () => {
    const e = make();
    e.interact('jar', 'look');
    expect(e.getLineAbout('A jar.')).toEqual(['jar']);
    e.interact('shelf', 'hand');
    expect(e.getLineAbout('A shelf.')).toEqual(['shelf', 'crack']);
    e.interact('shelf', 'look');
    expect(e.getLineAbout('A shelf.')).toEqual([]);
    expect(e.getLineAbout('never said')).toEqual([]);
  });
});
