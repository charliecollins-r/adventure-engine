// object.enter / object.leave checks (tools/lint/comings.mjs): the validator's path, number and verb checks, and the
// leavesOn() helper the words-picture, reactions and showcase-checklist lints use to count a leave as drawn.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { checkObject, leavesOn } from '../lint/comings.mjs';

const spr = { file: 'sprites/coati.png', frame_width: 19, frame_height: 20, columns: 3 };
const hand = [{ verb: 'hand', then: [{ type: 'message', text: 'It trots off.' }] }];

test('a good enter and leave pass clean', () => {
  const o = { id: 'coati', sprite: spr, interactions: hand,
    enter: { path: [[1010, 476]], seconds: 3, facing: 'left', sprite: spr },
    leave: { path: [[600, 400], [1050, 380]], seconds: 2.4, facing: 'right', fade_out: 0.3 } };
  const sheets = [];
  const r = checkObject(o, (sp, ctx) => sheets.push(ctx));
  assert.deepEqual(r, { errors: [], warnings: [] });
  assert.deepEqual(sheets, ['object coati enter sprite']);   // a run's own sheet is checked like the object's
});

test('bad shapes and numbers are errors', () => {
  const o = { id: 'x', sprite: spr, interactions: hand,
    enter: { path: [[1, 'a']], seconds: -1, facing: 'up', when: { type: 'flag_is' } },
    leave: { path: [[0, 0]], speed: Infinity, verbs: ['kick'], fade_out: -2, sprite: { file: 'a.png' } } };
  const { errors } = checkObject(o);
  for (const want of ['enter: needs a "path"', 'enter: "seconds"', 'enter: facing "up"', 'enter: "when"', 'leave: "speed"',
    'leave: "verbs"', 'leave: "fade_out"', 'leave: "sprite"']) assert.ok(errors.some((e) => e.includes(want)), want);
  assert.ok(checkObject({ id: 'y', sprite: spr, leave: 'off' }).errors[0].includes('must be an object'));
});

test('off-canvas points warn, past the edge only where it comes in or runs off', () => {
  const o = { id: 'b', sprite: spr, interactions: hand,
    enter: { path: [[-150, 300], [-100, 300]], seconds: 2 },          // the second point is inside the run: off canvas
    leave: { path: [[500, -100], [1300, 300]], seconds: 2 } };        // a middle point off; the last past the margin
  const { warnings } = checkObject(o);
  assert.ok(warnings.some((w) => w.includes('enter: path point #1')));
  assert.ok(!warnings.some((w) => w.includes('enter: path point #0')));
  assert.ok(warnings.some((w) => w.includes('leave: path point #0')) && warnings.some((w) => w.includes('leave: path point #1')));
});

test('a leave with nothing to send it off, or a click that changes state, warns', () => {
  const quiet = checkObject({ id: 'q', sprite: spr, interactions: [], leave: { path: [[0, 0]], seconds: 1 } });
  assert.ok(quiet.warnings.some((w) => w.includes('nothing sends it off')));
  const stateful = checkObject({ id: 's', sprite: spr, leave: { path: [[0, 0]], seconds: 1 },
    interactions: [{ verb: 'hand', then: [{ type: 'set_flag', flag: 'f' }] }] });
  assert.ok(stateful.warnings.some((w) => w.includes('presentation only')));
  assert.ok(checkObject({ id: 'n', leave: { path: [[0, 0]] }, interactions: hand }).warnings.some((w) => w.includes('no sprite')));
});

test('leavesOn follows the engine: Hand by default, take as Hand, use as use_item, a sprite needed', () => {
  const o = { id: 'a', sprite: spr, leave: { path: [[0, 0]] } };
  assert.equal(leavesOn(o, 'hand'), true);
  assert.equal(leavesOn(o, 'take'), true);
  assert.equal(leavesOn(o, 'talk'), false);
  const v = { ...o, leave: { path: [[0, 0]], verbs: ['talk', 'use_item'] } };
  assert.equal(leavesOn(v, 'talk'), true);
  assert.equal(leavesOn(v, 'use'), true);
  assert.equal(leavesOn(v, 'hand'), false);
  assert.equal(leavesOn({ ...o, sprite: undefined }, 'hand'), false);
  assert.equal(leavesOn({ ...o, leave: { path: [] } }, 'hand'), false);
  assert.equal(leavesOn({ id: 'z' }, 'hand'), false);
});

test('leave.with: ids of objects in its room that can go; anything else warns or errors', () => {
  const objs = { b: { id: 'b', sprite: spr, leave: { path: [[0, 0]] } }, still: { id: 'still', sprite: spr }, far: { id: 'far', sprite: spr, leave: { path: [[0, 0]] } } };
  const find = (id) => objs[id];
  const same = (a, b) => b !== 'far';
  const mk = (w) => checkObject({ id: 'a', sprite: spr, interactions: hand, leave: { path: [[0, 0]], seconds: 1, with: w } }, () => {}, find, same);
  assert.deepEqual(mk(['b']), { errors: [], warnings: [] });
  assert.ok(mk('b').errors.some((e) => e.includes('"with" must be a list')));
  assert.ok(mk(['ghost']).errors.some((e) => e.includes('unknown object "ghost"')));
  assert.ok(mk(['far']).warnings.some((w) => w.includes('not in its room')));
  assert.ok(mk(['still']).warnings.some((w) => w.includes('stays put')));
  assert.ok(mk(['a']).warnings.some((w) => w.includes('itself')));
  assert.ok(mk(Array(9).fill('b')).warnings.some((w) => w.includes('the first 8')));
});
