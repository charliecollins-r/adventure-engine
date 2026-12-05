// The validator's lint checks (tools/lint/*.mjs), each on a small fixture scenario, plus the key map's freshness.
//   node --test tools/test/lint.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, mkdtempSync, writeFileSync } from 'fs';
import { tmpdir } from 'os';
import { spawnSync } from 'child_process';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';
import { buildSchemaKeys, KEYS_FILE } from '../lint/schema-keys.mjs';
import * as unknownKeys from '../lint/unknown-keys.mjs';
import * as exitVerbs from '../lint/exit-verbs.mjs';
import * as fairHunt from '../lint/fair-hunt.mjs';
import * as reveals from '../lint/reveals.mjs';
import * as poseFit from '../lint/pose-fit.mjs';
import { lint } from '../lint/index.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const clone = (x) => JSON.parse(JSON.stringify(x));
const has = (ws, re) => ws.some((w) => re.test(w));

// A small two-room scenario every test starts from and bends.
const go = (view) => [{ type: 'set_view', view }];
const obj = (id, interactions, extra = {}) => ({ id, name: id, description: '', position: { x: 100, y: 100 }, size: { width: 50, height: 50 },
  visual: { color: '#fff', label: id }, initial_state: 'default', initially_visible: true, interactions, ...extra });
const BASE = {
  schema_version: '1.0',
  metadata: { id: 'fixture', title: 'Fixture', description: '', author: 'test', difficulty: 'easy', estimated_minutes: 5, tags: [], version: '1' },
  setting: { initial_view: 'hall', ambient_text: '', room_style: { background_color: '#000', wall_color: '#111', floor_color: '#222' } },
  flags: {},
  items: [],
  views: [
    { id: 'hall', background_key: 'hall', objects: ['door_a', 'door_b', 'door_c', 'lamp'] },
    { id: 'yard', background_key: 'yard', objects: ['gate'] },
    { id: 'cellar', background_key: 'cellar', objects: [] },
  ],
  objects: [
    obj('door_a', [{ verb: 'move', when: [], then: go('yard') }, { verb: 'hand', when: [], then: go('yard') }]),
    obj('door_b', [{ verb: 'move', when: [], then: go('cellar') }, { verb: 'hand', when: [], then: go('cellar') }]),
    obj('door_c', [{ verb: 'move', when: [], then: go('cellar') }, { verb: 'hand', when: [], then: go('cellar') }]),
    obj('lamp', [{ verb: 'look', when: [], then: [{ type: 'message', text: 'A lamp.' }] }]),
    obj('gate', [{ verb: 'move', when: [], then: go('hall') }, { verb: 'hand', when: [], then: go('hall') }]),
  ],
};

test('schema-keys.json is current with types.ts and ScenarioEngine.ts (run node tools/lint/schema-keys.mjs)', () => {
  const saved = readFileSync(KEYS_FILE, 'utf8');
  assert.equal(saved, JSON.stringify(buildSchemaKeys(), null, 2) + '\n');
});

test('schema-keys: interfaces become key lists; unread keys and engine types are found', () => {
  const k = buildSchemaKeys().kinds;
  assert.ok(k.view.keys.includes('walk_area') && k.object.keys.includes('walk_to') && k.patrol.keys.includes('warn_seconds'));
  assert.ok(k.metadata.keys.includes('lint') && k.metadata.keys.includes('audience'));
  assert.ok(k.effect.types.includes('set_view') && k.effect.types.includes('play_pose'));
  assert.ok(k.condition.types.includes('patrol_near') && !k.condition.types.includes('set_view'));
  for (const v of Object.values(k)) for (const u of v.unread) assert.ok(v.keys.includes(u));
});

test('unknown keys: typos, keys of another node, unread keys and unknown types, grouped', () => {
  const s = clone(BASE);
  s.views[0].walkarea = {};                                         // typo
  s.views[1].walk_to = { x: 1, y: 1 };                              // belongs on an object
  s.views[0].room_animation = 'breathe'; s.views[1].room_animation = 'breathe';   // declared, read by nothing
  s.objects[3].interactions[0].then.push({ type: 'set_flg', flag: 'x' });         // unknown effect type
  s.objects[3].interactions[0].when.push({ type: 'flag_is', flag: 'x', valu: 'true' });
  const w = unknownKeys.check(s);
  assert.ok(has(w, /"walkarea" on view.*did you mean "walk_area"/), w.join('\n'));
  assert.ok(has(w, /"walk_to" on view.*belongs on object/));
  assert.ok(has(w, /"room_animation" on view: types\.ts declares it but nothing.*2x: hall, yard/));
  assert.ok(has(w, /unknown effect type "set_flg".*did you mean "set_flag"/));
  assert.ok(has(w, /"valu" on condition.*did you mean "value"/));
  assert.deepEqual(unknownKeys.check(clone(BASE)), []);
});

test('unknown keys: --views scope leaves other views alone', () => {
  const s = clone(BASE);
  s.views[1].walkarea = {};
  assert.equal(unknownKeys.check(s, { prefix: 'hall' }).length, 0);
  assert.equal(unknownKeys.check(s, { prefix: '' }).length, 1);
});

test('exit verbs: a door that answers only Hand, and a Move that answers only sometimes', () => {
  const s = clone(BASE);
  s.objects[2].interactions = [{ verb: 'hand', when: [], then: go('cellar') }];   // door_c: Hand only
  let w = exitVerbs.check(s);
  assert.ok(has(w, /1 exit\(s\) take you through on hand only, while 3 of 4 answer move\+hand.*door_c \(hall\)/), w.join('\n'));
  const t = clone(BASE);
  t.objects[1].interactions = [{ verb: 'move', when: [{ type: 'flag_is', flag: 'unlocked' }], then: go('cellar') }, { verb: 'hand', when: [], then: go('cellar') }];
  w = exitVerbs.check(t);
  assert.ok(has(w, /1 exit\(s\) answer Move only under conditions.*door_b/), w.join('\n'));
  // a flag and its opposite cover every case
  t.objects[1].interactions.push({ verb: 'move', when: [{ type: 'flag_not', flag: 'unlocked' }], then: [{ type: 'message', text: 'Locked.' }] });
  assert.deepEqual(exitVerbs.check(t), []);
  // a Hand that changes the story (sleep) is an action, not a door
  const u = clone(BASE);
  u.objects[3].interactions.push({ verb: 'hand', when: [], then: [{ type: 'set_flag', flag: 'slept' }, ...go('yard')] });
  assert.deepEqual(exitVerbs.check(u), []);
});

const huntScenario = () => {
  const s = clone(BASE);
  s.patrols = [{ id: 'guard', period: 60, warn_seconds: 4, warn_message: 'Footsteps.', stops: [{ views: ['hall'], enter: 0, leave: 10 }, { views: ['yard', 'cellar'], enter: 10, leave: 20 }],
    on_caught: [{ type: 'game_over', result: 'lose', reason: 'Caught.' }] }];
  return s;
};

test('fair hunt: short warning, no grace, no hint, nowhere to go', () => {
  let w = fairHunt.check(huntScenario());
  assert.ok(has(w, /warn less than 6 s.*guard \(4\)/), w.join('\n'));
  assert.ok(has(w, /end the game on the first catch.*guard/));
  assert.ok(has(w, /3 room\(s\) a patrol sweeps have no hint.*guard in hall, yard, cellar/), w.join("\n"));
  // the hall's doors lead to rooms it isn't in when it comes: fine; the yard's gate leads to the hall it just left and
  // the cellar has no way out at all: both are traps
  assert.ok(has(w, /guard sweeps 2 room\(s\) with no hiding spot.*yard, cellar/), w.join('\n'));
  const s = huntScenario();
  s.patrols[0].warn_seconds = 7;
  s.patrols[0].on_caught = [{ type: 'conditional_effect', when: [{ type: 'flag_not', flag: 'grace' }], then: [{ type: 'set_flag', flag: 'grace' }], else: [{ type: 'game_over', result: 'lose', reason: 'Caught.' }] }];
  const near = [{ type: 'patrol_near', patrol: 'guard' }];
  for (const v of s.views) v.hints = [{ text: 'Look around.', when: [] }, { text: 'Hide!', when: near }];
  s.views[2].objects.push('crate');
  s.objects.push(obj('crate', [{ verb: 'hand', when: [{ type: 'any_of', conditions: near }], then: [{ type: 'start_hiding' }] }]));
  s.patrols[0].stops[1].safe_when = [{ type: 'flag_is', flag: 'on_wall' }];
  w = fairHunt.check(s);
  assert.deepEqual(w, []);
});

test('fair hunt: a hiding spot that answers another patrol does not count', () => {
  const s = huntScenario();
  s.views[2].objects.push('crate');
  s.objects.push(obj('crate', [{ verb: 'hand', when: [{ type: 'patrol_near', patrol: 'someone_else' }], then: [{ type: 'start_hiding' }] }]));
  assert.ok(has(fairHunt.check(s), /sweeps 2 room\(s\).*yard, cellar/));
});

test('reveals: a name said before its flag, with the flag on the path, after a set_flag, and in a room only reached after it', () => {
  const s = clone(BASE);
  s.metadata.lint = { reveals: { Curator: 'saw_curator' } };
  const say = (text) => ({ type: 'message', text });
  s.objects[3].interactions = [
    { verb: 'look', when: [], then: [say('The Curator watches.')] },                                                  // early
    { verb: 'talk', when: [{ type: 'flag_is', flag: 'saw_curator' }], then: [say('The Curator again.')] },           // gated
    { verb: 'hand', when: [], then: [{ type: 'set_flag', flag: 'saw_curator' }, say('That was the Curator.')] },     // set first
    { verb: 'hand', item: 'x', when: [], then: [{ type: 'conditional_effect', when: [{ type: 'all_of', conditions: [{ type: 'flag_is', flag: 'saw_curator' }] }], then: [say('Curator!')], else: [say('Curator?')] }] },
  ];
  s.views[0].hints = [{ text: 'Avoid the Curator.', when: [] }];
  s.objects[0].interactions = [{ verb: 'move', when: [{ type: 'flag_is', flag: 'saw_curator' }], then: go('yard') }];   // the yard needs the flag
  s.objects[4].interactions = [{ verb: 'look', when: [], then: [say('The Curator\'s garden.')] }];
  const w = reveals.check(s);
  assert.equal(w.length, 1, w.join('\n'));
  assert.ok(/3 line\(s\) name "Curator"/.test(w[0]), w[0]);
  assert.ok(/lamp \[look\]/.test(w[0]) && /Curator\?/.test(w[0]) && /hall hint/.test(w[0]));
  assert.ok(!/garden/.test(w[0]) && !/again/.test(w[0]) && !/That was/.test(w[0]));
  delete s.metadata.lint;
  assert.deepEqual(reveals.check(s), []);   // opt-in
});

test('pose fit: a pose drawn at the wrong size, and one anchored away from the walk_to', () => {
  const s = clone(BASE);
  s.character = { frame_width: 100, frame_height: 200, scale: 0.5, sprite_sets: { idle: { file: 'x.png', columns: 1, rows: 1 } } };
  s.views[0].walk_area = { floor: [[0, 400], [960, 400], [960, 720], [0, 720]], depth_scale: { far: 0.5, near: 1, far_y: 400, near_y: 720 } };
  const sprite = (fh, scale) => ({ file: 'p.png', frame_width: 100, frame_height: fh, columns: 1, rows: 1, frame_rate: 1, scale });
  s.objects.push(obj('sit', [], { position: { x: 300, y: 720 }, initially_visible: false, sprite: sprite(200, 0.5) }));   // 100 tall at near: fits
  s.objects.push(obj('big', [], { position: { x: 300, y: 720 }, initially_visible: false, sprite: sprite(200, 1) }));    // 200: twice his size
  s.objects.push(obj('far', [], { position: { x: 400, y: 720 }, initially_visible: false, sprite: sprite(200, 0.5) }));  // 100 units off
  s.views[0].objects.push('sit', 'big', 'far');
  s.objects[3].walk_to = { x: 300, y: 720 };
  s.objects[3].interactions.push({ verb: 'hand', when: [], then: [{ type: 'play_pose', object: 'sit', seconds: 2 }] });
  let w = poseFit.check(s);
  assert.deepEqual(w, []);
  s.objects[3].interactions.push({ verb: 'talk', when: [], then: [{ type: 'play_pose', steps: [{ object: 'big', seconds: 1 }, { object: 'far', seconds: 1 }] }] });
  w = poseFit.check(s);
  assert.ok(has(w, /1 pose\(s\) drawn more than 20%.*big \(200 tall\).*hero is 100 tall \(\+100%\)/), w.join('\n'));
  assert.ok(has(w, /1 pose\(s\) whose bottom-centre anchor.*far anchored at \(400, 720\), 100 units/), w.join('\n'));
  // further up the floor he is smaller: the same pose no longer fits
  s.objects[3].walk_to = { x: 300, y: 400 }; s.objects.find((o) => o.id === 'sit').position = { x: 300, y: 400 };
  assert.ok(has(poseFit.check(s), /sit \(100 tall\).*hero is 50 tall/));
});

test('lint() runs every check and never throws', () => {
  assert.deepEqual(lint(clone(BASE)), []);
  const w = lint({ ...clone(BASE), objects: null });
  assert.ok(Array.isArray(w));
});

test('the validator runs the lint checks and still passes a clean fixture', () => {
  const dir = join(ROOT, 'tools', 'test', 'fixtures', 'lint');
  const r = spawnSync(process.execPath, [join(ROOT, 'tools', 'validate-scenario.mjs'), join(dir, 'scenario.json')], { encoding: 'utf8' });
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.match(r.stdout, /unknown key "walkarea" on view.*did you mean "walk_area"/);
  assert.match(r.stdout, /exit\(s\) take you through on hand only/);
});

// --showcase runs the media checks as part of the gate: a pixel-art painting that is not drawn in whole game pixels
// is an error (it once shipped past a green validator: Isolation's ending marsh, 64% flat blocks)
test('--showcase: a soft pixel-art painting is an error', () => {
  const d = mkdtempSync(join(tmpdir(), 'showcase-'));
  // a 32x24 painting for a 16x12 game: a smooth gradient (soft) fails, hard 2x2 blocks pass
  const mk = (name, soft) => spawnSync('python3', ['-c', `
from PIL import Image
im = Image.new('RGB', (32, 24))
for y in range(24):
    for x in range(32):
        im.putpixel((x, y), ((x * 8) % 256, (y * 10) % 256, 90) if ${soft ? 'True' : 'False'} else (((x // 2) * 16) % 256, ((y // 2) * 20) % 256, 90))
im.save('${join(d, name)}')
`], { encoding: 'utf8' });
  mk('soft.png', true); mk('hard.png', false);
  const sc = clone(BASE);
  sc.setting.pixel_art = { width: 16, height: 12 };
  sc.views[0].background_file = 'soft.png'; sc.views[1].background_file = 'hard.png';
  writeFileSync(join(d, 'scenario.json'), JSON.stringify(sc));
  const r = spawnSync(process.execPath, [join(ROOT, 'tools/validate-scenario.mjs'), join(d, 'scenario.json'), '--showcase'], { encoding: 'utf8' });
  assert.match(r.stdout, /ERROR\s+showcase: pixel art not crisp: soft\.png/);
  assert.doesNotMatch(r.stdout, /not crisp: hard\.png/);
  assert.equal(r.status, 1);
  const quick = spawnSync(process.execPath, [join(ROOT, 'tools/validate-scenario.mjs'), join(d, 'scenario.json'), '--showcase', '--no-media'], { encoding: 'utf8' });
  assert.doesNotMatch(quick.stdout, /not crisp/);
});

test('speaker-portraits: a speaker with no portrait, or with one on some lines only, in a game that shows portraits', async () => {
  const sp = await import('../lint/speaker-portraits.mjs');
  const sc = clone(BASE);
  const say = (speaker, portrait) => ({ type: 'message', text: 'Hm.', speaker, ...(portrait ? { portrait: { image: 'p.png', name: speaker } } : {}) });
  sc.objects.push(obj('slot', [
    { verb: 'talk', when: [], then: [say('Preacher', true), say('Shoes', true), say('Shoes', false), say('Ruiz', false), say('Gus', false)] },
  ]));
  let ws = sp.check(sc);
  assert.ok(has(ws, /Shoes speaks 1 of 2 lines with no portrait/));
  assert.ok(has(ws, /Ruiz speaks 1 line\(s\) with no portrait while Preacher, Shoes have one/));
  assert.ok(!has(ws, /Preacher/) || !has(ws, /^portraits: Preacher/));
  sc.metadata.lint = { no_portrait: ['Gus', 'Ruiz'] };
  ws = sp.check(sc);
  assert.ok(!has(ws, /Gus|Ruiz speaks/));
  // a game with no portraits at all says nothing
  sc.objects.at(-1).interactions[0].then = [say('Ruiz', false), say('Shoes', false)];
  assert.deepEqual(sp.check(sc), []);
});

test('the showcase checklist passes what a showcase has and fails what it lacks', async () => {
  const { checklist, format } = await import('../lint/showcase-checklist.mjs');
  const room = { views: [{ id: 'attic', objects: ['cat'] }], phases: [{ id: 'p', on_enter: [] }], setting: {}, metadata: {}, character: {},
    objects: [{ id: 'cat', sprite: { file: 'cat.png', columns: 4 }, interactions: [{ verb: 'hand', then: [{ type: 'message', text: 'Soft.' }] }] }] };
  const rows = checklist(room, { dir: tmpdir() });
  const st = (re) => rows.find((r) => re.test(r.item))?.status;
  assert.equal(st(/Hand on an animated sprite/), 'fail');
  assert.equal(st(/drops the player into the room/), 'fail');
  assert.ok(rows.some((r) => r.status === 'manual'));
  room.objects[0].interactions[0].then.push({ type: 'play_sound', sound: 'purr' });
  room.setting.wake = { fade_seconds: 2 };
  room.phases[0].on_enter = [{ type: 'sequence', beats: [{ effects: [{ type: 'message', text: 'Hi', voice: 'a.mp3' }] }, { after_voice: true, effects: [] }] }];
  const again = checklist(room, { dir: tmpdir() });
  const st2 = (re) => again.find((r) => re.test(r.item))?.status;
  assert.equal(st2(/Hand on an animated sprite/), 'pass');
  assert.equal(st2(/drops the player/), 'pass');
  assert.equal(st2(/beat by beat/), 'pass');
  assert.match(format(again)[0], /Showcase checklist .* pass, .* fail, .* to check by eye/);
});

test('sprite-light: a bright sprite in a dark room warns until the room lights it (sprite_filter)', async () => {
  const { createCanvas } = await import('canvas');
  const { mkdirSync } = await import('fs');
  const { check } = await import('../lint/sprite-light.mjs');
  const dir = mkdtempSync(join(tmpdir(), 'sprite-light-'));
  mkdirSync(join(dir, 'backgrounds')); mkdirSync(join(dir, 'sprites'));
  const png = (w, h, draw) => { const c = createCanvas(w, h); draw(c.getContext('2d')); return c.toBuffer('image/png'); };
  writeFileSync(join(dir, 'backgrounds', 'cell.png'), png(960, 720, (g) => { g.fillStyle = '#202020'; g.fillRect(0, 0, 960, 720); }));
  writeFileSync(join(dir, 'sprites', 'guard.png'), png(60, 120, (g) => { g.fillStyle = '#e8d0b0'; g.fillRect(5, 5, 50, 110); }));
  const s = { views: [{ id: 'cell', background_file: 'backgrounds/cell.png', objects: ['guard'] }],
    objects: [{ id: 'guard', position: { x: 480, y: 500 }, sprite: { file: 'sprites/guard.png', frame_width: 60, frame_height: 120, columns: 1, rows: 1, scale: 1 } }] };
  const file = join(dir, 'scenario.json');
  writeFileSync(file, JSON.stringify(s));
  const w = check(s, { file });
  assert.equal(w.length, 1, w.join('\n'));
  assert.match(w[0], /guard .* is brighter than the painting behind it in 1 view/);
  s.views[0].sprite_filter = 'brightness(0.2)';
  writeFileSync(file, JSON.stringify(s));
  assert.deepEqual(check(s, { file }), []);
  s.views[0].sprite_filter = undefined; s.objects[0].sprite.filter = 'none';   // a lamp: lit by itself
  writeFileSync(file, JSON.stringify(s));
  assert.deepEqual(check(s, { file }), []);
});

test('a cutscene feed must show a room that exists', () => {
  const d = mkdtempSync(join(tmpdir(), 'feed-'));
  const sc = clone(BASE);
  sc.setting.cutscenes = { glimpse: [{ feed: { view: sc.views[0].id, label: 'CAM 1' }, hold: 2, lines: [{ text: 'Something moves.' }] }],
    bad: [{ feed: { view: 'no_such_room' }, hold: 2, lines: [{ text: 'Static.' }] }] };
  writeFileSync(join(d, 'scenario.json'), JSON.stringify(sc));
  const r = spawnSync(process.execPath, [join(ROOT, 'tools/validate-scenario.mjs'), join(d, 'scenario.json')], { encoding: 'utf8' });
  assert.match(r.stdout, /ERROR\s+cutscene bad scene #1: feed shows unknown view "no_such_room"/);
  assert.doesNotMatch(r.stdout, /cutscene glimpse scene #1: feed/);
});

test('exit_steps: an unknown pose is an error; one with no sprite or outside the room is skipped with a warning', () => {
  const d = mkdtempSync(join(tmpdir(), 'exit-'));
  const sc = clone(BASE);
  const room = sc.views[0];
  const pose = (id, extra = {}) => ({ ...obj(id, []), initially_visible: false, ...extra });
  sc.objects.push(pose('lying', { sprite: { file: 'x.png', frame_width: 4, frame_height: 4 }, exit_steps: [
    { object: 'ghost', seconds: 1 }, { object: 'plain', seconds: 1 }, { object: 'away', seconds: 0.5 }, { object: 'plain', seconds: 0 }] }),
    pose('plain'), pose('away', { sprite: { file: 'x.png', frame_width: 4, frame_height: 4 } }));
  room.objects.push('lying', 'plain');
  writeFileSync(join(d, 'x.png'), '');
  writeFileSync(join(d, 'scenario.json'), JSON.stringify(sc));
  const r = spawnSync(process.execPath, [join(ROOT, 'tools/validate-scenario.mjs'), join(d, 'scenario.json')], { encoding: 'utf8' });
  assert.match(r.stdout, /ERROR\s+object lying exit_steps #1: unknown object "ghost"/);
  assert.match(r.stdout, /object lying exit_steps #2: "plain" has no sprite/);
  assert.match(r.stdout, /object lying exit_steps #3: "away" is not in /);
  assert.match(r.stdout, /ERROR\s+object lying exit_steps #4: needs "seconds" above 0/);
});

test('look range: quiet until used; then a small detail with no range, a big thing that inherits one, an ignored range', async () => {
  const { check } = await import('../lint/look-range.mjs');
  const look = [{ verb: 'look', when: [], then: [{ type: 'message', text: 'x' }] }];
  const o = (id, w, h, extra = {}) => ({ id, position: { x: 100, y: 100 }, size: { width: w, height: h }, interactions: look, ...extra });
  const s = (setting = {}, objs = {}) => ({
    setting: { initial_view: 'hall', ...setting },
    views: [
      { id: 'hall', objects: ['label', 'window', 'door', 'crate'], character: { x: 100, y: 600 }, walk_area: { floor: [[0, 500], [960, 500], [960, 720], [0, 720]] } },
      { id: 'closeup', objects: ['dial'] },
    ],
    objects: [
      o('label', 30, 20, objs.label), o('window', 400, 300, objs.window), o('crate', 120, 100),
      o('door', 40, 40, { interactions: [{ verb: 'move', when: [], then: [{ type: 'set_view', view: 'closeup' }] }], ...objs.door }),
      o('dial', 20, 20, objs.dial),
    ],
  });
  assert.deepEqual(check(s()), []);                                                      // never mentioned: quiet
  const perObject = check(s({}, { window: { look_range: false } }));                      // opted in, no default
  assert.equal(perObject.length, 1);
  assert.match(perObject[0], /small detail.*label \(hall, 30x20\)/);
  assert.doesNotMatch(perObject[0], /door|dial/);                                       // exits and close-ups are exempt
  const withDefault = check(s({ look_range: 200 }));
  assert.equal(withDefault.length, 1);
  assert.match(withDefault[0], /big thing.*window \(hall, 400x300, inherits 200\)/);
  assert.deepEqual(check(s({ look_range: 200 }, { window: { look_range: false } })), []); // everything said: quiet
  const ignored = check(s({ look_range: 200 }, { window: { look_range: false }, door: { look_range: 100 }, dial: { look_range: 100 } }));
  assert.equal(ignored.length, 1);
  assert.match(ignored[0], /ignores look_range on door \(an exit\), dial \(shown only in views that don't walk\)/);
});

test('characters: a line about a character that uses a forbidden phrase warns; opt-in, and other characters are free', async () => {
  const ch = await import('../lint/characters.mjs');
  const sc = clone(BASE);
  const say = (text, extra = {}) => ({ type: 'message', text, ...extra });
  sc.views[0].objects.push('cage', 'v6_keth', 'statue');
  sc.objects.push(
    obj('cage', [{ verb: 'look', when: [], then: [say('Four hands grip the bars.')] }], { name: 'Caged Creature' }),
    obj('v6_keth', [{ verb: 'hand', when: [], then: [say('It clasps my hand in two of its four.')] }], { description: 'The four-armed prisoner.' }),
    obj('statue', [{ verb: 'look', when: [], then: [say('A four-armed god in stone.'), say('The Keth-Vari, FOUR-ARMED, waves.')] }]));
  assert.deepEqual(ch.check(sc), []);   // quiet until declared
  sc.metadata.lint = { characters: { keth: { names: ['Keth-Vari'], objects: ['cage'], forbid: ['four-armed', 'four hands', 'of its four'] } } };
  const ws = ch.check(sc);
  assert.ok(has(ws, /"four-armed".*v6_keth description/));
  assert.ok(has(ws, /"four-armed".*statue \[look\]: "The Keth-Vari, FOUR-ARMED/));   // named in the line, any case
  assert.ok(!has(ws, /A four-armed god/));                                          // another character
  assert.ok(has(ws, /"four hands".*cage \[look\]/));                                 // on its listed object
  assert.ok(has(ws, /"of its four".*v6_keth \[hand\]/));                             // on the object its id names
});

test('face size: a tiny face warns unless every line of its character has a portrait', async () => {
  const fs = await import('../lint/face-size.mjs');
  const sc = clone(BASE);
  const sprite = { file: 'sprites/face.png', frame_width: 5, frame_height: 47, scale: 2 };
  const line = (portrait) => ({ type: 'message', text: 'Lights out.', speaker: 'Sgt. Kroll', ...(portrait ? { portrait: { image: 'p.png', name: 'Sgt. Kroll' } } : {}) });
  sc.views[0].objects.push('kroll_face', 'big_face');
  sc.objects.push(obj('kroll_face', [{ verb: 'talk', when: [], then: [line(true), line(false)] }], { name: 'Kroll', sprite }),
    obj('big_face', [], { name: 'Moon face', sprite: { ...sprite, frame_width: 20, frame_height: 20 } }));
  let ws = fs.check(sc);
  assert.ok(has(ws, /kroll_face \(Kroll\) is a face 10x94 units.*1 of their lines have no portrait/));
  assert.ok(!has(ws, /big_face/));   // 40x40: readable
  sc.objects.find((o) => o.id === 'kroll_face').interactions[0].then = [line(true)];
  assert.deepEqual(fs.check(sc), []);   // the portrait says who it is
  sc.objects.find((o) => o.id === 'kroll_face').interactions[0].then = [];
  assert.ok(has(fs.check(sc), /no line of theirs has a portrait/));
  assert.deepEqual(fs.check(sc, { prefix: 'yard' }), []);   // out of the --views scope
});

test('item coverage: held rooms from the grant, uncovered pairs, the one-room warning and item_affinity', async () => {
  const ic = await import('../lint/item-coverage.mjs');
  const sc = clone(BASE);
  sc.items = [{ id: 'magnet', name: 'Magnet', description: '', icon: '', examine: [] }, { id: 'key', name: 'Key', description: '', icon: '', examine: [] }];
  sc.views[0].objects.push('shelf', 'chest');
  sc.objects.push(
    obj('shelf', [{ verb: 'hand', when: [], then: [{ type: 'add_item', item: 'magnet' }] }]),   // the magnet's source: not a pair
    obj('chest', [{ verb: 'look', when: [], then: [] }, { verb: 'use_item', item: 'magnet', when: [{ type: 'flag_is', flag: 'x' }], then: [] }]),
  );
  sc.combinations = [{ items: ['magnet', 'magnet'], result: 'key', consumes: false, message: '' }];
  const cv = ic.coverage(sc);
  const mag = cv.items.find((r) => r.item === 'magnet');
  assert.deepEqual(mag.views.sort(), ['cellar', 'hall', 'yard']);              // the hall and every room its doors reach
  assert.deepEqual(mag.pairs.map((p) => p.object).sort(), ['chest', 'lamp']);   // exits and its own source left out
  assert.equal(mag.pairs.find((p) => p.object === 'chest').covered, true);     // a conditional answer still counts
  assert.equal(cv.items.find((r) => r.item === 'key').pairs.length, 3);         // a combination's result: where its parts are held
  assert.equal(cv.oneRoom, false);
  assert.deepEqual(ic.check(sc), []);                                           // several rooms: information only
  assert.match(ic.format(cv), /item coverage: 1 of 5 .*\(20%\)/);
  // one room (the others out of scope): under 70% warns
  assert.ok(has(ic.check(sc, { prefix: 'hall' }), /item coverage: \d+% .* one-room game/));
  // an item_affinity pair with no use_item warns; a known one and an unknown object name themselves
  sc.metadata.lint = { item_affinity: { magnet: ['lamp', 'chest', 'nope'] } };
  const w = ic.check(sc);
  assert.ok(has(w, /1 pair\(s\) in metadata\.lint\.item_affinity .*magnet → lamp/), w.join('\n'));
  assert.ok(has(w, /names "nope"/));
  assert.ok(!has(w, /magnet → chest/));
});

test('choice voice: in a voiced game, a choice answered aloud before the hero says it warns; a voiced first line by the hero does not', async () => {
  const cv = await import('../lint/choice-voice.mjs');
  const sc = clone(BASE);
  sc.character = { ...(sc.character || {}), name: 'Gus' };
  sc.objects.find((o) => o.id === 'lamp').interactions[0].then[0].voice = 'audio/voice/lamp.mp3';
  const line = (text, extra = {}) => ({ type: 'message', text, voice: `audio/voice/${text.length}.mp3`, ...extra });
  const dlg = (then) => ({ type: 'show_dialogue', prompt: '?', choices: [{ label: 'Ask about the way out.', then }] });
  sc.objects.push(obj('keth', [{ verb: 'talk', when: [], then: [dlg([line('Down, where the walls are scratched.', { style: 'telepathic' })])] }]));
  assert.ok(has(cv.check(sc), /choice voice: 1 dialogue choice.*keth › "Ask about the way out\." \(telepathic answers\)/));
  // the hero says it first (in a sequence's first beat), the answer waits for his voice: quiet
  sc.objects.at(-1).interactions[0].then = [dlg([{ type: 'sequence', in_view: true, beats: [
    { effects: [line('Is there a way out?'), { type: 'set_flag', flag: 'asked', value: 'true' }] },
    { after_voice: true, effects: [line('Down, where the walls are scratched.', { speaker: 'Keth' })] }] }])];
  assert.deepEqual(cv.check(sc), []);
  // a hero line with no voice does not count: the answer is still first aloud
  sc.objects.at(-1).interactions[0].then = [dlg([{ type: 'message', text: 'Is there a way out?' }, line('Down.', { speaker: 'Keth' }), line('Fine.', { speaker: 'Keth' })])];
  assert.ok(has(cv.check(sc), /\(Keth answers\)/));
  // a game with mostly silent lines says nothing
  sc.objects.push(obj('quiet', [{ verb: 'look', when: [], then: Array.from({ length: 6 }, () => ({ type: 'message', text: 'Hm.' })) }]));
  assert.deepEqual(cv.check(sc), []);
});
