import { describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

/** setting.speakers (a speaker's portrait, by condition), game_over.epilogue, object.visible_with and
 *  character.talk_facing: four schema features that replaced Blackmarsh's build-time passes (Dec 2026). */
const obj = (id: string, extra: Record<string, unknown> = {}, then: unknown[] = []) => ({
  id, name: id, description: '', position: { x: 100, y: 100 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions: [{ verb: 'hand', when: [], then }], ...extra,
});
const make = (character: Record<string, unknown> = {}) => new AdventureEngine({
  schema_version: '1.0', metadata: { id: 'sp', title: 'SP' },
  setting: {
    initial_view: 'cell',
    speakers: {
      Kroll: { portrait: { image: 'portraits/kroll.png', name: 'Sgt. Kroll' },
        variants: [{ when: [{ type: 'flag_is', flag: 'time', value: 'night' }], portrait: { image: 'portraits/kroll_night.png', name: 'Sgt. Kroll' } }] },
      Shoes: { portrait: 'portraits/shoes.png' },
    },
  },
  character: { name: 'Gus', sprite_sets: {}, ...character },
  flags: { time: 'day', abel: 'false' }, items: [],
  views: [{ id: 'cell', name: 'Cell', background_key: 'cell', objects: ['door', 'face', 'body', 'tray', 'slot', 'end'], character: { x: 400, y: 600, facing: 'up', sprite_set: 'idle' } }],
  objects: [
    obj('door', {}, [{ type: 'message', text: '"Lights out."', speaker: 'Kroll' }]),
    obj('face', { initially_visible: false }, [{ type: 'message', text: '"Morning!"', speaker: 'Shoes' },
      { type: 'show_dialogue', prompt: 'What you need?', speaker: 'Shoes', choices: [{ label: 'Bye', then: [] }] }]),
    obj('body', { visible_with: 'face', visible_when: [{ type: 'object_state', object: 'tray', state: 'full' }] }),
    obj('tray', { initial_state: 'full' }),
    obj('slot', { visible_with: 'tray' }),
    obj('end', {}, [{ type: 'game_over', result: 'win', reason: 'I walked out.', epilogue: [
      { when: [{ type: 'flag_is', flag: 'abel' }], text: 'Abel Tate won.' }, { text: 'Shoes played on.' }] }]),
  ],
} as unknown as Adventure);
const ids = (e: AdventureEngine) => e.getVisibleObjects().map((o) => o.id);

describe('setting.speakers', () => {
  it("frames a speaker's line with their portrait, the first variant whose condition holds", () => {
    const e = make();
    e.interact('door', 'hand');
    expect(e.getPortrait('"Lights out."')?.image).toBe('portraits/kroll.png');
    expect(e.getSpeaker('"Lights out."')).toBe('Sgt. Kroll');   // named by the frame, so the box doesn't repeat it
    e.runEffects([{ type: 'set_flag', flag: 'time', value: 'night' }]);
    e.interact('door', 'hand');
    expect(e.getPortrait('"Lights out."')?.image).toBe('portraits/kroll_night.png');
  });
  it("a line's own portrait wins; a dialogue with a speaker gets theirs; the name defaults to the key", () => {
    const e = make();
    e.runEffects([{ type: 'message', text: '"Hm."', speaker: 'Kroll', portrait: 'portraits/other.png' }]);
    expect(e.getPortrait('"Hm."')?.image).toBe('portraits/other.png');
    e.runEffects([{ type: 'show_object', object: 'face' }]);
    e.interact('face', 'hand');
    expect(e.getPortrait('"Morning!"')).toMatchObject({ image: 'portraits/shoes.png', name: 'Shoes' });
    expect(e.getDialogue()?.portrait?.image).toBe('portraits/shoes.png');
  });
  it("captions the portrait with setting.speakers.<id>.name, and names a speaker with no portrait by it", () => {
    const e = make();
    const sp = (e as unknown as { adventure: Adventure }).adventure.setting.speakers!;
    sp.Shoes.name = 'Shoes Malone';
    sp.boatman = { name: 'The boatman' };
    e.runEffects([{ type: 'show_object', object: 'face' }]);
    e.interact('face', 'hand');
    expect(e.getPortrait('"Morning!"')?.name).toBe('Shoes Malone');
    expect(e.getSpeaker('"Morning!"')).toBe('Shoes Malone');
    expect(e.getDialogue()?.portrait?.name).toBe('Shoes Malone');
    // the portrait's own name still wins (Kroll's frame says "Sgt. Kroll")
    sp.Kroll.name = 'Kroll';
    e.interact('door', 'hand');
    expect(e.getPortrait('"Lights out."')?.name).toBe('Sgt. Kroll');
    e.runEffects([{ type: 'message', text: '"Hop in."', speaker: 'boatman' }]);
    expect(e.getPortrait('"Hop in."')).toBeNull();
    expect(e.getSpeaker('"Hop in."')).toBe('The boatman');
    expect(e.speakerName('nobody')).toBe('nobody');
  });
});

describe('object.visible_with', () => {
  it('follows its leader and its own conditions; show/hide on it do nothing', () => {
    const e = make();
    expect(ids(e)).not.toContain('body');
    expect(ids(e)).toContain('slot');
    e.runEffects([{ type: 'show_object', object: 'face' }]);
    expect(ids(e)).toContain('body');
    e.runEffects([{ type: 'set_state', object: 'tray', state: 'eaten' }]);
    expect(ids(e)).not.toContain('body');
    e.runEffects([{ type: 'set_state', object: 'tray', state: 'full' }, { type: 'hide_object', object: 'body' }]);
    expect(ids(e)).toContain('body');
    e.runEffects([{ type: 'hide_object', object: 'tray' }]);
    expect(ids(e)).not.toContain('slot');
    expect(e.isObjectShown('slot')).toBe(false);
  });
});

describe('game_over.epilogue', () => {
  it('adds the parts whose conditions hold after the reason', () => {
    let e = make();
    e.interact('end', 'hand');
    expect(e.getGameOverResult()?.text).toBe('I walked out. Shoes played on.');
    e = make();
    e.runEffects([{ type: 'set_flag', flag: 'abel', value: 'true' }]);
    e.interact('end', 'hand');
    expect(e.getGameOverResult()?.text).toBe('I walked out. Abel Tate won. Shoes played on.');
  });
  it("a shown part's voice is the card's voice when the game_over has none (a take per variant)", () => {
    const card = (voice?: string) => ({ type: 'game_over', result: 'win', reason: 'I walked out.', ...(voice ? { voice } : {}), epilogue: [
      { when: [{ type: 'flag_is', flag: 'abel' }], text: 'Abel won.', voice: 'abel.mp3' },
      { when: [{ type: 'flag_not', flag: 'abel' }], text: 'Preacher won.', voice: 'preacher.mp3' }, { text: 'Shoes played on.' }] });
    let e = make();
    e.runEffects([card() as never]);
    expect(e.getGameOverResult()?.voice).toBe('preacher.mp3');
    e = make();
    e.runEffects([{ type: 'set_flag', flag: 'abel', value: 'true' }, card() as never]);
    expect(e.getGameOverResult()?.voice).toBe('abel.mp3');
    e = make();
    e.runEffects([card('whole.mp3') as never]);
    expect(e.getGameOverResult()?.voice).toBe('whole.mp3');   // the game_over's own voice wins
  });
  it('voice_parts: the reason, then each shown part, in turn', () => {
    const card = { type: 'game_over', result: 'win', reason: 'I walked out.', voice: 'reason.mp3', voice_parts: true, epilogue: [
      { when: [{ type: 'flag_is', flag: 'abel' }], text: 'Abel won.', voice: 'abel.mp3' },
      { text: 'Shoes played on.' }, { text: 'The marsh kept quiet.', voice: 'marsh.mp3' }] };
    let e = make();
    e.runEffects([card as never]);
    expect(e.getGameOverResult()).toMatchObject({ voice: 'reason.mp3', voicesAfter: ['marsh.mp3'] });
    e = make();
    e.runEffects([{ type: 'set_flag', flag: 'abel', value: 'true' }, card as never]);
    expect(e.getGameOverResult()).toMatchObject({ voice: 'reason.mp3', voicesAfter: ['abel.mp3', 'marsh.mp3'] });
    e = make();
    e.runEffects([{ ...card, voice: undefined, epilogue: [{ text: 'Shoes played on.' }] } as never]);
    expect(e.getGameOverResult()?.voice).toBeUndefined();   // no part with a voice: no clip, never another part's
  });
  it('a narrator part closes the card: its own line, never joined, its voice said last', () => {
    const card = { type: 'game_over', result: 'win', reason: 'I walked out.', voice: 'reason.mp3', epilogue: [
      { text: 'The mail went out.' }, { text: 'And so she followed the water.', voice: 'narr.mp3', narrator: true }] };
    let e = make();
    e.runEffects([card as never]);
    expect(e.getGameOverResult()).toMatchObject({ text: 'I walked out. The mail went out.', closing: 'And so she followed the water.',
      voice: 'reason.mp3', voicesAfter: ['narr.mp3'] });
    e = make();
    e.runEffects([{ ...card, voice: undefined, voice_parts: true } as never]);
    expect(e.getGameOverResult()).toMatchObject({ voice: 'narr.mp3' });   // nothing else voiced: the narrator alone
    expect(e.getGameOverResult()?.voicesAfter).toBeUndefined();
    e = make();
    e.runEffects([{ ...card, epilogue: [card.epilogue[0], { ...card.epilogue[1], voice: undefined }] } as never]);
    expect(e.getGameOverResult()).toMatchObject({ closing: 'And so she followed the water.', voice: 'reason.mp3' });
    expect(e.getGameOverResult()?.voicesAfter).toBeUndefined();          // a caption until recorded
  });
});

describe('character.talk_facing', () => {
  const say = (e: AdventureEngine, m: Record<string, unknown>) => e.runEffects([{ type: 'message', ...m }]);
  it('turns him side-on (toward the middle) or to the camera for his own line when his back is to us', () => {
    let e = make({ talk_facing: 'side' });
    e.setCharacterPosition({ x: 300, y: 600, facing: 'up' });
    say(e, { text: 'A shelf.' });
    expect(e.getCharacterPlacement()?.facing).toBe('right');
    e = make({ talk_facing: 'camera' });
    e.setCharacterPosition({ x: 700, y: 600, facing: 'up' });
    say(e, { text: 'A shelf.' });
    expect(e.getCharacterPlacement()?.facing).toBe('down');
  });
  it('"camera" turns him from a side his talk set has no frames for, but not from one it has', () => {
    const sets = (dirs: string[]) => ({ idle: { file: 'i.png', columns: 1, rows: 3, directions: ['down', 'right', 'up'], talk: 'talk' },
      talk: { file: 't.png', columns: 4, rows: dirs.length, directions: dirs } });
    let e = make({ talk_facing: 'camera', sprite_sets: sets(['down']) });
    e.setCharacterPosition({ x: 300, y: 600, facing: 'right' });
    say(e, { text: 'Another day.' });
    expect(e.getCharacterPlacement()?.facing).toBe('down');
    e.setCharacterPosition({ x: 300, y: 600, facing: 'left' });
    say(e, { text: '"Lights out."', speaker: 'Kroll' });
    expect(e.getCharacterPlacement()?.facing).toBe('left');
    e = make({ talk_facing: 'camera', sprite_sets: sets(['down', 'right']) });
    e.setCharacterPosition({ x: 300, y: 600, facing: 'left' });
    say(e, { text: 'Another day.' });
    expect(e.getCharacterPlacement()?.facing).toBe('left');
    e = make({ talk_facing: 'side', sprite_sets: sets(['down']) });
    e.setCharacterPosition({ x: 300, y: 600, facing: 'right' });
    say(e, { text: 'Another day.' });
    expect(e.getCharacterPlacement()?.facing).toBe('right');
  });
  it('never turns him mid-action: a line said over one of his own sets playing on him keeps its facing', () => {
    const e = make({ talk_facing: 'camera', sprite_sets: { idle: { file: 'i.png', columns: 1, rows: 3, directions: ['down', 'right', 'up'] },
      slip: { file: 's.png', columns: 3, frame_rate: 6, loop: false, directions: ['right'] } } });
    e.setCharacterPosition({ x: 300, y: 600, facing: 'up' });
    e.runEffects([{ type: 'play_pose', steps: [{ sprite_set: 'slip', seconds: 1 }] } as never, { type: 'message', text: 'I slip.' }]);
    expect(e.getCharacterPlacement()?.facing).toBe('up');
    say(e, { text: 'Still on the stair.' });
    expect(e.getCharacterPlacement()?.facing).toBe('up');   // the pose is still playing
  });
  it('"camera": once the pose has played to its end, he turns to us for the line he said over it', () => {
    vi.useFakeTimers();
    try {
      const sets = { idle: { file: 'i.png', columns: 1, rows: 3, directions: ['down', 'right', 'up'], talk: 'talk' },
        talk: { file: 't.png', columns: 4, rows: 1, directions: ['down'] },
        kneel: { file: 'k.png', columns: 1, frame_rate: 0, directions: ['right'] } };
      let e = make({ talk_facing: 'camera', sprite_sets: sets });
      e.setCharacterPosition({ x: 300, y: 600, facing: 'right' });
      e.runEffects([{ type: 'play_pose', steps: [{ sprite_set: 'kneel', seconds: 1 }] } as never, { type: 'message', text: 'I heap the crumbs.' }]);
      expect(e.getCharacterPlacement()?.facing).toBe('right');   // the deed plays side-on
      vi.advanceTimersByTime(1100);
      expect(e.getCharacterPlacement()?.sprite_set).not.toBe('kneel');
      expect(e.getCharacterPlacement()?.facing).toBe('down');    // then she tells it to us
      // someone else's line over a pose never turns him afterwards
      e = make({ talk_facing: 'camera', sprite_sets: sets });
      e.setCharacterPosition({ x: 300, y: 600, facing: 'right' });
      e.runEffects([{ type: 'play_pose', steps: [{ sprite_set: 'kneel', seconds: 1 }] } as never, { type: 'message', text: 'Sit, sit.', speaker: 'Tito' }]);
      vi.advanceTimersByTime(1100);
      expect(e.getCharacterPlacement()?.facing).toBe('right');
      // a pose held past its line: the line is over when it ends, so no turn to us (Halfmoon's round 24: a frontal
      // frame popped in between the pour and the strike)
      e = make({ talk_facing: 'camera', sprite_sets: sets });
      e.setCharacterPosition({ x: 300, y: 600, facing: 'right' });
      e.runEffects([{ type: 'play_pose', steps: [{ sprite_set: 'kneel', seconds: 6 }] } as never, { type: 'message', text: 'Done.' }]);
      vi.advanceTimersByTime(6200);
      expect(e.isTalking()).toBe(false);
      expect(e.getCharacterPlacement()?.facing).toBe('right');
    } finally { vi.useRealTimers(); }
  });
  it('"camera": a pose whose `then` goes on into another (by a traverse) turns him only once the last has played', () => {
    vi.useFakeTimers();
    try {
      const sets = { idle: { file: 'i.png', columns: 1, rows: 3, directions: ['down', 'right', 'up'], talk: 'talk' },
        talk: { file: 't.png', columns: 4, rows: 1, directions: ['down'] },
        reach: { file: 'r.png', columns: 1, frame_rate: 0, directions: ['right'] },
        spin: { file: 's.png', columns: 1, frame_rate: 0, directions: ['right'] } };
      const e = make({ talk_facing: 'camera', sprite_sets: sets });
      e.setCharacterPosition({ x: 300, y: 600, facing: 'right' });
      // the Marguerite's polish round 8: her glove out to the wire, knocked back a stride, spun round, then told to us
      e.runEffects([{ type: 'play_pose', facing: 'right', steps: [{ sprite_set: 'reach', seconds: 1 }], then: [
        { type: 'traverse', path: [[300, 600], [274, 600]], seconds: 0.3, sprite_set: 'reach', facing: 'right', then: [
          { type: 'play_pose', facing: 'right', steps: [{ sprite_set: 'spin', seconds: 1 }] }] }] } as never,
      { type: 'message', text: 'I reach for the firing wire, and he knocks my glove away hard enough to spin me round and round and round.' }]);
      vi.advanceTimersByTime(1100);                             // the reach is over, the knock goes on
      expect(e.getCharacterPlacement()?.facing).toBe('right');
      vi.advanceTimersByTime(400);                              // knocked back, now spinning
      expect(e.getCharacterPlacement()?.sprite_set).toBe('spin');
      expect(e.getCharacterPlacement()?.facing).toBe('right');
      vi.advanceTimersByTime(1100);                             // spun round: now she tells it to us
      expect(e.isTalking()).toBe(true);
      expect(e.getCharacterPlacement()?.facing).toBe('down');
    } finally { vi.useRealTimers(); }
  });
  it('"camera": a catch-all or a plain description is his own line too, so he turns for it; an object\'s own fallbacks are left be', () => {
    // the Marguerite's first room (Dec 27 2026): a knife on Odile (the item's catch-all) was said side-on, a Hand on
    // the island (the adventure's catch-all) with her back to us
    const e = make({ talk_facing: 'camera', sprite_sets: { idle: { file: 'i.png', columns: 1, rows: 3, directions: ['down', 'right', 'up'],
      talk_overlay: { file: 'm.png', frame_width: 4, frame_height: 4, directions: ['down'] } } } });
    const slot = e['adventure'].objects.find((o) => o.id === 'slot')!;
    e.setCharacterPosition({ x: 300, y: 600, facing: 'up' });
    e.interact('slot', 'talk');                          // no talk answer: the engine's own catch-all
    expect(e.getCharacterPlacement()?.facing).toBe('down');
    e.setCharacterPosition({ x: 300, y: 600, facing: 'right' });
    e.interact('slot', 'look');                          // no look answer: its description
    expect(e.getCharacterPlacement()?.facing).toBe('down');
    slot.fallbacks = { talk: ['"Not now, son."'] };     // a person answering in his own voice
    e.setCharacterPosition({ x: 300, y: 600, facing: 'right' });
    e.interact('slot', 'talk');
    expect(e.getMessages()).toEqual(['"Not now, son."']);
    expect(e.getCharacterPlacement()?.facing).toBe('right');
  });
  it("leaves him be for someone else's line, a side facing, or with no talk_facing", () => {
    let e = make({ talk_facing: 'side' });
    e.setCharacterPosition({ x: 300, y: 600, facing: 'up' });
    say(e, { text: '"Lights out."', speaker: 'Kroll' });
    expect(e.getCharacterPlacement()?.facing).toBe('up');
    e.setCharacterPosition({ x: 300, y: 600, facing: 'left' });
    say(e, { text: 'Mine.' });
    expect(e.getCharacterPlacement()?.facing).toBe('left');
    e = make();
    e.setCharacterPosition({ x: 300, y: 600, facing: 'up' });
    say(e, { text: 'Mine.' });
    expect(e.getCharacterPlacement()?.facing).toBe('up');
  });
});
