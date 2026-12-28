import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const obj = (id: string, interactions: unknown[], visible = true) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: visible, interactions,
});

/** An attic: a chair she climbs into, sits in and climbs out of (three poses); a horse whose ride also shows the
 *  empty floor; a cat that trots out in three sheets while she stays drawn; a door whose pose ends in a win. */
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'pose-test', title: 'Pose' }, setting: { initial_view: 'attic' },
    flags: {}, items: [],
    views: [{ id: 'attic', background_key: 'attic',
      objects: ['chair', 'climb', 'sit', 'down', 'horse', 'ride', 'floor', 'cat', 'trot_a', 'trot_b', 'door', 'step', 'ball'],
      character: { x: 500, y: 650, facing: 'down', sprite_set: 'idle' } }],
    objects: [
      obj('chair', [{ verb: 'hand', when: [], then: [{ type: 'play_pose', steps: [
        { object: 'climb', seconds: 0.75 }, { object: 'sit', seconds: 5 }, { object: 'down', seconds: 0.8 }],
        then: [{ type: 'set_flag', flag: 'sat', value: 'true' }] }] }]),
      obj('climb', [], false), obj('sit', [], false), obj('down', [], false),
      obj('horse', [{ verb: 'hand', when: [], then: [{ type: 'play_pose', object: 'ride', seconds: 6, also: ['floor'] }] }]),
      obj('ride', [], false), obj('floor', [], false),
      obj('cat', [{ verb: 'hand', when: [], then: [{ type: 'play_pose', hide_player: false, steps: [
        { object: 'trot_a', seconds: 1 }, { object: 'trot_b', seconds: 1 }] }] }]),
      obj('trot_a', [], false), obj('trot_b', [], false),
      obj('door', [{ verb: 'move', when: [], then: [{ type: 'play_pose', object: 'step', seconds: 1,
        then: [{ type: 'game_over', result: 'win', reason: 'Out!' }] }] }]),
      obj('step', [], false),
      obj('ball', [{ verb: 'hand', when: [], then: [{ type: 'message', text: 'A ball.' }] }]),
    ],
  } as unknown as Adventure;
}
const visible = (e: AdventureEngine, id: string) => e.getVisibleObjects().some((o) => o.id === id);

describe('play_pose', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('plays the steps in turn in her place, then brings her back and runs then', () => {
    const e = new AdventureEngine(adventure());
    e.interact('chair', 'hand');
    expect(e.isHiding()).toBe(true);
    expect(visible(e, 'climb')).toBe(true);
    vi.advanceTimersByTime(800);
    expect(visible(e, 'climb')).toBe(false);
    expect(visible(e, 'sit')).toBe(true);
    vi.advanceTimersByTime(5000);
    expect(visible(e, 'sit')).toBe(false);
    expect(visible(e, 'down')).toBe(true);
    expect(e.getFlags().sat).not.toBe('true');
    vi.advanceTimersByTime(800);
    expect(visible(e, 'down')).toBe(false);
    expect(e.isHiding()).toBe(false);
    expect(e.getFlags().sat).toBe('true');
  });

  it('getPoseAlsoShown: a hero pose\'s also objects while it plays (GameView fades them in with its figure), none after', () => {
    const e = new AdventureEngine(adventure());
    expect(e.getPoseAlsoShown()).toEqual([]);
    e.interact('horse', 'hand');
    expect(e.getPoseAlsoShown()).toEqual(['floor']);
    vi.advanceTimersByTime(6100);
    expect(e.getPoseAlsoShown()).toEqual([]);
  });

  it('getPoseFeet: where the pose figures being shown stand (the subtitles keep clear of them)', () => {
    const e = new AdventureEngine(adventure());
    expect(e.getPoseFeet()).toEqual([]);
    e.interact('horse', 'hand');
    expect(e.getPoseFeet()).toEqual([{ x: 0, y: 0 }]);          // the ride only, not its `also` scenery
    vi.advanceTimersByTime(6000);
    expect(e.getPoseFeet()).toEqual([]);
    e.interact('chair', 'hand');
    vi.advanceTimersByTime(800);
    expect(e.getPoseFeet().length).toBe(1);                     // one step at a time
  });

  it('a single pose with also: both show, both go', () => {
    const e = new AdventureEngine(adventure());
    e.interact('horse', 'hand');
    expect(visible(e, 'ride')).toBe(true);
    expect(visible(e, 'floor')).toBe(true);
    vi.advanceTimersByTime(6000);
    expect(visible(e, 'ride')).toBe(false);
    expect(visible(e, 'floor')).toBe(false);
    expect(e.isHiding()).toBe(false);
  });

  it('hide_player false: another character plays a sequence, the hero stays out', () => {
    const e = new AdventureEngine(adventure());
    e.interact('cat', 'hand');
    expect(e.isHiding()).toBe(false);
    expect(visible(e, 'trot_a')).toBe(true);
    vi.advanceTimersByTime(1000);
    expect(visible(e, 'trot_a')).toBe(false);
    expect(visible(e, 'trot_b')).toBe(true);
    vi.advanceTimersByTime(1000);
    expect(visible(e, 'trot_b')).toBe(false);
  });

  it('walking off ends it: the pose goes, later steps are skipped, then still runs', () => {
    const e = new AdventureEngine(adventure());
    e.interact('chair', 'hand');
    e.stopHiding();
    expect(visible(e, 'climb')).toBe(false);
    vi.advanceTimersByTime(10000);
    expect(visible(e, 'sit')).toBe(false);
    expect(visible(e, 'down')).toBe(false);
    expect(e.getFlags().sat).toBe('true');
  });

  it('undo cancels a pose in progress', () => {
    const e = new AdventureEngine(adventure());
    const snap = e.snapshot();
    e.interact('chair', 'hand');
    e.restore(snap);
    vi.advanceTimersByTime(10000);
    expect(visible(e, 'sit')).toBe(false);
    expect(e.getFlags().sat).not.toBe('true');
  });

  it('immediateDelays (the soft-lock search) plays it all at once', () => {
    const e = new AdventureEngine(adventure());
    e.immediateDelays = true;
    e.interact('chair', 'hand');
    expect(e.isHiding()).toBe(false);
    expect(['climb', 'sit', 'down'].some((id) => visible(e, id))).toBe(false);
    expect(e.getFlags().sat).toBe('true');
  });

  it('a pose that ends in a win: the door still counts as an exit', () => {
    const e = new AdventureEngine(adventure());
    expect(e.isExit('door')).toBe(true);
    e.interact('door', 'move');
    vi.advanceTimersByTime(1000);
    expect(e.getGameOverResult()?.won).toBe(true);
  });
});

/** A night cell: lying on the bunk (a hiding pose), then talking into the pipe (start_hiding with no pose plus a
 *  show_object of the kneel, as Blackmarsh's generator writes it), or playing a kneel pose, or a dialogue in between. */
function nightCell(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'one-hero', title: 'One hero' }, setting: { initial_view: 'cell' },
    flags: {}, items: [],
    views: [{ id: 'cell', background_key: 'cell', objects: ['bunk', 'lie', 'pipe', 'kneel', 'saw', 'sawing', 'bars', 'lamp'],
      character: { x: 500, y: 650, facing: 'down', sprite_set: 'idle' } }],
    objects: [
      obj('bunk', [{ verb: 'hand', when: [], then: [{ type: 'start_hiding', object: 'lie' }] }]),
      obj('lie', [], false), obj('kneel', [], false), obj('sawing', [], false), obj('lamp', [], false),
      obj('pipe', [{ verb: 'talk', when: [], then: [{ type: 'start_hiding' }, { type: 'show_object', object: 'kneel' },
        { type: 'show_dialogue', prompt: 'Go on, son.', choices: [{ label: 'Bye.', then: [{ type: 'hide_object', object: 'kneel' }, { type: 'stop_hiding' }] }] }] }]),
      obj('saw', [{ verb: 'talk', when: [], then: [{ type: 'play_pose', object: 'sawing', seconds: 2, also: ['lamp'] }] }]),
      obj('bars', [{ verb: 'talk', when: [], then: [{ type: 'play_pose', hide_player: false, object: 'lamp', seconds: 1 }] }]),
    ],
  } as unknown as Adventure;
}

/** The night cell with a kneel pose at the bowl (so the kneel is one of his poses) and a play_pose of it. */
function nightCellKneel(): Adventure {
  const s = nightCell() as unknown as { views: { objects: string[] }[]; objects: unknown[] };
  s.views[0].objects.push('bowl');
  s.objects.push(obj('bowl', [{ verb: 'talk', when: [], then: [{ type: 'play_pose', object: 'kneel', seconds: 1 }] }]));
  return s as unknown as Adventure;
}

describe('one hero on screen at a time', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('a new start_hiding (no pose, then a show_object of the kneel) puts the lying pose away (the double Gus)', () => {
    const e = new AdventureEngine(nightCell());
    e.interact('bunk', 'hand');
    expect(e.getHeroPosesShown()).toEqual(['lie']);
    e.interact('pipe', 'talk');                      // talking does not get him up; the kneel replaces the lie
    expect(e.getHeroPosesShown()).toEqual([]);
    expect(visible(e, 'lie')).toBe(false);
    expect(visible(e, 'kneel')).toBe(true);
    expect(e.isHiding()).toBe(true);
    e.selectDialogueChoice(0);
    expect(visible(e, 'kneel')).toBe(false);
    expect(e.isHiding()).toBe(false);
  });

  it('a play_pose from the lying pose shows only the pose, and he comes back standing after it', () => {
    const e = new AdventureEngine(nightCell());
    e.interact('bunk', 'hand');
    e.interact('saw', 'talk');
    expect(e.getHeroPosesShown()).toEqual(['sawing']);
    expect(visible(e, 'lamp')).toBe(true);             // `also` scenery is not a hero pose
    vi.advanceTimersByTime(2000);
    expect(e.getHeroPosesShown()).toEqual([]);
    expect(e.isHiding()).toBe(false);
  });

  /** Heroes drawn: the character unless he hides (the UI's rule), plus every pose of his that shows. */
  const heroes = (e: AdventureEngine) => (e.isHiding() ? 0 : 1) + e.getHeroPosesShown().length;

  it('pose -> show_dialogue -> pose: exactly one hero at every point', () => {
    const e = new AdventureEngine(nightCellKneel());
    expect(heroes(e)).toBe(1);
    e.runEffects([{ type: 'play_pose', object: 'sawing', seconds: 5 }]);
    expect(e.getHeroPosesShown()).toEqual(['sawing']);
    expect(heroes(e)).toBe(1);
    // a dialogue opens over the pose (the kneel at the bowl stays while he talks): still one hero
    e.runEffects([{ type: 'show_dialogue', prompt: 'Go on, son.', choices: [{ label: 'Bye.', then: [] }] }]);
    expect(e.getDialogue()).not.toBeNull();
    expect(heroes(e)).toBe(1);
    // a second pose while the first is still running: the first is put away
    e.runEffects([{ type: 'start_hiding', object: 'lie' }]);
    expect(e.getHeroPosesShown()).toEqual(['lie']);
    expect(heroes(e)).toBe(1);
    e.runEffects([{ type: 'play_pose', object: 'kneel', seconds: 1 }]);
    expect(e.getHeroPosesShown()).toEqual(['kneel']);
    expect(heroes(e)).toBe(1);
    vi.advanceTimersByTime(6000);                    // both timers run out: he stands, no pose left behind
    expect(e.getHeroPosesShown()).toEqual([]);
    expect(heroes(e)).toBe(1);
  });

  it('a bare show_object of a pose takes his place until it is hidden, so he is never drawn beside it', () => {
    const e = new AdventureEngine(nightCellKneel());
    e.runEffects([{ type: 'show_object', object: 'kneel' }]);
    expect(e.isHiding()).toBe(true);
    expect(heroes(e)).toBe(1);
    e.runEffects([{ type: 'show_object', object: 'lie' }]);    // another pose replaces it
    expect(e.getHeroPosesShown()).toEqual(['lie']);
    expect(heroes(e)).toBe(1);
    e.runEffects([{ type: 'hide_object', object: 'lie' }]);
    expect(e.isHiding()).toBe(false);
    expect(heroes(e)).toBe(1);
    // a real hiding is not ended by hiding its pose (he stays out of sight), as before
    e.runEffects([{ type: 'start_hiding', object: 'lie' }, { type: 'hide_object', object: 'lie' }]);
    expect(e.isHiding()).toBe(true);
  });

  it('a pose that keeps the hero drawn (hide_player: false) is not one of his poses', () => {
    const e = new AdventureEngine(nightCell());
    e.interact('bunk', 'hand');
    e.interact('bars', 'talk');
    expect(e.getHeroPosesShown()).toEqual(['lie']);
  });
});

describe('play_pose instead_of and step sounds', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  /** Biscuit asleep in her loaf; a click plays her peek in its place (two sheets, a mrrp on the second), then the
   *  loaf is back. A hidden thing named in instead_of stays hidden. */
  const cat = () => {
    const s = adventure();
    s.views[0].objects.push('loaf', 'peek', 'peek_b', 'gone');
    s.setting.sounds = { mrrp: 'audio/sfx/mrrp.mp3' };
    s.objects.push(
      obj('loaf', [{ verb: 'hand', when: [], then: [{ type: 'play_pose', hide_player: false, instead_of: ['loaf', 'gone'],
        steps: [{ object: 'peek', seconds: 0.5 }, { object: 'peek_b', seconds: 0.5, sound: 'mrrp' }],
        then: [{ type: 'set_flag', flag: 'peeked', value: 'true' }] }] }]) as never,
      obj('peek', [], false) as never, obj('peek_b', [], false) as never, obj('gone', [], false) as never);
    return s;
  };

  it('hides what the pose stands in for, and shows it again as it ends, before then', () => {
    const e = new AdventureEngine(cat());
    e.interact('loaf', 'hand');
    expect(visible(e, 'loaf')).toBe(false);
    expect(visible(e, 'peek')).toBe(true);
    expect(e.getPendingSounds()).toEqual([]);
    vi.advanceTimersByTime(500);
    expect(visible(e, 'peek_b')).toBe(true);
    expect(e.getPendingSounds()).toEqual(['audio/sfx/mrrp.mp3']);   // on the step, not a delay timed beside it
    vi.advanceTimersByTime(500);
    expect(visible(e, 'peek_b')).toBe(false);
    expect(visible(e, 'loaf')).toBe(true);
    expect(visible(e, 'gone')).toBe(false);                          // only what was showing comes back
    expect(e.getFlags().peeked).toBe('true');
  });

  it('under immediate delays (the soft-lock search) the pose leaves the room as it found it', () => {
    const e = new AdventureEngine(cat());
    e.immediateDelays = true;
    e.interact('loaf', 'hand');
    expect(visible(e, 'loaf')).toBe(true);
    expect(visible(e, 'peek') || visible(e, 'peek_b')).toBe(false);
  });
});

describe('play_pose steps[].effects (frame cues)', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  /** She reaches for the magnet: on the reach step, 3 frames in (6 fps = 0.5 s), the shelf's magnet goes and she has it. */
  const reach = () => {
    const s = adventure();
    s.views[0].objects.push('shelf', 'reach_a', 'reach_b', 'magnet');
    s.items = [{ id: 'magnet', name: 'Magnet', description: '', examine: [] }] as never;
    s.objects.push(
      obj('shelf', [{ verb: 'hand', when: [], then: [{ type: 'play_pose', steps: [
        { object: 'reach_a', seconds: 1 },
        { object: 'reach_b', seconds: 2, at_frame: 3, effects: [{ type: 'hide_object', object: 'magnet' }, { type: 'add_item', item: 'magnet' }] }],
        then: [{ type: 'set_flag', flag: 'reached', value: 'true' }] }] }]) as never,
      { ...obj('reach_a', [], false), sprite: { frame_rate: 6 } } as never,
      { ...obj('reach_b', [], false), sprite: { frame_rate: 6 } } as never,
      obj('magnet', []) as never);
    return s;
  };

  it('runs a step\'s effects at_frame frames into the step, not before', () => {
    const e = new AdventureEngine(reach());
    e.interact('shelf', 'hand');
    vi.advanceTimersByTime(1000);                       // reach_b shows
    expect(visible(e, 'reach_b')).toBe(true);
    expect(visible(e, 'magnet')).toBe(true);
    vi.advanceTimersByTime(500);                        // frame 3 at 6 fps
    expect(visible(e, 'magnet')).toBe(false);
    expect(e.getInventory().some((i) => i.id === 'magnet')).toBe(true);
    expect(e.getFlags().reached).not.toBe('true');
    vi.advanceTimersByTime(1500);
    expect(e.getFlags().reached).toBe('true');
  });

  it('a pose cut short still runs the effects of the steps it never reached, before then', () => {
    const e = new AdventureEngine(reach());
    e.interact('shelf', 'hand');
    e.stopHiding();                                     // he walked off during the first step
    vi.advanceTimersByTime(1000);
    expect(e.getInventory().some((i) => i.id === 'magnet')).toBe(true);
    expect(e.getFlags().reached).toBe('true');
  });

  it('under immediate delays (the soft-lock search) the effects all run at once', () => {
    const e = new AdventureEngine(reach());
    e.immediateDelays = true;
    e.interact('shelf', 'hand');
    expect(e.getInventory().some((i) => i.id === 'magnet')).toBe(true);
    expect(visible(e, 'magnet')).toBe(false);
  });
});
