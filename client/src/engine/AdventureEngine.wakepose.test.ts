import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const door = (id: string, to: string) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions: [{ verb: 'move', when: [], then: [{ type: 'set_view', view: to }] }],
});
const adventure = () => ({
  schema_version: '1.0', metadata: { id: 'wake', title: 'Wake' }, setting: { initial_view: 'hold' }, flags: {}, items: [],
  views: [{ id: 'hold', background_key: 'h', objects: ['out'], character: { x: 100, y: 600 } },
    { id: 'hall', background_key: 'g', objects: [], character: { x: 200, y: 600 } }],
  objects: [door('out', 'hall')],
}) as unknown as Adventure;

describe('the wake-up pose belongs to the room he woke in', () => {
  it('a set_view drops the standup override (he stands in the next room)', () => {
    const e = new AdventureEngine(adventure());
    e.setCharacterOverride({ sprite_set: 'standup', frame: 0 });
    e.interact('out', 'move');
    expect(e.getCharacterPlacement()?.sprite_set).not.toBe('standup');
  });
  it('a jump (navigateToView) does too, and other overrides survive', () => {
    const e = new AdventureEngine(adventure());
    e.setCharacterOverride({ sprite_set: 'standup', frame: 0, facing: 'left' });
    e.navigateToView('hall');
    expect(e.getCharacterPlacement()?.sprite_set).not.toBe('standup');
    expect(e.getCharacterPlacement()?.facing).toBe('left');
    e.setCharacterOverride({ sprite_set: 'idle_helmet' });
    e.navigateToView('hold');
    expect(e.getCharacterPlacement()?.sprite_set).toBe('idle_helmet');
  });
});
