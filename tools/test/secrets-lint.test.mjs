#!/usr/bin/env node
/** The secrets lint (setting.secrets) and the unknown-keys lint on a secret.  node --test tools/test/secrets-lint.test.mjs */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as secrets from '../lint/secrets.mjs';
import * as unknownKeys from '../lint/unknown-keys.mjs';
import { buildSchemaKeys } from '../lint/schema-keys.mjs';

const game = (list, extra = {}) => ({
  metadata: { id: 't', title: 'T' }, flags: { lit: 'true' },
  setting: { initial_view: 'r', secrets: list, ...extra },
  views: [{ id: 'r', objects: ['cat'] }],
  objects: [{ id: 'cat', interactions: [{ verb: 'talk', when: [], then: [{ type: 'set_flag', flag: 'petted' }] }] }],
});
const fine = { id: 'cat', title: 'Petted the cat', when: [{ type: 'flag_is', flag: 'petted' }, { type: 'flag_is', flag: 'lit' }], points: 1, line: { text: 'Good cat.' } };

test('a well-made secret passes', () => {
  assert.deepEqual(secrets.check(game([fine])), []);
  assert.deepEqual(secrets.check(game(undefined)), []);
});

test('ids, titles, conditions, points, line and secrets_reveal are checked', () => {
  const w = secrets.check(game([fine, { ...fine }, { id: 'x', title: '', when: [] }, { id: 'y', title: 'Y', when: [{ type: 'flag_is', flag: 'petted' }], points: -1, line: 'hi' }], { secrets_reveal: 'all' }));
  const has = (re) => assert.ok(w.some((x) => re.test(x)), `${re} in\n${w.join('\n')}`);
  has(/secrets_reveal is "all"/);
  has(/the id "cat" is used twice/);
  has(/\(x\) has no title/);
  has(/\(x\) needs a non-empty "when"/);
  has(/\(y\): points must be a positive number/);
  has(/\(y\): line must be/);
});

test('a secret on a flag nothing sets can never be found', () => {
  const w = secrets.check(game([{ id: 'z', title: 'Z', when: [{ type: 'flag_is', flag: 'unicorn' }, { type: 'flag_is', flag: 'petted', value: 'twice' }] }]));
  assert.equal(w.length, 1);
  assert.match(w[0], /\(z\) can never be found: nothing sets unicorn=true, petted=twice/);
});

test('unknown keys inside a secret', () => {
  const w = unknownKeys.check(game([{ ...fine, effects: [] }]), {}, buildSchemaKeys());
  assert.ok(w.some((x) => /effects/.test(x) && /secret/.test(x)), w.join('\n'));
});
