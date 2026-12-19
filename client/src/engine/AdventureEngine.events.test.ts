import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';

function adventure(events: unknown[]): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'events-test', title: 'Events' }, setting: { initial_view: 'room' },
    flags: {}, items: [],
    views: [{ id: 'room', background_key: 'r', objects: ['bell', 'pillow', 'clock'] }],
    objects: [
      { id: 'bell', name: 'Bell', description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true,
        interactions: [{ verb: 'hand', when: [], then: [{ type: 'add_noise', amount: 30 }, { type: 'message', text: 'DONG' }] }] },
      { id: 'pillow', name: 'Pillow', description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true,
        interactions: [{ verb: 'hand', when: [], then: [{ type: 'set_noise', amount: 0 }, { type: 'message', text: 'shh' }] }] },
      { id: 'clock', name: 'Clock', description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' }, initial_state: 'default', initially_visible: true,
        interactions: [{ verb: 'look', when: [], then: [{ type: 'message', text: 'tick' }] }] },
    ],
    events,
  } as unknown as Adventure;
}

/** Lines on screen plus timed lines waiting for the line being said (an event's line waits behind the click's). */
const said = (e: AdventureEngine) => [...e.getMessages(), ...e.getQueuedLines()];

describe('condition-triggered events', () => {
  it('fire when the trigger becomes true, again only after it was false (not one_shot)', () => {
    const e = new AdventureEngine(adventure([{ id: 'loud', trigger: { type: 'noise_above', threshold: 49 }, one_shot: false, effects: [{ type: 'message', text: 'Something listens.' }] }]));
    expect(e.interact('bell', 'hand').messages).toEqual(['DONG']);
    expect(said(e)).not.toContain('Something listens.');
    e.interact('bell', 'hand'); // 60 > 49: fires
    expect(said(e)).toContain('Something listens.');
    expect(e.getMessages()).toEqual(['DONG']);   // after the click's own line, never in its place
    e.restore(e.snapshot());   // (drop the waiting line)
    e.interact('clock', 'look'); // still true: does not fire again
    expect(said(e)).not.toContain('Something listens.');
    e.interact('pillow', 'hand'); // drops to 0
    e.interact('bell', 'hand'); e.interact('bell', 'hand'); // rises again: fires again
    expect(said(e)).toContain('Something listens.');
  });
  it('one_shot events fire once', () => {
    const e = new AdventureEngine(adventure([{ id: 'once', trigger: { type: 'noise_above', threshold: 10 }, one_shot: true, effects: [{ type: 'message', text: 'Once.' }] }]));
    e.interact('bell', 'hand'); expect(said(e)).toContain('Once.');
    e.restore(e.snapshot());
    e.interact('pillow', 'hand'); e.interact('bell', 'hand'); expect(said(e)).not.toContain('Once.');
  });
  it('can end the game', () => {
    const e = new AdventureEngine(adventure([{ id: 'caught', trigger: { type: 'noise_above', threshold: 89 }, one_shot: true, effects: [{ type: 'game_over', result: 'lose', reason: 'Found.', title: 'Caught' }] }]));
    e.interact('bell', 'hand'); e.interact('bell', 'hand'); expect(e.isGameOver()).toBe(false);
    e.interact('bell', 'hand'); e.interact('bell', 'hand');
    expect(e.isGameOver()).toBe(true);
    expect(e.getGameOverResult()).toMatchObject({ won: false, text: 'Found.', title: 'Caught' });
  });
  it('time-based triggers are not fired by actions', () => {
    const e = new AdventureEngine(adventure([{ id: 'later', trigger: { type: 'time_after', seconds: 10 }, one_shot: true, effects: [{ type: 'message', text: 'Later.' }] }]));
    e.interact('bell', 'hand');
    expect(e.getMessages()).not.toContain('Later.');
  });
});
