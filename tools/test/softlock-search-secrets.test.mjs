#!/usr/bin/env node
/**
 * setting.secrets never change a proof: no condition can read whether a secret was found, so the search leaves them out
 * (its state, its reads, its logic fingerprint). A flag read only by a secret stays out of the state: the same states,
 * the same answers, with or without secrets.
 *
 *   node --test tools/test/softlock-search-secrets.test.mjs
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { obj, pickup, adventure, run, msg, has, setFlag, win, tmpFile } from './softlock-search-fixtures.mjs';

const states = (out) => Number((out.match(/explored (\d+) states/) || [])[1] ?? NaN);

function game(secrets) {
  const sc = adventure({
    views: [{ id: 'room', objects: ['key', 'door', 'cat', 'bell'] }],
    items: ['key'],
    devSkip: [{ label: 'key', effects: [{ type: 'add_item', item: 'key' }, { type: 'hide_object', object: 'key' }] }],
    objects: [
      pickup('key', 'key'),
      obj('door', [{ verb: 'hand', when: [has('key')], then: [win] }, { verb: 'hand', when: [], then: [msg('Locked.')] }]),
      // two flags nothing but a secret reads: with the secret's reads counted they would split every state in four
      obj('cat', [{ verb: 'talk', when: [], then: [setFlag('petted'), msg('Purr.')] }]),
      obj('bell', [{ verb: 'hand', when: [], then: [setFlag('rang'), msg('Ding.')] }]),
    ],
  });
  if (secrets) sc.setting.secrets = [{ id: 'cat_and_bell', title: 'Cat and bell', when: [{ type: 'flag_is', flag: 'petted' }, { type: 'flag_is', flag: 'rang' }], points: 2 }];
  return sc;
}

test('a proof is the same with and without setting.secrets', () => {
  const a = run(game(false), '--goal', 'win');
  const b = run(game(true), '--goal', 'win');
  assert.equal(a.code, 0, a.out + a.err);
  assert.equal(b.code, 0, b.out + b.err);
  assert.ok(Number.isFinite(states(a.out)));
  assert.equal(states(b.out), states(a.out));
  const strip = (o) => o.replace(/^.*(\d+(\.\d+)? ?m?s|elapsed).*$/gm, '');
  assert.equal(strip(b.out), strip(a.out));
});

test('adding secrets re-proves nothing: the logic fingerprint is the same (--cache)', () => {
  const cache = tmpFile('secrets-cache.json');
  const first = run(game(false), '--milestones', '--cache', cache);
  assert.equal(first.code, 0, first.out + first.err);
  const status = run(game(true), '--milestones', '--cache', cache, '--cache-status');
  assert.equal(status.code, 0, status.out + status.err);
  assert.match(status.out, /segments proven/);
  assert.doesNotMatch(status.out, /STALE/);
});
