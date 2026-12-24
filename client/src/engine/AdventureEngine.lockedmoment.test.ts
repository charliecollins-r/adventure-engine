import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const obj = (id: string, interactions: unknown[]) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions,
});
const flag = (f: string) => ({ type: 'set_flag', flag: f, value: 'true' });

/** An opening said sitting down (Follow the Water: her first lines under the wing, lock_input, then she gets up), run
 *  from the start phase's on_enter, outside any action; and a plain sequence with no locked line. */
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'locked-test', title: 'Locked' }, setting: { initial_view: 'crash' },
    flags: {}, items: [],
    phases: [{ id: 'start', name: 'Start', on_enter: [{ type: 'sequence', in_view: true, beats: [
      { wait: 1, effects: [{ type: 'message', text: 'Still here.', voice: 'audio/voice/a.mp3', lock_input: true }] },
      { after_voice: true, wait: 0.4, effects: [{ type: 'message', text: 'Pruitt\'s rules.', voice: 'audio/voice/b.mp3', lock_input: true }] },
      { after_voice: true, wait: 0.5, effects: [flag('got_up')] },
    ] }] }],
    views: [{ id: 'crash', background_key: 'crash', objects: ['tin', 'bird'] }],
    objects: [
      obj('tin', [{ verb: 'hand', when: [], then: [flag('machete')] }]),
      obj('bird', [{ verb: 'look', when: [], then: [{ type: 'sequence', beats: [
        { effects: [{ type: 'message', text: 'A bird.' }] }, { wait: 2, effects: [flag('flew')] },
      ] }] }]),
    ],
  } as unknown as Adventure;
}

describe('isLockedMoment: a staged moment still playing', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('holds from the opening\'s first beat to its last, the pauses between locked lines included', () => {
    const e = new AdventureEngine(adventure());
    expect(e.isLockedMoment()).toBe(true);        // waiting out the first beat's pause
    vi.advanceTimersByTime(1000);
    expect(e.getMessages()).toEqual(['Still here.']);
    expect(e.isLockedMoment()).toBe(true);
    e.voiceEnded('audio/voice/a.mp3');
    expect(e.isLockedMoment()).toBe(true);        // the 0.4 s pause between the lines: a click here once walked her off
    vi.advanceTimersByTime(400);
    e.voiceEnded('audio/voice/b.mp3');
    expect(e.isLockedMoment()).toBe(true);
    vi.advanceTimersByTime(500);
    expect(e.getFlags().got_up).toBe('true');
    expect(e.isLockedMoment()).toBe(false);       // over: clicks play at once again
  });

  it('a sequence with no locked line is never a locked moment', () => {
    const e = new AdventureEngine(adventure());
    vi.advanceTimersByTime(1000); e.voiceEnded('audio/voice/a.mp3'); vi.advanceTimersByTime(400);
    e.voiceEnded('audio/voice/b.mp3'); vi.advanceTimersByTime(500);
    expect(e.isLockedMoment()).toBe(false);
    e.interact('bird', 'look');
    expect(e.isLockedMoment()).toBe(false);
    vi.advanceTimersByTime(2000);
    expect(e.getFlags().flew).toBe('true');
    expect(e.isLockedMoment()).toBe(false);
  });

  it('a pose begun in a locked beat holds the moment until its `then` has run, and a locked sequence there holds on', () => {
    // the Marguerite's climax: W-H-O said, then her answer struck on the plates (a play_pose), and only in its
    // `then` the rest of the scene; a click in the pose once walked her off to the funnel
    const a = adventure();
    a.character = { sprite_sets: { strike: { columns: 1, frame_rate: 6 } } } as unknown as Adventure['character'];
    (a.objects as unknown[]).push(obj('plates', [{ verb: 'hand', when: [], then: [{ type: 'sequence', beats: [
      { effects: [{ type: 'message', text: 'Who.', lock_input: true }] },
      { wait: 0.5, effects: [{ type: 'play_pose', steps: [{ sprite_set: 'strike', seconds: 3 }], then: [{ type: 'sequence', beats: [
        { wait: 2.5, effects: [{ type: 'message', text: 'A long time.', lock_input: true }] },
        { wait: 1, effects: [flag('up')] },
      ] }] }] },
    ] }] }]));
    (a.views[0].objects as string[]).push('plates');
    const e = new AdventureEngine(a);
    vi.advanceTimersByTime(1000); e.voiceEnded('audio/voice/a.mp3'); vi.advanceTimersByTime(400);
    e.voiceEnded('audio/voice/b.mp3'); vi.advanceTimersByTime(500);
    expect(e.isLockedMoment()).toBe(false);
    e.interact('plates', 'hand');
    for (let t = 0; t < 7; t += 0.25) {
      expect(e.isLockedMoment()).toBe(true);       // every quarter second from the first line to the last beat
      vi.advanceTimersByTime(250);
    }
    expect(e.getFlags().up).toBe('true');
    vi.advanceTimersByTime(5000);                // "A long time." read out: since round 17 the moment holds till then
    expect(e.isLockedMoment()).toBe(false);
  });

  it('a sequence marked lock_input holds with no locked line: its pose, then the cutscene it starts (a climax in pictures)', () => {
    // Halfmoon's round 24: the strike, the lamp catching (a pose's hold step) and the cutscene's beat, no line said;
    // a click on the log walked him off the lit lamp mid-payoff
    const a = adventure();
    a.character = { sprite_sets: { strike: { columns: 1, frame_rate: 6 }, reach: { columns: 1, frame_rate: 6 } } } as unknown as Adventure['character'];
    (a.objects as unknown[]).push(obj('lamp', [{ verb: 'hand', when: [], then: [{ type: 'sequence', lock_input: true, beats: [
      { effects: [{ type: 'play_pose', steps: [{ sprite_set: 'strike', seconds: 1.3 }, { sprite_set: 'reach', seconds: 4.2, effects: [flag('lit')] }],
        then: [{ type: 'play_cutscene', cutscene: 'lamp_lit', then: [flag('card')] }] }] },
    ] }] }]));
    (a.views[0].objects as string[]).push('lamp');
    const e = new AdventureEngine(a);
    vi.advanceTimersByTime(1000); e.voiceEnded('audio/voice/a.mp3'); vi.advanceTimersByTime(400);
    e.voiceEnded('audio/voice/b.mp3'); vi.advanceTimersByTime(500);
    e.interact('lamp', 'hand');
    for (let t = 0; t < 5.5; t += 0.25) {
      expect(e.isLockedMoment()).toBe(true);
      vi.advanceTimersByTime(250);
    }
    expect(e.getFlags().lit).toBe('true');
    // the cutscene the pose's `then` started is part of the moment while it plays (a click under it once walked him)
    expect(e.getCutscene()?.id).toBe('lamp_lit');
    vi.advanceTimersByTime(5000);
    expect(e.isLockedMoment()).toBe(true);
    e.finishCutscene();
    expect(e.getFlags().card).toBe('true');
    expect(e.isLockedMoment()).toBe(false);
  });

  it('a pose begun outside a staged moment holds nothing', () => {
    const a = adventure();
    a.character = { sprite_sets: { strike: { columns: 1, frame_rate: 6 } } } as unknown as Adventure['character'];
    (a.objects as unknown[]).push(obj('plates', [{ verb: 'hand', when: [], then: [
      { type: 'play_pose', steps: [{ sprite_set: 'strike', seconds: 3 }], then: [flag('up')] }] }]));
    (a.views[0].objects as string[]).push('plates');
    const e = new AdventureEngine(a);
    vi.advanceTimersByTime(1000); e.voiceEnded('audio/voice/a.mp3'); vi.advanceTimersByTime(400);
    e.voiceEnded('audio/voice/b.mp3'); vi.advanceTimersByTime(500);
    e.interact('plates', 'hand');
    expect(e.isLockedMoment()).toBe(false);
    vi.advanceTimersByTime(3000);
    expect(e.getFlags().up).toBe('true');
  });

  it('a locked line still waiting its turn behind the line being said holds the moment until it is said', () => {
    // the climax's last beat ran while Teo's line was still being said: "I'm coming up" waited its turn in the queue,
    // and a click in that wait walked her off (and hushed the line)
    const a = adventure();
    (a.objects as unknown[]).push(obj('plates', [{ verb: 'hand', when: [], then: [{ type: 'sequence', beats: [
      { effects: [{ type: 'message', text: 'Ida? The Corbetts are hauling their charge. What did you say to them, love? Tell me.', lock_input: true }] },
      { wait: 0.2, effects: [{ type: 'message', text: "His name. I'm coming up.", lock_input: true }] },
    ] }] }]));
    (a.views[0].objects as string[]).push('plates');
    const e = new AdventureEngine(a);
    vi.advanceTimersByTime(1000); e.voiceEnded('audio/voice/a.mp3'); vi.advanceTimersByTime(400);
    e.voiceEnded('audio/voice/b.mp3'); vi.advanceTimersByTime(500);
    e.interact('plates', 'hand');
    vi.advanceTimersByTime(300);                 // the last beat has run: its line waits behind Teo's
    expect(e.getMessages().join(' ')).not.toContain('His name');
    expect(e.isLockedMoment()).toBe(true);
    vi.advanceTimersByTime(15000);
    expect(e.getMessages().join(' ')).toContain('His name');
    expect(e.isLockedMoment()).toBe(false);       // said and its reading time over (still on screen)
  });

  it('the last locked line holds the moment while it is said, voiced or read, and lets go once it ends or is skipped', () => {
    // the Marguerite's round 17: the climax's last beat had run, "His name. Teo, I'm coming up." was still being said,
    // and a Look on the hull cut it off
    const a = adventure();
    (a.objects as unknown[]).push(obj('plates', [{ verb: 'hand', when: [], then: [{ type: 'sequence', beats: [
      { effects: [{ type: 'message', text: 'STOP.', lock_input: true }] },
      { wait: 1, effects: [{ type: 'message', text: "His name. Teo, I'm coming up.", voice: 'audio/voice/up.mp3', lock_input: true }] },
    ] }] }]));
    (a.views[0].objects as string[]).push('plates');
    const e = new AdventureEngine(a);
    vi.advanceTimersByTime(1000); e.voiceEnded('audio/voice/a.mp3'); vi.advanceTimersByTime(400);
    e.voiceEnded('audio/voice/b.mp3'); vi.advanceTimersByTime(500);
    e.interact('plates', 'hand');
    vi.advanceTimersByTime(5000);
    expect(e.getMessages()).toEqual(["His name. Teo, I'm coming up."]);
    expect(e.isLockedMoment()).toBe(true);        // every beat has run; the line is still being said
    e.voiceEnded('audio/voice/up.mp3');
    vi.advanceTimersByTime(10000);
    expect(e.isLockedMoment()).toBe(false);
    // skipped: a click only skips it, and the moment is over with it
    e.interact('plates', 'hand');
    vi.advanceTimersByTime(5000);
    expect(e.isLockedMoment()).toBe(true);
    e.skipLine('audio/voice/up.mp3');
    expect(e.isLockedMoment()).toBe(false);
  });

  it('an unlocked line on screen holds nothing', () => {
    const e = new AdventureEngine(adventure());
    vi.advanceTimersByTime(1000); e.voiceEnded('audio/voice/a.mp3'); vi.advanceTimersByTime(400);
    e.voiceEnded('audio/voice/b.mp3'); vi.advanceTimersByTime(500);
    e.interact('bird', 'look');
    expect(e.getMessages()).toEqual(['A bird.']);
    expect(e.isLockedMoment()).toBe(false);
  });
});

describe('a locked moment forgets its words when it is over (the Marguerite\'s round 18)', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });
  it('the same words said later without lock_input are not part of a moment', () => {
    const a = adventure();
    (a.objects as unknown[]).push(obj('log', [{ verb: 'look', when: [], then: [{ type: 'message', text: 'Still here.' }] }]));
    (a.views[0].objects as string[]).push('log');
    const e = new AdventureEngine(a);
    vi.advanceTimersByTime(1000); e.voiceEnded('audio/voice/a.mp3'); vi.advanceTimersByTime(400);
    e.voiceEnded('audio/voice/b.mp3'); vi.advanceTimersByTime(500);
    vi.advanceTimersByTime(8000);
    expect(e.isLockedMoment()).toBe(false);
    e.interact('log', 'look');                   // "Still here." again, a plain Look this time
    expect(e.getMessages()).toContain('Still here.');
    expect(e.isLockedMoment()).toBe(false);
  });
  it('an object with no interactions answers nothing and never throws', () => {
    const a = adventure();
    const bare = obj('rock', []) as Record<string, unknown>; delete bare.interactions;
    (a.objects as unknown[]).push(bare);
    (a.views[0].objects as string[]).push('rock');
    const e = new AdventureEngine(a);
    expect(() => e.interact('rock', 'look')).not.toThrow();
  });
});
