// The told-deed lint (tools/lint/told-deed.mjs): a first-person hand deed said over its sound with nothing on the
// hero showing it.   node --test tools/test/told-deed.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as toldDeed from '../lint/told-deed.mjs';
import { CHECKS } from '../lint/index.mjs';

const say = (text, extra = {}) => ({ type: 'message', text, ...extra });
const tap = { type: 'play_sound', sound: 'audio/tap.mp3' };
const adv = (then, lint = true, extra = {}) => ({
  metadata: { id: 't', title: 'T', lint: lint === null ? {} : { told_deed: lint } },
  character: { name: 'Ida' },
  views: [{ id: 'stern', objects: ['hull'] }],
  objects: [{ id: 'hull', interactions: [{ verb: 'use_item', item: 'hammer', then }] }],
  ...extra,
});

test('is one of the validator checks', () => {
  assert.equal(CHECKS['told-deed'], toldDeed);
});

test('flags a first-person hand deed said over its sound with nothing on the hero', () => {
  const ws = toldDeed.check(adv([tap, say('I tap the only answer there is.')]));
  assert.equal(ws.length, 1);
  assert.match(ws[0], /told deed: 1 action/);
  assert.match(ws[0], /hull use_item hammer/);
});

test('finds it in a sequence beat and in a puzzle widget on_solve', () => {
  const seq = { type: 'sequence', beats: [{ effects: [tap, say('I tap my name, letter by letter.')] }] };
  const ws = toldDeed.check(adv([seq], true, { puzzle_widgets: [{ id: 'morse', on_solve: [tap, say('I knock three times.')] }] }));
  assert.match(ws[0], /2 action/);
  assert.match(ws[0], /widget morse on_solve/);
});

test('passes when a pose, a sprite_set step or an animation shows it, even under a condition', () => {
  const pose = { type: 'play_pose', steps: [{ sprite_set: 'hammer_tap', seconds: 4, sound: 'audio/tap.mp3' }] };
  assert.deepEqual(toldDeed.check(adv([{ type: 'conditional_effect', when: [], then: [pose] }, say('I tap it.')])), []);
  const ida = { objects: [{ id: 'hull', interactions: [{ verb: 'use_item', item: 'hammer', then: [tap, { type: 'play_animation', object: 'ida' }, say('I tap it.')] }] },
    { id: 'ida', sprite: { frame_width: 30, frame_height: 60, scale: 2 } }] };
  assert.deepEqual(toldDeed.check(adv([], true, ida)), []);
  assert.deepEqual(toldDeed.check(adv([{ type: 'set_character', sprite_set: 'hammer_tap' }, tap, say('I tap it.')])), []);
});

test("passes without a sound, without the first person, and on someone else's line", () => {
  assert.deepEqual(toldDeed.check(adv([say('I tap it.')])), []);
  assert.deepEqual(toldDeed.check(adv([tap, say('Two taps on her plates: all is well.')])), []);
  assert.deepEqual(toldDeed.check(adv([tap, say('I tap it.', { speaker: 'teo' })])), []);
  assert.deepEqual(toldDeed.check(adv([tap, say('I tap it.', { style: 'radio' })])), []);
});

test('is opt-in, and accepts an object by id with why', () => {
  assert.deepEqual(toldDeed.check(adv([tap, say('I tap it.')], null)), []);
  assert.deepEqual(toldDeed.check(adv([tap, say('I tap it.')], { hull: 'the plates ring on their own' })), []);
  assert.equal(toldDeed.check(adv([tap, say('I tap it.')], { other: 'x' })).length, 1);
});

test('a thing shown with nothing on the hero counts like a sound, and showing it is not showing her do it', () => {
  const show = { type: 'show_object', object: 'hand_line' };
  const ws = toldDeed.check(adv([show, say('Two turns round the tree and a bowline. I throw the coil down the bank.')]));
  assert.match(ws[0], /told deed: 1 action/);
  assert.match(ws[0], /a thing appears/);
  const pose = { type: 'play_pose', steps: [{ sprite_set: 'kneel', seconds: 1, effects: [show] }] };
  assert.deepEqual(toldDeed.check(adv([pose, say('I tie it off and throw the coil down.')])), []);
  assert.deepEqual(toldDeed.check(adv([show, say('The line hangs down the bank.')])), []);
});

test('round 15: running a blade round, folding, cracking and untying are hand deeds', () => {
  for (const line of ['I run the knife round the wax and lift the lid.', 'I fold the silk tight.', 'I crack my faceplate.', 'I untie the cord.']) {
    assert.equal(toldDeed.check(adv([tap, say(line)])).length, 1, line);
  }
  assert.deepEqual(toldDeed.check(adv([tap, say('I run back to the ladder.')])), []);
});

test('round 15: an animation on a sprite under SMALL units (a lid, a latch) does not show her hands', () => {
  const withLid = (h) => ({ objects: [{ id: 'hull', interactions: [{ verb: 'use_item', item: 'knife', then: [tap, { type: 'play_animation', object: 'lid' }, say('I run the knife round the wax.')] }] },
    { id: 'lid', sprite: { frame_width: 12, frame_height: h, scale: 2 } }] });
  assert.equal(toldDeed.SMALL, 30);
  assert.equal(toldDeed.check(adv([], true, withLid(6))).length, 1);
  assert.deepEqual(toldDeed.check(adv([], true, withLid(20))), []);
});

test('round 16: easing, sliding or pulling a thing out, free or loose is a hand deed', () => {
  for (const line of ['I ease the loose page out of the log.', 'I slide the key free.', 'I pull the pin loose.', 'I work the bolt out of its socket.']) {
    assert.equal(toldDeed.check(adv([tap, say(line)])).length, 1, line);
  }
  for (const line of ['I ease back.', 'I slide out of the hatch.', 'I pull out.']) {
    assert.deepEqual(toldDeed.check(adv([tap, say(line)])), [], line);
  }
});
