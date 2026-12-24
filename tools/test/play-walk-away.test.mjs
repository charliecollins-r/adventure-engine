// play.cjs's walkAwayVerdict: an exit clicked every 1.5 s through a staged moment must be held until its last line
// has been said and the moment is over (the Marguerite's round 16: after W-H-O she walked off to the funnel).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { walkAwayVerdict } = require('../playthrough/play.cjs');
const S = (view, locked, ...lines) => ({ view, locked, lines });

test('every click held until the last line, then the moment ends: ok', () => {
  const r = walkAwayVerdict([S('stern', true, 'STOP.'), S('stern', true, 'W, H, O.'), S('stern', true, "His name. Teo, I'm coming up."), S('stern', false, "His name. Teo, I'm coming up.")], 'stern', "I'm coming up");
  assert.deepEqual(r, { ok: true, clicks: 4, heardAt: 3 });
});

test('a click that walks her off mid-moment is an error', () => {
  const r = walkAwayVerdict([S('stern', true, 'STOP.'), S('funnel', false), S('funnel', true, 'A long time, nothing.')], 'stern', "I'm coming up");
  assert.match(r.error, /walked off to funnel at sample 2 of 3, before "I'm coming up" was said/);
});

test('leaving while the last line still holds the moment is an error', () => {
  const r = walkAwayVerdict([S('stern', true, "I'm coming up"), S('funnel', true, "I'm coming up")], 'stern', "I'm coming up");
  assert.match(r.error, /while the moment still played/);
});

test('a line never said is an error', () => {
  const r = walkAwayVerdict([S('stern', false), S('stern', false)], 'stern', "I'm coming up");
  assert.match(r.error, /never said/);
});

// round 17: the clicks land on the water and on the hero too, and none may be answered while the moment plays
const LOCKED = new Set(['STOP.', 'W, H, O.', "His name. Teo, I'm coming up."]);

test('a click on the water answered mid-moment is an error (176ea20: "Water, and the light moving in it.")', () => {
  const r = walkAwayVerdict([S('stern', true, 'STOP.'), S('stern', true, 'Water, and the light moving in it.'), S('stern', true, "His name. Teo, I'm coming up."), S('stern', false, "His name. Teo, I'm coming up.")], 'stern', "I'm coming up", LOCKED);
  assert.match(r.error, /answered "Water, and the light moving in it\." at sample 2 of 4 while the moment still played/);
});

test('only the moment\'s own lines while it plays, then a line after it: ok', () => {
  const r = walkAwayVerdict([S('stern', true, 'STOP.'), S('stern', true, 'W, H, O.'), S('stern', true, "His name. Teo, I'm coming up."), S('stern', false, 'Water, and the light moving in it.')], 'stern', "I'm coming up", LOCKED);
  assert.deepEqual(r, { ok: true, clicks: 4, heardAt: 3 });
});

// round 18: a real mouse click on Ida was held through the climax and her own Look said over its last line
const { strayAfterMoment } = require('../playthrough/play.cjs');
test('a line in the room after the moment that is not one of its own is a click answered late', () => {
  const r = strayAfterMoment([S('stern', false, "His name. Teo, I'm coming up."), S('stern', false, "Twenty-one years down, and I'm the first visitor.")], 'stern', LOCKED, ["His name. Teo, I'm coming up."]);
  assert.match(r.error, /answered "Twenty-one years down.*0\.2 s after the moment ended/);
});
test('the moment\'s own lines after it, then she leaves by the held way out: ok', () => {
  assert.equal(strayAfterMoment([S('stern', false, "His name. Teo, I'm coming up."), S('funnel', false, 'The funnel.')], 'stern', LOCKED), null);
});

// round 19: real clicks on the stern hull were held through the climax and its Look said after it, gone stale
const { WALK_AWAY_ALSO } = require('../playthrough/play.cjs');
test('a walk-away clicks a thing that is no way out too (the real mouse on the stern hull)', () => {
  assert.ok(WALK_AWAY_ALSO.includes('thing'));
  assert.deepEqual(WALK_AWAY_ALSO, ['empty', 'self', 'hero', 'thing']);
});
test("a thing's Look said after the moment is a click answered late", () => {
  const r = strayAfterMoment([S('stern', false, "His name. Teo, I'm coming up."), S('stern', false, "Sully's charge, on her plates. You could play it, if you had something to say.")], 'stern', LOCKED, ["His name. Teo, I'm coming up."]);
  assert.match(r.error, /answered "Sully's charge/);
});
