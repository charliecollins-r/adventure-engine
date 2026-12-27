import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';
/** The clip sounded long enough for its line to be read (lineFloorSeconds): its end lets the next beat go at once. */
const played = () => vi.setSystemTime(Date.now() + 15000);

// Co-op timing (coop/session.ts): the host's game ('lead') runs its timed work on its own timers and voices and
// reports each piece; a guest's game ('follow') holds its own and runs each piece only when the host's word comes, so
// the two games run every delay, beat and clock event at the same point between the same commands.

const obj = (id: string, interactions: unknown[]) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true, interactions,
});
const msg = (text: string, extra: Record<string, unknown> = {}) => ({ type: 'message', text, ...extra });
const flag = (f: string) => ({ type: 'set_flag', flag: f, value: 'true' });
const V1 = 'audio/voice/w1.mp3', V2 = 'audio/voice/w2.mp3';

function adventure(): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'coop-timing', title: 'Timing' }, setting: { initial_view: 'cell', clock: {} },
    flags: {}, items: [{ id: 'cup', name: 'Cup', description: 'A cup.' }],
    views: [{ id: 'cell', background_key: 'cell', objects: ['window', 'door', 'bunk', 'bible', 'radio'] }],
    events: [{ id: 'yard_call', trigger: { type: 'time_after', seconds: 3 }, one_shot: true,
      effects: [msg('Yard!'), { type: 'delay_then', seconds: 1, effects: [{ type: 'add_item', item: 'cup' }] }] }],
    objects: [
      obj('window', [{ verb: 'look', when: [], then: [{ type: 'sequence', beats: [
        { effects: [msg('A window.', { voice: V1 })] },
        { after_voice: true, effects: [msg('A stripe of sun.', { voice: V2 }), flag('stripe')] },
        { wait: 2, effects: [flag('clock_seen')] },
      ] }] }]),
      // the first match changes once the delayed flag is set: a click on either side of it answers differently
      obj('door', [
        { verb: 'hand', when: [{ type: 'flag_is', flag: 'unlocked' }], then: [flag('walked_out')] },
        { verb: 'hand', when: [], then: [msg('Locked.'), { type: 'delay_then', seconds: 1.5, effects: [flag('unlocked')] }] },
      ]),
      obj('bunk', [{ verb: 'look', when: [], then: [msg('A bunk.')] }]),
      // a voiced line and an unvoiced one in one beat: the second waits for the first's voice to end
      obj('bible', [{ verb: 'look', when: [], then: [{ type: 'sequence', beats: [
        { effects: [msg('Light.', { voice: V1 })] },
        { after_voice: true, effects: [msg('Light with light.', { voice: V2 }), msg('And whatever Birdie brings.')] },
      ] }] }]),
      obj('radio', [{ verb: 'look', when: [], then: [msg('Static.', { voice: V1 }), { type: 'delay_then', seconds: 3, effects: [msg('A voice in it.')] }] }]),
    ],
  } as unknown as Adventure;
}

/** A host and a guest game in step: commands in the same scope, the host's beats delivered when `deliver` runs. */
function pair() {
  const host = new AdventureEngine(adventure()), guest = new AdventureEngine(adventure());
  const beats: { id: string; v: number }[] = [];
  host.setTiming('lead', (id, v) => beats.push({ id, v }));
  guest.setTiming('follow');
  let seq = 0;
  const both = (fn: (e: AdventureEngine) => void) => { seq++; for (const e of [host, guest]) e.withGateScope(`c${seq}`, () => fn(e)); };
  const deliver = () => { const out = beats.splice(0).map((b) => guest.hostRan(b.id, b.v)); return out; };
  return { host, guest, beats, both, deliver };
}

describe('co-op timing: the host keeps time', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it("a guest's own timer never runs its delay; the host's word does, and only then", () => {
    const { host, guest, both, deliver } = pair();
    both((e) => e.interact('door', 'hand'));
    vi.advanceTimersByTime(1600);                    // both games' timers have come
    expect(host.getFlags().unlocked).toBe('true');
    expect(guest.getFlags().unlocked).toBeUndefined();
    expect(guest.getHeldWork()).toEqual({ held: 1, due: 1 });
    expect(guest.isAtRest()).toBe(false);           // it is late, not idle: no state check now
    expect(deliver()).toEqual([true]);
    expect(guest.getFlags().unlocked).toBe('true');
    expect(guest.getHeldWork()).toEqual({ held: 0, due: 0 });
  });

  it('a click that lands between the host running a delay and the guest\'s timer gets the same answer on both', () => {
    const { host, guest, both, deliver } = pair();
    both((e) => e.interact('door', 'hand'));
    vi.advanceTimersByTime(1500);                    // the host's delay ran …
    deliver();                                       // … and its word reached the guest before the next command
    both((e) => e.interact('door', 'hand'));
    expect(host.getFlags().walked_out).toBe('true');
    expect(guest.getFlags().walked_out).toBe('true');
  });

  it("a sequence waits for the host's voice, not the guest's", () => {
    const { host, guest, both, deliver } = pair();
    both((e) => e.interact('window', 'look'));
    guest.voiceStarted(V1); guest.voiceEnded(V1);    // the guest's clip ends first: its beat still waits
    expect(guest.getFlags().stripe).toBeUndefined();
    host.voiceStarted(V1); played(); host.voiceEnded(V1);
    expect(host.getFlags().stripe).toBe('true');
    deliver();
    expect(guest.getFlags().stripe).toBe('true');
    vi.advanceTimersByTime(2000);                    // the pause after it: the guest's own timer is held again
    expect(guest.getFlags().clock_seen).toBeUndefined();
    deliver();
    expect(guest.getFlags().clock_seen).toBe('true');
    expect(guest.getMessages()).toEqual(host.getMessages());
  });

  it('a new action cuts the last one\'s talk the same way everywhere, at once', () => {
    const { host, guest, both, beats } = pair();
    both((e) => e.interact('window', 'look'));
    both((e) => { e.cutTalk(); e.interact('bunk', 'look'); });   // waiting for V1: both carry on now
    expect(host.getFlags().stripe).toBe('true');
    expect(guest.getFlags().stripe).toBe('true');
    expect(beats.length).toBe(1);                   // the host reports it; the guest has run it already, so the word
    expect(guest.hostRan(beats[0].id, beats[0].v)).toBe(true);   // is no news (not work it lacks: no state asked for)
    expect(guest.getMessages()).toEqual(host.getMessages());
  });

  it("the guest's clock follows the host's steps: the clock event and its delay land the same", () => {
    const { host, guest, deliver } = pair();
    const steps: number[] = [];
    for (let i = 0; i < 14; i++) { steps.push(0.25); host.advanceClock(0.25); }
    for (const d of steps) guest.advanceClock(d);
    expect(guest.getClock()).toBe(host.getClock());
    vi.advanceTimersByTime(1000);
    expect(host.getInventoryIds()).toContain('cup');
    expect(guest.getInventoryIds()).not.toContain('cup');
    expect(deliver()).toEqual([true, true]);         // the event's line and its delay have the same ids in both games
    expect(guest.getInventoryIds()).toContain('cup');
  });

  it("a guest whose clock came apart by a hair takes the host's clock and names the event's delay the same", () => {
    // the delay a clock event schedules is named from the clock; a guest a rounding tail away named it differently
    // and waited for a beat that never came (Blackmarsh's yard call: Dunleavy's face stayed at the door window)
    const { host, guest, deliver } = pair();
    for (let i = 0; i < 14; i++) host.advanceClock(0.25);
    guest.advanceClock(0.1); guest.advanceClock(0.2);            // 0.30000000000000004, not 0.3
    for (let i = 0; i < 13; i++) guest.advanceClock(0.25);
    guest.advanceClock(0.25 - 0.3 + 0.1);
    expect(guest.getClock()).not.toBe(host.getClock());
    vi.advanceTimersByTime(1000);
    expect(deliver()).toEqual([false, false]);       // the bug: no line or delay by those ids here
    const { host: h2, guest: g2, deliver: d2 } = pair();
    g2.advanceClock(1e-9);                           // the same hair apart
    for (let i = 0; i < 14; i++) {
      const from = h2.getClock();
      h2.advanceClock(0.25);
      g2.followClock(from); g2.advanceClock(0.25);    // the fix: the host's clock first, then its step
    }
    expect(g2.getClock()).toBe(h2.getClock());
    vi.advanceTimersByTime(1000);
    expect(d2()).toEqual([true, true]);
    expect(g2.getInventoryIds()).toContain('cup');
  });

  it('followClock is for a following game only', () => {
    const e = new AdventureEngine(adventure());
    e.advanceClock(1);
    e.followClock(5);
    expect(e.getClock()).toBe(1);
    e.setTiming('follow');
    for (const t of [NaN, -1, Infinity]) e.followClock(t);
    expect(e.getClock()).toBe(1);
    e.followClock(5);
    expect(e.getClock()).toBe(5);
  });

  it('timed work the UI owns (a walk arriving) is held for the host too, and a later command can cancel it', () => {
    const { host, guest, beats, both, deliver } = pair();
    const ran: string[] = [];
    let hw: ReturnType<AdventureEngine['deferred']>, gw: ReturnType<AdventureEngine['deferred']>;
    both((e) => { const d = e.deferred('walk', () => ran.push(e === host ? 'host' : 'guest')); if (e === host) hw = d; else gw = d; });
    gw!.trigger();                                   // the guest's walk got there first: held
    expect(ran).toEqual([]);
    hw!.trigger();
    deliver();
    expect(ran).toEqual(['host', 'guest']);
    both((e) => { const d = e.deferred('walk', () => ran.push('again')); if (e === host) hw = d; else gw = d; });
    hw!.cancel(); gw!.cancel();                      // a redirect on both
    hw!.trigger(); gw!.trigger();
    expect(beats).toEqual([]);
    expect(ran).toEqual(['host', 'guest']);
    expect(guest.getHeldWork().held).toBe(0);
  });

  it("work every game runs at once (a walk of no length) is no news when the host's word for it comes", () => {
    // clicking the bunk while standing on its spot: both games end the walk at once, the host still sends its beat,
    // and the guest used to take it for work it didn't have and ask for the host's whole state
    const { host, guest, beats, both, deliver } = pair();
    const ran: string[] = [];
    both((e) => e.deferred('walk', () => ran.push(e === host ? 'host' : 'guest')).now());
    expect(ran).toEqual(['host', 'guest']);
    expect(beats).toHaveLength(1);
    expect(deliver()).toEqual([true]);
    expect(ran).toEqual(['host', 'guest']);          // not run twice
    expect(guest.hostRan(beats[0]?.id ?? 'gone')).toBe(false);
  });

  it("the host's voice ending ends the line on a guest whose clip still plays: the next beat's lines aren't held back", () => {
    const { host, guest, both, deliver } = pair();
    both((e) => e.interact('bible', 'look'));
    guest.voiceStarted(V1);                          // started late here, still playing
    host.voiceStarted(V1); host.voiceEnded(V1);
    deliver();
    expect(guest.getMessages()).toEqual(host.getMessages());
    expect(guest.getQueuedLines()).toEqual(host.getQueuedLines());
  });

  it("a line waiting for a voice is said when the host's voice ends, not when this screen's does", () => {
    // the guest's clip started late: its last line stayed up seconds after the host's had gone
    const { host, guest, both, deliver } = pair();
    both((e) => e.interact('bible', 'look'));
    for (const e of [host, guest]) e.voiceStarted(V1);
    played();
    for (const e of [host, guest]) e.voiceEnded(V1);
    deliver();
    for (const e of [host, guest]) expect(e.getQueuedLines()).toEqual(['And whatever Birdie brings.']);
    guest.voiceStarted(V2);                          // still playing here
    host.voiceStarted(V2); played(); host.voiceEnded(V2);
    vi.advanceTimersByTime(1000);
    expect(host.getMessages()).toContain('And whatever Birdie brings.');
    expect(guest.getMessages()).not.toContain('And whatever Birdie brings.');
    deliver();
    expect(guest.getMessages()).toEqual(host.getMessages());
    expect(guest.getQueuedLines()).toEqual([]);
    guest.voiceEnded(V2);                            // its own clip ending later changes nothing
    vi.advanceTimersByTime(1000);
    expect(guest.getMessages()).toEqual(host.getMessages());
    expect(guest.getHeldWork().held).toBe(0);
  });

  it("a timed line one screen holds for its own voice and the other says at once ends up said on both, no state asked for", () => {
    for (const [late, early] of [['host', 'guest'], ['guest', 'host']] as const) {
      const { host, guest, both, deliver } = pair();
      const games = { host, guest };
      both((e) => e.interact('radio', 'look'));
      games[late].voiceStarted(V1);                  // this screen's clip still plays when the delay comes
      games[early].voiceStarted(V1); games[early].voiceEnded(V1);
      vi.advanceTimersByTime(3000);
      expect(deliver().every(Boolean)).toBe(true);   // the delay (and the line's turn if the host said it)
      games[late].voiceEnded(V1);
      vi.advanceTimersByTime(1000);
      expect(deliver().every(Boolean)).toBe(true);   // never a word the guest takes for work it lacks
      expect(guest.getMessages()).toEqual(host.getMessages());
      expect(host.getMessages()).toContain('A voice in it.');
      expect(guest.getHeldWork().held).toBe(0);
    }
  });

  it("an unknown id is refused; a game that stops following runs what was already due", () => {
    const { guest, both } = pair();
    expect(guest.hostRan('nope')).toBe(false);
    both((e) => e.interact('door', 'hand'));
    vi.advanceTimersByTime(1500);
    expect(guest.getFlags().unlocked).toBeUndefined();
    guest.setTiming('none');                         // the host left: this game plays on alone
    expect(guest.getFlags().unlocked).toBe('true');
  });

  it('alone (no timing) nothing changes: timers run as always', () => {
    const e = new AdventureEngine(adventure());
    e.interact('door', 'hand');
    vi.advanceTimersByTime(1500);
    expect(e.getFlags().unlocked).toBe('true');
    expect(e.getHeldWork()).toEqual({ held: 0, due: 0 });
  });
});
