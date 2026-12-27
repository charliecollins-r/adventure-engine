import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

/** setting.exit_hints (exitHint) and delay_then `chain: true`. */
const obj = (id: string, interactions: unknown[]) => ({ id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true, interactions });
const make = () => new AdventureEngine({
  schema_version: '1.0', metadata: { id: 'exits', title: 'Exits' }, setting: { initial_view: 'cell', exit_hints: true },
  flags: { open: 'false' }, items: [],
  views: [
    { id: 'cell', name: 'Cell D-14', background_key: 'cell', objects: ['door', 'wall', 'late_door', 'preacher', 'gate', 'hatch', 'shaft'] },
    { id: 'yard', name: 'Exercise Yard', background_key: 'yard', objects: ['back'] },
    { id: 'chow', background_key: 'chow', objects: [] },
  ],
  objects: [
    obj('door', [
      { verb: 'move', when: [{ type: 'flag_is', flag: 'open', value: 'true' }], then: [{ type: 'set_view', view: 'yard' }] },
      { verb: 'move', when: [], then: [{ type: 'message', text: 'Locked.' }] },
      { verb: 'hand', when: [], then: [{ type: 'set_flag', flag: 'open', value: 'true' }] },
    ]),
    obj('wall', [{ verb: 'look', when: [], then: [{ type: 'message', text: 'A wall.' }] }]),
    obj('late_door', [{ verb: 'move', when: [], then: [{ type: 'delay_then', seconds: 1, effects: [{ type: 'set_view', view: 'chow' }] }] }]),
    obj('preacher', [{ verb: 'talk', when: [], then: [
      { type: 'message', text: 'One.' },
      { type: 'delay_then', seconds: 2, chain: true, effects: [{ type: 'message', text: 'Two.' },
        { type: 'delay_then', seconds: 2, chain: true, effects: [{ type: 'message', text: 'Three.' }] }] },
    ] }]),
    obj('hatch', [{ verb: 'move', when: [], then: [{ type: 'show_dialogue', prompt: 'Yard?', choices: [
      { label: 'Not today', then: [{ type: 'message', text: 'Fine.' }] },
      { label: 'Yard', then: [{ type: 'set_view', view: 'yard' }] }] }] }]),
    obj('shaft', [{ verb: 'move', when: [], then: [{ type: 'traverse', path: [[0, 0], [0, -50]], seconds: 1, then: [{ type: 'set_view', view: 'yard' }] }] }]),
    obj('gate', [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'yard' }] }]),
    obj('back', [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'cell' }] }]),
  ],
} as unknown as Adventure);

describe('exitHint', () => {
  it('names the room a way out leads to; shut for now, only a room the player has been in', () => {
    const e = make();
    expect(e.exitHint('door')).toBeNull();   // locked, the yard never seen: no spoiler (Blackmarsh's grille, round 25)
    e.interact('door', 'hand');
    expect(e.exitHint('door')).toBe('Exercise Yard');   // open: the Move that holds leads out
    (e as unknown as { flags: Record<string, string> }).flags.open = 'false';
    expect(e.exitHint('door')).toBeNull();
    e.interact('gate', 'move');                         // into the yard and back: now it is a room he knows
    e.interact('back', 'move');
    expect(e.exitHint('door')).toBe('Exercise Yard');   // shut for now (boots on, a locked hour), but a known room
    expect(e.exitHint('wall')).toBeNull();
    expect(e.exitHint('late_door')).toBe('chow');
    expect(e.exitHint('hatch')).toBe('Exercise Yard');   // through a dialogue choice
    expect(e.exitHint('shaft')).toBe('Exercise Yard');   // after a carried walk (traverse.then): a float up a shaft   // inside delay_then; a view without a name falls back to its id
  });
});

describe('exitHint on a shut way the player can see (exit_known)', () => {
  // Follow the Water's lane: the Cub's fallen tops lie across it until cut; its open Move is a carried walk (traverse)
  // with the room change in its `then`. The room behind is plain to see (daylight at the end), so it names it shut.
  const blocked = { verb: 'move', when: [{ type: 'flag_not', flag: 'open', value: 'true' }], then: [{ type: 'message', text: 'Trees across it.' }] };
  const lane = (id: string, known: boolean, then: unknown) => ({ ...obj(id, [blocked, { verb: 'move', when: [], then: [then] }]), ...(known ? { exit_known: true } : {}) });
  const walk = { type: 'traverse', path: [[0, 0], [0, 50]], seconds: 1, then: [{ type: 'set_view', view: 'yard' }] };
  const pose = { type: 'play_pose', steps: [{ object: 'x', seconds: 1 }], then: [{ type: 'set_view', view: 'yard' }] };
  const later = { type: 'delay_then', seconds: 1, effects: [{ type: 'set_view', view: 'yard' }] };
  const build = () => new AdventureEngine({
    schema_version: '1.0', metadata: { id: 'lane', title: 'Lane' }, setting: { initial_view: 'crash', exit_hints: true },
    flags: { open: 'false' }, items: [],
    views: [{ id: 'crash', name: 'Crash', background_key: 'c', objects: ['lane', 'pose_lane', 'late_lane', 'grille'] },
      { id: 'yard', name: 'The Swath', background_key: 'y', objects: [] }],
    objects: [lane('lane', true, walk), lane('pose_lane', true, pose), lane('late_lane', true, later), lane('grille', false, walk)],
  } as unknown as Adventure);
  it('names the room behind a shut way through a traverse, pose or delay; a plain shut way still waits for a visit', () => {
    const e = build();
    expect(e.exitHint('lane')).toBe('The Swath');        // shut, never visited, but the player can see where it goes
    expect(e.exitHint('pose_lane')).toBe('The Swath');   // after a pose (play_pose.then)
    expect(e.exitHint('late_lane')).toBe('The Swath');   // after a beat (delay_then)
    expect(e.exitHint('grille')).toBeNull();             // without exit_known: no spoiler
    (e as unknown as { flags: Record<string, string> }).flags.open = 'true';
    expect(e.exitHint('grille')).toBe('The Swath');      // open: the Move that holds names it
  });
});

describe('exitHint after a code start (seen_views)', () => {
  it('names a shut way out\'s room once the milestone seeds it as visited, as after playing there', () => {
    const e = make();
    e.startFromPassword({ id: 'p', title: 'Later', code: 'LATER', effects: [], seen_views: ['yard', 'nowhere'] });
    expect(e.exitHint('door')).toBe('Exercise Yard');   // locked, but the yard is a room he has been in by now
    expect(e.getViewStack()[0]).toBe('yard');            // at the bottom of the history, never where Back reads
  });
  it('a dev_skip\'s seen_views count too, for a code started from it', () => {
    const e = make();
    const a = e.getAdventure() as unknown as { setting: { dev_skip: unknown[] } };
    a.setting.dev_skip = [{ label: 'Skip', effects: [], seen_views: ['yard'] }];
    e.startFromPassword({ id: 'p', title: 'Later', code: 'LATER', from_dev_skip: 0 });
    expect(e.exitHint('door')).toBe('Exercise Yard');
  });
  it('without seen_views a code start knows only its own room', () => {
    const e = make();
    e.startFromPassword({ id: 'p', title: 'Later', code: 'LATER', effects: [] });
    expect(e.exitHint('door')).toBeNull();
  });
});

describe('delay_then chain', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });
  const said = (e: AdventureEngine) => e.getJournal().recent.map((x) => x.text);

  it('plays every chained line when nothing interrupts it', () => {
    const e = make();
    e.interact('preacher', 'talk');
    vi.advanceTimersByTime(4100);
    expect(said(e)).toEqual(['Three.', 'Two.', 'One.']);
  });

  it('drops the later lines once the room changes', () => {
    const e = make();
    e.interact('preacher', 'talk');
    vi.advanceTimersByTime(2100);
    e.interact('gate', 'move');
    vi.advanceTimersByTime(3000);
    expect(said(e)).toEqual(['Two.', 'One.']);
  });

  it('a newer chain replaces an older one still waiting', () => {
    const e = make();
    e.interact('preacher', 'talk');
    vi.advanceTimersByTime(500);
    e.interact('preacher', 'talk');
    vi.advanceTimersByTime(5000);
    const t = said(e);
    expect(t.filter((x) => x === 'Two.')).toHaveLength(1);
    expect(t.filter((x) => x === 'Three.')).toHaveLength(1);
  });
});
