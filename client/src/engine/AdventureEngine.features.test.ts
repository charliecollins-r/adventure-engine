import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const obj = (id: string, interactions: unknown[], extra: object = {}) => ({ id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true, interactions, ...extra });
const make = (setting: object = {}) => new AdventureEngine({
  schema_version: '1.0', metadata: { id: 'features', title: 'Features' }, setting: { initial_view: 'a', max_score: 10, ...setting },
  flags: { alarm: 'false' }, items: [],
  views: [
    { id: 'a', background_key: 'a', objects: ['bell', 'door', 'quiet_door', 'gem', 'switch', 'fan'],
      ambient_lighting: { lights: [{ x: 0.5, y: 0.5, radius: 0.3, color: [0, 0, 255], pulse_speed: 0, pulse_amount: 0, alpha: 0.1 }] },
      lighting_variants: [{ when: [{ type: 'flag_is', flag: 'alarm', value: 'true' }], lighting: { lights: [{ x: 0.5, y: 0.5, radius: 0.3, color: [255, 0, 0], pulse_speed: 2, pulse_amount: 0.5, alpha: 0.3 }] } }] },
    { id: 'b', background_key: 'b', objects: ['back'], enter_sound: null },
  ],
  objects: [
    obj('bell', [{ verb: 'hand', when: [], then: [{ type: 'add_noise', amount: 30 }] }]),
    obj('door', [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'b' }] }]),
    obj('quiet_door', [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'b', sound: 'crawl' }] }]),
    obj('back', [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'a' }] }]),
    obj('gem', [{ verb: 'hand', when: [], then: [{ type: 'add_score', points: 3, id: 'gem' }] }]),
    obj('switch', [{ verb: 'hand', when: [], then: [{ type: 'set_flag', flag: 'alarm', value: 'true' }] }]),
    obj('fan', [{ verb: 'hand', when: [], then: [{ type: 'play_animation', object: 'fan' }] }], { initially_visible: false }),
  ],
} as unknown as Adventure);

describe('engine features for set pieces', () => {
  it('noise fades by setting.noise_decay on every room change', () => {
    const e = make({ noise_decay: 10 });
    e.interact('bell', 'hand'); expect(e.getNoiseLevel()).toBe(30);
    e.interact('door', 'move'); expect(e.getNoiseLevel()).toBe(20);
    e.interact('back', 'move'); expect(e.getNoiseLevel()).toBe(10);
  });
  it('no decay unless the adventure asks for it', () => {
    const e = make();
    e.interact('bell', 'hand'); e.interact('door', 'move');
    expect(e.getNoiseLevel()).toBe(30);
  });
  it('set_view can name its own transition sound, once', () => {
    const e = make();
    e.interact('quiet_door', 'move');
    expect(e.takeTransitionSound()).toBe('crawl');
    expect(e.takeTransitionSound()).toBeUndefined();
    e.interact('back', 'move');
    expect(e.takeTransitionSound()).toBeUndefined();
  });
  it('add_score with an id is awarded once; undo rolls it back', () => {
    const e = make();
    const snap = e.snapshot();
    e.interact('gem', 'hand'); e.interact('gem', 'hand');
    expect(e.getScore()).toBe(3);
    e.restore(snap);
    expect(e.getScore()).toBe(0);
    e.interact('gem', 'hand'); expect(e.getScore()).toBe(3);
  });
  it('lighting_variants replace the lighting while their conditions hold', () => {
    const e = make();
    expect(e.getLighting()?.lights[0].color).toEqual([0, 0, 255]);
    e.interact('switch', 'hand');
    expect(e.getLighting()?.lights[0].color).toEqual([255, 0, 0]);
  });
  it("a lighting variant's sprite_filter replaces the view's while it holds", () => {
    const e = make();
    const view = { sprite_filter: 'brightness(0.6)', lighting_variants: [
      { when: [{ type: 'flag_is', flag: 'alarm' }], sprite_filter: 'sepia(0.4)' },
      { when: [{ type: 'flag_is', flag: 'other' }] }] } as never;
    expect(e.getSpriteFilter(view)).toBe('brightness(0.6)');
    e.interact('switch', 'hand');
    expect(e.getSpriteFilter(view)).toBe('sepia(0.4)');
    expect(e.getSpriteFilter()).toBeUndefined();   // a variant without one keeps the view's (none here)
  });
  it('play_animation shows the object and restarts its sprite', () => {
    const e = make();
    expect(e.getAnimationRun('fan')).toBe(0);
    e.interact('fan', 'hand');
    expect(e.getAnimationRun('fan')).toBe(1);
    expect(e.getVisibleObjects().map((o) => o.id)).toContain('fan');
  });
});

describe('delayed effects', () => {
  it('a delay_then ending the game tells the UI to redraw when it fires', async () => {
    const e = new AdventureEngine({
      schema_version: '1.0', metadata: { id: 'delay', title: 'Delay' }, setting: { initial_view: 'a' }, flags: {}, items: [],
      views: [{ id: 'a', background_key: 'a', objects: ['trap'] }],
      objects: [obj('trap', [{ verb: 'hand', when: [], then: [{ type: 'delay_then', seconds: 0.05, effects: [{ type: 'game_over', result: 'lose', reason: 'Got you.' }] }] }])],
    } as unknown as Adventure);
    let redraws = 0;
    e.setChangeListener(() => { redraws++; });
    e.interact('trap', 'hand');
    expect(e.getGameOverResult()).toBeFalsy();
    await new Promise((r) => setTimeout(r, 120));
    expect(e.getGameOverResult()).toBeTruthy();
    expect(redraws).toBe(1);
  });
});

describe('traverse, floor variants and tool mode (regressions)', () => {
  const make2 = () => new AdventureEngine({
    schema_version: '1.0', metadata: { id: 'rope', title: 'Rope' }, setting: { initial_view: 'a' }, flags: {}, items: [],
    character: { sprite_sets: { idle: { file: 'i.png', columns: 1, rows: 1 } }, frame_width: 10, frame_height: 10, scale: 1 },
    views: [{
      id: 'a', background_key: 'a', objects: ['line', 'door'],
      character: { x: 100, y: 600, sprite_set: 'idle' },
      walk_area: { floor: [[50, 550], [300, 550], [300, 700], [50, 700]] },
      walk_area_variants: [{ when: [{ type: 'flag_is', flag: 'ledge', value: 'true' }], walk_area: { floor: [[700, 450], [800, 450], [800, 500], [700, 500]] } }],
    }],
    objects: [
      obj('line', [
        { verb: 'hand', when: [{ type: 'flag_not', flag: 'ledge', value: 'true' }], then: [
          { type: 'traverse', path: [[200, 600], [500, 520], [750, 480]], seconds: 2, facing: 'right' },
          { type: 'set_flag', flag: 'ledge', value: 'true' },
          { type: 'hide_object', object: 'line' },
          { type: 'delay_then', seconds: 2, effects: [{ type: 'show_object', object: 'line' }] }] },
      ]),
      obj('door', []),
    ],
  } as unknown as Adventure);

  it('traverse puts him at the end of the route and hands the route to the UI once', () => {
    const e = make2();
    e.interact('line', 'hand');
    expect(e.getCharacterPosition()).toMatchObject({ x: 750, y: 480, facing: 'right' });
    const route = e.takeTraverse();
    expect(route?.path).toHaveLength(3);
    expect(route?.seconds).toBe(2);
    expect(e.takeTraverse()).toBeNull();
  });

  it('a floor variant replaces the floor when its condition holds', () => {
    const e = make2();
    expect(e.getWalkArea()?.floor[0]).toEqual([50, 550]);
    e.interact('line', 'hand');
    expect(e.getWalkArea()?.floor[0]).toEqual([700, 450]);
  });

  it('in tool mode delay_then applies at once (the soft-lock search relies on this)', () => {
    const e = make2();
    e.immediateDelays = true;
    e.interact('line', 'hand');
    expect(e.getVisibleObjects().some((o) => o.id === 'line')).toBe(true);
  });

  it('normally delay_then waits', () => {
    const e = make2();
    e.interact('line', 'hand');
    expect(e.getVisibleObjects().some((o) => o.id === 'line')).toBe(false);
  });
});

describe('setting.fallbacks.combine', () => {
  const make3 = (fallbacks?: object) => new AdventureEngine({
    schema_version: '1.0', metadata: { id: 'combine', title: 'Combine' }, setting: { initial_view: 'a', fallbacks },
    flags: {}, objects: [],
    items: [{ id: 'cup', name: 'Cup', description: '', examine: [] }, { id: 'sock', name: 'Sock', description: '', examine: [] }],
    views: [{ id: 'a', background_key: 'a', objects: [] }],
  } as unknown as Adventure);
  it('answers a failed combination in the adventure\'s own voice, naming both items', () => {
    const e = make3({ combine: ['A {a} and a {b}? Not even in here.'] });
    e.runEffects([{ type: 'add_item', item: 'cup' }, { type: 'add_item', item: 'sock' }] as never);
    expect(e.combineItems('cup', 'sock').messages).toEqual(['A cup and a sock? Not even in here.']);
  });
  it('keeps the engine line without one', () => {
    const e = make3();
    e.runEffects([{ type: 'add_item', item: 'cup' }, { type: 'add_item', item: 'sock' }] as never);
    expect(e.combineItems('cup', 'sock').messages).toEqual(["Those items can't be combined."]);
  });
  it('puts the line on screen, and plays a voiced entry', () => {
    const e = make3({ combine: [{ text: 'Not those two.', voice: 'audio/voice/no_combine.mp3' }] });
    e.runEffects([{ type: 'add_item', item: 'cup' }, { type: 'add_item', item: 'sock' }] as never);
    e.clearPendingSounds();
    e.combineItems('cup', 'sock');
    expect(e.getMessages()).toEqual(['Not those two.']);
    expect(e.getPendingSounds()).toEqual(['audio/voice/no_combine.mp3']);
  });
});

describe('voiced fallback entries ({text, voice})', () => {
  const make = (fallbacks: object) => new AdventureEngine({
    schema_version: '1.0', metadata: { id: 'vf', title: 'VF' }, setting: { initial_view: 'a', fallbacks },
    flags: {}, items: [],
    objects: [{ id: 'box', name: 'Box', description: 'A box.', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, interactions: [] }],
    views: [{ id: 'a', background_key: 'a', objects: ['box'] }],
  } as unknown as Adventure);
  it('says a voiced entry with its take on an object', () => {
    const e = make({ hand: [{ text: 'It stays put.', voice: 'audio/voice/stays.mp3' }] });
    e.clearPendingSounds();
    e.interact('box', 'hand');
    expect(e.getMessages()).toEqual(['It stays put.']);
    expect(e.getPendingSounds()).toEqual(['audio/voice/stays.mp3']);
  });
  it('mixes plain and voiced entries, and fills {object} in plain ones', () => {
    const e = make({ talk: ['The {object} says nothing.'] });
    e.clearPendingSounds();
    e.interact('box', 'talk');
    expect(e.getMessages()).toEqual(['The box says nothing.']);
    expect(e.getPendingSounds()).toEqual([]);
  });
  it('plays an entry\'s react frames on the object as the line is said', () => {
    const e = make({ hand: [{ text: 'It shrugs.', react: { frames: [1, 2, 1], fps: 4 } }] });
    e.interact('box', 'hand');
    expect(e.getMessages()).toEqual(['It shrugs.']);
    expect(e.getAnimationOnce('box')).toEqual({ frames: [1, 2, 1], fps: 4 });
  });
  it('gives the empty and self pools their voices through fallbackEntry and showMessage', () => {
    const e = make({ empty: { hand: [{ text: 'Nothing there.', voice: 'v/n.mp3' }] } });
    const got = e.fallbackEntry('hand', 'empty');
    expect(got).toEqual({ text: 'Nothing there.', voice: 'v/n.mp3', from: 'setting' });
    expect(e.fallbackLine('hand', 'empty')).toBe('Nothing there.');
    e.clearPendingSounds();
    e.showMessage(got!.text, got!.voice);
    expect(e.getPendingSounds()).toEqual(['v/n.mp3']);
  });
  it('answers an item on empty ground or the hero with the item\'s own fallback after the empty pools', () => {
    const own = [{ text: 'Not everything needs chopping.', voice: 'v/c.mp3' }, { text: 'Not {object}.' }];
    const bare = make({});
    expect(bare.fallbackEntry('use_item', 'empty', '', 'Machete', undefined, { itemFallback: own }))
      .toEqual({ text: 'Not everything needs chopping.', voice: 'v/c.mp3', from: 'item' });
    expect(bare.fallbackEntry('use_item', 'self', '', 'Machete', undefined, { itemFallback: own })?.from).toBe('item');
    const pooled = make({ empty: { use_item: ['Not on the ground.'] } });
    expect(pooled.fallbackEntry('use_item', 'empty', '', 'Machete', undefined, { itemFallback: own })?.text).toBe('Not on the ground.');
    expect(bare.fallbackEntry('use_item', 'empty', '', 'Machete', undefined, { itemFallback: [{ text: 'Not {object}.' }] })).toBeNull();
  });
  it('answers an item tried on the hero with its own on_self lines before the self pools', () => {
    const e = make({ self: { use_item: ['Not on me.'] } });
    const mine = [{ text: 'A match is for the lamp, not the keeper.', voice: 'v/m.mp3' }];
    expect(e.fallbackEntry('use_item', 'self', '', 'Matches', undefined, { itemSelf: mine }))
      .toEqual({ text: 'A match is for the lamp, not the keeper.', voice: 'v/m.mp3', from: 'item' });
    expect(e.fallbackEntry('use_item', 'self', '', 'Matches')?.text).toBe('Not on me.');
    // never on empty ground or a thing
    expect(e.fallbackEntry('use_item', 'empty', '', 'Matches', undefined, { itemSelf: mine })).toBeNull();
  });
});

describe('view.fallbacks', () => {
  const make = () => new AdventureEngine({
    schema_version: '1.0', metadata: { id: 'vfb', title: 'View fallbacks' },
    setting: { initial_view: 'a', fallbacks: { look: ['Adventure look.'], hand: ['Adventure hand.'], self: { look: ['Adventure self.'] } } },
    flags: {}, objects: [], items: [],
    views: [
      { id: 'a', background_key: 'a', objects: [], fallbacks: { look: ['View look.'], self: { look: ['View self.'], talk: ['View talk.'] } } },
      { id: 'b', background_key: 'b', objects: [] }],
  } as unknown as Adventure);
  it('uses the view\'s pool first, pool by pool, then the adventure\'s', () => {
    const e = make();
    expect(e.fallbackLine('look')).toBe('View look.');
    expect(e.fallbackLine('hand')).toBe('Adventure hand.');
    expect(e.fallbackLine('look', 'self')).toBe('View self.');
    expect(e.fallbackLine('talk', 'self')).toBe('View talk.');
    expect(e.fallbackLine('hand', 'self')).toBeNull();
  });
  it('falls back to the adventure\'s lines in a view without its own', () => {
    const e = make();
    e.runEffects([{ type: 'set_view', view: 'b' }] as never);
    expect(e.fallbackLine('look')).toBe('Adventure look.');
    expect(e.fallbackLine('look', 'self')).toBe('Adventure self.');
    expect(e.fallbackLine('talk', 'self')).toBeNull();
  });
});

describe('object.fallbacks', () => {
  const make = () => new AdventureEngine({
    schema_version: '1.0', metadata: { id: 'ofb', title: 'Object fallbacks' },
    setting: { initial_view: 'a', fallbacks: { use_item: ['Adventure: the {item} on the {object}.'], hand: ['Adventure hand.'], talk: ['Adventure talk.'] } },
    flags: {}, items: [{ id: 'spoon', name: 'Bent Spoon', description: '', icon: '' }],
    views: [{ id: 'a', background_key: 'a', objects: ['guard', 'crate'], fallbacks: { hand: ['View hand on the {object}.'] } }],
    objects: [
      obj('guard', [{ verb: 'talk', when: [], then: [{ type: 'message', text: 'Move along.' }] }],
        { name: 'Officer Kroll', fallbacks: { use_item: ['Kroll: "Keep your {item}, inmate."'], hand: ['Kroll: "Hands off the {object}."'], look: ['never said'] } }),
      obj('crate', [], { name: 'Crate', fallbacks: { use_item: ['A crate wants no {item}.'], move: ['The crate stays put.'] } }),
    ],
  } as unknown as Adventure);
  it('answers any item offered in the object\'s own voice, {item} and {object} filled in', () => {
    const e = make();
    e.runEffects([{ type: 'add_item', item: 'spoon' }] as never);
    expect(e.interact('guard', 'use', 'spoon').messages).toEqual(['Kroll: "Keep your bent spoon, inmate."']);
    expect(e.interact('guard', 'use_item', 'spoon').messages).toEqual(['Kroll: "Keep your bent spoon, inmate."']);
  });
  it('wins over the view\'s pool, which wins over the adventure\'s', () => {
    const e = make();
    expect(e.interact('guard', 'hand').messages).toEqual(['Kroll: "Hands off the officer kroll."']);
    expect(e.interact('crate', 'hand').messages).toEqual(['View hand on the crate.']);
    expect(e.interact('crate', 'talk').messages).toEqual(['Adventure talk.']);
    expect(e.interact('crate', 'move').messages).toEqual(['The crate stays put.']);
  });
  it('fills placeholders in the view and adventure pools too', () => {
    const e = make();
    e.runEffects([{ type: 'add_item', item: 'spoon' }] as never);
    // the crate's own {item} line wins; with it gone, the adventure's line names both
    expect(e.interact('crate', 'use', 'spoon').messages).toEqual(['A crate wants no bent spoon.']);
    expect(e.fallbackLine('use_item', undefined, 'Crate', 'Bent Spoon')).toBe('Adventure: the bent spoon on the crate.');
  });
  it('keeps the description for a Look and never uses object pools for empty or self clicks', () => {
    const e = make();
    expect(e.interact('guard', 'look').messages).toEqual(['']);
    expect(e.fallbackLine('hand', 'self', '', '', { hand: ['object line'] })).toBeNull();
  });
  it('skips an {item} line with nothing in hand', () => {
    const e = make();
    expect(e.fallbackLine('use_item', undefined, 'Crate', '', { use_item: ['A crate wants no {item}.'] })).toBeNull();
  });
});

describe('names in templated lines and item fallbacks', () => {
  const make = () => new AdventureEngine({
    schema_version: '1.0', metadata: { id: 'names', title: 'Names' },
    setting: { initial_view: 'a', fallbacks: { use_item: ['No use putting the {item} on the {object}.'],
      combine: ['The {a} and the {b}? No.', '{A} + {B}'] } },
    flags: {}, items: [
      { id: 'marker', name: "Dunleavy's Marker", description: '', icon: '' },
      { id: 'letter', name: 'Letter to Danny', name_in_line: 'letter to Danny', description: '', icon: '' },
      { id: 'scalpel', name: 'Surgical Scalpel', description: '', icon: '', fallback: ['The scalpel is too fine for the {object}.'] },
    ],
    views: [{ id: 'a', background_key: 'a', objects: ['crate', 'preacher'] }],
    objects: [obj('crate', [], { name: 'Wooden Crate' }), obj('preacher', [], { name: 'Preacher', name_in_line: 'Preacher' })],
  } as unknown as Adventure);
  it('keeps a possessive, all capitals and name_in_line as written; {Item} as named', () => {
    expect(AdventureEngine.inLine("Dunleavy's Marker")).toBe("Dunleavy's marker");
    expect(AdventureEngine.inLine("The Queen's Egg")).toBe("the Queen's egg");
    expect(AdventureEngine.inLine('PVC Pipe')).toBe('PVC pipe');
    const e = make();
    e.runEffects([{ type: 'add_item', item: 'marker' }, { type: 'add_item', item: 'letter' }] as never);
    expect(e.interact('crate', 'use', 'marker').messages).toEqual(["No use putting the Dunleavy's marker on the wooden crate."]);
    expect(e.interact('preacher', 'use', 'letter').messages).toEqual(['No use putting the letter to Danny on the Preacher.']);
    expect(e.fallbackLine('use_item', undefined, 'Crate', 'Spork', { use_item: ['{Item} stays a {item}.'] })).toBe('Spork stays a spork.');
  });
  it("an item's own fallback answers before the view's and the adventure's, after an object's own pool", () => {
    const e = make();
    e.runEffects([{ type: 'add_item', item: 'scalpel' }] as never);
    expect(e.interact('crate', 'use', 'scalpel').messages).toEqual(['The scalpel is too fine for the wooden crate.']);
    expect(e.fallbackLine('use_item', undefined, 'Crate', 'Surgical Scalpel', { use_item: ['Mine first.'] })).toBe('Mine first.');
  });
});

describe('tiered hints and the status line', () => {
  const make4 = () => new AdventureEngine({
    schema_version: '1.0', metadata: { id: 'hints', title: 'Hints' },
    setting: { initial_view: 'a', status_line: [
      { when: [{ type: 'flag_is', flag: 'time', value: 'night' }], text: 'Night' },
      { when: [], text: 'Day {flag:day} · Morning' }] },
    flags: { time: 'morning', day: '2', key: 'false' }, items: [],
    views: [{ id: 'a', background_key: 'a', objects: ['k'], hints: [
      { text: 'Look around.', when: [] },
      { text: 'Use the key on the door.', nudge: 'Something in here opens something else.', when: [{ type: 'flag_is', flag: 'key', value: 'true' }] }] }],
    objects: [obj('k', [{ verb: 'hand', when: [], then: [{ type: 'set_flag', flag: 'key', value: 'true' }] }])],
  } as unknown as Adventure);
  it('gives a hint\'s nudge first and its full text when asked again', () => {
    const e = make4();
    expect(e.getHint()).toBe('Look around.');
    e.interact('k', 'hand');
    expect(e.getHint()).toBe('Something in here opens something else.');
    expect(e.getHint()).toBe('Use the key on the door.');
  });
  it('remembers seen nudges through undo', () => {
    const e = make4();
    e.interact('k', 'hand');
    const snap = e.snapshot();
    e.getHint();
    const after = e.snapshot();
    e.restore(snap);
    expect(e.getHint()).toBe('Something in here opens something else.');
    e.restore(after);
    expect(e.getHint()).toBe('Use the key on the door.');
  });
  it('shows the first matching status line with flags filled in', () => {
    const e = make4();
    expect(e.getStatusLine()).toBe('Day 2 · Morning');
    e.runEffects([{ type: 'set_flag', flag: 'time', value: 'night' }] as never);
    expect(e.getStatusLine()).toBe('Night');
  });
});
