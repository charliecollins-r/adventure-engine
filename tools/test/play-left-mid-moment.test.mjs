// play.cjs's leftMidMoment: a route step that leaves a room while a staged moment still plays there is an error
// (a player's click is held until it is over), and one that leaves while the last action has beats to come a warning.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { leftMidMoment } = require('../playthrough/play.cjs');

test('staying in the room is never flagged', () => {
  assert.equal(leftMidMoment({ view: 'stern', locked: true, chain: true }, { view: 'stern' }), null);
});

test('leaving mid staged moment is an error', () => {
  const r = leftMidMoment({ view: 'stern', locked: true, chain: false }, { view: 'funnel' });
  assert.match(r.error, /stern for funnel/);
});

test('leaving with the last action still playing is a warning', () => {
  const r = leftMidMoment({ view: 'stern', locked: false, chain: true }, { view: 'funnel' });
  assert.ok(r.warning && !r.error);
});

test('leaving a room at rest is fine', () => {
  assert.equal(leftMidMoment({ view: 'stern', locked: false, chain: false }, { view: 'funnel' }), null);
});
