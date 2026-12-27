// tools/playthrough/room-fade.cjs: its verdict on a filmed room change (Follow the Water, Dec 27 2026: the fade came
// back up onto the room he had left, then the new one cut in).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'module';

const { judge } = createRequire(import.meta.url)('../playthrough/room-fade.cjs');

// two rooms as small grey pictures: a left-bright room and a right-bright room
const N = 64 * 36;
const room = (left) => Float32Array.from({ length: N }, (_, i) => ((i % 64 < 32) === left ? 160 : 40));
const dim = (r, k) => r.map((v) => v * k);
const OLD = room(true), NEW = room(false);

test('a clean room change: the old room, black, the new room fading up', () => {
  const frames = [OLD, OLD, dim(OLD, 0.02), dim(NEW, 0.02), dim(NEW, 0.3), dim(NEW, 0.7), NEW, NEW];
  assert.deepEqual(judge(frames).problems, []);
});

test('the old room fading back up after the black is a flicker', () => {
  const frames = [OLD, dim(OLD, 0.02), dim(OLD, 0.4), dim(OLD, 0.9), NEW, NEW];
  const v = judge(frames);
  assert.ok(v.problems.some((p) => /old room after dark/.test(p)), v.problems.join('\n'));
});

test('the black coming back once the new room is up is a flicker', () => {
  const frames = [OLD, dim(NEW, 0.01), dim(NEW, 0.8), dim(NEW, 0.02), dim(NEW, 0.5), NEW];
  const v = judge(frames);
  assert.ok(v.problems.some((p) => /dark again/.test(p)), v.problems.join('\n'));
});

test('a cut with no black between is not judged', () => {
  assert.deepEqual(judge([OLD, OLD, NEW, NEW]).problems, []);
});
