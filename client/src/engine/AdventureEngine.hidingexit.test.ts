import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const sprite = { file: 'sprites/x.png', frame_width: 10, frame_height: 10, frames: 1, frame_rate: 0, pass_through: true };
const obj = (id: string, interactions: unknown[], visible = true, extra: Record<string, unknown> = {}) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: visible, interactions, ...extra,
});

/** A cell: a bunk he lies in (a lying pose that declares how he gets out: sit, then stand), a crate he crouches
 *  behind (a pose with no way out declared), and a pose that lives in another room. */
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'exit-test', title: 'Exit' },
    setting: { initial_view: 'cell', sounds: { creak: 'audio/sfx/creak.mp3' } },
    flags: {}, items: [],
    views: [
      { id: 'cell', background_key: 'cell', objects: ['bunk', 'lying', 'sit', 'rise', 'no_sprite', 'crate', 'crouch'],
        character: { x: 500, y: 650, facing: 'down', sprite_set: 'idle' } },
      { id: 'yard', background_key: 'yard', objects: ['elsewhere'], character: { x: 500, y: 650, facing: 'down', sprite_set: 'idle' } },
    ],
    objects: [
      obj('bunk', [{ verb: 'hand', when: [], then: [{ type: 'start_hiding', object: 'lying', at: { x: 300, y: 610, facing: 'down' } }] }]),
      obj('lying', [], false, { sprite, exit_steps: [
        { object: 'sit', seconds: 1.2, sound: 'creak' }, { object: 'elsewhere', seconds: 1 }, { object: 'no_sprite', seconds: 1 },
        { object: 'rise', seconds: 0.4, sound: 'audio/sfx/rise.mp3' }] }),
      obj('sit', [], false, { sprite }), obj('rise', [], false, { sprite }), obj('no_sprite', [], false),
      obj('crate', [{ verb: 'hand', when: [], then: [{ type: 'start_hiding', object: 'crouch' }] }]),
      obj('crouch', [], false, { sprite }),
      obj('elsewhere', [], false, { sprite }),
    ],
  } as unknown as Adventure;
}

describe('object.exit_steps: how he gets out of a hiding pose', () => {
  it('gives the steps to show before a walk: sprite objects in this room, sounds resolved', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bunk', 'hand');
    const exit = e.getHidingExit();
    expect(exit?.steps.map((s) => [s.object.id, s.seconds, s.sound])).toEqual([
      ['sit', 1.2, 'audio/sfx/creak.mp3'],   // a setting.sounds key
      ['rise', 0.4, 'audio/sfx/rise.mp3'],   // a file path as is
    ]);
  });

  it('is presentation only: reading it changes nothing, and walking still ends the hiding at once', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bunk', 'hand');
    const before = JSON.stringify(e.snapshot());
    e.getHidingExit();
    expect(JSON.stringify(e.snapshot())).toBe(before);
    e.stopHiding();
    expect(e.isHiding()).toBe(false);
    expect(e.getVisibleObjects().some((o) => o.id === 'lying')).toBe(false);
    expect(e.getCharacterPlacement()).toMatchObject({ x: 300, y: 610 });   // he walks off from start_hiding's `at`
    expect(e.getHidingExit()).toBeNull();
  });

  it('is null when he is not hiding or the pose declares no way out', () => {
    const e = new AdventureEngine(adventure());
    expect(e.getHidingExit()).toBeNull();
    e.interact('crate', 'hand');
    expect(e.isHiding()).toBe(true);
    expect(e.getHidingExit()).toBeNull();
  });
});
