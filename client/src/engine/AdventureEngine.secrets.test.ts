import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import type { Adventure } from './types';
import { stateHash } from '../coop/stateHash';

const obj = (id: string, flag: string) => ({
  id, name: id, description: '', position: { x: 0, y: 0 }, size: { width: 10, height: 10 }, visual: { color: '', label: '' },
  initial_state: 'default', initially_visible: true,
  interactions: [{ verb: 'hand', when: [], then: [{ type: 'set_flag', flag }, { type: 'message', text: `took ${id}` }] }],
});

/** A room with three things to take; two secrets: all three taken (2 points, a line), and the bell alone. */
function adventure(extra: Record<string, unknown> = {}): Adventure {
  return {
    schema_version: '1.0', metadata: { id: 'secrets-test', title: 'Secrets' },
    setting: {
      initial_view: 'room', max_score: 1,
      secrets: [
        { id: 'all_three', title: 'Took everything', when: [{ type: 'flag_is', flag: 'a' }, { type: 'flag_is', flag: 'b' }, { type: 'flag_is', flag: 'c' }], points: 2, line: { text: 'That is everything.' } },
        { id: 'bell', title: 'Rang it', when: [{ type: 'flag_is', flag: 'c' }] },
      ],
      ...extra,
    },
    flags: {}, items: [],
    views: [{ id: 'room', background_key: 'r', objects: ['apple', 'pear', 'bell'] }],
    objects: [obj('apple', 'a'), obj('pear', 'b'), obj('bell', 'c')],
  } as unknown as Adventure;
}

const said = (e: AdventureEngine) => [...e.getMessages(), ...e.getQueuedLines()];

describe('setting.secrets', () => {
  it('the status line counts them with {secrets} and {secrets_total}', () => {
    const e = new AdventureEngine(adventure({ status_line: [{ when: [], text: 'Secrets: {secrets} of {secrets_total}' }] }));
    expect(e.getStatusLine()).toBe('Secrets: 0 of 2');
    e.interact('bell', 'hand');
    expect(e.getStatusLine()).toBe('Secrets: 1 of 2');
  });

  it('needs every condition, fires once, and its points stay off the score', () => {
    const e = new AdventureEngine(adventure());
    e.interact('apple', 'hand'); e.interact('pear', 'hand');
    expect(e.getSecretsFound()).toEqual([]);
    expect(e.takeFoundSecrets()).toEqual([]);
    e.interact('bell', 'hand');
    expect(e.getSecretsFound()).toEqual(['all_three', 'bell']);
    expect(e.takeFoundSecrets().map((s) => s.id)).toEqual(['all_three', 'bell']);
    expect(e.takeFoundSecrets()).toEqual([]);   // taken once
    expect(said(e)).toContain('That is everything.');
    expect(e.getSecretPoints()).toBe(2);
    expect(e.getScore()).toBe(0);
    expect(e.getBonus()).toBe(0);
    e.interact('bell', 'hand');   // still holds: never found twice
    expect(e.getSecretsFound()).toEqual(['all_three', 'bell']);
    expect(e.takeFoundSecrets()).toEqual([]);
    expect(e.getSecretPoints()).toBe(2);
  });

  it('survives a save and restore (the snapshot carries them)', () => {
    const e = new AdventureEngine(adventure());
    e.interact('bell', 'hand');
    const snap = JSON.parse(JSON.stringify(e.snapshot()));   // as saves.ts stores it
    const f = new AdventureEngine(adventure());
    f.restore(snap);
    expect(f.getSecretsFound()).toEqual(['bell']);
    expect(f.takeFoundSecrets()).toEqual([]);   // a restore is no find: no toast
    f.interact('apple', 'hand'); f.interact('pear', 'hand');
    expect(f.getSecretsFound()).toEqual(['bell', 'all_three']);
  });

  it('undo goes back to before the find, and finding it again counts once', () => {
    const e = new AdventureEngine(adventure());
    e.interact('apple', 'hand'); e.interact('pear', 'hand');
    const before = e.snapshot();
    e.interact('bell', 'hand');
    expect(e.getSecretsFound()).toHaveLength(2);
    e.restore(before);
    expect(e.getSecretsFound()).toEqual([]);
    e.interact('bell', 'hand');
    expect(e.getSecretsFound()).toEqual(['all_three', 'bell']);
    expect(e.getSecretPoints()).toBe(2);
  });

  it('is part of the co-op state hash (every screen agrees on what was found)', () => {
    const e = new AdventureEngine(adventure());
    const f = new AdventureEngine(adventure());
    e.interact('bell', 'hand'); f.interact('bell', 'hand');
    expect(stateHash(e.snapshot())).toBe(stateHash(f.snapshot()));
    const g = new AdventureEngine(adventure());
    g.interact('bell', 'hand');
    const snap = g.snapshot(); snap.secrets = [];
    expect(stateHash(snap)).not.toBe(stateHash(e.snapshot()));
  });

  it('a secret with no conditions is never found (a blank `when` is no combination)', () => {
    const e = new AdventureEngine(adventure({ secrets: [{ id: 'free', title: 'Free', when: [] }] }));
    e.interact('apple', 'hand');
    expect(e.getSecretsFound()).toEqual([]);
  });

  it('an adventure without secrets is unchanged', () => {
    const e = new AdventureEngine(adventure({ secrets: undefined }));
    e.interact('bell', 'hand');
    expect(e.getSecretsFound()).toEqual([]);
    expect(e.getSecretPoints()).toBe(0);
  });
});
