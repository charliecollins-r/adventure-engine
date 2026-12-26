import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

// character.talk_facing "camera" and character.walk_in: a line of his said as he comes through a door turns him to us,
// and the walk-in he is drawn on ends facing that way, not on its route's own facing (Follow the Water polish round 5:
// arriving at the Old Reservoir he finished an 8 s line side-on with his mouth still).
function adventure(talk_facing?: 'camera' | 'side'): Adventure {
  const floor = [[100, 450], [860, 450], [860, 700], [100, 700]];
  return {
    schema_version: '1.0', metadata: { id: 'walkin-turn', title: 'Walk-in turn' }, setting: { initial_view: 'path' },
    character: { name: 'Nell', walk_in: 140, ...(talk_facing ? { talk_facing } : {}), sprite_sets: {
      idle: { file: 'i.png', columns: 1, rows: 3, directions: ['down', 'right', 'up'], talk: 'talk' },
      talk: { file: 't.png', columns: 4, rows: 1, directions: ['down'] },
    } },
    flags: {}, items: [],
    views: [
      { id: 'path', background_key: 'path', objects: ['east'], character: { x: 480, y: 600, facing: 'right', sprite_set: 'idle' }, walk_area: { floor } },
      { id: 'pond', background_key: 'pond', objects: [], character: { x: 480, y: 600, facing: 'right', sprite_set: 'idle' }, walk_area: { floor } },
    ],
    objects: [{
      id: 'east', name: 'east', description: '', position: { x: 900, y: 400 }, size: { width: 60, height: 300 }, visual: { color: '', label: '' },
      initial_state: 'default', initially_visible: true,
      interactions: [{ verb: 'move', when: [], then: [
        { type: 'set_view', view: 'pond', at: { x: 150, y: 600 } },
        { type: 'message', text: "That pond's too still." },
      ] }],
    }],
  } as unknown as Adventure;
}

describe('a line said on a walk-in turns the walk-in\'s end', () => {
  it('"camera": the walk-in ends facing us when his own line turned him', () => {
    const e = new AdventureEngine(adventure('camera'));
    e.interact('east', 'move');
    expect(e.getCharacterPlacement()?.facing).toBe('down');
    const walk = e.takeWalkIn();
    expect(walk).not.toBeNull();
    expect(walk!.end.facing).toBe('down');
  });
  it('without talk_facing the walk-in keeps its route\'s facing', () => {
    const e = new AdventureEngine(adventure());
    e.interact('east', 'move');
    const walk = e.takeWalkIn();
    expect(walk!.end.facing).toBe('right');
  });
});
