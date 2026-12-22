// The silent-sound lint (tools/lint/silent-sound.mjs): a line that says a sound happens over an action that plays
// none.   node --test tools/test/silent-sound.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as silentSound from '../lint/silent-sound.mjs';

const game = (then, lint = true) => ({
  metadata: { lint: { sound_words: lint } }, character: { name: 'Ida' },
  views: [{ id: 'funnel', objects: ['funnel_obj'] }],
  objects: [{ id: 'funnel_obj', interactions: [{ verb: 'hand', then }] }],
});
const say = (text) => ({ type: 'message', text });

test('a sound said over silence warns', () => {
  assert.equal(silentSound.check(game([say('It rings faintly, like a bell.')])).length, 1);
  assert.equal(silentSound.check(game([say('BONNNG. It hums through the sand.')])).length, 1);
});
test('a sound played beside it, or on a pose step, passes', () => {
  assert.equal(silentSound.check(game([{ type: 'play_sound', sound: 'audio/bell.mp3' }, say('It rings faintly.')])).length, 0);
  assert.equal(silentSound.check(game([{ type: 'play_pose', steps: [{ sprite_set: 'tap', sound: 'audio/bell.mp3' }] },
    say('It rings faintly.')])).length, 0);
});
test('a sound denied or wished for is no sound', () => {
  assert.equal(silentSound.check(game([say("I hang my weight on it. It doesn't even creak.")])).length, 0);
  assert.equal(silentSound.check(game([say('I need something that rings.')])).length, 0);
  assert.equal(silentSound.check(game([say('A fire ring of stones.')])).length, 0);
});
test('opt-in, and an accepted id is skipped', () => {
  assert.equal(silentSound.check(game([say('It rings faintly.')], false)).length, 0);
  assert.equal(silentSound.check(game([say('It rings faintly.')], { funnel_obj: 'the bed rings' })).length, 0);
});
test('a Look may name a sound the thing makes', () => {
  const s = game([]);
  s.objects[0].interactions = [{ verb: 'look', then: [say('It clangs when struck.')] }];
  assert.equal(silentSound.check(s).length, 0);
});
