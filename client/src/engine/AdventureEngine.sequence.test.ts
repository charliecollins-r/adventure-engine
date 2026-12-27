import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine, lineFloorSeconds } from './AdventureEngine';
import type { Adventure } from './types';

const obj = (id: string, interactions: unknown[]) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions,
});
const flag = (f: string) => ({ type: 'set_flag', flag: f, value: 'true' });

/** A hub with a monitor whose sighting is a staged moment: a line, a beat that waits for the line's voice, a timed
 *  beat, and a door out. A second monitor's sequence only plays while he stays in the hub. */
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'seq-test', title: 'Sequence' }, setting: { initial_view: 'hub' },
    flags: {}, items: [],
    views: [
      { id: 'hub', background_key: 'hub', objects: ['monitor', 'feed', 'door', 'exit_seq'] },
      { id: 'hall', background_key: 'hall', objects: [] },
    ],
    objects: [
      obj('monitor', [{ verb: 'look', when: [], then: [{ type: 'sequence', beats: [
        { effects: [{ type: 'message', text: 'Something moves on the feed.', voice: 'audio/voice/a.mp3' }, flag('one')] },
        { after_voice: true, effects: [{ type: 'message', text: 'It turns.', voice: 'audio/voice/b.mp3' }, flag('two')] },
        { after_voice: true, wait: 1, effects: [flag('three')] },
      ] }] }]),
      obj('feed', [{ verb: 'look', when: [], then: [{ type: 'sequence', in_view: true, beats: [
        { effects: [flag('f1')] },
        { wait: 2, effects: [flag('f2')] },
        { wait: 2, effects: [flag('f3')] },
      ] }] }]),
      obj('door', [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'hall' }] }]),
      obj('exit_seq', [{ verb: 'move', when: [], then: [{ type: 'sequence', beats: [{ wait: 1, effects: [{ type: 'set_view', view: 'hall' }] }] }] }]),
    ],
  } as unknown as Adventure;
}
const f = (e: AdventureEngine, k: string) => e.getFlags()[k] === 'true';

describe('sequence', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('runs the first beat at once and the next when the voice ends, then waits', () => {
    const e = new AdventureEngine(adventure());
    e.interact('monitor', 'look');
    expect(f(e, 'one')).toBe(true);
    expect(f(e, 'two')).toBe(false);
    vi.advanceTimersByTime(500);
    expect(f(e, 'two')).toBe(false);          // still waiting for the clip
    e.voiceEnded('audio/voice/a.mp3');
    expect(f(e, 'two')).toBe(true);
    expect(e.getMessages()).toEqual(['It turns.']);   // a late voiced line replaces the one on screen
    e.voiceEnded('audio/voice/b.mp3');
    expect(f(e, 'three')).toBe(false);        // then `wait` more
    vi.advanceTimersByTime(1000);
    expect(f(e, 'three')).toBe(true);
  });

  it('a quick voice holds the next beat until its line could be read (lineFloorSeconds), and a skip does not wait', () => {
    const e = new AdventureEngine(adventure());
    e.interact('monitor', 'look');
    e.voiceStarted('audio/voice/a.mp3');
    vi.advanceTimersByTime(500);
    e.voiceEnded('audio/voice/a.mp3');        // "Something moves on the feed." said in half a second
    expect(f(e, 'two')).toBe(false);
    expect(e.getMessages()).toEqual(['Something moves on the feed.']);
    expect(lineFloorSeconds('Something moves on the feed.')).toBeCloseTo(5 / 2.8 + 0.6, 5);
    vi.advanceTimersByTime(lineFloorSeconds('Something moves on the feed.') * 1000 - 500);
    expect(f(e, 'two')).toBe(true);
    const k = new AdventureEngine(adventure());
    k.interact('monitor', 'look');
    k.voiceStarted('audio/voice/a.mp3');
    k.skipLine('audio/voice/a.mp3');          // the player skips it: on at once
    expect(f(k, 'two')).toBe(true);
  });

  it('never sticks: a clip that never reports back carries on after its reading time', () => {
    const e = new AdventureEngine(adventure());
    e.interact('monitor', 'look');
    vi.advanceTimersByTime(4000);              // 1.2 s + 28 chars x 0.07 s
    expect(f(e, 'two')).toBe(true);
    e.voiceEnded('audio/voice/a.mp3');         // a late report changes nothing
    vi.advanceTimersByTime(10000);
    expect(f(e, 'three')).toBe(true);
  });

  it('in_view: leaving the room stops the remaining beats', () => {
    const e = new AdventureEngine(adventure());
    e.interact('feed', 'look');
    expect(f(e, 'f1')).toBe(true);
    vi.advanceTimersByTime(2000);
    expect(f(e, 'f2')).toBe(true);
    e.interact('door', 'move');
    vi.advanceTimersByTime(5000);
    expect(f(e, 'f3')).toBe(false);
  });

  it('an undo (restore) drops the beats still waiting', () => {
    const e = new AdventureEngine(adventure());
    const snap = e.snapshot();
    e.interact('feed', 'look');
    e.restore(snap);
    vi.advanceTimersByTime(5000);
    expect(f(e, 'f2')).toBe(false);
  });

  it('immediateDelays (the soft-lock search) runs every beat at once', () => {
    const e = new AdventureEngine(adventure());
    e.immediateDelays = true;
    e.interact('monitor', 'look');
    expect(f(e, 'three')).toBe(true);
  });

  it('a set_view inside a beat makes the object an exit', () => {
    const e = new AdventureEngine(adventure());
    expect(e.isExit('exit_seq')).toBe(true);
    expect(e.exitHint('exit_seq')).toBe('hall');
  });

  it('after_voice follows a voiced line said inside a conditional_effect branch', () => {
    const s = adventure();
    (s.objects as unknown as { id: string; interactions: unknown[] }[]).push(obj('radio', [{ verb: 'look', when: [], then: [{ type: 'sequence', beats: [
      { effects: [{ type: 'conditional_effect', when: [{ type: 'flag_not', flag: 'never' }], then: [{ type: 'message', text: 'Static, then a voice.', voice: 'audio/voice/c.mp3' }] }] },
      { after_voice: true, effects: [flag('heard')] },
    ] }] }]) as never);
    s.views[0].objects.push('radio');
    const e = new AdventureEngine(s);
    e.interact('radio', 'look');
    vi.advanceTimersByTime(500);
    expect(f(e, 'heard')).toBe(false);        // held for the branch's clip
    e.voiceEnded('audio/voice/c.mp3');
    expect(f(e, 'heard')).toBe(true);
  });
  it('after_voice after an unvoiced line waits its reading time, and a skip of that line brings it on', () => {
    const s = adventure();
    const said = 'The pipe drips, slow and steady.';   // 32 chars: 1.2 s + 2.24 s = 3.44 s to read
    (s.objects as unknown as { id: string; interactions: unknown[] }[]).push(obj('pipe', [{ verb: 'look', when: [], then: [{ type: 'sequence', beats: [
      { effects: [{ type: 'message', text: said }] },
      { after_voice: true, wait: 0.5, effects: [flag('next')] },
    ] }] }]) as never);
    s.views[0].objects.push('pipe');
    const e = new AdventureEngine(s);
    e.interact('pipe', 'look');
    vi.advanceTimersByTime(3400);
    expect(f(e, 'next')).toBe(false);         // still reading the line
    vi.advanceTimersByTime(100);
    expect(f(e, 'next')).toBe(false);         // read: now the beat's own wait
    vi.advanceTimersByTime(500);
    expect(f(e, 'next')).toBe(true);

    const e2 = new AdventureEngine(s);
    e2.interact('pipe', 'look');
    vi.advanceTimersByTime(400);
    expect(e2.getMessages()).toEqual([said]);
    e2.skipLine();                            // skipped like a voiced line: the reading wait ends
    vi.advanceTimersByTime(500);
    expect(f(e2, 'next')).toBe(true);
  });

  it('after_voice after a beat with no line at all waits only its own wait', () => {
    const s = adventure();
    (s.objects as unknown as { id: string; interactions: unknown[] }[]).push(obj('box', [{ verb: 'look', when: [], then: [{ type: 'sequence', beats: [
      { effects: [flag('a')] },
      { after_voice: true, effects: [flag('b')] },
    ] }] }]) as never);
    s.views[0].objects.push('box');
    const e = new AdventureEngine(s);
    e.interact('box', 'look');
    expect(f(e, 'b')).toBe(true);
  });
});
