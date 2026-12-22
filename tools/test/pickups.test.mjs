// The pickups lint (tools/lint/pickups.mjs): a thing taken as an item must be seen taken, the hand on it first.
//   node --test tools/test/pickups.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as pickups from '../lint/pickups.mjs';

const game = (hand, lint = true, extra = {}) => ({
  metadata: { lint: lint === null ? {} : { pickups: lint } },
  character: { sprite_sets: { kneel: { frame_rate: 0 }, grab: { frame_rate: 6 } } },
  views: [{ id: 'room', walk_area: { floor: [[0, 0], [9, 0], [9, 9]] }, objects: ['machete', ...(extra.objs || [])] }],
  objects: [{ id: 'machete', sprite: { file: 'm.png' }, visible_when: [{ type: 'not_has_item', item: 'machete' }],
    interactions: [{ verb: 'hand', then: hand }] }, ...(extra.defs || [])],
});
const ADD = { type: 'add_item', item: 'machete' };

test('off unless opted in', () => {
  assert.deepEqual(pickups.check(game([ADD], null)), []);
});

test('a bare pickup has no reach', () => {
  const w = pickups.check(game([ADD, { type: 'message', text: 'Got it.' }]));
  assert.equal(w.length, 1); assert.match(w[0], /no reach.*room: machete hand/);
});

test('the item on a still first step is gone before the grab; on a second step it is fine', () => {
  const first = pickups.check(game([{ type: 'play_pose', steps: [{ sprite_set: 'kneel', seconds: 1, effects: [ADD] }] }]));
  assert.equal(first.length, 1); assert.match(first[0], /before the grab/);
  const at0 = pickups.check(game([{ type: 'play_pose', steps: [{ sprite_set: 'kneel', seconds: 1, at_frame: 2, effects: [ADD] }] }]));
  assert.match(at0[0], /before the grab/, 'at_frame on a still sheet lands at once');
  assert.deepEqual(pickups.check(game([{ type: 'play_pose', steps: [{ sprite_set: 'kneel', seconds: 0.5 },
    { sprite_set: 'kneel', seconds: 0.6, effects: [ADD] }] }])), []);
  assert.deepEqual(pickups.check(game([{ type: 'play_pose', steps: [{ sprite_set: 'grab', seconds: 1, at_frame: 3, effects: [ADD] }] }])), []);
  assert.deepEqual(pickups.check(game([{ type: 'play_pose', steps: [{ sprite_set: 'kneel', seconds: 1 }], then: [ADD] }])), []);
});

test('a hide_object or a flag counts; carried off or accepted does not warn', () => {
  const g = game([{ type: 'add_item', item: 'x' }, { type: 'hide_object', object: 'machete' }]);
  assert.equal(pickups.check(g).length, 1);
  const f = game([{ type: 'add_item', item: 'x' }, { type: 'set_flag', flag: 'took' }]);
  f.objects[0].visible_when = [{ type: 'flag_not', flag: 'took' }];
  assert.equal(pickups.check(f).length, 1);
  assert.deepEqual(pickups.check(game([ADD, { type: 'move_object', object: 'machete', path: [[1, 1]] }])), []);
  assert.deepEqual(pickups.check(game([ADD], { machete: 'taken in a close-up' })), []);
});

test('told pickup: his own "I take" over an item with nothing on him, opt-in (Blackmarsh round 24)', () => {
  const told = (then, lint = { pickups: true, told_pickups: true }) => {
    const g = game(then); g.metadata.lint = lint; g.character.name = 'Gus';
    g.objects[0].visible_when = undefined; g.objects[0].sprite = undefined;   // nothing in the room goes
    return pickups.check(g);
  };
  const add = { type: 'add_item', item: 'hair' };
  const w = told([add, { type: 'message', text: 'I pocket the hair. Gross.' }]);
  assert.equal(w.length, 1); assert.match(w[0], /told pickup.*room: machete hand \("I pocket"\)/);
  assert.deepEqual(told([add, { type: 'message', text: 'I pocket the hair.' }], { pickups: true }), [], 'off unless told_pickups');
  assert.deepEqual(told([add, { type: 'message', text: '"Take it," he says. I take it.', speaker: 'Tank' }]), [], 'another speaker hands it over');
  assert.deepEqual(told([add, { type: 'message', text: 'Mine now.' }]), [], 'no taking word');
  assert.deepEqual(told([{ type: 'play_pose', steps: [{ sprite_set: 'kneel', seconds: 0.5 }, { sprite_set: 'kneel', seconds: 0.5, effects: [add] }] },
    { type: 'message', text: 'I take the hair.' }]), [], 'shown on him');
});
