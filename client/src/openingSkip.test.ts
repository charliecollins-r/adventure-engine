import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './engine/AdventureEngine';
import type { Adventure } from './engine/types';
import { OPENING_SKIP_IDLE_MS, OPENING_SKIP_MAX_MS, openingSkipStep, startOpeningSkip } from './openingSkip';

const now0 = 1000;
const st = (over: Partial<Parameters<typeof openingSkipStep>[2]> = {}) => ({ talking: false, lockedLine: false, busy: false, staging: false, over: false, ...over });

describe('openingSkipStep', () => {
  it('skips a locked line while it is being said', () => {
    expect(openingSkipStep(startOpeningSkip(now0), now0 + 10, st({ talking: true, lockedLine: true, busy: true }))).toBe('skip');
  });
  it('a locked line said under a pose or a walk waits for it to end, then is skipped', () => {
    const s = startOpeningSkip(now0);
    expect(openingSkipStep(s, now0 + 10, st({ talking: true, lockedLine: true, busy: true, staging: true }))).toBe('wait');
    expect(openingSkipStep(s, now0 + 4000, st({ talking: true, lockedLine: true, busy: true }))).toBe('skip');
  });
  it('waits for what is staged between lines (a beat, a pose, a walk, a held lock)', () => {
    const s = startOpeningSkip(now0);
    expect(openingSkipStep(s, now0 + 10, st({ busy: true }))).toBe('wait');
    expect(openingSkipStep(s, now0 + 5000, st({ busy: true, talking: true }))).toBe('wait');   // an unlocked line mid-chain
  });
  it('stops at a line that does not lock input: that one is the player\'s', () => {
    expect(openingSkipStep(startOpeningSkip(now0), now0 + 10, st({ talking: true }))).toBe('done');
  });
  it('stops once nothing has been said or staged for a moment, not before', () => {
    const s = startOpeningSkip(now0);
    expect(openingSkipStep(s, now0 + 100, st())).toBe('wait');
    expect(openingSkipStep(s, now0 + 100 + OPENING_SKIP_IDLE_MS - 1, st())).toBe('wait');
    expect(openingSkipStep(s, now0 + 100 + OPENING_SKIP_IDLE_MS, st())).toBe('done');
  });
  it('a line after a quiet moment starts the count again', () => {
    const s = startOpeningSkip(now0);
    openingSkipStep(s, now0 + 100, st());
    expect(openingSkipStep(s, now0 + 300, st({ talking: true, lockedLine: true }))).toBe('skip');
    expect(openingSkipStep(s, now0 + 400, st())).toBe('wait');
    expect(openingSkipStep(s, now0 + 400 + OPENING_SKIP_IDLE_MS - 1, st())).toBe('wait');
  });
  it('stops when the player takes over, the game ends, or the cap is reached', () => {
    expect(openingSkipStep(startOpeningSkip(now0), now0 + 10, st({ over: true, talking: true, lockedLine: true }))).toBe('done');
    expect(openingSkipStep(startOpeningSkip(now0), now0 + OPENING_SKIP_MAX_MS, st({ talking: true, lockedLine: true }))).toBe('done');
  });
});

// The promise: state ends exactly as if the lines had played. A landing of locked, voiced lines with deeds between
// them, once heard out and once skipped by the driver above.
const V = (n: number) => `audio/voice/land_${n}.mp3`;
const msg = (text: string, n: number) => ({ type: 'message', text, voice: V(n), lock_input: true });
function landing(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'landing', title: 'Landing' }, setting: { initial_view: 'room' },
    flags: {}, items: [{ id: 'letter', name: 'Letter', description: 'A letter.' }],
    views: [{ id: 'room', background_key: 'room', objects: ['start', 'box'] }],
    objects: [
      { id: 'start', name: 'start', description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
        initial_state: 'default', initially_visible: true, interactions: [{ verb: 'look', when: [], then: [{ type: 'sequence', beats: [
          { effects: [msg('Dozed off over my letter.', 1), { type: 'set_flag', flag: 'woke', value: 'true' }] },
          { wait: 0.4, after_voice: true, effects: [msg('The lamp is out.', 2), { type: 'add_item', item: 'letter' }, { type: 'show_object', object: 'box' }] },
          { wait: 1.5, effects: [{ type: 'set_state', object: 'box', state: 'open' }] },
          { wait: 0.4, after_voice: true, effects: [msg('And a ship is coming.', 3), { type: 'add_score', points: 1, id: 'landed' },
            { type: 'delay_then', seconds: 2, effects: [{ type: 'set_flag', flag: 'later', value: 'true' }] }] },
        ] }] }] },
      { id: 'box', name: 'box', description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
        initial_state: 'shut', initially_visible: false, interactions: [] },
    ],
  } as unknown as Adventure;
}
const voiceOf = (e: AdventureEngine) => e.getPendingSounds().find((s) => s.includes('voice/')) ?? null;
const facts = (e: AdventureEngine) => { const s = e.snapshot() as unknown as Record<string, unknown>; return JSON.stringify({ flags: e.getFlags(), items: e.getInventoryIds(), score: e.getScore(), vis: e.getVisibleObjects().map((o) => o.id), s }); };

describe('skipping the landing leaves the game where hearing it out does', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  /** Play the landing; `skip` drives it as AdventurePlayer does after Skip intro, else each voice plays 6 s. */
  function run(skip: boolean) {
    const e = new AdventureEngine(landing());
    e.interact('start', 'look');
    const s = startOpeningSkip(0);
    let playing: string | null = null, endsAt = 0, skipped = 0;
    for (let t = 0; t < 60000; t += 60) {
      const v = voiceOf(e);
      if (v) { e.voiceStarted(v); e.clearPendingSounds(); playing = v; endsAt = t + 6000; }
      if (playing && t >= endsAt) { e.voiceEnded(playing); playing = null; }
      if (skip) {
        const step = openingSkipStep(s, t, { talking: !!playing || e.isTalking() || e.isChainBusy(), lockedLine: e.getMessages().length > 0, busy: e.isBusy({ lines: false }), staging: e.isStaging(), over: false });
        if (step === 'skip') { e.skipLine(playing ?? undefined); playing = null; skipped++; }
      }
      vi.advanceTimersByTime(60);
    }
    return { e, skipped };
  }

  it('every flag, item, state, point and delayed deed lands either way; only the waiting differs', () => {
    const heard = run(false), skippedRun = run(true);
    expect(skippedRun.skipped).toBe(3);
    expect(skippedRun.e.getFlags()).toMatchObject({ woke: 'true', later: 'true' });
    expect(skippedRun.e.getInventoryIds()).toEqual(['letter']);
    expect(facts(skippedRun.e)).toBe(facts(heard.e));
  });
});
