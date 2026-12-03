// The guides carry no retired facts (tools/check-docs.mjs): a fact someone retired must not come back.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { findRetired, RETIRED } from '../check-docs.mjs';

test('the retired-facts patterns catch what they retire', () => {
  const samples = ['S.pixelate(rgb, low=(384, 216), out=(1920, 1080))', 'each room at 384x216 game pixels', 'run the five review personas',
    'master the bed to about -30 LUFS', 'Chain voiced lines by delaying each by the clip lengths before it.'];
  for (const s of samples) assert.ok(RETIRED.some(([re]) => re.test(s)), s);
  assert.ok(!RETIRED.some(([re]) => re.test('a 480x270 game drawn 4x at scale 2.0, six personas')));
});

test('no retired facts in the docs', () => {
  assert.deepEqual(findRetired(), []);
});
