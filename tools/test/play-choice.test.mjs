// play.cjs's choice matching: exact label, then id, then a label prefix, then the one label containing the words.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { pickChoice } = require('../playthrough/play.cjs');

const choices = [
  { label: 'Yard' },
  { label: 'Yard time, please.' },
  { label: 'Ask about the showers.', id: 'showers' },
  { label: 'Never mind.' },
];

test('an exact label wins over a longer label that starts with it', () => {
  assert.equal(pickChoice(choices, { label: 'yard' }).index, 0);
});

test('a choice id matches when no label is exact', () => {
  assert.equal(pickChoice(choices, { id: 'showers' }).index, 2);
  assert.equal(pickChoice(choices, { label: 'showers' }).index, 2);
});

test('a label prefix matches', () => {
  assert.equal(pickChoice(choices, { label: 'Yard time' }).index, 1);
  assert.equal(pickChoice(choices, { label: 'ask about' }).index, 2);
});

test('words inside one label still match (older routes)', () => {
  assert.equal(pickChoice(choices, { label: 'mind' }).index, 3);
});

test('no match names the closest labels', () => {
  const r = pickChoice(choices, { label: 'Nevr mind' });
  assert.equal(r.index, undefined);
  assert.match(r.error, /^choice not found: "Nevr mind"; closest is "Never mind\."/);
  assert.equal(r.closest.length, 3);
});
