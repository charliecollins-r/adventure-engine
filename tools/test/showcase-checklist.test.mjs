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

test('small details make him walk closer: checked even before the adventure uses look_range', () => {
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
  // round 24: the ride brought in to her (a move_object before the win) passes; one run off (hide_at_end) doesn't
  tr.then.unshift({ type: 'move_object', object: 'boat', path: [[300, 450]], seconds: 3, hide_at_end: true });
  assert.equal(status(s, /walks out at the end/).status, 'fail');
  delete tr.then[0].hide_at_end;
  assert.equal(status(s, /walks out at the end/).status, 'pass');
  tr.then.shift();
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

test('the opening: a narrated animated intro (20-30 s, scenes that blend, 3-6 narrator lines), a warning unless opening_legacy', () => {
  const s = room();
  let r = status(s, /narrated animated opening/);
  assert.equal(r.status, 'fail');
  assert.equal(r.warn, true);                                                        // a --strict warning since round 11
  s.metadata.lint = { ...(s.metadata.lint || {}), opening_legacy: 'built before the rule' };
  assert.equal(status(s, /narrated animated opening/).warn, false);                  // printed, not a warning
  delete s.metadata.lint.opening_legacy;
  assert.match(r.detail, /no setting\.intro_scenes/);
  const plane = { file: 'sprites/plane.png', frame_width: 32, frame_height: 16, columns: 2, frame_rate: 6, scale: 2,
    at: [1000, 160], move: { to: [520, 330], seconds: 4 } };
  s.setting.intro_scenes = [
    { background: 'backgrounds/strip.webp', lines: [{ text: 'Flores, 1953. The mail goes out on Tuesdays.', pause: 1 }],
      hold: 9, transition: 'dissolve' },
    { background: 'backgrounds/sky.webp', sprites: [plane], sounds: [{ file: 'audio/sfx/engine.mp3' }],
      lines: [{ text: 'Two hundred miles of trees, and no road.', pause: 1 }, { text: '"Come on, girl."' }], hold: 7, transition: 'dissolve' },
    { background: 'backgrounds/crash_site.webp', sound: 'audio/sfx/crash.mp3', effects: [{ type: 'shake', amount: 6, until: 0.8 }],
      lines: [{ text: 'She walked away from it.' }], hold: 4, transition: 'cut' }];
  r = status(s, /narrated animated opening/);
  assert.equal(r.status, 'pass', r.detail);
  assert.match(r.detail, /3 scenes, about 23\.1 s, 3 narrator lines, plus the 5 s title card/);   // 9 + 8.4 (the lines outlast hold 7) + 4.8, no black between, two 0.45 s steps between scenes
  s.setting.intro_scenes[0].transition = 'fade';                                     // through black: not a blend
  assert.match(status(s, /narrated animated opening/).detail, /scene 1 fades through black/);
  s.setting.intro_scenes[0].transition = 'dissolve';
  s.setting.intro_scenes[1].sprites = [{ ...plane, move: undefined }];               // a still sprite: nothing moves
  assert.match(status(s, /narrated animated opening/).detail, /nothing moves/);
  s.setting.intro_scenes[1].effects = [{ type: 'particles', motion: 'fall', area: [0, 0, 960, 720], count: 40, color: [200, 200, 200] }];
  assert.equal(status(s, /narrated animated opening/).status, 'pass');               // particles move too
  s.setting.intro_scenes[2].hold = 20;                                               // too long
  assert.match(status(s, /narrated animated opening/).detail, /about 38\.3 s long/);
  s.setting.intro_scenes[2].hold = 4;
  const all = s.setting.intro_scenes;
  s.setting.intro_scenes = all.slice(1);                                             // no back-story scene: too short (the first scene fades in over 3.5 s)
  assert.match(status(s, /narrated animated opening/).detail, /about 16\.2 s long \(make it 20-30 s/);
  s.setting.intro_scenes = all;
  s.setting.intro_scenes[2].lines = [{ text: 'RADIO CHECK', style: 'radio' }];       // radio is a character, not the narrator
  assert.match(status(s, /narrated animated opening/).detail, /2 narrator line\(s\)/);
  s.setting.intro_scenes[2].lines = [{ text: 'She walked away from it.' }];
  delete s.setting.intro_scenes[1].sounds; delete s.setting.intro_scenes[2].sound;
  assert.match(status(s, /narrated animated opening/).detail, /no sound/);
});

test('the opening: a playable prologue with an animated cutscene counts (The Harvest)', () => {
  const s = room();
  s.setting.prologue = { view: 'room' };
  s.setting.cutscenes = { taken: [{ sound: 'a.mp3', sprites: [{ file: 'ship.png', frame_width: 9, frame_height: 9, columns: 1,
    frame_rate: 0, scale: 1, at: [1700, 250], move: { to: [430, 250], seconds: 9 } }] }] };
  assert.equal(status(s, /narrated animated opening/).status, 'pass');
});

// The opening's length (round 6, the Marguerite: the estimate said 20.6 s where the browser measured 32.1 s, since it
// timed voiced lines by their text and left fade_in out)
import { introSeconds, mp3Seconds, SCENE_STEP_S } from '../lint/showcase-checklist.mjs';

/** A silent CBR MP3: `frames` MPEG-1 layer III frames at 128 kbps, 44.1 kHz (1152 samples, 417 bytes each). */
function mp3(frames) {
  const frame = Buffer.alloc(417);
  frame[0] = 0xff; frame[1] = 0xfb; frame[2] = 0x90; frame[3] = 0x64;
  return Buffer.concat(Array.from({ length: frames }, () => frame));
}

test('mp3Seconds walks the frames, past an ID3 tag', () => {
  const secs = mp3Seconds(mp3(100));
  assert.ok(Math.abs(secs - 100 * 1152 / 44100) < 1e-9);
  const tag = Buffer.concat([Buffer.from('ID3'), Buffer.from([4, 0, 0, 0, 0, 0, 20]), Buffer.alloc(20)]);
  assert.ok(Math.abs(mp3Seconds(Buffer.concat([tag, mp3(10)])) - 10 * 1152 / 44100) < 1e-9);
  assert.equal(mp3Seconds(Buffer.from('not an mp3 at all')), null);
});

test('introSeconds times a voiced line by its clip and counts a fade_in longer than the first pause', () => {
  const dir = mkdtempSync(join(tmpdir(), 'intro-'));
  mkdirSync(join(dir, 'audio', 'voice'), { recursive: true });
  const A = 230, B = 191;                     // frames: about 6 s and about 5 s
  const a = A * 1152 / 44100, b = B * 1152 / 44100;
  writeFileSync(join(dir, 'audio', 'voice', 'a.mp3'), mp3(A));
  writeFileSync(join(dir, 'audio', 'voice', 'b.mp3'), mp3(B));
  writeFileSync(join(dir, 'audio', 'voice', 'voices.json'), JSON.stringify({ 'Five seconds by voices.json.': 'audio/voice/b.mp3' }));
  const scenes = [
    { fade_in: 2, tail: 0.2, transition: 'dissolve', lines: [{ text: 'Short.', voice: 'audio/voice/a.mp3', pause: 0.8 }] },
    { tail: 0.3, transition: 'cut', lines: [{ text: 'Five seconds by voices.json.', pause: 0.6 }] },
  ];
  // by text: 3 s each (the old estimate); fade_in 2 over the 0.8 pause
  assert.equal(introSeconds(scenes), Math.round((2 + 3 + 0.2 + SCENE_STEP_S + 0.6 + 3 + 0.3) * 10) / 10);
  // by the clips: about 6 s from the line's own voice, about 5 s from voices.json
  assert.equal(introSeconds(scenes, { dir }), Math.round((2 + a + 0.2 + SCENE_STEP_S + 0.6 + b + 0.3) * 10) / 10);
  // a fade_in under the pause adds nothing
  scenes[0].fade_in = 0.5;
  assert.equal(introSeconds(scenes, { dir }), Math.round((0.8 + a + 0.2 + SCENE_STEP_S + 0.6 + b + 0.3) * 10) / 10);
});
