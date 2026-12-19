import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine, lineReadingSeconds } from './AdventureEngine';
import type { Adventure } from './types';

const obj = (id: string, interactions: unknown[]) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions,
});
const msg = (text: string, extra: Record<string, unknown> = {}) => ({ type: 'message', text, ...extra });
const flag = (f: string) => ({ type: 'set_flag', flag: f, value: 'true' });
const look = (id: string, then: unknown[]) => obj(id, [{ verb: 'look', when: [], then }]);

/** A cell: Gus talks (a voiced line, then a line two seconds later), a cough comes through the wall on a timer, a
 *  chained line that belongs to the cell, an urgent line, a door out, and a trap that ends the game. */
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'queue-test', title: 'Queue' }, setting: { initial_view: 'cell' },
    flags: {}, items: [],
    views: [
      { id: 'cell', background_key: 'cell', objects: ['gus', 'bunk', 'wall', 'chain', 'alarm', 'door', 'trap', 'twice'] },
      { id: 'yard', background_key: 'yard', objects: [] },
    ],
    objects: [
      look('gus', [msg('"Name\'s Gus. Don\'t touch my stuff."', { voice: 'audio/voice/gus1.mp3' }),
        { type: 'delay_then', seconds: 1, effects: [msg('"And don\'t snore."', { voice: 'audio/voice/gus2.mp3' }), flag('gus_done')] }]),
      look('bunk', [msg('A bunk.')]),
      look('wall', [{ type: 'delay_then', seconds: 1, effects: [msg('Someone coughs through the wall.'), flag('coughed')] }]),
      look('chain', [msg('A long, slow line that takes a while to read through.'),
        { type: 'delay_then', seconds: 1, chain: true, effects: [msg('This belongs to the cell.')] },
        { type: 'delay_then', seconds: 1, effects: [msg('This goes anywhere.')] }]),
      look('alarm', [msg('A long, slow line that takes a while to read through.'),
        { type: 'delay_then', seconds: 1, effects: [msg('SIREN!', { interrupt: true })] }]),
      look('twice', [msg('A long, slow line that takes a while to read through.'),
        { type: 'delay_then', seconds: 1, effects: [msg('Footsteps.')] },
        { type: 'delay_then', seconds: 1.5, effects: [msg('Footsteps.')] }]),
      obj('door', [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'yard' }] }]),
      look('trap', [msg('A long, slow line that takes a while to read through.'),
        { type: 'delay_then', seconds: 1, effects: [msg('The floor gives way.'), { type: 'game_over', reason: 'You fell.' }] }]),
    ],
  } as unknown as Adventure;
}

describe('timed lines wait for the line being said', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('a timed line waits for an unvoiced line\'s reading time; its other effects apply at once', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bunk', 'look');                      // "A bunk." reads for 1.2 + 8 x 0.07 = 1.76 s
    e.interact('wall', 'look');
    expect(e.getMessages()).toEqual([]);             // (the wall has no line of its own)
    e.interact('bunk', 'look');
    vi.advanceTimersByTime(1000);                    // the cough comes due while "A bunk." is being read
    expect(e.getFlags().coughed).toBe('true');       // the state change is not held back
    expect(e.getMessages()).toEqual(['A bunk.']);
    expect(e.getQueuedLines()).toEqual(['Someone coughs through the wall.']);
    vi.advanceTimersByTime(lineReadingSeconds('A bunk.') * 1000);
    expect(e.getMessages()).toContain('Someone coughs through the wall.');
    expect(e.getQueuedLines()).toEqual([]);
  });

  it('a timed line with nothing being said comes at once', () => {
    const e = new AdventureEngine(adventure());
    e.interact('wall', 'look');
    vi.advanceTimersByTime(1000);
    expect(e.getMessages()).toEqual(['Someone coughs through the wall.']);
  });

  it('waits for a voice still playing past its reading time, then follows it (and replaces the line on screen)', () => {
    const e = new AdventureEngine(adventure());
    e.interact('gus', 'look');
    e.voiceStarted('audio/voice/gus1.mp3');
    e.clearPendingSounds();
    vi.advanceTimersByTime(10000);                   // far past the reading time: the clip is still playing
    expect(e.getFlags().gus_done).toBe('true');
    expect(e.getMessages()).toEqual(['"Name\'s Gus. Don\'t touch my stuff."']);
    expect(e.getPendingSounds()).toEqual([]);        // the second clip has not started over the first
    e.voiceEnded('audio/voice/gus1.mp3');
    vi.advanceTimersByTime(400);                     // a breath between lines
    expect(e.getMessages()).toEqual(['"And don\'t snore."']);
    expect(e.getPendingSounds()).toEqual(['audio/voice/gus2.mp3']);
  });

  it('a voice cut off by the player\'s click no longer holds the queue', () => {
    const e = new AdventureEngine(adventure());
    e.interact('gus', 'look');
    e.voiceStarted('audio/voice/gus1.mp3');
    vi.advanceTimersByTime(1000);
    expect(e.getQueuedLines()).toHaveLength(1);
    e.interact('bunk', 'look');                      // a click says its line at once
    e.voiceStopped('audio/voice/gus1.mp3');          // (the player cut Gus's clip off for it)
    expect(e.getMessages()).toEqual(['A bunk.']);
    vi.advanceTimersByTime(lineReadingSeconds('A bunk.') * 1000 + 400);
    expect(e.getMessages()).toEqual(['"And don\'t snore."']);
  });

  it('message.interrupt says it at once', () => {
    const e = new AdventureEngine(adventure());
    e.interact('alarm', 'look');
    vi.advanceTimersByTime(1000);
    expect(e.getMessages()).toContain('SIREN!');
  });

  it('the same words already waiting are not queued twice', () => {
    const e = new AdventureEngine(adventure());
    e.interact('twice', 'look');
    vi.advanceTimersByTime(1600);
    expect(e.getQueuedLines()).toEqual(['Footsteps.']);
  });

  it('leaving the room drops a chained line, but a plain delayed line still comes', () => {
    const e = new AdventureEngine(adventure());
    e.interact('chain', 'look');
    vi.advanceTimersByTime(1000);
    expect(e.getQueuedLines()).toEqual(['This belongs to the cell.', 'This goes anywhere.']);
    e.interact('door', 'move');
    vi.advanceTimersByTime(1000);
    expect(e.getMessages()).toEqual(['This goes anywhere.']);
  });

  it('a line that comes with the game\'s end is said at once; an undo drops the lines waiting', () => {
    const e = new AdventureEngine(adventure());
    const snap = e.snapshot();
    e.interact('trap', 'look');
    vi.advanceTimersByTime(1000);
    expect(e.getMessages()).toContain('The floor gives way.');
    expect(e.isGameOver()).toBe(true);
    e.restore(snap);
    e.interact('wall', 'look'); e.interact('bunk', 'look');
    vi.advanceTimersByTime(1000);
    expect(e.getQueuedLines()).toHaveLength(1);
    e.restore(snap);
    expect(e.getQueuedLines()).toEqual([]);
    vi.advanceTimersByTime(5000);
    expect(e.getMessages()).toEqual([]);
  });

  it('the soft-lock search (immediateDelays) never queues', () => {
    const e = new AdventureEngine(adventure());
    e.immediateDelays = true;
    e.interact('gus', 'look');
    expect(e.getMessages()).toContain('"And don\'t snore."');
  });
});
