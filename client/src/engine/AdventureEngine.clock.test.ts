import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

const obj = (id: string, interactions: unknown[]) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions,
});

/** One room with a talkative crate, a drone that comes in at 10 s, and clock-timed events. */
function adventure(extra: Record<string, unknown> = {}): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'clock-test', title: 'Clock' }, setting: { initial_view: 'a' },
    flags: {}, items: [],
    views: [{ id: 'a', background_key: 'a', objects: ['crate'] }, { id: 'b', background_key: 'b', objects: [] }],
    objects: [obj('crate', [{ verb: 'talk', when: [], then: [{ type: 'show_dialogue', prompt: 'Say?', choices: [{ label: 'Bye', then: [] }] }] }])],
    events: [
      { id: 'drip', one_shot: true, trigger: { type: 'time_after', seconds: 5 }, effects: [{ type: 'message', text: 'Drip.' }] },
      { id: 'early', one_shot: true, trigger: { type: 'all_of', conditions: [{ type: 'time_before', seconds: 3 }, { type: 'view_is', view: 'b' }] },
        effects: [{ type: 'message', text: 'Early in b.' }] },
      { id: 'quake', one_shot: true, trigger: { type: 'time_after', seconds: 8 }, effects: [{ type: 'visual_cue', cue: 'shake' }] },
    ],
    patrols: [{
      id: 'bot', period: 100, warn_seconds: 2, notice_seconds: 0.5, first_after: 10,
      stops: [{ views: ['a'], enter: 0, leave: 6 }],
      on_caught: [{ type: 'conditional_effect', when: [{ type: 'flag_not', flag: 'grace' }],
        then: [{ type: 'set_flag', flag: 'grace', value: 'true' }, { type: 'message', text: 'It lets you go.' }],
        else: [{ type: 'game_over', reason: 'Caught.' }] }],
    }],
    ...extra,
  } as unknown as Adventure;
}

/** Like the player's clock loop: small steps, none while the clock is held. */
function run(e: AdventureEngine, seconds: number) {
  for (let t = 0; t < seconds - 1e-9; t += 0.1) if (!e.isClockHeld()) e.advanceClock(Math.min(0.1, seconds - t));
}

describe('game clock: time triggers, holds, visual cues, spared catches', () => {
  it('time_after fires an event once the clock passes it, as the clock runs', () => {
    const e = new AdventureEngine(adventure());
    run(e, 4.8);
    expect(e.getMessages()).not.toContain('Drip.');
    run(e, 0.4);
    expect(e.getMessages()).toContain('Drip.');
  });

  it('time_before holds only early on', () => {
    const e = new AdventureEngine(adventure());
    run(e, 4);
    e.runEffects([{ type: 'set_view', view: 'b' }]);
    expect(e.getMessages()).not.toContain('Early in b.');
    const f = new AdventureEngine(adventure());
    f.runEffects([{ type: 'set_view', view: 'b' }]);
    expect(f.getMessages()).toContain('Early in b.');
  });

  it('a held clock (a voice playing) or an open dialogue stops time', () => {
    const e = new AdventureEngine(adventure());
    e.holdClock('voice', true);
    expect(e.isClockHeld()).toBe(true);
    run(e, 3);
    expect(e.getClock()).toBe(0);
    e.holdClock('voice', false);
    run(e, 1);
    expect(e.getClock()).toBeCloseTo(1, 5);
    e.interact('crate', 'talk');
    expect(e.getDialogue()).not.toBeNull();
    run(e, 3);
    expect(e.getClock()).toBeCloseTo(1, 5);
  });

  it('visual_cue gives the player a screen cue', () => {
    const e = new AdventureEngine(adventure());
    run(e, 8.2);
    const cue = e.takeScreenCue();
    expect(cue?.shake).toBeGreaterThan(0);
  });

  it('a catch that does not end the game spares him for the rest of that visit; the next visit catches', () => {
    const e = new AdventureEngine(adventure());
    run(e, 11);
    // "Drip." (5 s) is still being read in real time, so the catch's line waits its turn behind it
    expect([...e.getMessages(), ...e.getQueuedLines()]).toContain('It lets you go.');
    run(e, 4);
    expect(e.isGameOver()).toBe(false);
    run(e, 100);   // the next sweep: no second grace
    expect(e.isGameOver()).toBe(true);
  });

  it('Undo with patrolGrace pushes the patrol back: the whole warning again, and time to act', () => {
    const s = adventure();
    (s.patrols![0] as { on_caught: unknown[] }).on_caught = [{ type: 'game_over', reason: 'Caught.' }];
    const e = new AdventureEngine(s);
    run(e, 9);                       // the warning is on (it comes in at 10)
    const before = e.snapshot();
    run(e, 3);
    expect(e.isGameOver()).toBe(true);
    e.restore(before, { patrolGrace: 15 });
    run(e, 14.5);
    expect(e.isGameOver()).toBe(false);   // no warning or visit for 15 s
    run(e, 4);
    expect(e.isGameOver()).toBe(true);    // then it comes, warning first
    const plain = new AdventureEngine(s);
    run(plain, 9); const snap = plain.snapshot(); run(plain, 3);
    plain.restore(snap); run(plain, 2);
    expect(plain.isGameOver()).toBe(true); // without grace it is the same sweep again
  });

  it('hold_in_closeups: the clock waits in a close-up, but not on a security feed', () => {
    const s = adventure({ setting: { initial_view: 'a', clock: { hold_in_closeups: true } } });
    s.views.push({ id: 'zoom', background_key: 'z', back_label: 'Back', objects: [] } as never,
      { id: 'feed', background_key: 'f', back_label: 'Back', cctv: { cameras: [] }, objects: [] } as never);
    const e = new AdventureEngine(s);
    e.runEffects([{ type: 'set_view', view: 'zoom' }]);
    run(e, 2);
    expect(e.getClock()).toBe(0);
    e.runEffects([{ type: 'set_view', view: 'feed' }]);
    run(e, 2);
    expect(e.getClock()).toBeCloseTo(2, 5);
  });
});

