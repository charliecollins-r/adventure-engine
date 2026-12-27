import { afterEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

/** The engine's seeded dice (setRandomState/getRandomState): random_message and the fallback pools pick the same line
 *  on every engine seeded alike (co-op), and previewWidgetSubmit answers as submitWidget would without doing it. */
const obj = (id: string, interactions: unknown[]) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions,
});
const LINES = Array.from({ length: 12 }, (_, i) => `Line ${i}.`);
function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'rng', title: 'RNG' },
    setting: { initial_view: 'room', fallbacks: { combine: ['Combine A.', 'Combine B.', 'Combine C.', 'Combine D.', 'Combine E.'] } },
    flags: {}, items: [{ id: 'cup', name: 'Cup', description: '' }, { id: 'rope', name: 'Rope', description: '' }],
    views: [{ id: 'room', background_key: 'room', objects: ['parrot', 'rock', 'gift', 'box'] }],
    puzzle_widgets: [{ id: 'lock', widget_type: 'keypad', max_attempts: 3,
      config: { keys: ['1', '2', '3'], solution: '123', fail_text: ['Nope.', 'Still no.', 'Third time.'] },
      on_solve: [{ type: 'set_flag', flag: 'open', value: 'true' }],
      on_fail: [{ type: 'set_flag', flag: 'failed', value: 'true' }] }],
    objects: [
      obj('parrot', [{ verb: 'talk', when: [], then: [{ type: 'random_message', messages: LINES }] }]),
      obj('rock', []),
      obj('gift', [{ verb: 'hand', when: [], then: [{ type: 'add_item', item: 'cup' }, { type: 'add_item', item: 'rope' }] }]),
      obj('box', [{ verb: 'hand', when: [], then: [{ type: 'open_widget', widget: 'lock' }] }]),
    ],
  } as unknown as Adventure;
}

/** What a run of clicks says, one line per click. */
function play(e: AdventureEngine): string[] {
  const out: string[] = [];
  e.interact('gift', 'hand');
  for (let i = 0; i < 8; i++) out.push(e.interact('parrot', 'talk').messages.join(' '));
  for (let i = 0; i < 4; i++) out.push(e.combineItems('cup', 'rope').messages.join(' '));
  for (const verb of ['hand', 'talk', 'move', 'hand']) out.push(e.interact('rock', verb).messages.join(' '));
  return out;
}

describe('seeded dice', () => {
  afterEach(() => { vi.restoreAllMocks(); });

  it('two engines seeded alike pick the same random_message lines and fallbacks', () => {
    const a = new AdventureEngine(adventure()), b = new AdventureEngine(adventure());
    a.setRandomState(1234); b.setRandomState(1234);
    const spy = vi.spyOn(Math, 'random');
    const la = play(a), lb = play(b);
    expect(la).toEqual(lb);
    expect(spy).not.toHaveBeenCalled();            // seeded: Math.random is never asked
    expect(new Set(la.slice(0, 8)).size).toBeGreaterThan(1);   // and it does vary
    for (const l of la.slice(0, 8)) expect(LINES).toContain(l);
    for (const l of la.slice(8, 12)) expect(l).toMatch(/^Combine [A-E]\.$/);
    expect(a.getRandomState()).toBe(b.getRandomState());
  });

  it('different seeds give a different run', () => {
    const a = new AdventureEngine(adventure()), b = new AdventureEngine(adventure());
    a.setRandomState(1); b.setRandomState(2);
    expect(play(a)).not.toEqual(play(b));
  });

  it('getRandomState round-trips: an engine handed the state carries on where the other is', () => {
    const a = new AdventureEngine(adventure());
    a.setRandomState(99);
    a.interact('parrot', 'talk'); a.interact('parrot', 'talk');
    const state = a.getRandomState();
    expect(typeof state).toBe('number');
    const b = new AdventureEngine(adventure());
    b.setRandomState(state);
    expect(b.getRandomState()).toBe(state);
    expect(play(b)).toEqual(play(a));
  });

  it('every pick moves the state on', () => {
    const e = new AdventureEngine(adventure());
    e.setRandomState(7);
    const s0 = e.getRandomState();
    e.interact('parrot', 'talk');
    expect(e.getRandomState()).not.toBe(s0);
  });

  it('is unseeded (null, Math.random) by default and after setRandomState(null)', () => {
    const e = new AdventureEngine(adventure());
    expect(e.getRandomState()).toBeNull();
    vi.spyOn(Math, 'random').mockReturnValue(0.99);
    expect(e.interact('parrot', 'talk').messages).toEqual([LINES[11]]);
    e.setRandomState(5);
    expect(e.getRandomState()).toBe(5);
    e.setRandomState(null);
    expect(e.getRandomState()).toBeNull();
    expect(e.interact('parrot', 'talk').messages).toEqual([LINES[11]]);
  });

  it('keeps the state a whole 32-bit number', () => {
    const e = new AdventureEngine(adventure());
    e.setRandomState(-1);
    expect(e.getRandomState()).toBe(4294967295);
    e.setRandomState(2 ** 32 + 5);
    expect(e.getRandomState()).toBe(5);
    e.setRandomState(3.7);
    expect(e.getRandomState()).toBe(3);
    for (let i = 0; i < 20; i++) {
      e.interact('parrot', 'talk');
      const s = e.getRandomState()!;
      expect(Number.isInteger(s) && s >= 0 && s < 2 ** 32).toBe(true);
    }
  });

  it('the same seed gives the same lines whatever happened before the seeding', () => {
    const a = new AdventureEngine(adventure()), b = new AdventureEngine(adventure());
    for (let i = 0; i < 3; i++) a.interact('parrot', 'talk');   // unseeded talk on one only
    a.setRandomState(42); b.setRandomState(42);
    expect(a.interact('parrot', 'talk').messages).toEqual(b.interact('parrot', 'talk').messages);
  });
});

describe('catch-all pools', () => {
  it('say every line of a pool before one comes back, never the same line twice running', () => {
    const pool = ['Talk A.', 'Talk B.', 'Talk C.'];
    for (const seed of [1, 7, 42, 1234]) {
      const adv = adventure();
      (adv.setting as { fallbacks?: unknown }).fallbacks = { talk: pool };
      const e = new AdventureEngine(adv);
      e.setRandomState(seed);
      const said = Array.from({ length: 12 }, () => e.interact('rock', 'talk').messages.join(' '));
      for (let i = 0; i < 12; i += 3) expect(new Set(said.slice(i, i + 3))).toEqual(new Set(pool));
      for (let i = 1; i < 12; i++) expect(said[i]).not.toBe(said[i - 1]);
    }
  });

  it('two engines seeded alike say the same catch-alls in the same order (co-op)', () => {
    const run = () => {
      const adv = adventure();
      (adv.setting as { fallbacks?: unknown }).fallbacks = { talk: ['One.', 'Two.', 'Three.', 'Four.'] };
      const e = new AdventureEngine(adv);
      e.setRandomState(99);
      return Array.from({ length: 10 }, () => e.interact('rock', 'talk').messages.join(' '));
    };
    expect(run()).toEqual(run());
  });
});

describe('previewWidgetSubmit', () => {
  function opened() {
    const e = new AdventureEngine(adventure());
    e.interact('box', 'hand');
    expect(e.getActiveWidget()?.id).toBe('lock');
    return e;
  }

  it('answers nothing with no widget open', () => {
    const e = new AdventureEngine(adventure());
    expect(e.previewWidgetSubmit(['1', '2', '3'])).toEqual({ solved: false, feedback: null });
  });

  it('says a right entry solves it, without solving it', () => {
    const e = opened();
    expect(e.previewWidgetSubmit(['1', '2', '3'])).toEqual({ solved: true, feedback: null });
    expect(e.getActiveWidget()?.id).toBe('lock');
    expect(e.getFlags().open).toBeUndefined();
    expect(e.submitWidget(['1', '2', '3']).solved).toBe(true);
    expect(e.getFlags().open).toBe('true');
  });

  it('gives the feedback the real submit would, attempt by attempt, and changes nothing', () => {
    const e = opened();
    const before = e.snapshot();
    for (let i = 0; i < 5; i++) {
      const p = e.previewWidgetSubmit(['3', '2', '1']);
      expect(p, `preview ${i}`).toEqual(e.previewWidgetSubmit(['3', '2', '1']));   // asking twice changes nothing
      const r = e.submitWidget(['3', '2', '1']);
      expect(p).toEqual({ solved: r.solved, feedback: r.feedback });
    }
    expect(before.flags.failed).toBeUndefined();
    expect(e.getFlags().failed).toBe('true');
  });

  it('a preview leaves the attempt count and flags alone', () => {
    const e = opened();
    for (let i = 0; i < 4; i++) e.previewWidgetSubmit(['1']);
    expect(e.snapshot().widgetAttempts).toEqual({});
    expect(e.getFlags().failed).toBeUndefined();
    expect(e.submitWidget(['1']).feedback).toBe('Nope.');
  });

  it('answers nothing once the game is over', () => {
    const s = adventure();
    (s.objects as unknown[]).push(obj('pit', [{ verb: 'move', when: [], then: [{ type: 'game_over', result: 'lose', reason: 'You fall.' }] }]));
    s.views[0].objects.push('pit');
    const e = new AdventureEngine(s);
    e.interact('box', 'hand');
    e.interact('pit', 'move');
    expect(e.isGameOver()).toBe(true);
    expect(e.previewWidgetSubmit(['1', '2', '3'])).toEqual({ solved: false, feedback: null });
  });
});
