// The Showcase Recipe checklist's rows for the hero, look ranges, floor masks, people's Hands and the walk-out
// (tools/lint/showcase-checklist.mjs). Run: node --test tools/test/showcase-checklist.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, writeFileSync } from 'fs';
import { tmpdir } from 'os';
import { join } from 'path';
import { checklist } from '../lint/showcase-checklist.mjs';

const floor = [[0, 540], [960, 540], [960, 720], [0, 720]];
const room = () => ({
  views: [{ id: 'room', objects: ['door', 'label', 'man'], walk_area: { floor }, character: { x: 480, y: 640 } }],
  phases: [{ id: 'p', on_enter: [] }], setting: {}, metadata: {},
  character: { sprite_sets: { idle: { columns: 4, frame_rate: 2 }, walk: { columns: 6, frame_rate: 7.6 } } },
  objects: [
    { id: 'door', size: { width: 180, height: 370 }, interactions: [
      { verb: 'look', then: [{ type: 'message', text: 'A door.' }] },
      { verb: 'move', then: [{ type: 'traverse', path: [[730, 592], [730, 548]], hide_at_end: true,
        then: [{ type: 'game_over', result: 'win', title: 'Out!', reason: "I'm out." }] }] }] },
    { id: 'label', size: { width: 40, height: 20 }, interactions: [{ verb: 'look', then: [{ type: 'message', text: 'Tiny print.' }] }] },
    { id: 'man', sprite: { file: 'man.png', columns: 4 }, interactions: [
      { verb: 'talk', then: [{ type: 'message', text: 'Hm?', speaker: 'Ruiz', portrait: 'ruiz.png' }] },
      { verb: 'hand', then: [{ type: 'message', text: 'I keep my hands to myself.' }] }] },
  ],
});
const status = (s, re, dir = tmpdir()) => checklist(s, { dir }).find((r) => re.test(r.item));

test('the hero walks, idles and talks: an idle set, a walk on an even cycle, mouths', () => {
  const s = room();
  const r = status(s, /walks, idles and talks/);
  assert.equal(r.status, 'fail');
  assert.match(r.detail, /a talk set or mouths/);
  s.character.sprite_sets.talk = { columns: 4, frame_rate: 0 };
  s.character.sprite_sets.idle.talk = 'talk';
  assert.equal(status(s, /walks, idles and talks/).status, 'pass');
  s.character.sprite_sets.walk.columns = 5;                     // an odd cycle puts steps off the plant frames
  assert.match(status(s, /walks, idles and talks/).detail, /walk set/);
});

test('the hero talks with no mouths when the owner decided so (metadata.lint.hero_talk + talk_facing camera)', () => {
  const s = room();
  s.metadata.lint = { hero_talk: 'owner: no mouth movement, faces camera' };
  let r = status(s, /walks, idles and talks/);
  assert.equal(r.status, 'fail');                                 // the reason alone isn't enough: he must face us
  assert.match(r.detail, /talk_facing "camera"/);
  s.character.talk_facing = 'camera';
  r = status(s, /walks, idles and talks/);
  assert.equal(r.status, 'pass');
  assert.match(r.detail, /owner: no mouth movement, faces camera/);
  s.character.sprite_sets.walk.columns = 5;                     // the decision covers the mouth, not the walk
  assert.equal(status(s, /walks, idles and talks/).status, 'fail');
  s.character.sprite_sets.walk.columns = 6;
  s.metadata.lint.hero_talk = '  ';                              // an empty reason is no decision
  assert.equal(status(s, /walks, idles and talks/).status, 'fail');
});

test('small details make him walk closer: checked even before the scenario uses look_range', () => {
  const s = room();
  const r = status(s, /walk closer to look/);
  assert.equal(r.status, 'fail');
  assert.match(r.detail, /label \(room\)/);
  assert.doesNotMatch(r.detail, /door/);                         // big, and an exit
  s.setting.look_range = 220;
  assert.equal(status(s, /walk closer to look/).status, 'pass');
  delete s.setting.look_range;
  s.objects[1].look_range = false;                               // seen from anywhere, on purpose
  assert.equal(status(s, /walk closer to look/).status, 'pass');
});

test('every walking view has a floor mask', () => {
  const dir = mkdtempSync(join(tmpdir(), 'mask-'));
  const s = room();
  assert.match(status(s, /floor mask/, dir).detail, /room/);
  mkdirSync(join(dir, 'backgrounds', 'floor_masks'), { recursive: true });
  writeFileSync(join(dir, 'backgrounds', 'floor_masks', 'room.png'), 'x');
  assert.equal(status(s, /floor mask/, dir).status, 'pass');
});

test('a person answers a Hand with a line plus a sound or a pose, a creature with anything but words', () => {
  const s = room();
  const r = status(s, /Hand on an animated sprite/);
  assert.equal(r.status, 'fail');
  assert.match(r.detail, /people: .*man/);
  s.objects[2].interactions[1].then.push({ type: 'play_sound', sound: 'audio/shuffle.mp3' });
  assert.equal(status(s, /Hand on an animated sprite/).status, 'pass');
  s.objects[2].interactions[1].then = [{ type: 'message', text: 'Nope.' }, { type: 'play_animation', object: 'man' }];
  assert.equal(status(s, /Hand on an animated sprite/).status, 'fail');   // a person: an animation alone is a creature's answer
});

test('a creature that runs off (move_object) reacts; its afterwards line ("The cat is gone.") is not a Hand of its own', () => {
  const s = room();
  s.views[0].objects.push('cat');
  s.objects.push({ id: 'cat', sprite: { file: 'cat.png', columns: 4 }, interactions: [
    { verb: 'hand', when: [{ type: 'flag_not', flag: 'petted' }], then: [{ type: 'message', text: 'Purr.' }, { type: 'set_flag', flag: 'petted', value: 'true' },
      { type: 'move_object', object: 'cat', path: [[900, 600]], seconds: 1, hide_at_end: true }] },
    { verb: 'hand', when: [{ type: 'flag_is', flag: 'petted' }], then: [{ type: 'message', text: 'The cat is gone.' }] }] });
  s.objects[2].interactions[1].then.push({ type: 'move_object', object: 'man', path: [[100, 600]], seconds: 2 });   // a person who walks off reacts too
  assert.equal(status(s, /Hand on an animated sprite/).status, 'pass');
  s.objects[3].interactions[0].then = [{ type: 'message', text: 'Purr.' }];          // only words: the cat fails
  assert.match(status(s, /Hand on an animated sprite/).detail, /cat/);
});

test('the walk-out: a traverse that leaves, then the win (hide_at_end, or a set_view to the ending)', () => {
  const s = room();
  assert.equal(status(s, /walks out at the end/).status, 'pass');
  const tr = s.objects[0].interactions[1].then[0];
  delete tr.hide_at_end;
  assert.equal(status(s, /walks out at the end/).status, 'fail');
  // Blackmarsh's gate: the traverse, then a set_view to the ending room and the win in the same action
  const win = tr.then.pop();
  s.objects[0].interactions[1].then.push({ type: 'delay_then', seconds: 1, effects: [{ type: 'set_view', view: 'end' }, win] });
  assert.equal(status(s, /walks out at the end/).status, 'pass');
});

test('a scope with no win in it lists the ending rows as out of scope, not as fails', () => {
  const s = room();
  s.objects[0].interactions[1].then = [{ type: 'set_view', view: 'next_act' }];   // this part of the game doesn't end it
  const rows = checklist(s, { dir: tmpdir(), prefix: 'room' });
  for (const re of [/win has a title/, /walks out at the end/]) {
    const r = rows.find((x) => re.test(x.item));
    assert.equal(r.status, 'manual');
    assert.match(r.detail, /^out of scope/);
  }
  assert.equal(status(s, /win has a title/).status, 'fail');                     // the whole game: still a fail
});

test('the music plays from the first beat: a music_when that holds it back at the start fails', () => {
  const s = room();
  s.setting.music = 'audio/theme.mp3';
  s.flags = { chest_open: 'false', walking_out: 'false' };
  s.setting.music_when = [{ type: 'flag_is', flag: 'chest_open' }];
  assert.equal(status(s, /first beat/).status, 'fail');
  s.setting.music_when = [{ type: 'flag_not', flag: 'walking_out' }];              // Tilly: it ends as she walks out
  assert.equal(status(s, /first beat/).status, 'pass');
  delete s.setting.music_when;
  assert.equal(status(s, /first beat/), undefined);                                // ungated: nothing to judge
});
