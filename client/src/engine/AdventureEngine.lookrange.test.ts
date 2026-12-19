import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure, AdventureObject } from './types';
import { findPath, isOnFloor, lookDistance, lookStop } from './walkable';

// Look range (ADVENTURE_SCHEMA → Look range): a Look on something too far away walks him into range first.

const obj = (o: Partial<AdventureObject> & { id: string }): AdventureObject => ({
  name: o.id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 },
  visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true,
  interactions: [{ verb: 'look', when: [], then: [{ type: 'message', text: `It's the ${o.id}.` }] }], ...o,
});

function adventure(setting: Record<string, unknown> = {}, hall: Record<string, unknown> = {}): Adventure {
  return {
    schema_version: '1.0',
    metadata: { id: 'look-range-test', title: 'Look range test' },
    setting: { initial_view: 'hall', ...setting },
    flags: {},
    items: [],
    character: { frame_width: 100, frame_height: 200, scale: 0.5, sprite_sets: { idle: { file: 'i.png', columns: 1, rows: 1, frame_rate: 0 } } },
    views: [
      {
        id: 'hall', background_key: 'hall', objects: ['label', 'window', 'door', 'poster', 'note', 'dial'],
        character: { x: 100, y: 650, facing: 'right', sprite_set: 'idle' },
        walk_area: { floor: [[0, 500], [960, 500], [960, 720], [0, 720]] }, ...hall,
      },
      { id: 'closeup', background_key: 'c', objects: ['dial'], back_label: 'Hall' },
      { id: 'deep', background_key: 'd', objects: ['note'], character: { x: 100, y: 700, sprite_set: 'idle' },
        walk_area: { floor: [[0, 400], [960, 400], [960, 720], [0, 720]], depth_scale: { far_y: 400, far: 0.5, near_y: 720, near: 1 } } },
    ],
    objects: [
      // a small label on a crate at the far right: stand point (820, 650)
      obj({ id: 'label', position: { x: 800, y: 600 }, size: { width: 40, height: 50 }, look_range: 150 }),
      obj({ id: 'window', position: { x: 700, y: 100 }, size: { width: 200, height: 200 }, look_range: false }),
      obj({ id: 'door', position: { x: 900, y: 300 }, size: { width: 60, height: 200 },
        interactions: [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'closeup' }] }] }),
      obj({ id: 'poster', position: { x: 600, y: 300 }, size: { width: 60, height: 80 } }),
      obj({ id: 'note', position: { x: 880, y: 640 }, size: { width: 20, height: 20 }, walk_to: { x: 860, y: 690, facing: 'right' } }),
      obj({ id: 'dial', position: { x: 300, y: 300 }, size: { width: 20, height: 20 }, walk_to: false }),
    ],
  } as unknown as Adventure;
}

describe('look range', () => {
  it('walk-then-look: too far, he stops where he first comes within range on the way to the stand point', () => {
    const e = new AdventureEngine(adventure());
    expect(e.getLookRange('label')).toBe(150);
    const stop = e.getLookApproach('label')!;
    expect(stop).not.toBeNull();
    const area = e.getWalkArea()!;
    expect(isOnFloor(area, stop)).toBe(true);
    // on the straight line from (100,650) to (820,650), 150 short of the stand point, not all the way there
    expect(stop.x).toBeCloseTo(670, 0);
    expect(stop.y).toBeCloseTo(650, 0);
    expect(stop.facing).toBe('right');
    // he walks there (the player's walk), and now the look runs where he stands
    e.setCharacterPosition(stop);
    expect(e.getLookApproach('label')).toBeNull();
    e.interact('label', 'look');
    expect(e.getMessages().join(' ')).toContain('label');
  });

  it('already in range: the look runs at once', () => {
    const e = new AdventureEngine(adventure());
    e.setCharacterPosition({ x: 760, y: 680 });
    expect(e.getLookApproach('label')).toBeNull();
  });

  it('look_range: false is lookable from anywhere, even under a default', () => {
    const e = new AdventureEngine(adventure({ look_range: 100 }));
    expect(e.getLookRange('window')).toBeNull();
    expect(e.getLookApproach('window')).toBeNull();
  });

  it('the default: off unless setting.look_range or view.look_range opts in; the object, then the view win', () => {
    expect(new AdventureEngine(adventure()).getLookApproach('poster')).toBeNull();   // off by default
    const e = new AdventureEngine(adventure({ look_range: 200 }));
    expect(e.getLookRange('poster')).toBe(200);
    expect(e.getLookApproach('poster')).not.toBeNull();
    expect(e.getLookRange('label')).toBe(150);                                    // the object's own wins
    const v = new AdventureEngine(adventure({ look_range: 200 }, { look_range: 300 }));
    expect(v.getLookRange('poster')).toBe(300);                                   // the view's wins over the setting
    const off = new AdventureEngine(adventure({ look_range: 200 }, { look_range: false }));
    expect(off.getLookRange('poster')).toBeNull();                                // a view can turn it off
    expect(off.getLookRange('label')).toBe(150);                                  // but an object's own still holds
  });

  it('exempt: a non-walking view (a close-up), an exit, walk_to: false and a hero in hiding', () => {
    const e = new AdventureEngine(adventure({ look_range: 50 }));
    expect(e.getLookRange('door')).toBeNull();          // exits never need it
    expect(e.getLookRange('dial')).toBeNull();          // walk_to: false
    e.interact('door', 'move');
    expect(e.getCurrentView().id).toBe('closeup');
    expect(e.getWalkArea()).toBeNull();
    expect(e.getLookRange('dial')).toBeNull();          // a close-up never walks
    const h = new AdventureEngine(adventure({ look_range: 50 }));
    (h as unknown as { _isHiding: boolean })._isHiding = true;
    expect(h.getLookApproach('poster')).toBeNull();      // walking would bring him out of hiding
  });

  it('a Talk out of range gets him out of hiding first, unless the person answers in_place', () => {
    const talky = (inPlace: boolean) => {
      const s = adventure({ talk_range: 60 });
      const poster = s.objects.find((o) => o.id === 'poster')!;
      poster.interactions.push({ verb: 'talk', when: [], then: [{ type: 'message', text: 'Hi.' }], ...(inPlace ? { in_place: true } : {}) } as never);
      const e = new AdventureEngine(s);
      (e as unknown as { _isHiding: boolean })._isHiding = true;
      return e;
    };
    expect(talky(false).getTalkApproach('poster')).not.toBeNull();   // across the room: he gets up and walks over
    expect(talky(false).getLookApproach('poster')).toBeNull();       // a Look is still said from where he lies
    expect(talky(true).getTalkApproach('poster')).toBeNull();        // in_place: answered from the hiding place
  });

  it('cancellation: a look planned mid-walk starts from where he is drawn, and a new click replaces it', () => {
    const e = new AdventureEngine(adventure());
    const first = e.getLookApproach('label')!;
    // halfway there he is clicked onto the note: the plan starts from his drawn spot, not his last standing place
    const mid = { x: 400, y: 650 };
    const again = e.getLookApproach('label', mid)!;
    expect(again.x).toBeCloseTo(first.x, 0);
    // from a spot already in range, nothing to walk: the player stops him and looks at once
    expect(e.getLookApproach('label', { x: 700, y: 650 })).toBeNull();
    // the engine's own state is untouched by planning: he still stands at his placement
    expect(e.getCharacterPlacement()).toMatchObject({ x: 100, y: 650 });
  });

  it('depth: a far part of a depth_scale room counts each step at full size', () => {
    const e = new AdventureEngine(adventure({ look_range: 120 }));
    e.navigateToView('deep');
    const area = e.getWalkArea()!;
    // 100 units apart at the back (scale 0.5) are 200 units at full size; at the front (scale 1) just 100
    expect(lookDistance(area, { x: 100, y: 400 }, { x: 200, y: 400 })).toBeCloseTo(200, 5);
    expect(lookDistance(area, { x: 100, y: 720 }, { x: 200, y: 720 })).toBeCloseTo(100, 5);
    const stand = { x: 860, y: 690 };
    const stop = lookStop(area, findPath(area, { x: 100, y: 700 }, stand), stand, 120);
    expect(lookDistance(area, stop, stand)).toBeCloseTo(120, 0);
  });

  it('a stand point out of reach: he walks as near as he can and looks from there', () => {
    const area = { floor: [[0, 500], [400, 500], [400, 720], [0, 720]] as [number, number][] };
    const stop = lookStop(area, findPath(area, { x: 50, y: 600 }, { x: 900, y: 600 }), { x: 900, y: 600 }, 100);
    expect(stop.x).toBeCloseTo(400, 0);
  });
});
