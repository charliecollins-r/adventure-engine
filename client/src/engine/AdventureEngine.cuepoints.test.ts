import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const obj = (id: string, interactions: unknown[], extra: Record<string, unknown> = {}) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions, ...extra,
});
const flag = (f: string) => ({ type: 'set_flag', flag: f, value: 'true' });
const CLIP = 'audio/voice/catch.mp3';

/** A crack she fishes in (a beat at the CLINK inside the line's clip), and a round door she walks out through (an
 *  occluder shown as her feet pass its rim, then she is gone and the win comes). */
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'cue-test', title: 'Cues' }, setting: { initial_view: 'attic' },
    flags: {}, items: [],
    views: [{ id: 'attic', background_key: 'attic', objects: ['crack', 'door', 'rim'] }],
    objects: [
      obj('crack', [{ verb: 'hand', when: [], then: [{ type: 'sequence', beats: [
        { effects: [{ type: 'message', text: 'Wiggle, wiggle... CLINK! A key!', voice: CLIP }] },
        { at_voice: 2, effects: [flag('clink')] },
        { after_voice: true, effects: [flag('after')] },
      ] }] }]),
      obj('door', [{ verb: 'move', when: [], then: [{ type: 'traverse', path: [[400, 540], [400, 500], [400, 440]],
        seconds: 2, front: { object: 'rim', from_y: 460 }, hide_at_end: true, then: [flag('gone')] }] }]),
      obj('rim', [], { initially_visible: false }),
    ],
  } as unknown as Adventure;
}
const f = (e: AdventureEngine, k: string) => e.getFlags()[k] === 'true';
const visible = (e: AdventureEngine, id: string) => e.getVisibleObjects().some((o) => o.id === id);

describe('sequence at_voice (a mark inside a voiced line)', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('runs that many seconds after the clip starts, re-timed when it reports starting', () => {
    const e = new AdventureEngine(adventure());
    e.interact('crack', 'hand');
    vi.advanceTimersByTime(1000);
    e.voiceStarted(CLIP);                      // the clip starts a second late
    vi.advanceTimersByTime(1500);
    expect(f(e, 'clink')).toBe(false);         // 2.5 s after the line, 1.5 s into the clip
    vi.advanceTimersByTime(600);
    expect(f(e, 'clink')).toBe(true);          // 2 s into the clip
    expect(f(e, 'after')).toBe(false);         // the next beat still waits for the clip... (its own voice: none)
  });

  it('never later than the clip: it ends first, the mark runs', () => {
    const e = new AdventureEngine(adventure());
    e.interact('crack', 'hand');
    e.voiceStarted(CLIP);
    vi.advanceTimersByTime(500);
    e.voiceEnded(CLIP);                         // a short re-take
    expect(f(e, 'clink')).toBe(true);
  });

  it('without a clip report it counts from when the line was said', () => {
    const e = new AdventureEngine(adventure());
    e.interact('crack', 'hand');
    vi.advanceTimersByTime(2000);
    expect(f(e, 'clink')).toBe(true);
  });

  it('immediate delays (the soft-lock search) run it at once', () => {
    const e = new AdventureEngine(adventure());
    e.immediateDelays = true;
    e.interact('crack', 'hand');
    expect(f(e, 'clink')).toBe(true);
    expect(f(e, 'after')).toBe(true);
  });
});

describe('traverse front, hide_at_end and then', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('shows the occluder as his feet pass from_y, then hides him and runs then', () => {
    const e = new AdventureEngine(adventure());
    e.interact('door', 'move');
    expect(visible(e, 'rim')).toBe(false);
    vi.advanceTimersByTime(1300);              // 100 px route at 2 s: y 460 is 80 px in, at 1.6 s
    expect(visible(e, 'rim')).toBe(false);
    vi.advanceTimersByTime(400);
    expect(visible(e, 'rim')).toBe(true);
    expect(e.isHiding()).toBe(false);
    expect(f(e, 'gone')).toBe(false);
    vi.advanceTimersByTime(400);
    expect(e.isHiding()).toBe(true);
    expect(f(e, 'gone')).toBe(true);
  });

  it('immediate delays apply it all at once', () => {
    const e = new AdventureEngine(adventure());
    e.immediateDelays = true;
    e.interact('door', 'move');
    expect(visible(e, 'rim')).toBe(true);
    expect(f(e, 'gone')).toBe(true);
  });
});

describe('at_voice then after_voice', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it('the beat after the mark waits for the same clip to end', () => {
    const e = new AdventureEngine(adventure());
    e.interact('crack', 'hand');
    e.voiceStarted(CLIP);
    vi.advanceTimersByTime(2100);
    expect(f(e, 'clink')).toBe(true);
    expect(f(e, 'after')).toBe(false);
    vi.setSystemTime(Date.now() + 15000);                 // the clip plays on, long enough to read its line
    e.voiceEnded(CLIP);
    expect(f(e, 'after')).toBe(true);
  });

  it('a clip that ends before the mark lets both beats run', () => {
    const e = new AdventureEngine(adventure());
    e.interact('crack', 'hand');
    e.voiceStarted(CLIP);
    e.voiceEnded(CLIP);
    expect(f(e, 'clink')).toBe(true);
    expect(f(e, 'after')).toBe(true);
  });
});
