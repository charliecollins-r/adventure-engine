// tools/review-check.mjs: a round's quoted word fixes checked against the build.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { check, promises } from '../review-check.mjs';

test('review check: a cut must be gone, a rewrite must be there, owner rows and prose are not read', () => {
  const round = { personas: [{ improvements: [
    { title: "Cut 'but only if you go now' from the yard call", fix: 'Cut the clause from the take.', needs_owner: false },
    { title: 'Trim', fix: "chess set → \"A lifetime of patience in thirty-two pieces.\"; 'Why help me?' → \"Too old to crawl, too stubborn to die.\"", needs_owner: false },
    { title: "Cut 'the owner line'", fix: '', needs_owner: true },
    { title: 'Make it better', fix: 'Rewrite the dummy lines in his own words.', needs_owner: false },
  ] }] };
  assert.equal(promises(round.personas[0].improvements[3]).length, 0);
  const scn = { objects: [{ interactions: [{ then: [{ type: 'message', text: "\"Yard's open. You get an hour, but only if you go now.\"" },
    { type: 'message', text: 'A lifetime of patience in thirty-two pieces.' }] }] }] };
  const r = check(round, scn);
  assert.deepEqual(r.map((x) => [x.kind, x.words, x.kept]), [
    ['cut', 'but only if you go now', false],
    ['add', 'A lifetime of patience in thirty-two pieces.', true],
    ['add', 'Too old to crawl, too stubborn to die.', false],
  ]);
});

test('review check: a quoted fragment is matched without its ellipses', () => {
  const round = { personas: [{ improvements: [
    { title: 'Vary the similes', fix: "Ring of Steel → \"…rings down the tier like a dropped tray.\"", needs_owner: false },
  ] }] };
  const scn = { objects: [{ reason: 'One stroke at 1 a.m. rings down the tier like a dropped tray. Kroll came.' }] };
  assert.deepEqual(check(round, scn).map((x) => [x.words, x.kept]), [['rings down the tier like a dropped tray.', true]]);
});
