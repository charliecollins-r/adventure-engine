import { describe, expect, it } from 'vitest';
import { AdventureEngine } from '../engine/AdventureEngine';
import type { Adventure } from '../engine/types';
import type { Cmd } from './protocol';
import { snapshotFits, dialogueKey, validateCmd } from './validate';

const obj = (id: string, interactions: unknown[], extra: Record<string, unknown> = {}) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions, ...extra,
});
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'coop-validate', title: 'Validate' },
    setting: { initial_view: 'room', actions: [{ id: 'crawl', label: 'Crawl', when: [{ type: 'flag_is', flag: 'in_vent' }], effects: [] }] },
    character: { frame_width: 100, frame_height: 200, sprite_sets: { idle: { file: 'i.png', columns: 1, rows: 1 } } },
    flags: {}, items: [{ id: 'key', name: 'Key', description: '' }, { id: 'rope', name: 'Rope', description: '' }, { id: 'hook', name: 'Hook', description: '' }],
    views: [
      { id: 'room', background_key: 'room', objects: ['door', 'safe', 'npc', 'box', 'gift', 'vent', 'photo'], character: { x: 100, y: 600 }, walk_area: { floor: [[0, 500], [960, 500], [960, 720], [0, 720]] } },
      { id: 'hall', background_key: 'hall', objects: ['lamp'] },
    ],
    puzzle_widgets: [{ id: 'lock', widget_type: 'keypad', config: { keys: ['1', '2'], solution: '12' }, on_solve: [] }],
    objects: [
      obj('door', [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'hall' }] }]),
      obj('safe', [{ verb: 'look', when: [], then: [{ type: 'message', text: 'A safe.' }] }], { initially_visible: false }),
      obj('npc', [{ verb: 'talk', when: [], then: [{ type: 'show_dialogue', prompt: 'Yes?', choices: [{ label: 'Hi.', then: [] }, { label: 'Bye.', then: [] }] }] }]),
      obj('box', [{ verb: 'hand', when: [], then: [{ type: 'open_widget', widget: 'lock' }] }]),
      obj('gift', [{ verb: 'hand', when: [], then: [{ type: 'add_item', item: 'key' }, { type: 'add_item', item: 'rope' }] }]),
      obj('vent', [{ verb: 'move', when: [], then: [{ type: 'set_flag', flag: 'in_vent', value: 'true' }] }]),
      obj('lamp', [{ verb: 'look', when: [], then: [{ type: 'game_over', result: 'lose', reason: 'Zap.' }] }]),
      obj('photo', [{ verb: 'look', when: [], then: [{ type: 'show_closeup', image: 'photo.png' }] }]),
    ],
  } as unknown as Adventure;
}
const ok = (e: AdventureEngine, c: Cmd) => validateCmd(e, c);

describe('validateCmd against a real engine', () => {
  it('accepts a click on a visible object in the room', () => {
    const e = new AdventureEngine(adventure());
    expect(ok(e, { k: 'click', obj: 'door', verb: 'move' })).toBe(true);
    expect(ok(e, { k: 'click', obj: 'npc', verb: 'look', x: 5, y: 5 })).toBe(true);
  });

  it('refuses clicks and walks in the picture while it is faded to black; the rest still plays', () => {
    const e = new AdventureEngine(adventure());
    const dark = { dark: true };
    expect(validateCmd(e, { k: 'click', obj: 'door', verb: 'move' }, dark)).toBe(false);
    expect(validateCmd(e, { k: 'walk', x: 400, y: 600 }, dark)).toBe(false);
    expect(validateCmd(e, { k: 'skip' }, dark)).toBe(true);
    expect(validateCmd(e, { k: 'click', obj: 'door', verb: 'move' }, { dark: false })).toBe(true);
  });

  it('refuses clicks and walks in the room while a close-up covers it: a click there closes the close-up', () => {
    // the co-op route clicked the yard's pines through the cell window's close-up, and the signal never went
    const e = new AdventureEngine(adventure());
    e.interact('photo', 'look');
    expect(e.getCloseupImage()).toBeTruthy();
    expect(ok(e, { k: 'click', obj: 'door', verb: 'move' })).toBe(false);
    expect(ok(e, { k: 'walk', x: 400, y: 600 })).toBe(false);
    expect(ok(e, { k: 'closeup' })).toBe(true);
    e.dismissCloseup();
    expect(ok(e, { k: 'click', obj: 'door', verb: 'move' })).toBe(true);
  });

  it('refuses a hidden object, one in another room, and one that does not exist', () => {
    const e = new AdventureEngine(adventure());
    expect(ok(e, { k: 'click', obj: 'safe', verb: 'look' })).toBe(false);
    expect(ok(e, { k: 'click', obj: 'lamp', verb: 'look' })).toBe(false);
    expect(ok(e, { k: 'click', obj: 'nothing', verb: 'look' })).toBe(false);
  });

  it('refuses an item the host does not hold', () => {
    const e = new AdventureEngine(adventure());
    expect(ok(e, { k: 'click', obj: 'door', verb: 'use_item', item: 'key' })).toBe(false);
    expect(ok(e, { k: 'examine', item: 'key' })).toBe(false);
    expect(ok(e, { k: 'combine', a: 'key', b: 'rope' })).toBe(false);
    e.interact('gift', 'hand');
    expect(ok(e, { k: 'click', obj: 'door', verb: 'use_item', item: 'key' })).toBe(true);
    expect(ok(e, { k: 'examine', item: 'key' })).toBe(true);
    expect(ok(e, { k: 'combine', a: 'key', b: 'rope' })).toBe(true);
    expect(ok(e, { k: 'combine', a: 'key', b: 'hook' })).toBe(false);
    expect(ok(e, { k: 'click', obj: 'door', verb: 'use_item', item: 'hook' })).toBe(false);
  });

  it('refuses a dialogue choice when none is open or the index is out of range', () => {
    const e = new AdventureEngine(adventure());
    expect(ok(e, { k: 'choose', i: 0 })).toBe(false);
    e.interact('npc', 'talk');
    expect(ok(e, { k: 'choose', i: 0 })).toBe(true);
    expect(ok(e, { k: 'choose', i: 1 })).toBe(true);
    expect(ok(e, { k: 'choose', i: 2 })).toBe(false);
    expect(ok(e, { k: 'choose', i: 63 })).toBe(false);
  });

  it('refuses an answer meant for another question (a late one, or a suggestion taken after the talk moved on)', () => {
    const e = new AdventureEngine(adventure());
    expect(dialogueKey(e)).toBeNull();
    e.interact('npc', 'talk');
    const q = dialogueKey(e)!;
    expect(q).toMatch(/^[0-9a-z]{1,16}$/);
    expect(ok(e, { k: 'choose', i: 0, q })).toBe(true);
    expect(ok(e, { k: 'choose', i: 0, q: 'otherquestion' })).toBe(false);
  });

  it('refuses back with no history, accepts it after a room change', () => {
    const e = new AdventureEngine(adventure());
    expect(ok(e, { k: 'back' })).toBe(false);
    e.interact('door', 'move');
    expect(e.getCurrentView().id).toBe('hall');
    expect(ok(e, { k: 'back' })).toBe(true);
  });

  it('allows a walk only where there is a floor', () => {
    const e = new AdventureEngine(adventure());
    expect(ok(e, { k: 'walk', x: 100, y: 600 })).toBe(true);
    e.interact('door', 'move');
    expect(ok(e, { k: 'walk', x: 100, y: 600 })).toBe(false);
  });

  it('allows widget keys only while a widget is open, and rhythm only on a rhythm widget', () => {
    const e = new AdventureEngine(adventure());
    for (const c of [{ k: 'wkey' }, { k: 'wsubmit', entry: ['1'] }, { k: 'wclose' }] as Cmd[]) expect(ok(e, c)).toBe(false);
    e.interact('box', 'hand');
    for (const c of [{ k: 'wkey' }, { k: 'wsubmit', entry: ['1'] }, { k: 'wclose' }] as Cmd[]) expect(ok(e, c)).toBe(true);
    expect(ok(e, { k: 'rhythm', solved: true })).toBe(false);
  });

  it('the shared keypad: a key must be one of the open keypad\'s keys; Clear only while it is open', () => {
    const e = new AdventureEngine(adventure());
    expect(ok(e, { k: 'wkey', i: 0 })).toBe(false);
    expect(ok(e, { k: 'wclear' })).toBe(false);
    e.interact('box', 'hand');
    expect(ok(e, { k: 'wkey', i: 0 })).toBe(true);
    expect(ok(e, { k: 'wkey', i: 1 })).toBe(true);
    expect(ok(e, { k: 'wkey', i: 2 })).toBe(false);   // the lock has two keys
    expect(ok(e, { k: 'wclear' })).toBe(true);
  });

  it('allows an action button only while it is offered', () => {
    const e = new AdventureEngine(adventure());
    expect(ok(e, { k: 'action', id: 'crawl' })).toBe(false);
    e.interact('vent', 'move');
    expect(ok(e, { k: 'action', id: 'crawl' })).toBe(true);
    expect(ok(e, { k: 'action', id: 'fly' })).toBe(false);
  });

  it('after the end only a skip is allowed', () => {
    const e = new AdventureEngine(adventure());
    e.interact('door', 'move');
    e.interact('lamp', 'look');
    expect(e.isGameOver()).toBe(true);
    expect(ok(e, { k: 'click', obj: 'lamp', verb: 'look' })).toBe(false);
    expect(ok(e, { k: 'back' })).toBe(false);
    expect(ok(e, { k: 'closeup' })).toBe(false);
    expect(ok(e, { k: 'skip' })).toBe(true);
  });
});

describe('snapshotFits', () => {
  it("accepts a real engine's snapshot, also mid-game", () => {
    const e = new AdventureEngine(adventure());
    expect(snapshotFits(adventure(), e.snapshot())).toBe(true);
    e.interact('gift', 'hand'); e.interact('door', 'move');
    expect(snapshotFits(adventure(), JSON.parse(JSON.stringify(e.snapshot())))).toBe(true);
  });

  it('rejects a snapshot naming an unknown room or item', () => {
    const e = new AdventureEngine(adventure());
    const good = () => JSON.parse(JSON.stringify(e.snapshot()));
    expect(snapshotFits(adventure(), { ...good(), view: 'dungeon' })).toBe(false);
    expect(snapshotFits(adventure(), { ...good(), viewHistory: ['room', 'dungeon'] })).toBe(false);
    expect(snapshotFits(adventure(), { ...good(), inventory: ['key', 'master_sword'] })).toBe(false);
  });

  it('rejects wrong shapes', () => {
    const e = new AdventureEngine(adventure());
    const good = () => JSON.parse(JSON.stringify(e.snapshot()));
    for (const bad of [null, 'x', [], 42]) expect(snapshotFits(adventure(), bad)).toBe(false);
    expect(snapshotFits(adventure(), { ...good(), inventory: 'key' })).toBe(false);
    expect(snapshotFits(adventure(), { ...good(), inventory: [7] })).toBe(false);
    expect(snapshotFits(adventure(), { ...good(), flags: { lamp: 1 } })).toBe(false);
    expect(snapshotFits(adventure(), { ...good(), objectStates: [] })).toBe(false);
    expect(snapshotFits(adventure(), { ...good(), objectStates: { safe: { open: true } } })).toBe(false);
    expect(snapshotFits(adventure(), { ...good(), objectVisibility: null })).toBe(false);
    expect(snapshotFits(adventure(), { ...good(), score: 'lots' })).toBe(false);
    expect(snapshotFits(adventure(), { ...good(), score: Infinity })).toBe(false);
    expect(snapshotFits(adventure(), { ...good(), eventsFired: 'all' })).toBe(false);
    const { equipped: _e, ...noEquipped } = good();
    expect(snapshotFits(adventure(), noEquipped)).toBe(false);
  });
});
