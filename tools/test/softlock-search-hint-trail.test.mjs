#!/usr/bin/env node
/**
 * Tests for softlock-search.mjs --hint-trail: the hint the engine shows before each step of the shortest win, and the
 * off-route, stale and no-hint warnings; and --fair-keypads, which makes the route find a code's clue first.
 *
 *   node --test tools/test/softlock-search-hint-trail.test.mjs
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'fs';
import { adventure, run, obj, door, pickup, has, flagIs, setFlag, msg, win, tmpFile } from './softlock-search-fixtures.mjs';

// cell: take the rope, then the key (it hangs out of reach until you have the rope), then the door; yard: the gate wins.
const prison = (cellHints, yardHints) => adventure({
  views: [{ id: 'cell', objects: ['rope', 'key', 'cell_door'], hints: cellHints }, { id: 'yard', name: 'The Yard', objects: ['gate'], ...(yardHints ? { hints: yardHints } : {}) }],
  items: [{ id: 'rope', name: 'Coil of rope', description: 'rope' }, { id: 'brass_key', name: 'Brass key', description: 'key' }],
  objects: [
    pickup('rope', 'rope', [], 'Coil of rope'),
    pickup('key', 'brass_key', [has('rope')], 'Brass key on a hook'),
    door('cell_door', 'yard', [has('brass_key')], 'Cell door'),
    obj('gate', [{ verb: 'hand', then: [win] }], 'Rusty gate'),
  ],
});
const rows = (md) => [...md.matchAll(/^\| (\d+) \| (\S+) \| (.*?) \| (.*?) \| (yes|) \| (.*?) \|$/gm)].map((m) => ({ view: m[2], hint: m[3], action: m[4], changed: !!m[5], warn: m[6] }));

test('the hint before each step, last match wins, and the warnings', () => {
  const r = run(prison(
    [{ text: 'Grab the rope.' }, { when: [has('brass_key')], text: 'Use the door.' }],
    [{ text: 'Nice weather out here.' }],
  ), '--goal', 'win', '--hint-trail');
  assert.equal(r.code, 0, r.err);
  const t = rows(r.out);
  assert.deepEqual(t.map((s) => s.action), ['HAND rope', 'HAND key', 'MOVE cell_door', 'HAND gate']);
  assert.deepEqual(t.map((s) => s.hint), ['Grab the rope.', 'Grab the rope.', 'Use the door.', 'Nice weather out here.']);
  assert.deepEqual(t.map((s) => s.warn), ['', 'stale', '', 'off-route']);
  assert.match(r.out, /\*\*Hint warnings: 2\*\* \(1 stale, 1 off-route\)/);
  assert.match(r.out, /\*\*off-route\*\*, step 4, `yard`: "Nice weather out here\." names none of what the route does next here: rusty, gate/);
});

test('a room with nothing to say on the route, and a hint that names the next room', () => {
  const r = run(prison([{ text: 'Get the rope, then the key, and out to the yard.' }]), '--goal', 'win', '--hint-trail');
  const t = rows(r.out);
  assert.deepEqual(t.map((s) => s.warn), ['', '', '', 'no hint']);
});

test('nudges show on the first ask; the trail can go to a file', () => {
  const f = tmpFile('trail.md');
  const r = run(prison([{ text: 'Take the rope, the key, then the door.', nudge: 'Something up there...' }], [{ text: 'The gate is rusty.' }]), '--goal', 'win', '--hint-trail', f);
  assert.match(r.out, /hint trail: 4 steps, 0 warnings →/);
  const md = readFileSync(f, 'utf8');
  assert.match(md, /\| 1 \| cell \| _Something up there\.\.\._ → Take the rope, the key, then the door\. \| HAND rope \| yes \|/);
});

// a keypad whose code is on a note: with --hint-trail the route reads the note before typing the code
const keypadRoom = () => adventure({
  views: [{ id: 'study', objects: ['note', 'lock', 'gate'], hints: [{ text: 'Read the note on the desk.' }, { when: [flagIs('code_read')], text: 'Try the lock.' }] }],
  widgets: [{ id: 'pad', widget_type: 'keypad', presentation: 'overlay', config: { keys: ['1', '2', '3'], solution: ['3', '1'] }, on_solve: [setFlag('unlocked')], on_fail: [msg('No.')] }],
  objects: [
    obj('note', [{ verb: 'look', then: [msg('It says 3 1.'), setFlag('code_read')] }]),
    obj('lock', [{ verb: 'hand', then: [{ type: 'open_widget', widget: 'pad' }] }]),
    obj('gate', [{ verb: 'move', when: [flagIs('unlocked')], then: [win] }]),
  ],
});

test('--hint-trail makes the route find the clue before the code (fair keypads)', () => {
  const r = run(keypadRoom(), '--goal', 'win', '--hint-trail');
  assert.match(r.out, /fair keypads: .*pad after code_read=true/);
  assert.deepEqual(rows(r.out).map((s) => s.action), ['LOOK note', 'HAND lock', 'ENTER pad = 3,1', 'MOVE gate']);
  const guess = run(keypadRoom(), '--goal', 'win', '--hint-trail', '--guess-codes');
  assert.deepEqual(rows(guess.out).map((s) => s.action), ['HAND lock', 'ENTER pad = 3,1', 'MOVE gate']);
  assert.match(guess.out, /this win guesses a code/);
});

test('--milestones --hint-trail: one trail per segment', () => {
  const sc = prison([{ text: 'Grab the rope, then the key, then the door.' }], [{ text: 'The gate.' }]);
  sc.setting.dev_skip = [{ label: 'Skip: yard', effects: [{ type: 'add_item', item: 'rope' }, { type: 'add_item', item: 'brass_key' }, { type: 'hide_object', object: 'rope' }, { type: 'hide_object', object: 'key' }, { type: 'set_view', view: 'yard' }] }];
  const f = tmpFile('trails.md');
  const r = run(sc, '--milestones', '--hint-trail', f);
  assert.equal(r.code, 0, r.out + r.err);
  const md = readFileSync(f, 'utf8');
  assert.match(md, /## Segment 1: the start → 0: yard/);
  assert.match(md, /## Segment 2: 0: yard → win/);
  assert.match(r.out, /hint trail → .* \(warnings: none\)/);
});
