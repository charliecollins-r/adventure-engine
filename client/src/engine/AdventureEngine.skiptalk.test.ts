import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

// Skipping talk (ADVENTURE_SCHEMA → Skipping talk): the player can always skip a line; a new action drops the rest of
// what the last one was saying, but never a flag, item, state or point that came with those words.

const obj = (id: string, interactions: unknown[]) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions,
});
const msg = (text: string, extra: Record<string, unknown> = {}) => ({ type: 'message', text, ...extra });
const flag = (f: string) => ({ type: 'set_flag', flag: f, value: 'true' });
const look = (id: string, then: unknown[]) => obj(id, [{ verb: 'look', when: [], then }]);
const V1 = 'audio/voice/w1.mp3', V2 = 'audio/voice/w2.mp3', V3 = 'audio/voice/w3.mp3';

function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'skip-test', title: 'Skip' }, setting: { initial_view: 'cell' },
    flags: {}, items: [{ id: 'letter', name: 'Letter', description: 'A letter.' }],
    views: [{ id: 'cell', background_key: 'cell', objects: ['window', 'staged', 'bunk', 'paced', 'chained', 'fall', 'door'] }],
    puzzle_widgets: [{ id: 'lock', widget_type: 'keypad', config: { keys: ['1', '2'], solution: '12' }, on_solve: [] }],
    objects: [
      // a voiced look in three beats (each after the one before has been said), with state in the later beats
      look('window', [{ type: 'sequence', beats: [
        { effects: [msg('A window four inches wide.', { voice: V1 })] },
        { wait: 0.5, after_voice: true, effects: [msg('Mornings the sun lays a stripe.', { voice: V2 }), flag('saw_stripe')] },
        { wait: 0.5, after_voice: true, effects: [msg('Best clock in the building.', { voice: V3, journal: true }),
          { type: 'add_item', item: 'letter' }, { type: 'add_score', points: 2, id: 'window_clock' }] },
      ] }]),
      // the same, with a line the player must hear: a staged moment
      look('staged', [{ type: 'sequence', beats: [
        { effects: [msg('Listen to me.', { voice: V1, lock_input: true })] },
        { wait: 0.5, after_voice: true, effects: [msg('This matters.', { voice: V2 }), flag('staged_done')] },
      ] }]),
      look('bunk', [msg('A bunk.')]),
      // a look that opens the lock once its line has been said (Tilly's round door)
      look('door', [{ type: 'sequence', beats: [
        { effects: [msg('A puzzle lock.', { voice: V1 })] },
        { wait: 0.4, after_voice: true, effects: [{ type: 'open_widget', widget: 'lock' }] },
      ] }]),
      // unvoiced lines paced by plain pauses
      look('paced', [{ type: 'sequence', beats: [
        { effects: [msg('One.')] },
        { wait: 4, effects: [msg('Two.'), flag('two')] },
      ] }]),
      // a back-and-forth in chained delays
      look('chained', [msg('First.', { voice: V1 }),
        { type: 'delay_then', seconds: 1, chain: true, effects: [msg('Second.', { voice: V2 })] }]),
      // a death after a fall: its words come with the end of the game
      look('fall', [{ type: 'sequence', beats: [
        { effects: [msg('The floor creaks.', { voice: V1 })] },
        { wait: 0.5, after_voice: true, effects: [msg('It gives way.'), { type: 'game_over', reason: 'You fell.' }] },
      ] }]),
    ],
  } as unknown as Adventure;
}

/** What the UI does when a voice starts: the engine hears of it, and the sound is taken. */
function play(e: AdventureEngine, voice: string) { e.voiceStarted(voice); e.clearPendingSounds(); }

describe('skipping talk', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('a skip ends the line being said and the next line of the chain follows', () => {
    const e = new AdventureEngine(adventure());
    e.interact('window', 'look');
    play(e, V1);
    expect(e.getMessages()).toEqual(['A window four inches wide.']);
    expect(e.isChainBusy()).toBe(true);
    e.skipLine(V1);
    expect(e.getMessages()).toEqual([]);                       // the subtitle clears at once
    vi.advanceTimersByTime(500);                               // the beat's own breath, then the next line
    expect(e.getMessages()).toEqual(['Mornings the sun lays a stripe.']);
    expect(e.getFlags().saw_stripe).toBe('true');
    play(e, V2);
    e.skipLine(V2);
    vi.advanceTimersByTime(500);
    expect(e.getMessages()).toEqual(['Best clock in the building.']);
    expect(e.getInventoryIds()).toContain('letter');
    play(e, V3);
    e.skipLine(V3);
    expect(e.isChainBusy()).toBe(false);
    expect(e.getMessages()).toEqual([]);
  });

  it('a skip brings a beat waiting out a pause at once', () => {
    const e = new AdventureEngine(adventure());
    e.interact('paced', 'look');
    expect(e.getMessages()).toEqual(['One.']);
    e.skipLine();
    expect(e.getMessages()).toEqual(['Two.']);
    expect(e.getFlags().two).toBe('true');
    expect(e.isChainBusy()).toBe(false);
  });

  it('a new action drops what the last one had still to say, but every effect still applies', () => {
    const e = new AdventureEngine(adventure());
    e.interact('window', 'look');
    play(e, V1);
    vi.advanceTimersByTime(2000);
    e.voiceStopped(V1);                                        // the UI cut the clip off: a new click
    e.cutTalk();
    e.interact('bunk', 'look');
    expect(e.getMessages()).toEqual(['A bunk.']);
    vi.advanceTimersByTime(30000);
    // the window's later lines were never said, nor their voices played ...
    expect(e.getMessages()).not.toContain('Mornings the sun lays a stripe.');
    expect(e.getMessages()).not.toContain('Best clock in the building.');
    expect(e.getPendingSounds()).toEqual([]);
    expect(e.getQueuedLines()).toEqual([]);
    // ... but their flag, item and points came, as if they had been heard
    expect(e.getFlags().saw_stripe).toBe('true');
    expect(e.getInventoryIds()).toContain('letter');
    expect(e.getScore()).toBe(2);
    // and the words can still be read in the journal (a key line stays pinned)
    const j = e.getJournal();
    expect(j.recent.map((x) => x.text)).toContain('Best clock in the building.');
    expect(j.pinned.map((x) => x.text)).toContain('Best clock in the building.');
  });

  it('a puzzle the last action would open after its words is dropped when the player moves on', () => {
    const e = new AdventureEngine(adventure());
    e.interact('door', 'look');
    play(e, V1);
    e.voiceStopped(V1);                                        // a click on something else while the line plays
    e.cutTalk();
    e.interact('bunk', 'look');
    vi.advanceTimersByTime(5000);
    expect(e.getActiveWidget()).toBeNull();                    // the lock never covers the room
    expect(e.getMessages()).toEqual(['A bunk.']);
    // heard to the end (or skipped), the same look opens it
    const f = new AdventureEngine(adventure());
    f.interact('door', 'look');
    play(f, V1);
    f.skipLine(V1);
    vi.advanceTimersByTime(400);
    expect(f.getActiveWidget()?.id).toBe('lock');
  });

  it('cut lines leave the queue and never come in later', () => {
    const e = new AdventureEngine(adventure());
    e.interact('chained', 'look');
    play(e, V1);
    vi.advanceTimersByTime(1000);                              // "Second." is due while "First." is still being said
    expect(e.getQueuedLines()).toEqual(['Second.']);
    e.voiceStopped(V1);
    e.cutTalk();
    expect(e.getQueuedLines()).toEqual([]);
    e.interact('bunk', 'look');
    vi.advanceTimersByTime(10000);
    expect(e.getMessages()).not.toContain('Second.');
  });

  it('the same action again while it is still talking is "next line" (the chain is busy), never a restart', () => {
    const e = new AdventureEngine(adventure());
    e.interact('window', 'look');
    play(e, V1);
    expect(e.isChainBusy()).toBe(true);                        // the UI then calls skipLine instead of interact
    expect(e.isSayingLastAction()).toBe(true);
    e.skipLine(V1);
    vi.advanceTimersByTime(500);
    play(e, V2);
    expect(e.isChainBusy()).toBe(true);
    e.skipLine(V2);
    vi.advanceTimersByTime(500);
    play(e, V3);
    expect(e.isChainBusy()).toBe(false);                       // the last line: nothing more to come
    expect(e.isSayingLastAction()).toBe(true);
    e.voiceEnded(V3);
    vi.advanceTimersByTime(20000);
    expect(e.isSayingLastAction()).toBe(false);                // all said: a click now looks again
  });

  it('a staged moment (lock_input) skips line by line, and a new action never drops its lines', () => {
    const e = new AdventureEngine(adventure());
    e.interact('staged', 'look');
    play(e, V1);
    expect(e.isStagedTalk()).toBe(true);
    e.skipLine(V1);
    vi.advanceTimersByTime(500);
    expect(e.getMessages()).toEqual(['This matters.']);       // the sequence carried on
    e.cutTalk();                                               // a new click: the staged chain is not hushed
    e.interact('bunk', 'look');
    expect(e.getFlags().staged_done).toBe('true');
    // a staged moment's pauses keep their timing: a skip doesn't hurry them
    const f = new AdventureEngine(adventure());
    f.interact('staged', 'look');
    play(f, V1);
    f.skipLine(V1);
    expect(f.getMessages()).toEqual([]);
    vi.advanceTimersByTime(300);
    expect(f.getMessages()).toEqual([]);
    vi.advanceTimersByTime(200);
    expect(f.getMessages()).toEqual(['This matters.']);
  });

  it('a cut staged line still comes after the new action\'s line', () => {
    const e = new AdventureEngine(adventure());
    e.interact('staged', 'look');
    play(e, V1);
    vi.setSystemTime(Date.now() + 15000);
    e.voiceEnded(V1);                                          // heard to the end
    e.cutTalk();                                               // a click in the breath before "This matters."
    e.interact('bunk', 'look');
    vi.advanceTimersByTime(500);
    expect(e.getQueuedLines()).toEqual(['This matters.']);    // waits its turn after "A bunk."
    vi.advanceTimersByTime(5000);
    expect(e.getMessages()).toEqual(['This matters.']);
  });

  it('a death\'s words are never dropped', () => {
    const e = new AdventureEngine(adventure());
    e.interact('fall', 'look');
    play(e, V1);
    e.voiceStopped(V1);
    e.cutTalk();
    vi.advanceTimersByTime(1000);
    expect(e.isGameOver()).toBe(true);
    expect(e.getMessages()).toContain('It gives way.');
  });

  it('a skip with nothing being said changes nothing', () => {
    const e = new AdventureEngine(adventure());
    e.skipLine();
    e.cutTalk();
    expect(e.getMessages()).toEqual([]);
    expect(e.isChainBusy()).toBe(false);
  });
});
