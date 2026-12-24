// tools/lint/death-zone-path.mjs: a killing floor zone on the way between a room's ways in and out (round 16,
// Follow the Water's crocodile bank). Run: node --test tools/test/death-zone-path.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { check } from '../lint/death-zone-path.mjs';

const room = (zoneX0, foot = 580) => ({
  setting: {}, metadata: {},
  character: { name: 'Hero', frame_width: 40, frame_height: 90, scale: 1, sprite_sets: { idle: { directions: ['down'] } } },
  views: [
    { id: 'pond', objects: ['door'], character: { x: 800, y: 600 },
      walk_area: { floor: [[100, 540], [860, 540], [860, 660], [100, 660]],
                   zones: [{ flag: 'bank', value: 'true', region: [[zoneX0, 540], [600, 540], [600, foot], [zoneX0, foot]] }] } },
    { id: 'path', objects: ['back'], character: { x: 400, y: 600 } },
  ],
  objects: [
    { id: 'door', name: 'Door', position: { x: 0, y: 500 }, size: { width: 60, height: 100 }, walk_to: { x: 140, y: 560 },
      interactions: [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'path' }] }] },
    { id: 'back', name: 'Back', position: { x: 900, y: 500 }, size: { width: 60, height: 100 }, walk_to: { x: 900, y: 600 },
      interactions: [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'pond', at: { x: 800, y: 600 } }] }] },
  ],
  items: [],
  events: [{ id: 'croc', trigger: { type: 'all_of', conditions: [{ type: 'flag_is', flag: 'bank' }] },
             effects: [{ type: 'game_over', reason: 'Eaten.' }] }],
});

test('death zone path: a door whose approach stands in a killing zone, then the zone shaped to the water', () => {
  let ws = check(room(100));
  assert.ok(ws.some((w) => /way out "door".*inside bank=true/.test(w)), ws.join('\n'));
  ws = check(room(300));                      // off the door's corner, but still across the walk to it
  assert.ok(!ws.some((w) => /inside bank/.test(w)) && ws.some((w) => /1 pair\(s\).*through bank=true/.test(w)), ws.join('\n'));
  assert.deepEqual(check(room(300, 560)), []); // the bank at the water only: every walk between the doors clear
  const s = room(100);
  s.metadata.lint = { death_zone_path: { pond: 'test' } };
  assert.deepEqual(check(s), []);
  s.events = [];                              // a zone nothing kills in is never checked
  s.metadata.lint = {};
  assert.deepEqual(check(s), []);
});
