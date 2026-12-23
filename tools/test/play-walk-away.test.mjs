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
