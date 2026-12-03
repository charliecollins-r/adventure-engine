// tools/lint/roaming-talk.mjs and item-icon-path.mjs on small fixtures.   node --test tools/test/lint-staging.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as roaming from '../lint/roaming-talk.mjs';
import * as iconPath from '../lint/item-icon-path.mjs';

const seq = (extra, later) => ({ type: 'sequence', ...extra, beats: [{ effects: [{ type: 'message', text: 'Hi.' }] }, { after_voice: true, effects: later }] });
const scen = (effect) => ({
  views: [{ id: 'room', objects: ['npc'] }],
  objects: [{ id: 'npc', interactions: [{ verb: 'talk', then: [effect] }] }],
  items: [],
});
const DLG = { type: 'show_dialogue', prompt: 'Well?', choices: [{ text: 'Bye', then: [] }] };

test('roaming talk: a later dialogue with no in_view is reported', () => {
  const w = roaming.check(scen(seq({}, [DLG])));
  assert.equal(w.length, 1);
  assert.match(w[0], /npc \(a dialogue\)/);
});
test('roaming talk: voiced and locked later lines count; plain words and sounds do not', () => {
  assert.match(roaming.check(scen(seq({}, [{ type: 'message', text: 'x', voice: 'a.mp3' }])))[0], /a voiced line/);
  assert.match(roaming.check(scen(seq({}, [{ type: 'message', text: 'x', lock_input: true }])))[0], /a locked line/);
  assert.deepEqual(roaming.check(scen(seq({}, [{ type: 'message', text: 'x' }, { type: 'play_sound', sound: 's.mp3' }]))), []);
});
test('roaming talk: in_view true, or false on purpose, is quiet', () => {
  assert.deepEqual(roaming.check(scen(seq({ in_view: true }, [DLG]))), []);
  assert.deepEqual(roaming.check(scen(seq({ in_view: false }, [DLG]))), []);
});
test('roaming talk: a dialogue in the first beat runs at once and is fine', () => {
  const e = { type: 'sequence', beats: [{ effects: [DLG] }, { effects: [{ type: 'message', text: 'x' }] }] };
  assert.deepEqual(roaming.check(scen(e)), []);
});
test('item icon path: a path in icon is reported, a key or icon_file is not', () => {
  const s = { items: [{ id: 'chip', icon: 'items/chip.png' }, { id: 'vial', icon: 'vial' }, { id: 'map', icon: 'map', icon_file: 'items/map.png' }] };
  const w = iconPath.check(s);
  assert.equal(w.length, 1);
  assert.match(w[0], /item chip: "icon" holds a file path/);
});
