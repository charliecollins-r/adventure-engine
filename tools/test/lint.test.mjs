// The validator's lint checks (tools/lint/*.mjs), each on a small fixture adventure, plus the key map's freshness.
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
import * as itemPromise from '../lint/item-promise.mjs';
import { classify as acceptClassify, ADVISORY } from '../lint/accept.mjs';
import { lint } from '../lint/index.mjs';
import * as shadowed from '../lint/shadowed.mjs';
import * as reworded from '../lint/reworded.mjs';
import * as tagsLint from '../lint/tags.mjs';
import * as deedFacing from '../lint/deed-facing.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const clone = (x) => JSON.parse(JSON.stringify(x));
const has = (ws, re) => ws.some((w) => re.test(w));

// A small two-room adventure every test starts from and bends.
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
    obj('door_b', [{ verb: 'move', when: [], then: go('cellar') }, { verb: 'hand', when: [], then: go('cellar') }], { position: { x: 200, y: 100 } }),
    obj('door_c', [{ verb: 'move', when: [], then: go('cellar') }, { verb: 'hand', when: [], then: go('cellar') }], { position: { x: 300, y: 100 } }),
    obj('lamp', [{ verb: 'look', when: [], then: [{ type: 'message', text: 'A lamp.' }] }], { position: { x: 400, y: 100 } }),
    obj('gate', [{ verb: 'move', when: [], then: go('hall') }, { verb: 'hand', when: [], then: go('hall') }]),
  ],
};

test('schema-keys.json is current with types.ts and AdventureEngine.ts (run node tools/lint/schema-keys.mjs)', () => {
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

test('unknown keys: an event trigger is one condition, and an unknown type there is caught (it fires at once)', () => {
  const s = clone(BASE);
  s.events = [{ id: 'cave', trigger: { type: 'condition', conditions: [{ type: 'view_is', view: 'yard' }] }, one_shot: true, effects: [] },
              { id: 'ok', trigger: { type: 'all_of', conditions: [{ type: 'view_is', view: 'yard' }] }, effects: [] }];
  const w = unknownKeys.check(s);
  assert.ok(has(w, /unknown condition type "condition".*always true.*cave/), w.join('\n'));
  assert.equal(w.length, 1, w.join('\n'));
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
  // a pose on the way through that Move plays too (the torch held out at the cave mouth) is still a door both ways
  const v = clone(BASE);
  const through = [{ type: 'play_pose', steps: [{ object: 'lean', seconds: 1 }], then: go('cellar') }];
  v.objects[2].interactions = [{ verb: 'move', when: [], then: through }, { verb: 'hand', when: [], then: through }];
  assert.deepEqual(exitVerbs.check(v), []);
  v.objects[2].interactions = [{ verb: 'move', when: [], then: go('cellar') }, { verb: 'hand', when: [], then: through }];
  assert.ok(has(exitVerbs.check(v), /take you through on move only/));
});

test('exit verbs: a first line said on the way through keeps a Hand door a door', () => {
  const s = clone(BASE);
  const first = { type: 'conditional_effect', when: [{ type: 'flag_not', flag: 'seen' }],
    then: [{ type: 'set_flag', flag: 'seen' }, { type: 'message', text: 'Still water.' }] };
  s.objects[2].interactions = [{ verb: 'move', when: [], then: [...go('cellar'), first] },
                               { verb: 'hand', when: [], then: [...go('cellar'), first] }];
  assert.deepEqual(exitVerbs.check(s), []);
  // one that also changes something else is still an action
  s.objects[2].interactions[1].then = [...go('cellar'), { ...first, then: [...first.then, { type: 'add_item', item: 'x' }] }];
  assert.ok(has(exitVerbs.check(s), /take you through on move only/));
  // a first line said as the played walk in ends, as a sequence of lines (the Marguerite's landing tip)
  const landed = [{ type: 'traverse', path: [[0, 0], [10, 10]], then: [{ ...first, then: [first.then[0],
    { type: 'sequence', beats: [{ effects: [{ type: 'message', text: 'My bag.' }] }, { after_voice: true, effects: [{ type: 'message', text: 'My boots.' }] }] }] }] }];
  s.objects[2].interactions = [{ verb: 'move', when: [], then: [...go('cellar'), ...landed] },
                               { verb: 'hand', when: [], then: [...go('cellar'), ...landed] }];
  assert.deepEqual(exitVerbs.check(s), []);
});

const huntAdventure = () => {
  const s = clone(BASE);
  s.patrols = [{ id: 'guard', period: 60, warn_seconds: 4, warn_message: 'Footsteps.', stops: [{ views: ['hall'], enter: 0, leave: 10 }, { views: ['yard', 'cellar'], enter: 10, leave: 20 }],
    on_caught: [{ type: 'game_over', result: 'lose', reason: 'Caught.' }] }];
  return s;
};

test('fair hunt: short warning, no grace, no hint, nowhere to go', () => {
  let w = fairHunt.check(huntAdventure());
  assert.ok(has(w, /warn less than 6 s.*guard \(4\)/), w.join('\n'));
  assert.ok(has(w, /end the game on the first catch.*guard/));
  assert.ok(has(w, /3 room\(s\) a patrol sweeps have no hint.*guard in hall, yard, cellar/), w.join("\n"));
  // the hall's doors lead to rooms it isn't in when it comes: fine; the yard's gate leads to the hall it just left and
  // the cellar has no way out at all: both are traps
  assert.ok(has(w, /guard sweeps 2 room\(s\) with no hiding spot.*yard, cellar/), w.join('\n'));
  const s = huntAdventure();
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
  const s = huntAdventure();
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

test("reveals: a line's caption (its speaker's portrait name) names him as much as its words", () => {
  const s = clone(BASE);
  s.metadata.lint = { reveals: { Preacher: 'met_preacher' } };
  s.setting.speakers = { Preacher: { portrait: { image: 'p.png', name: 'Preacher' } } };
  s.objects[3].interactions = [
    { verb: 'hand', when: [], then: [{ type: 'message', text: '"Bail your bowl."', speaker: 'Preacher' }] },                   // early, by its caption
    { verb: 'talk', when: [], then: [{ type: 'message', text: '"...bowl..."', speaker: 'Voice next door' }] },                 // nobody yet
    { verb: 'look', when: [{ type: 'flag_is', flag: 'met_preacher' }], then: [{ type: 'message', text: '"Count."', speaker: 'Preacher' }] },
  ];
  const w = reveals.check(s);
  assert.equal(w.length, 1, w.join('\n'));
  assert.ok(/1 line\(s\) name "Preacher"/.test(w[0]) && /lamp \[hand\] \(speaker\)/.test(w[0]), w[0]);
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
  // an in_place interaction that walks him from where he stands to the pose's spot first is held to that walk's end
  s.objects[3].interactions = [{ verb: 'hand', when: [], in_place: true, then: [{ type: 'traverse', path: [[400, 720]], from_here: true,
    then: [{ type: 'play_pose', steps: [{ object: 'far', seconds: 1 }] }] }] }];
  assert.deepEqual(poseFit.check(s).filter((x) => /anchor/.test(x)), []);
  s.objects[3].interactions[0].then[0].path = [[300, 720]];
  assert.ok(has(poseFit.check(s), /far anchored at \(400, 720\), 100 units from the walk lamp's hand opens with/), poseFit.check(s).join('\n'));
});

test('pose fit: the legacy pose chain (start_hiding of a sprite, or start_hiding then show_object) is checked like play_pose', () => {
  const s = clone(BASE);
  s.character = { frame_width: 100, frame_height: 200, scale: 0.5, sprite_sets: { idle: { file: 'x.png', columns: 1, rows: 1 } } };
  const sprite = (fh, scale) => ({ file: 'p.png', frame_width: 100, frame_height: fh, columns: 1, rows: 1, frame_rate: 1, scale });
  s.objects.push(obj('lie', [], { position: { x: 300, y: 720 }, initially_visible: false, sprite: sprite(200, 1) }));     // 200: twice his size
  s.objects.push(obj('kneel', [], { position: { x: 420, y: 720 }, initially_visible: false, sprite: sprite(200, 0.5) }));  // 120 units off
  s.objects.push(obj('spot', [], { position: { x: 300, y: 700 } }));                                                      // no sprite: a hiding spot
  s.views[0].objects.push('lie', 'kneel', 'spot');
  const host = s.objects[3];
  host.walk_to = { x: 300, y: 720 };
  // start_hiding naming the pose sprite itself
  host.interactions.push({ verb: 'hand', when: [], then: [{ type: 'start_hiding', object: 'lie', at: { x: 300, y: 720 } }] });
  let w = poseFit.check(s);
  assert.ok(has(w, /lie \(200 tall\).*hero is 100 tall \(\+100%\)/), w.join('\n'));
  s.metadata = { ...(s.metadata || {}), lint: { pose_fit: { lie: 'drawn lying down, cropped to the figure' } } };
  assert.deepEqual(poseFit.check(s), []);
  // start_hiding a plain spot, then show_object of the pose sprite in the same list, chained in a delay
  host.interactions = host.interactions.filter((it) => it.verb !== 'hand');
  host.interactions.push({ verb: 'hand', when: [], then: [{ type: 'start_hiding', object: 'spot' }, { type: 'show_object', object: 'kneel' },
    { type: 'delay_then', seconds: 1, effects: [{ type: 'stop_hiding' }, { type: 'hide_object', object: 'kneel' }] }] });
  w = poseFit.check(s);
  assert.ok(has(w, /kneel anchored at \(420, 720\), 120 units from/), w.join('\n'));
  // a show_object with no start_hiding before it is a prop, not a pose
  host.interactions[host.interactions.length - 1].then.shift();
  assert.deepEqual(poseFit.check(s), []);
  // getting up out of hiding (a branch on is_hiding): the first pose may be anywhere (he is already hidden); the last
  // must stand at its start_hiding's at, where he gets up
  s.objects.push(obj('rise', [], { position: { x: 600, y: 720 }, initially_visible: false, sprite: sprite(200, 0.5) }));
  s.views[0].objects.push('rise');
  s.metadata.lint.pose_fit = {};
  host.interactions = host.interactions.filter((it) => it.verb !== 'hand');
  host.interactions.push({ verb: 'hand', when: [], then: [{ type: 'conditional_effect', when: [{ type: 'is_hiding' }], then: [
    { type: 'start_hiding', object: 'kneel', at: { x: 600, y: 720 } },
    { type: 'delay_then', seconds: 0.5, effects: [{ type: 'start_hiding', object: 'rise', at: { x: 600, y: 720 } }] }] }] });
  assert.deepEqual(poseFit.check(s), []);
  host.interactions[host.interactions.length - 1].then[0].then[1].effects[0].at = { x: 500, y: 720 };
  assert.ok(has(poseFit.check(s), /rise anchored at \(600, 720\), 100 units from the start_hiding at of lamp's hand \(500, 720\)/), poseFit.check(s).join('\n'));
});

test('tags: too long, too many, twice, an unknown family; plain and family tags pass', () => {
  const s = (tags) => ({ metadata: { tags } });
  assert.deepEqual(tagsLint.check(s(['theme: prison break', 'style: VGA pixel art', 'retro'])), []);
  assert.deepEqual(tagsLint.check({ metadata: {} }), []);
  assert.ok(has(tagsLint.check(s(['feature: a very long feature name here'])), /over 24/));
  assert.ok(has(tagsLint.check(s(Array.from({ length: 11 }, (_, i) => `t${i}`))), /11 tags, more than 10/));
  assert.ok(has(tagsLint.check(s(['theme: Kids', 'theme:  kids'])), /given twice/));
  assert.ok(has(tagsLint.check(s(['genre: horror'])), /unknown family "genre:"/));
  assert.ok(has(tagsLint.check(s(['ok', ''])), /not a non-empty string/));
  assert.deepEqual(tagsLint.parseTag('Feature: day loop'), { family: 'feature', text: 'day loop' });
});

test('lint() runs every check and never throws', () => {
  assert.deepEqual(lint(clone(BASE)), []);
  const w = lint({ ...clone(BASE), objects: null });
  assert.ok(Array.isArray(w));
});

test('the validator runs the lint checks and still passes a clean fixture', () => {
  const dir = join(ROOT, 'tools', 'test', 'fixtures', 'lint');
  const r = spawnSync(process.execPath, [join(ROOT, 'tools', 'validate-adventure.mjs'), join(dir, 'adventure.json')], { encoding: 'utf8' });
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.match(r.stdout, /unknown key "walkarea" on view.*did you mean "walk_area"/);
  assert.match(r.stdout, /exit\(s\) take you through on hand only/);
});

// --showcase runs the media checks as part of the gate: a pixel-art painting that is not drawn in whole game pixels
// is an error (it once shipped past a green validator: Blackmarsh's ending marsh, 64% flat blocks)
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
  writeFileSync(join(d, 'adventure.json'), JSON.stringify(sc));
  const r = spawnSync(process.execPath, [join(ROOT, 'tools/validate-adventure.mjs'), join(d, 'adventure.json'), '--showcase'], { encoding: 'utf8' });
  assert.match(r.stdout, /ERROR\s+showcase: pixel art not crisp: soft\.png/);
  assert.doesNotMatch(r.stdout, /not crisp: hard\.png/);
  assert.equal(r.status, 1);
  const quick = spawnSync(process.execPath, [join(ROOT, 'tools/validate-adventure.mjs'), join(d, 'adventure.json'), '--showcase', '--no-media'], { encoding: 'utf8' });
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
  const file = join(dir, 'adventure.json');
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

test('sprite-light: a sprite cut as an opaque box of the painting warns; a drop-shadow filter is read', async () => {
  const { createCanvas } = await import('canvas');
  const { mkdirSync } = await import('fs');
  const { check } = await import('../lint/sprite-light.mjs');
  const dir = mkdtempSync(join(tmpdir(), 'sprite-box-'));
  mkdirSync(join(dir, 'backgrounds')); mkdirSync(join(dir, 'sprites'));
  const png = (w, h, draw) => { const c = createCanvas(w, h); draw(c.getContext('2d')); return c.toBuffer('image/png'); };
  writeFileSync(join(dir, 'backgrounds', 'cell.png'), png(960, 720, (g) => { g.fillStyle = '#506070'; g.fillRect(0, 0, 960, 720); }));
  // a dummy in the bunk made by copying the room: the room's colour edge to edge, the change in the middle
  writeFileSync(join(dir, 'sprites', 'dummy.png'), png(100, 60, (g) => { g.fillStyle = '#506070'; g.fillRect(0, 0, 100, 60); g.fillStyle = '#806040'; g.fillRect(30, 20, 40, 20); }));
  const s = { views: [{ id: 'cell', background_file: 'backgrounds/cell.png', objects: ['dummy'], sprite_filter: 'drop-shadow(0 0 2px rgba(0,0,0,0.5)) brightness(0.8)' }],
    objects: [{ id: 'dummy', position: { x: 300, y: 400 }, sprite: { file: 'sprites/dummy.png', frame_width: 100, frame_height: 60, columns: 1, rows: 1, scale: 1 } }] };
  const file = join(dir, 'adventure.json');
  writeFileSync(file, JSON.stringify(s));
  const w = check(s, { file });
  assert.equal(w.length, 1, w.join('\n'));
  assert.match(w[0], /sprite cut as a box: dummy/);
  // keyed to the change: no box
  writeFileSync(join(dir, 'sprites', 'dummy.png'), png(100, 60, (g) => { g.fillStyle = '#806040'; g.fillRect(30, 20, 40, 20); }));
  assert.deepEqual(check(s, { file }), []);
});

test('a cutscene feed must show a room that exists', () => {
  const d = mkdtempSync(join(tmpdir(), 'feed-'));
  const sc = clone(BASE);
  sc.setting.cutscenes = { glimpse: [{ feed: { view: sc.views[0].id, label: 'CAM 1' }, hold: 2, lines: [{ text: 'Something moves.' }] }],
    bad: [{ feed: { view: 'no_such_room' }, hold: 2, lines: [{ text: 'Static.' }] }] };
  writeFileSync(join(d, 'adventure.json'), JSON.stringify(sc));
  const r = spawnSync(process.execPath, [join(ROOT, 'tools/validate-adventure.mjs'), join(d, 'adventure.json')], { encoding: 'utf8' });
  assert.match(r.stdout, /ERROR\s+cutscene bad scene #1: feed shows unknown view "no_such_room"/);
  assert.doesNotMatch(r.stdout, /cutscene glimpse scene #1: feed/);
});

test('sequence: an after_voice beat after an at_voice beat waits for the line before it', () => {
  const d = mkdtempSync(join(tmpdir(), 'seq-'));
  const sc = clone(BASE);
  const say = { type: 'message', text: 'I push the paste through.', voice: 'audio/voice/x.mp3' };
  const gulp = { type: 'play_sound', sound: 'audio/gulp.mp3' };
  const thanks = { type: 'message', text: 'Thank you.', speaker: 'Keth' };
  sc.objects.find((o) => o.id === 'lamp').interactions = [{ verb: 'talk', when: [], then: [{ type: 'sequence', beats: [
    { effects: [say] }, { at_voice: 2, effects: [gulp] }, { after_voice: true, effects: [thanks] }] }] }];
  writeFileSync(join(d, 'adventure.json'), JSON.stringify(sc));
  let r = spawnSync(process.execPath, [join(ROOT, 'tools/validate-adventure.mjs'), join(d, 'adventure.json')], { encoding: 'utf8' });
  assert.doesNotMatch(r.stdout, /waits for a line/);
  // a line with no clip still counts (after_voice waits its reading time)
  sc.objects.find((o) => o.id === 'lamp').interactions[0].then[0].beats[0].effects = [{ ...say, voice: undefined }];
  writeFileSync(join(d, 'adventure.json'), JSON.stringify(sc));
  r = spawnSync(process.execPath, [join(ROOT, 'tools/validate-adventure.mjs'), join(d, 'adventure.json')], { encoding: 'utf8' });
  assert.doesNotMatch(r.stdout, /waits for a line/);
  // a beat that says nothing (a sound alone): the after_voice beat runs at once
  sc.objects.find((o) => o.id === 'lamp').interactions[0].then[0].beats[0].effects = [gulp];
  writeFileSync(join(d, 'adventure.json'), JSON.stringify(sc));
  r = spawnSync(process.execPath, [join(ROOT, 'tools/validate-adventure.mjs'), join(d, 'adventure.json')], { encoding: 'utf8' });
  assert.match(r.stdout, /beat #3 waits for a line \(after_voice\), but beat #1 says none/);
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
  writeFileSync(join(d, 'adventure.json'), JSON.stringify(sc));
  const r = spawnSync(process.execPath, [join(ROOT, 'tools/validate-adventure.mjs'), join(d, 'adventure.json')], { encoding: 'utf8' });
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

test('item coverage: a person\'s own fallbacks.use_item answers every item, with or without {item}', async () => {
  const ic = await import('../lint/item-coverage.mjs');
  const sc = clone(BASE);
  sc.items = ['magnet', 'key', 'cup'].map((id) => ({ id, name: id, description: '', icon: '', examine: [] }));
  sc.views[0].objects.push('shelf', 'guard');
  const say = (text, speaker) => ({ type: 'message', text, speaker });
  sc.objects.push(
    obj('shelf', [{ verb: 'hand', when: [], then: ['magnet', 'key', 'cup'].map((item) => ({ type: 'add_item', item })) }]),
    obj('guard', [{ verb: 'talk', when: [], then: [say('"Move along."', 'Kroll')] }]),
  );
  const guard = () => ic.coverage(sc).persons.find((p) => p.object === 'guard');
  assert.equal(guard().ratio, 0);                               // nothing of his own: every item gets the shrug
  assert.ok(has(ic.check(sc), /guard/));                        // a person under 50% warns
  sc.objects.at(-1).fallbacks = { use_item: ['Kroll looks at it. "Put that away before I make it evidence."'] };
  assert.equal(guard().ratio, 0.5);                             // his own line, no {item}: half, like an {item} line
  assert.ok(!has(ic.check(sc), /guard/));
  sc.objects.at(-1).fallbacks = { use_item: ['"Put the {item} away."'] };
  assert.equal(guard().ratio, 0.5);
  sc.objects.at(-1).fallbacks = { use_item: ['  '] };           // an empty line is no answer
  assert.equal(guard().ratio, 0);
});

test('death staging (--showcase): a death card straight after words warns; a pose, a sprite, a cue or a sound before it does not', async () => {
  const ds = await import('../lint/death-staging.mjs');
  const die = (title) => ({ type: 'game_over', result: 'lose', title, reason: 'You died.' });
  const say = (text) => ({ type: 'message', text });
  const sc = clone(BASE);
  const lamp = sc.objects.find((o) => o.id === 'lamp');
  lamp.interactions.push({ verb: 'hand', when: [], then: [say('Zap.'), die('Zapped')] });
  assert.deepEqual(ds.check(sc), []);                           // only under --showcase
  let w = ds.check(sc, { showcase: true });
  assert.equal(w.length, 1);
  assert.ok(w[0].startsWith('death staging: "Zapped" cuts from words to its card with nothing shown or played first (lamp hand)'), w[0]);
  const { classify } = await import('../lint/accept.mjs');
  assert.deepEqual(classify(w[0]), { cls: 'death-staging', count: 1 });
  // staged: a pose on the hero with the card in its then; a cue or a sound before it; a delay after one
  const staged = [
    [{ type: 'play_pose', steps: [{ sprite_set: 'idle', seconds: 1 }], then: [die('Zapped')] }],
    [{ type: 'visual_cue', cue: 'flash' }, die('Zapped')],
    [{ type: 'play_sound', sound: 'zap' }, { type: 'delay_then', seconds: 1, effects: [die('Zapped')] }],
    [{ type: 'sequence', beats: [{ effects: [{ type: 'show_object', object: 'door_a' }] }, { wait: 1, effects: [die('Zapped')] }] }],
    [{ type: 'game_over', result: 'lose', title: 'Zapped', reason: 'x', image: 'backgrounds/zap.webp' }],
  ];
  for (const then of staged) {
    lamp.interactions.at(-1).then = then;
    assert.deepEqual(ds.check(sc, { showcase: true }), [], JSON.stringify(then));
  }
  // a flag a picture reads is staging (Tank stands up); one nothing draws is not
  sc.objects.find((o) => o.id === 'gate').visible_when = [{ type: 'flag_is', flag: 'up' }];
  lamp.interactions.at(-1).then = [{ type: 'set_flag', flag: 'up', value: 'true' }, die('Zapped')];
  assert.deepEqual(ds.check(sc, { showcase: true }), []);
  lamp.interactions.at(-1).then = [{ type: 'set_flag', flag: 'other', value: 'true' }, { type: 'hide_object', object: 'door_a' }, die('Zapped')];
  assert.equal(ds.check(sc, { showcase: true }).length, 1);    // hiding a face is not a scene
  // a dialogue choice starts a new chain: the sound before the dialogue doesn't stage the card inside it
  lamp.interactions.at(-1).then = [{ type: 'play_sound', sound: 'zap' },
    { type: 'show_dialogue', prompt: '?', choices: [{ label: 'Lick it.', then: [die('Zapped')] }] }];
  assert.equal(ds.check(sc, { showcase: true }).length, 1);
  // a win is never flagged; a patrol's on_caught is read; a title can be accepted with a reason, or the check switched off
  lamp.interactions.at(-1).then = [{ type: 'game_over', result: 'win', title: 'Home', reason: 'You won.' }];
  sc.patrols = [{ id: 'guard', stops: [{ views: ['hall'] }], on_caught: [die('Caught')] }];
  w = ds.check(sc, { showcase: true });
  assert.equal(w.length, 1);
  assert.match(w[0], /"Caught" .*\(patrol guard on_caught\)/);
  assert.deepEqual(ds.check(sc, { showcase: true, prefix: 'yard' }), []);   // its stops are out of scope
  sc.metadata.lint = { death_staging: { Caught: 'the card says it all' } };
  assert.deepEqual(ds.check(sc, { showcase: true }), []);
  sc.metadata.lint = { death_staging: false };
  assert.deepEqual(ds.check(sc, { showcase: true }), []);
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

// ── stand spots, words vs picture, vanish ───────────────────────────────────────
const walkRoom = (sc) => {
  sc.character = { name: 'Hero', frame_width: 40, frame_height: 90, scale: 1, sprite_sets: { idle: { directions: ['down', 'right', 'up'] } } };
  Object.assign(sc.views[0], { character: { x: 480, y: 600, sprite_set: 'idle' }, walk_area: { floor: [[100, 500], [860, 500], [860, 700], [100, 700]] } });
  return sc;
};
const hand = (then) => ({ verb: 'hand', when: [], then });

test('stand spot: the port of walkable.ts finds the engine\'s floor points and facings', async () => {
  const { createRequire } = await import('module');
  const req = createRequire(join(ROOT, 'client', 'package.json'));
  const out = join(mkdtempSync(join(tmpdir(), 'stand-')), 'walk.cjs');
  req('esbuild').buildSync({ stdin: { contents: "export * from './walkable';", resolveDir: join(ROOT, 'client/src/engine'), loader: 'ts' },
    bundle: true, platform: 'node', format: 'cjs', outfile: out, logLevel: 'error' });
  const W = createRequire(out)(out);
  const ss = await import('../lint/stand-spot.mjs');
  const blackmarsh = JSON.parse(readFileSync(join(ROOT, 'adventures/blackmarsh/adventure.json'), 'utf8'));
  let n = 0, seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (const v of blackmarsh.views) {
    if (!v.walk_area?.floor) continue;
    for (let i = 0; i < 40; i++) {
      const p = { x: rnd() * 960, y: rnd() * 720 };
      assert.deepEqual(ss.nearestFloorPoint(v.walk_area, p), W.nearestFloorPoint(v.walk_area, p)); n++;
      const dx = rnd() * 400 - 200, dy = rnd() * 400 - 200;
      assert.equal(ss.facingFromDelta(dx, dy), W.facingFromDelta(dx, dy));
      for (const dirs of [undefined, ['right', 'down'], ['down']]) assert.equal(ss.resolveFacing(ss.facingFromDelta(dx, dy), dirs, dx), W.resolveFacing(W.facingFromDelta(dx, dy), dirs, dx));
    }
  }
  assert.ok(n > 100);
});

test('stand spot: on the cat, reaching from afar, and his back to us while he speaks', async () => {
  const { check, standSpot } = await import('../lint/stand-spot.mjs');
  const sc = walkRoom(clone(BASE));
  const cat = { file: 'cat.png', frame_width: 30, frame_height: 30, columns: 4, rows: 1, scale: 1 };
  sc.views[0].objects.push('cat', 'shelf', 'poster');
  sc.objects.push(
    obj('cat', [hand([{ type: 'message', text: 'Purr.' }])], { position: { x: 400, y: 600 }, sprite: cat }),   // no walk_to: he stands on it
    obj('shelf', [hand([{ type: 'message', text: 'Dusty.' }])], { position: { x: 800, y: 560 }, size: { width: 30, height: 20 }, walk_to: { x: 300, y: 600 } }),
    obj('poster', [hand([{ type: 'message', text: 'Old.' }])], { position: { x: 300, y: 300 }, size: { width: 60, height: 80 } }),
  );
  let ws = check(sc);
  assert.ok(has(ws, /on top of a sprite.*cat \(400,600\) on cat/), ws.join('\n'));
  assert.ok(has(ws, /reaching from afar.*shelf \(300,600\) \d+\.\d widths/));
  assert.ok(has(ws, /back to us.*poster \(330,500\)/));
  assert.equal(standSpot(sc, sc.views[0], sc.objects.find((o) => o.id === 'poster')).facing, 'up');
  // fixed: beside the cat, the shelf's walk_to by it, and he turns to us before the poster line
  const o = (id) => sc.objects.find((x) => x.id === id);
  o('cat').walk_to = { x: 360, y: 600, facing: 'right' };
  o('shelf').walk_to = { x: 790, y: 600, facing: 'up' };
  o('poster').interactions[0].then.unshift({ type: 'set_character', facing: 'down' });
  assert.deepEqual(check(sc), []);
  // a turn after the line is too late; metadata.lint.stand_spot accepts a spot
  o('poster').interactions[0].then.reverse();
  assert.ok(has(check(sc), /back to us/));
  sc.metadata.lint = { stand_spot: { poster: 'he reads it' } };
  assert.deepEqual(check(sc), []);
  assert.deepEqual(check(walkRoom(clone(BASE)), { prefix: 'yard' }), []);
});

test('stand spot: every sprite that can show, a run\'s end, and (opt-in) a watched sprite hidden behind him', async () => {
  const { check, visibleSprites } = await import('../lint/stand-spot.mjs');
  const sc = walkRoom(clone(BASE));
  const sheet = (h = 30) => ({ file: 'x.png', frame_width: 30, frame_height: h, columns: 1, rows: 1, scale: 1 });
  sc.views[0].objects.push('dish', 'cat_eating', 'hen', 'ship', 'keeper');
  sc.objects.push(
    obj('dish', [hand([{ type: 'message', text: 'Empty.' }])], { position: { x: 600, y: 600 }, size: { width: 20, height: 10 }, walk_to: { x: 400, y: 600, facing: 'right' } }),
    // a sprite shown later by derived visibility, right where he stands for the dish (not the dish itself)
    obj('cat_eating', [], { position: { x: 400, y: 600 }, sprite: sheet(), initially_visible: false, visible_when: [{ type: 'flag_is', flag: 'fed' }] }),
    // a hen that a move_object runs to the shelf's stand spot
    obj('hen', [hand([{ type: 'move_object', object: 'hen', path: [{ x: 700, y: 650 }] }])], { position: { x: 200, y: 680 }, sprite: sheet(), walk_to: { x: 260, y: 680, facing: 'left' } }),
    obj('shelf', [hand([{ type: 'message', text: 'Dusty.' }])], { position: { x: 690, y: 560 }, size: { width: 30, height: 20 }, walk_to: { x: 700, y: 650, facing: 'up' } }),
    // a far ship that appears later (visible_when), and the lantern spot right in front of it
    obj('ship', [], { position: { x: 300, y: 540 }, sprite: sheet(40), initially_visible: false, visible_when: [{ type: 'flag_is', flag: 'storm' }] }),
    obj('lantern', [hand([{ type: 'message', text: 'Lit.' }])], { position: { x: 290, y: 560 }, size: { width: 20, height: 20 }, walk_to: { x: 300, y: 620, facing: 'right' } }),
  );
  sc.views[0].objects.push('shelf', 'lantern');
  assert.ok(visibleSprites(sc, sc.views[0]).some((o) => o.id === 'hen@end'));
  // a run staged on the way into a death (beside the fatal walk, or inside the fatal pose) ends under the card: no <id>@end
  const lose = [{ type: 'game_over', result: 'lose', reason: 'Caught.' }];
  const doomed = clone(sc);
  doomed.objects.find((o) => o.id === 'hen').interactions = [hand([
    { type: 'move_object', object: 'hen', path: [{ x: 700, y: 650 }] },
    { type: 'traverse', path: [[300, 680]], then: [{ type: 'play_pose', steps: [{ sprite_set: 'idle', seconds: 1,
      effects: [{ type: 'move_object', object: 'hen', path: [{ x: 600, y: 600 }] }] }], then: lose }] }])];
  assert.ok(!visibleSprites(doomed, doomed.views[0]).some((o) => o.id === 'hen@end'));
  let ws = check(sc);
  assert.ok(has(ws, /on top of a sprite.*dish \(400,600\) on cat_eating/), ws.join('\n'));
  assert.ok(has(ws, /on top of a sprite.*shelf \(700,650\) on hen@end/), ws.join('\n'));
  assert.ok(!has(ws, /in front of a sprite/), 'check (d) is opt-in');
  sc.metadata.lint = { stand_spot_hides: true, stand_spot: { dish: 'test', shelf: 'test' } };
  ws = check(sc);
  assert.ok(has(ws, /1 Hand\/use spot\(s\) put his figure in front of a sprite farther back.*lantern \(300,620\) hides ship/), ws.join('\n'));
  sc.metadata.lint.stand_spot['hide:lantern'] = 'the ship is drawn above his head';
  assert.deepEqual(check(sc), []);
});

test('stand spot (g, opt-in): a reaction played behind him, and an arrival off every floor', async () => {
  const { check } = await import('../lint/stand-spot.mjs');
  const sc = walkRoom(clone(BASE));
  const sheet = { file: 'x.png', frame_width: 30, frame_height: 20, columns: 2, rows: 1, scale: 1 };
  // the crates: a Hand flares the fish on their lid, a sprite farther back right behind where he stands
  sc.views[0].objects.push('crates', 'fish');
  sc.objects.push(
    obj('fish', [], { position: { x: 400, y: 540 }, sprite: sheet }),
    obj('crates', [hand([{ type: 'play_animation', object: 'fish', frames: [1] }, { type: 'message', text: 'Spines!' }])],
      { position: { x: 360, y: 540 }, size: { width: 80, height: 60 }, walk_to: { x: 400, y: 620, facing: 'left' } }),
  );
  const gate = sc.objects.find((o) => o.id === 'gate');
  gate.interactions[0].then = [{ type: 'set_view', view: 'hall', at: { x: 480, y: 420 } }];   // above the floor (y 500-700)
  let ws = check(sc);
  assert.ok(!has(ws, /the click plays on|off every floor/), 'check (g) is opt-in');
  sc.metadata.lint = { stand_spot_over: true };
  ws = check(sc);
  assert.ok(has(ws, /in front of the sprite the click plays on.*crates \(400,620\) in front of fish/), ws.join('\n'));
  assert.ok(has(ws, /1 arrival spot\(s\) are off every floor.*\(480,420\)/), ws.join('\n'));
  // a step aside shows the fish; an "at" on a variant's floor counts as on the floor
  sc.objects.find((o) => o.id === 'crates').walk_to = { x: 520, y: 620, facing: 'left' };
  sc.views[0].walk_area_variants = [{ when: [{ type: 'flag_is', flag: 'afloat' }], walk_area: { floor: [[100, 380], [860, 380], [860, 700], [100, 700]] } }];
  ws = check(sc);
  assert.ok(!has(ws, /the click plays on|off every floor/), ws.join('\n'));
});

test('stand spot: an arrival spot (set_view "at", from a choice or a delay too) on top of a person', async () => {
  const { check } = await import('../lint/stand-spot.mjs');
  const sc = walkRoom(clone(BASE));
  sc.views[0].objects.push('guard');
  sc.objects.push(obj('guard', [], { position: { x: 400, y: 600 }, sprite: { file: 'guard.png', frame_width: 30, frame_height: 60, columns: 1, rows: 1, scale: 1 } }));
  const gate = sc.objects.find((o) => o.id === 'gate');
  gate.interactions[0].then = [{ type: 'set_view', view: 'hall', at: { x: 400, y: 600 } }];
  gate.interactions[1].then = [{ type: 'delay_then', seconds: 1, then: [{ type: 'show_dialogue', choices: [{ label: 'Go', then: [{ type: 'set_view', view: 'hall', at: { x: 402, y: 610 } }] }] }] }];
  let ws = check(sc);
  assert.ok(has(ws, /2 arrival spot\(s\).*hall x2 \(\(400,600\) from gate \[move\] on guard, \(402,610\) from gate \[hand\] on guard\)/), ws.join('\n'));
  gate.interactions[0].then[0].at = { x: 600, y: 600 };           // clear of him
  sc.metadata.lint = { stand_spot: { 'arrive:hall:402,610': 'he shoves past the guard on purpose' } };
  assert.deepEqual(check(sc), []);
  assert.deepEqual(check(sc, { prefix: 'yard' }), [], 'the arrival is scoped by the view it lands in');
});

test('stand spot: a talk range walks him up to a person and stops him on a crate', async () => {
  const { check, rangeApproaches } = await import('../lint/stand-spot.mjs');
  const sc = walkRoom(clone(BASE));
  const box = (w, h) => ({ file: 'x.png', frame_width: w, frame_height: h, columns: 1, rows: 1, scale: 1 });
  sc.views[0].objects.push('cat', 'crate');
  sc.objects.push(
    obj('cat', [{ verb: 'talk', when: [], then: [{ type: 'message', text: 'Meow.' }] }], { position: { x: 400, y: 600 }, sprite: box(30, 30), talk_range: 60, walk_to: { x: 360, y: 600 } }),
    obj('crate', [], { position: { x: 425, y: 600 }, sprite: box(30, 30) }),
  );
  // from his start (480,600) toward the cat's spot (360,600): in range 60 at (420,600), half over the crate
  const r = rangeApproaches(sc, sc.views[0]);
  assert.equal(r.length, 1); assert.equal(r[0].verb, 'talk'); assert.deepEqual(r[0].on, ['crate']);
  assert.ok(Math.abs(r[0].stop.x - 420) < 1 && Math.abs(r[0].stop.y - 600) < 1, JSON.stringify(r[0].stop));
  let ws = check(sc);
  assert.ok(has(ws, /1 look\/talk range approach.*talk cat from its start spot stops at \(420,600\) on crate/), ws.join('\n'));
  // no talk interaction, no talk walk; a look range walks him the same way
  sc.objects.find((o) => o.id === 'cat').interactions[0].verb = 'look';
  assert.deepEqual(check(sc), []);
  sc.objects.find((o) => o.id === 'cat').look_range = 60;
  assert.ok(has(check(sc), /look cat from its start spot/));
  sc.metadata.lint = { stand_spot: { 'look:cat': 'he looks over the crate' } };
  assert.deepEqual(check(sc), []);
});

test('words vs picture: a line that says the room changed, with nothing in the picture on its flag (--showcase only)', async () => {
  const { check } = await import('../lint/words-picture.mjs');
  const sc = clone(BASE);
  sc.views[0].objects.push('switch', 'glow');
  sc.objects.push(
    obj('switch', [{ verb: 'hand', when: [], then: [{ type: 'set_flag', flag: 'lights_off', value: 'true' }] }]),
    obj('glow', [], { initially_visible: true }),
  );
  sc.objects.find((o) => o.id === 'lamp').interactions = [
    { verb: 'look', when: [{ type: 'flag_is', flag: 'lights_off' }], then: [{ type: 'message', text: 'The lamp is dark now.' }] },
    { verb: 'look', when: [], then: [{ type: 'message', text: 'A lamp.' }] },
  ];
  assert.deepEqual(check(sc), []);   // only under --showcase
  assert.ok(has(check(sc, { showcase: true }), /words vs picture: 1 line.*hall: lamp look on lights_off says "dark now"/));
  // the picture follows: hide the glow as the flag is set, or a lighting variant on it
  const sw = sc.objects.find((o) => o.id === 'switch');
  sw.interactions[0].then.push({ type: 'hide_object', object: 'glow' });
  assert.deepEqual(check(sc, { showcase: true }), []);
  sw.interactions[0].then.pop();
  sc.views[0].lighting_variants = [{ when: [{ type: 'flag_is', flag: 'lights_off' }], lighting: { enabled: true, darkness: 0.8, lights: [] } }];
  assert.deepEqual(check(sc, { showcase: true }), []);
  delete sc.views[0].lighting_variants;
  // a flag only a Look sets changes nothing; a word every line says is a description; the opt-outs
  sw.interactions[0].verb = 'look';
  assert.deepEqual(check(sc, { showcase: true }), []);
  sw.interactions[0].verb = 'hand';
  sc.objects.find((o) => o.id === 'lamp').interactions[1].then[0].text = 'A lamp, dark now as ever.';
  assert.deepEqual(check(sc, { showcase: true }), []);
  sc.objects.find((o) => o.id === 'lamp').interactions[1].then[0].text = 'A lamp.';
  sc.metadata.lint = { change_words: ['blazing'] };
  assert.deepEqual(check(sc, { showcase: true }), []);
  sc.metadata.lint = { words_picture: { lights_off: 'the narrator means the bulb' } };
  assert.deepEqual(check(sc, { showcase: true }), []);
});

test('words vs picture: change phrases, not bare words; a reaction that says the thing changes must draw it', async () => {
  const { check } = await import('../lint/words-picture.mjs');
  const sc = clone(BASE);
  sc.views[0].objects.push('switch', 'growth');
  sc.objects.push(obj('switch', [{ verb: 'hand', when: [], then: [{ type: 'set_flag', flag: 'seen_it', value: 'true' }] }]));
  // descriptions that only share a word with a change: not flagged (the old bare-word check caught all five)
  sc.objects.find((o) => o.id === 'lamp').interactions = [
    { verb: 'look', when: [{ type: 'flag_is', flag: 'seen_it' }], then: [{ type: 'message', text: 'The specimens are dead. One has curled shut, an open hand, dark hair, a book open at the first page.' }] },
    { verb: 'look', when: [], then: [{ type: 'message', text: 'A lamp.' }] }];
  assert.deepEqual(check(sc, { showcase: true }), []);
  sc.objects.find((o) => o.id === 'lamp').interactions[0].then[0].text = 'The lamp has gone out. The bulb is now dark.';
  assert.ok(has(check(sc, { showcase: true }), /lamp look on seen_it says "has gone out"/), check(sc, { showcase: true }).join('\n'));
  sc.objects.find((o) => o.id === 'lamp').interactions[0].then[0].text = 'A lamp.';
  // a reaction: The Harvest's corridor growth glows brighter at a touch, and nothing is drawn
  const touch = [{ type: 'message', text: 'Warm and damp. It flinches at my touch, glows brighter, then settles.' }];
  sc.objects.push(obj('growth', [{ verb: 'hand', when: [], then: touch },
    { verb: 'look', when: [], then: [{ type: 'message', text: 'It lights up the wall.' }] }]));     // a Look describes
  assert.ok(has(check(sc, { showcase: true }), /words vs picture: 1 line.*hall: growth hand says "glows brighter" and draws nothing/), check(sc, { showcase: true }).join('\n'));
  touch.push({ type: 'play_animation', object: 'growth' });                       // drawn: a pulse on its sprite
  assert.deepEqual(check(sc, { showcase: true }), []);
  touch.pop();
  sc.metadata.lint = { words_picture: { growth: 'the glow is the painting\'s own' } };   // or accepted by id
  assert.deepEqual(check(sc, { showcase: true }), []);
  sc.metadata.lint = {};
  // wishes and imperatives are not changes: "I don't want to go out", "then start flashing things"
  touch[0].text = "I don't want to go out in the rain. Read it first, then start flashing things at trees.";
  assert.deepEqual(check(sc, { showcase: true }), []);
});

test('words vs picture: the hero\'s own deed on a thing ("I close his eyes") must show in the picture', async () => {
  const { check } = await import('../lint/words-picture.mjs');
  const sc = clone(BASE);
  sc.views[0].objects.push('body', 'chair');
  const close = [{ type: 'message', text: 'A man, like me. I close his eyes. Cold, but not stiff.' }];
  sc.objects.push(obj('body', [{ verb: 'hand', when: [], then: close }]),
    obj('chair', [{ verb: 'hand', when: [], then: [{ type: 'message', text: 'I set it upright. It falls straight back over.' }] }]));
  const out = check(sc, { showcase: true });
  assert.ok(has(out, /words vs picture: 2 line.*body hand does "I close his eyes" and the picture doesn't change/), out.join('\n'));
  assert.ok(has(out, /chair hand does "I set it upright"/), out.join('\n'));
  // not deeds: a pronoun without a result, a wish, a Look, someone else's words
  sc.objects.find((o) => o.id === 'chair').interactions[0].then[0].text = 'I could set it upright, but I open it gently and I wipe my hands.';
  close[0].text = 'His eyes are open. I want to close them.';
  assert.deepEqual(check(sc, { showcase: true }), []);
  close[0].text = 'A man, like me. I close his eyes.';
  // drawn: a state sprite for the closed eyes; or accepted by id; or the deeds turned off
  close.push({ type: 'set_state', object: 'body', state: 'eyes_closed' });
  assert.deepEqual(check(sc, { showcase: true }), []);
  close.pop();
  sc.metadata.lint = { words_picture: { body: 'the repaint with his eyes shut is on its way' } };
  assert.deepEqual(check(sc, { showcase: true }), []);
  sc.metadata.lint = { deed_words: false };
  assert.deepEqual(check(sc, { showcase: true }), []);
});

test('words vs picture: a piece that "comes away" from a thing must show where it came from', async () => {
  const { check } = await import('../lint/words-picture.mjs');
  const sc = clone(BASE);
  sc.views[0].objects.push('stump', 'stump_split');
  // Follow the Water round 21: the machete splits a stick off the stump, and the stump looks the same after
  const split = [{ type: 'add_item', item: 'ocote' }, { type: 'set_flag', flag: 'stump_split', value: 'true' },
    { type: 'message', text: 'Ten minutes of hacking and a split stick of heartwood comes away, heavy and sticky.' }];
  sc.objects.push(obj('stump', [{ verb: 'use_item', item: 'machete', when: [], then: split }]), obj('stump_split', []));
  assert.ok(has(check(sc, { showcase: true }), /stump use_item machete says "comes away"/), check(sc, { showcase: true }).join('\n'));
  for (const t of ['A strip of bark peels away.', 'The vine is cut through.', 'The plank splits in two.']) {
    split[2].text = t;
    assert.ok(has(check(sc, { showcase: true }), /stump use_item machete says/), t);
  }
  // the notch drawn: a sprite shown on the flag the deed sets
  sc.objects.find((o) => o.id === 'stump_split').visible_when = [{ type: 'flag_is', flag: 'stump_split' }];
  assert.deepEqual(check(sc, { showcase: true }), []);
});

test('words vs picture: a threat that comes "nearer" must be seen to, room by room or from a clock event', async () => {
  const { check } = await import('../lint/words-picture.mjs');
  const sc = clone(BASE);
  sc.views[0].objects.push('window', 'ship_far', 'ship_near');
  sc.objects.push(obj('window', [
    { verb: 'look', when: [{ type: 'flag_is', flag: 'ship_2' }], then: [{ type: 'message', text: 'Her lantern is nearer now.' }] },
    { verb: 'look', when: [], then: [{ type: 'message', text: 'A lantern, far out on the black water.' }] }]),
  obj('ship_far', [], { initially_visible: true }), obj('ship_near', []));
  // Halfmoon round 1: a clock event says the schooner is closer, and the lantern never moves
  sc.events = [{ id: 'ship_2', trigger: { type: 'time_after', seconds: 120 }, one_shot: true,
    effects: [{ type: 'set_flag', flag: 'ship_2', value: 'true' }, { type: 'message', text: "The schooner's lantern is closer. She hasn't turned." }] }];
  const out = check(sc, { showcase: true });
  assert.ok(has(out, /words vs picture: 2 line.*hall: window look on ship_2 says "is nearer"/), out.join('\n'));
  assert.ok(has(out, /\(any room\): event ship_2 says "lantern is closer"|\(any room\): event ship_2 says "is closer"/), out.join('\n'));
  // the picture follows: the near lantern shows on the stage's flag (visible_when), so both lines are true
  sc.objects.find((o) => o.id === 'ship_near').visible_when = [{ type: 'flag_is', flag: 'ship_2' }];
  assert.deepEqual(check(sc, { showcase: true }), []);
  // other approach phrases; "has turned the key" and "she hasn't turned" are not
  delete sc.objects.find((o) => o.id === 'ship_near').visible_when;
  for (const t of ['She is coming on fast.', 'The light is getting bigger.', 'The wind has turned.']) {
    sc.events[0].effects[1].text = t;
    assert.ok(has(check(sc, { showcase: true }), /event ship_2 says/), t);
  }
  sc.objects.find((o) => o.id === 'window').interactions.shift();
  for (const t of ['Haskell has turned the key twice.', "She hasn't turned.", 'For a closer look, I squint.']) {
    sc.events[0].effects[1].text = t;
    assert.deepEqual(check(sc, { showcase: true }), [], t);
  }
  // an event that draws itself, or one accepted by id, is fine
  sc.events[0].effects[1].text = 'She is closer.';
  sc.metadata.lint = { words_picture: { ship_2: 'the storm hides her' } };
  assert.deepEqual(check(sc, { showcase: true }), []);
});

test('vanish: an animated sprite a click hides pops out of existence unless something carries it off', async () => {
  const { check } = await import('../lint/vanish.mjs');
  const sc = clone(BASE);
  const sprite = { file: 'cat.png', frame_width: 30, frame_height: 30, columns: 4, rows: 1, frame_rate: 4, scale: 1 };
  sc.views[0].objects.push('cat', 'cat_run', 'gem');
  const pet = [{ type: 'message', text: 'Purr.' }, { type: 'hide_object', object: 'cat' }];
  sc.objects.push(obj('cat', [hand(pet)], { sprite }), obj('cat_run', [], { sprite: { ...sprite, pass_through: true }, initially_visible: false }),
    obj('gem', [hand([{ type: 'add_item', item: 'gem' }, { type: 'hide_object', object: 'gem' }])], { sprite }));
  assert.ok(has(check(sc), /vanish: 1 animated sprite.*cat \(hall, by cat hand\)/), check(sc).join('\n'));   // the gem is a pickup
  pet.push({ type: 'move_object', object: 'cat', path: [[600, 600]], seconds: 1 });
  assert.deepEqual(check(sc), []);
  pet.pop(); pet.push({ type: 'show_object', object: 'cat_run' });                   // a swap to the running cat
  assert.deepEqual(check(sc), []);
  pet.pop(); pet.push({ type: 'set_view', view: 'yard' });                           // he leaves: not seen
  assert.deepEqual(check(sc), []);
  pet.pop(); sc.objects.find((o) => o.id === 'cat').sprite.columns = 1;               // a still picture: a state change
  assert.deepEqual(check(sc), []);
  sc.objects.find((o) => o.id === 'cat').sprite.columns = 4;
  sc.metadata.lint = { vanish: { cat: 'it is a ghost' } };
  assert.deepEqual(check(sc), []);
});

test('pop-in: an animated sprite shown with nothing to bring it on appears out of nowhere', async () => {
  const { check } = await import('../lint/pop-in.mjs');
  const sc = clone(BASE);
  const sprite = { file: 'fish.png', frame_width: 30, frame_height: 30, columns: 2, rows: 1, frame_rate: 4, scale: 1 };
  sc.views[0].objects.push('bell', 'fish', 'fish_sit');
  const ring = [{ type: 'message', text: 'Clang.' }, { type: 'show_object', object: 'fish' }];
  sc.objects.push(obj('bell', [hand(ring)]), obj('fish', [], { sprite, initially_visible: false }),
    obj('fish_sit', [], { sprite, initially_visible: false }));
  sc.phases = [{ id: 'noon', on_enter: [{ type: 'show_object', object: 'fish_sit' }] }];
  assert.ok(has(check(sc), /pop-in: 2 animated sprite.*fish \(hall, by bell hand\).*fish_sit \(hall, by phase noon\)/), check(sc).join('\n'));
  ring.push({ type: 'move_object', object: 'fish', path: [[600, 600]], seconds: 1 });   // it swims in
  sc.phases = [];
  assert.deepEqual(check(sc), []);
  ring.pop(); sc.objects.find((o) => o.id === 'fish').sprite.fade_in = 0.4;            // it fades in
  assert.deepEqual(check(sc), []);
  delete sc.objects.find((o) => o.id === 'fish').sprite.fade_in;
  ring.push({ type: 'sequence', beats: [{ wait: 1, effects: [{ type: 'move_object', object: 'fish', path: [[600, 600]], seconds: 1 }] }] });
  assert.ok(has(check(sc), /pop-in: 1 animated sprite.*fish \(hall/), 'a swim a beat later: it sits there first');
  ring.pop();
  sc.metadata.lint = { pop_in: { fish: 'shown while he is upstairs' } };
  assert.deepEqual(check(sc), []);
});

test('delay after a pose: a delay_then as long as a traverse or play_pose beside it belongs in the pose\'s then', async () => {
  const { check } = await import('../lint/delay-after-pose.mjs');
  const sc = clone(BASE);
  const gate = sc.objects.find((o) => o.id === 'gate');
  // Blackmarsh's escape: a 1.3 s traverse, then a delay_then of 1.3 s to hide him
  gate.interactions = [{ verb: 'move', when: [], then: [
    { type: 'traverse', path: [[330, 606], [342, 578]], seconds: 1.3 },
    { type: 'delay_then', seconds: 1.3, effects: [{ type: 'set_flag', flag: 'out', value: 'true' }] },
    { type: 'delay_then', seconds: 2.4, effects: [{ type: 'message', text: 'Free.' }] }] }];
  assert.ok(has(check(sc), /delay after a pose: 1 delay_then.*gate move: delay_then 1.3 s beside a traverse of 1.3 s/), check(sc).join('\n'));
  assert.deepEqual(check(sc, { prefix: 'hall' }), []);                              // out of scope
  // a pose of steps counts them together; nested in a branch too
  gate.interactions[0].then = [{ type: 'conditional_effect', when: [], then: [
    { type: 'play_pose', steps: [{ object: 'p1', seconds: 0.5 }, { object: 'p2', seconds: 1 }] },
    { type: 'delay_then', seconds: 1.5, effects: [] }] }];
  assert.ok(has(check(sc), /delay_then 1.5 s beside a play_pose of 1.5 s/));
  // the fix: the pose's own then
  gate.interactions[0].then = [{ type: 'traverse', path: [[330, 606]], seconds: 1.3, then: [{ type: 'set_flag', flag: 'out', value: 'true' }] },
    { type: 'delay_then', seconds: 2.4, effects: [] }];
  assert.deepEqual(check(sc), []);
});

test('deed timed beside a pose: a delay_then of any length that shows, hides, gives or scores beside a pose', async () => {
  const { check } = await import('../lint/delay-after-pose.mjs');
  const sc = clone(BASE);
  const gate = sc.objects.find((o) => o.id === 'gate');
  gate.interactions = [{ verb: 'hand', when: [], then: [
    { type: 'play_pose', object: 'p1', seconds: 2 },
    { type: 'delay_then', seconds: 0.8, effects: [{ type: 'hide_object', object: 'magnet' }, { type: 'add_item', item: 'magnet' }] },
    { type: 'delay_then', seconds: 1, effects: [{ type: 'message', text: 'Got it.' }] }] }];   // words only: fine
  assert.ok(has(check(sc), /deed timed beside a pose: 1 delay_then.*gate hand: delay_then 0.8 s \(hide_object, add_item\) beside a play_pose/), check(sc).join('\n'));
  // the fix: the step's effects at a frame
  gate.interactions[0].then = [{ type: 'play_pose', steps: [{ object: 'p1', seconds: 2, at_frame: 3, effects: [{ type: 'hide_object', object: 'magnet' }] }] }];
  assert.deepEqual(check(sc), []);
});

test('delay after a pose: a one-shot play_animation counts its frames', async () => {
  const { check } = await import('../lint/delay-after-pose.mjs');
  const sc = clone(BASE);
  sc.objects.push(obj('drone', [], { initially_visible: false, sprite: { file: 'd.png', columns: 8, rows: 1, frame_rate: 4, loop: false, sequence: [0, 1, 2, 3, 4, 5] } }));
  const gate = sc.objects.find((o) => o.id === 'gate');
  gate.interactions = [{ verb: 'hand', when: [], then: [{ type: 'play_animation', object: 'drone' },
    { type: 'delay_then', seconds: 1.5, effects: [{ type: 'set_flag', flag: 'dropped', value: 'true' }] }] }];
  assert.ok(has(check(sc), /delay_then 1.5 s beside a play_animation of drone \(1.5 s/), check(sc).join('\n'));
});

test('delay after a pose: a legacy start_hiding pose chain timed to its sheet by hand', async () => {
  const { check } = await import('../lint/delay-after-pose.mjs');
  const sc = clone(BASE);
  sc.objects.push(obj('swing', [], { initially_visible: false, sprite: { file: 's.png', columns: 4, rows: 1, frame_rate: 8 } }),   // 0.5 s
    obj('sit', [], { initially_visible: false, sprite: { file: 't.png', columns: 1, rows: 1, frame_rate: 0 } }),
    obj('spot', []));
  sc.views[0].objects.push('swing', 'sit', 'spot');
  const lamp = sc.objects.find((o) => o.id === 'lamp');
  // Blackmarsh's bunk: start_hiding the swing, 0.5 s later (its 4 frames at 8 fps) the next pose
  lamp.interactions = [{ verb: 'hand', when: [], then: [{ type: 'start_hiding', object: 'swing' },
    { type: 'delay_then', seconds: 0.5, effects: [{ type: 'start_hiding', object: 'sit' }] }] }];
  assert.ok(has(check(sc), /lamp hand: delay_then 0.5 s beside a start_hiding pose swing of 0.5 s \(its sheet\)/), check(sc).join('\n'));
  // start_hiding a plain spot, then the show_object of the sheet: the same
  lamp.interactions[0].then = [{ type: 'start_hiding', object: 'spot' }, { type: 'show_object', object: 'swing' },
    { type: 'delay_then', seconds: 0.5, effects: [{ type: 'stop_hiding' }] }];
  assert.ok(has(check(sc), /start_hiding pose swing of 0.5 s/));
  // a still pose has no length of its own: nothing to drift from
  lamp.interactions[0].then = [{ type: 'start_hiding', object: 'sit' }, { type: 'delay_then', seconds: 0.5, effects: [{ type: 'stop_hiding' }] }];
  assert.deepEqual(check(sc), []);
  // a sound partway through the legacy pose's sheet is timed by hand too
  lamp.interactions[0].then = [{ type: 'start_hiding', object: 'swing' }, { type: 'delay_then', seconds: 0.25, effects: [{ type: 'play_sound', sound: 'creak' }] }];
  assert.ok(has(check(sc), /sound timed by hand: 1 .*lamp hand: creak 0.25 s into swing/), check(sc).join('\n'));
});

test('delay after a pose: a delay_then as long as start_hiding\'s way in (steps) belongs in its then', async () => {
  const { check } = await import('../lint/delay-after-pose.mjs');
  const sc = clone(BASE);
  sc.objects.push(obj('sit', [], { initially_visible: false, sprite: { file: 't.png', columns: 1, rows: 1, frame_rate: 0 } }),
    obj('lie', [], { initially_visible: false, sprite: { file: 'l.png', columns: 1, rows: 1, frame_rate: 0 } }));
  sc.views[0].objects.push('sit', 'lie');
  const lamp = sc.objects.find((o) => o.id === 'lamp');
  // Blackmarsh's fall_asleep: lie down (0.6 + 0.4 s), then eyes shut 1 s later, timed by hand
  lamp.interactions = [{ verb: 'hand', when: [], then: [
    { type: 'start_hiding', object: 'lie', steps: [{ object: 'sit', seconds: 0.6 }, { object: 'sit', seconds: 0.4 }] },
    { type: 'delay_then', seconds: 1, effects: [{ type: 'set_flag', flag: 'eyes_shut', value: 'true' }] }] }];
  assert.ok(has(check(sc), /lamp hand: delay_then 1 s beside a start_hiding of 1 s/), check(sc).join('\n'));
  // the fix: start_hiding's own then
  lamp.interactions[0].then = [{ type: 'start_hiding', object: 'lie', steps: [{ object: 'sit', seconds: 0.6 }, { object: 'sit', seconds: 0.4 }],
    then: [{ type: 'set_flag', flag: 'eyes_shut', value: 'true' }] }];
  assert.deepEqual(check(sc), []);
});

test('validator: start_hiding steps name pose objects with seconds', () => {
  const d = mkdtempSync(join(tmpdir(), 'enter-'));
  const sc = clone(BASE);
  sc.objects.push(obj('sit', [], { initially_visible: false }));
  sc.views[0].objects.push('sit');
  sc.objects.find((o) => o.id === 'lamp').interactions = [{ verb: 'hand', when: [], then: [{ type: 'start_hiding',
    steps: [{ object: 'nobody', seconds: 1 }, { object: 'sit', seconds: 0 }, { object: 'sit', seconds: 0.5, sound: 'nope.mp3' }] }] }];
  writeFileSync(join(d, 'adventure.json'), JSON.stringify(sc));
  const r = spawnSync(process.execPath, [join(ROOT, 'tools/validate-adventure.mjs'), join(d, 'adventure.json')], { encoding: 'utf8' });
  const out = r.stdout + r.stderr;
  assert.match(out, /start_hiding step on unknown object "nobody"/);
  assert.match(out, /start_hiding step "sit" needs "seconds" above 0/);
  assert.match(out, /start_hiding step "sit" sound "nope.mp3" is neither/);
  assert.match(out, /start_hiding step "sit" has no sprite/);
});

test('sound timed by hand: a delay_then that only plays a sound partway through a sheet belongs on its frame', async () => {
  const { check } = await import('../lint/delay-after-pose.mjs');
  const sc = clone(BASE);
  sc.objects.push(obj('peek', [], { initially_visible: false, sprite: { file: 'p.png', columns: 6, rows: 1, frame_rate: 8 } }),
    obj('still', [], { initially_visible: false, sprite: { file: 's.png', columns: 1, rows: 1, frame_rate: 0 } }));
  sc.views[0].objects.push('peek', 'still');
  const lamp = sc.objects.find((o) => o.id === 'lamp');
  // Tilly's peek: hide the loaf, show the peek, a mrrp 0.3 s in
  lamp.interactions = [{ verb: 'hand', when: [], then: [{ type: 'show_object', object: 'peek' },
    { type: 'delay_then', seconds: 0.3, effects: [{ type: 'play_sound', sound: 'mrrp' }] }] }];
  assert.ok(has(check(sc), /sound timed by hand: 1 .*lamp hand: mrrp 0.3 s into peek/), check(sc).join('\n'));
  lamp.interactions[0].then[0].object = 'still';                                     // a still picture: nothing to drift from
  assert.deepEqual(check(sc), []);
  lamp.interactions[0].then[1].effects.push({ type: 'set_flag', flag: 'x', value: 'true' });   // not only a sound
  lamp.interactions[0].then[0].object = 'peek';
  assert.deepEqual(check(sc), []);
});

// A sprite sheet whose picture doesn't match its frames (frame_width x columns, frame_height x rows): the agent panel's
// probe, tilly_tug's 6120x561 sheet (18 frames of 340) declared as 20 frames of 300, passed the validator 0/0
test('validator: a sprite sheet that does not match its declared frames is an error', () => {
  const d = mkdtempSync(join(tmpdir(), 'sheet-'));
  const png = (name, w, h) => spawnSync('python3', ['-c', `from PIL import Image; Image.new('RGBA', (${w}, ${h})).save('${join(d, name)}')`]);
  png('tug.png', 6120, 561); png('ok.png', 600, 100); png('wide.png', 900, 100);
  const sc = clone(BASE);
  const spr = (id, file, fw, cols) => ({ ...obj(id, []), sprite: { file, frame_width: fw, frame_height: fw === 300 ? 561 : 100, columns: cols, rows: 1, frame_rate: 3, scale: 0.2 } });
  sc.objects.push(spr('tug', 'tug.png', 300, 20), spr('fine', 'ok.png', 200, 3), spr('extra', 'wide.png', 200, 3));
  sc.views[0].objects.push('tug', 'fine', 'extra');
  writeFileSync(join(d, 'adventure.json'), JSON.stringify(sc));
  const r = spawnSync(process.execPath, [join(ROOT, 'tools/validate-adventure.mjs'), join(d, 'adventure.json')], { encoding: 'utf8' });
  assert.match(r.stdout, /ERROR\s+object tug sprite: tug\.png is 6120x561, but 20 column\(s\) x 1 row\(s\) of 300x561 frames is 6000x561/);
  assert.match(r.stdout, /ERROR\s+object extra sprite: wide\.png is 900x100/);
  assert.doesNotMatch(r.stdout, /object fine sprite/);
  assert.equal(r.status, 1);
});

test('passwords: codes that can be typed and told apart, a state each, shown to the player (errors and warnings)', async () => {
  const pw = await import('../lint/passwords.mjs');
  const sc = clone(BASE);
  sc.metadata.estimated_minutes = 60;   // a game longer than a sitting (a short one needs no codes)
  // a shortcut but no passwords: a warning to give players codes
  sc.setting.dev_skip = [{ label: 'Skip: yard', effects: [{ type: 'set_flag', flag: 'out', value: 'true' }, { type: 'message', text: 'Skipped (testing only)' }, ...go('yard')] }];
  assert.ok(has(pw.check(sc), /1 setting.dev_skip milestone\(s\) but no setting.passwords/), pw.check(sc).join('\n'));
  assert.deepEqual(pw.errors(sc), []);
  // good passwords: no errors; one never shown and one with the shortcut's tester lines are warned about
  sc.setting.passwords = [
    { id: 'yard', title: 'Out in the yard', code: 'YARD-47', from_dev_skip: 0, reveal_when: [{ type: 'view_is', view: 'yard' }] },
    { id: 'cellar', title: 'Down the cellar', code: 'cellar door', effects: go('cellar') },
  ];
  assert.deepEqual(pw.errors(sc), []);
  const w = pw.check(sc);
  assert.ok(has(w, /1 password\(s\) with no "reveal_when".*cellar/), w.join('\n'));
  assert.ok(has(w, /tester lines are said to players: yard \(dev_skip 0\)/), w.join('\n'));
  assert.ok(!has(w, /no setting.passwords/));
  // errors: a duplicate code (case, spaces and hyphens don't count), a bad alphabet, a short code, a missing shortcut, no state
  sc.setting.passwords.push(
    { id: 'dup', title: 'Again', code: 'yard 47', effects: go('yard') },
    { id: 'zero', title: 'Zero', code: 'CELL-D14', effects: go('yard') },
    { id: 'short', title: 'Short', code: 'AB', effects: go('yard') },
    { id: 'ghost', title: 'Ghost', code: 'GHOST', from_dev_skip: 3 },
    { id: 'yard', code: 'EMPTY' },
  );
  const e = pw.errors(sc);
  assert.ok(has(e, /"dup": code "yard 47" is the same as setting.passwords\[0\]/), e.join('\n'));
  assert.ok(has(e, /"zero": code "CELL-D14" uses 0 or 1/), e.join('\n'));
  assert.ok(has(e, /"short": code "AB" is 2 characters/), e.join('\n'));
  assert.ok(has(e, /"ghost": from_dev_skip 3 names no setting.dev_skip entry/), e.join('\n'));
  assert.ok(has(e, /"ghost": no state/), e.join('\n'));
  assert.ok(has(e, /"yard": the id is used twice/), e.join('\n'));
  assert.ok(has(e, /"yard": no "title"/), e.join('\n'));
  // the lint pass runs the warnings
  assert.ok(has(lint(sc), /passwords: /));
});

test('passwords: a short or young-audience game needs none; a reveal mid-moment is warned about', async () => {
  const pw = await import('../lint/passwords.mjs');
  const sc = clone(BASE);
  sc.setting.dev_skip = [{ label: 'Skip: yard', effects: [{ type: 'set_flag', flag: 'out', value: 'true' }, ...go('yard')] }];
  sc.metadata = { ...(sc.metadata || {}), audience: 'young' };
  assert.ok(!has(pw.check(sc), /no setting.passwords/), pw.check(sc).join('\n'));
  sc.metadata = { ...sc.metadata, audience: 'all', estimated_minutes: 10 };
  assert.ok(!has(pw.check(sc), /no setting.passwords/));
  sc.metadata.estimated_minutes = 45;
  assert.ok(has(pw.check(sc), /no setting.passwords/));
  // the flag that reveals the code set beside the pose that stages the moment: warned
  const obj = sc.objects[0];
  obj.interactions = [{ verb: 'hand', when: [], then: [{ type: 'play_pose', object: 'kneel', seconds: 2 }, { type: 'set_flag', flag: 'caught', value: 'true' }] }];
  sc.setting.passwords = [{ id: 'caught', title: 'Caught it', code: 'CAUGHT', effects: go('yard'), reveal_when: [{ type: 'flag_is', flag: 'caught' }] }];
  assert.ok(has(pw.check(sc), /1 reveal\(s\) in the middle of a staged moment.*caught \(door_a hand: set_flag caught beside a play_pose\)/), pw.check(sc).join('\n'));
  // in the pose's then (after the moment) it is fine, and so is a flag beside a single line
  obj.interactions = [{ verb: 'hand', when: [], then: [{ type: 'play_pose', object: 'kneel', seconds: 2, then: [{ type: 'set_flag', flag: 'caught', value: 'true' }] }] },
    { verb: 'look', when: [], then: [{ type: 'message', text: 'Got it.', voice: 'a.mp3' }, { type: 'set_flag', flag: 'caught', value: 'true' }] }];
  assert.ok(!has(pw.check(sc), /middle of a staged moment/), pw.check(sc).join('\n'));
});

test('passwords: the validator checks their references and fails on a bad code', () => {
  const dir = mkdtempSync(join(tmpdir(), 'pw-'));
  const sc = clone(BASE);
  sc.setting.passwords = [
    { id: 'yard', title: 'Out in the yard', code: 'YARD-47', effects: [{ type: 'add_item', item: 'no_such_item' }, ...go('nowhere')],
      reveal_when: [{ type: 'view_is', view: 'nowhere' }] },
    { id: 'bad', title: 'Bad', code: 'B0B', effects: go('yard'), reveal_when: [{ type: 'view_is', view: 'yard' }] },
  ];
  const f = join(dir, 'adventure.json');
  writeFileSync(f, JSON.stringify(sc));
  const r = spawnSync(process.execPath, [join(ROOT, 'tools/validate-adventure.mjs'), f, '--no-media'], { encoding: 'utf8' });
  const out = r.stdout + r.stderr;
  assert.match(out, /setting.passwords\[0\]: unknown item "no_such_item"/);
  assert.match(out, /setting.passwords\[0\]: set_view to unknown view "nowhere"/);
  assert.match(out, /setting.passwords\[0\] reveal_when: condition on unknown view "nowhere"/);
  assert.match(out, /"bad": code "B0B"/);
  assert.notEqual(r.status, 0);
});

// A sprite sheet against its declared frames, its talking sheet and its sidecar: a sheet rebuilt with one more
// frame than the JSON says plays every frame sliced (the AI Agent's probe: tilly_tug, 6120x561 = 340 x 18, declared
// as 300 x 20, passed silently before)
test('sprite sheets: size against frames (objects, cutscenes, talk sheets) and drift from the sidecar', () => {
  const d = mkdtempSync(join(tmpdir(), 'sheet-'));
  const png = (name, w, h) => {   // the header is all the validator reads
    const b = Buffer.alloc(33);
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]).copy(b, 0);
    b.writeUInt32BE(13, 8); b.write('IHDR', 12, 'ascii'); b.writeUInt32BE(w, 16); b.writeUInt32BE(h, 20);
    writeFileSync(join(d, name), b);
  };
  png('tug.png', 6120, 561); png('ok.png', 680, 200); png('ok_talk.png', 680, 600); png('bad_talk.png', 600, 600); png('cut.png', 400, 100);
  png('side.png', 300, 100);
  writeFileSync(join(d, 'side.json'), JSON.stringify({ file: 'side.png', frame_width: 100, frame_height: 100, columns: 3, frame_rate: 6 }));
  const sc = clone(BASE);
  const spr = (file, fw, fh, columns, extra = {}) => ({ file, frame_width: fw, frame_height: fh, columns, rows: 1, frame_rate: 6, scale: 1, ...extra });
  sc.objects.push(obj('tug', [], { sprite: spr('tug.png', 300, 561, 20) }),
    obj('ok', [], { sprite: spr('ok.png', 340, 200, 2, { talk: { file: 'ok_talk.png', rows: 3 } }) }),
    obj('mouth', [], { sprite: spr('ok.png', 340, 200, 2, { talk: { file: 'bad_talk.png', rows: 3 } }) }),
    obj('side', [], { sprite: spr('side.png', 150, 100, 2) }));
  sc.views[0].objects.push('tug', 'ok', 'mouth', 'side');
  sc.setting.cutscenes = { c: [{ hold: 1, lines: [{ text: 'Hm.' }], sprites: [{ file: 'cut.png', frame_width: 100, frame_height: 100, columns: 3, frame_rate: 4, scale: 1, at: [480, 600] }] }] };
  writeFileSync(join(d, 'adventure.json'), JSON.stringify(sc));
  const r = spawnSync(process.execPath, [join(ROOT, 'tools/validate-adventure.mjs'), join(d, 'adventure.json'), '--no-media'], { encoding: 'utf8' });
  assert.match(r.stdout, /ERROR\s+object tug sprite: tug\.png is 6120x561, but 20 column\(s\) x 1 row\(s\) of 300x561 frames is 6000x561/);
  assert.doesNotMatch(r.stdout, /object ok sprite/);
  assert.match(r.stdout, /ERROR\s+object mouth sprite\.talk: bad_talk\.png is 600x600/);
  assert.match(r.stdout, /ERROR\s+cutscene c scene #1 sprite #1: cut\.png is 400x100, but 3 column\(s\)/);
  assert.match(r.stdout, /object side sprite: frame_width 150, columns 2, but its sidecar side\.json says frame_width 100, columns 3/);
  assert.equal(r.status, 1);
});

// Sounds on a sheet's frames and on a pose's steps, instead of delays timed by hand beside them (Tilly round 12)
test('frame_sounds and pose step sounds: a frame the sheet has, a sound that exists', () => {
  const d = mkdtempSync(join(tmpdir(), 'framesnd-'));
  writeFileSync(join(d, 'creak.mp3'), '');
  const sc = clone(BASE);
  sc.setting.sounds = { mrrp: 'creak.mp3' };
  const spr = { file: 'cat.png', frame_width: 10, frame_height: 10, columns: 4, rows: 1, frame_rate: 4, scale: 1 };
  sc.objects.push(obj('cat', [{ verb: 'hand', when: [], then: [{ type: 'play_pose', hide_player: false, instead_of: ['cat', 'ghost'],
    steps: [{ object: 'peek', seconds: 1, sound: 'mrrp' }, { object: 'peek', seconds: 1, sound: 'nope.mp3' }] }] }],
  { sprite: { ...spr, frame_sounds: { 2: 'mrrp', 3: 'creak.mp3', 7: 'mrrp', 1: 'missing.mp3' } } }),
  obj('peek', [], { initially_visible: false, sprite: spr }));
  sc.views[0].objects.push('cat', 'peek');
  writeFileSync(join(d, 'adventure.json'), JSON.stringify(sc));
  const r = spawnSync(process.execPath, [join(ROOT, 'tools/validate-adventure.mjs'), join(d, 'adventure.json'), '--no-media'], { encoding: 'utf8' });
  assert.match(r.stdout, /object cat sprite frame_sounds: frame "7" is not one of its 4 frames/);
  assert.match(r.stdout, /frame_sounds\["1"\].*missing file missing\.mp3/);
  assert.doesNotMatch(r.stdout, /frame "2"|frame "3"|frame_sounds\["[23]"\]/);
  assert.match(r.stdout, /play_pose on unknown object "ghost"/);
  assert.match(r.stdout, /play_pose step "peek" sound "nope\.mp3" is neither/);
  assert.doesNotMatch(r.stdout, /sound "mrrp"/);
});

test('shadowed: a later interaction the first match always beats, an earlier hint the last match always beats', () => {
  const msg = (text) => [{ type: 'message', text }];
  const F = (flag, value) => ({ type: 'flag_is', flag, ...(value ? { value } : {}) });
  const sc = clone(BASE);
  sc.objects.push(obj('guard', [
    { verb: 'look', when: [F('bribed')], then: msg('He looks rested.') },
    { verb: 'look', when: [{ type: 'flag_not', flag: 'bribed' }], then: msg('He glares.') },
    // the same conditions, written another way (all_of, an explicit "true", keys in another order): dead
    { verb: 'look', when: [{ type: 'all_of', conditions: [{ value: 'true', flag: 'bribed', type: 'flag_is' }] }], then: msg('Pay somebody off?') },
    // a superset of #0: dead too
    { verb: 'look', when: [F('bribed'), F('night')], then: msg('Asleep on his feet.') },
    // any_of and negations are opaque atoms: not proven dead, so no warning (no false positives)
    { verb: 'look', when: [{ type: 'any_of', conditions: [F('bribed'), F('night')] }], then: msg('Either way.') },
    { verb: 'look', when: [], then: msg('A guard.') },
    // another verb, another item: never shadowed by a look or by another item's use
    { verb: 'talk', when: [F('bribed')], then: msg('Hey.') },
    { verb: 'use_item', item: 'coin', when: [], then: msg('He pockets it.') },
    { verb: 'use_item', item: 'cake', when: [F('bribed')], then: msg('He eats it.') },
    { verb: 'use_item', item: 'coin', when: [F('night')], then: msg('Again?') },
  ]));
  sc.views[0].objects.push('guard');
  sc.views[0].hints = [
    { text: 'Look around.', when: [] },
    { text: 'Pay the guard.', when: [F('met'), F('broke')] },   // the later #3 holds whenever this does: never shown
    { text: 'Night falls.', when: [{ type: 'any_of', conditions: [F('met'), F('night')] }] },
    { text: 'Find money.', when: [F('met')] },
  ];
  const w = shadowed.check(sc);
  assert.equal(w.length, 4, w.join('\n'));
  assert.ok(has(w, /guard look #2 \("Pay somebody off\?"\) never runs: #0 above it has the same conditions \(bribed\)/));
  assert.ok(has(w, /guard look #3 .*#0 above it \(when bribed\) matches whenever it does \(when bribed & night\)/));
  assert.ok(has(w, /guard use_item coin #9 .*never runs: #7 above it \(when always\)/));
  assert.ok(has(w, /view hall hint #1 \("Pay the guard\."\) is never shown: the later hint #3 \(when met\)/));
  assert.ok(!has(w, /look #4|look #5|talk|cake|hint #0|hint #2/));
  // the validator runs it (warnings)
  assert.ok(has(lint(sc), /^shadowed: guard look #2/));
  // atoms: all_of opened, no value reads as "true", key order ignored
  assert.deepEqual([...shadowed.atoms([{ type: 'all_of', conditions: [F('a'), { flag: 'b', type: 'flag_not' }] }])],
    [...shadowed.atoms([{ type: 'flag_is', flag: 'a', value: 'true' }, { type: 'flag_not', value: 'true', flag: 'b' }])]);
});

test('reworded: an unused clip is paired with the unvoiced line it was recorded for (difflib ratio, as Python)', () => {
  // the same numbers Python's difflib.SequenceMatcher(None, a, b).ratio() gives (autojunk on a long b included)
  assert.equal(reworded.ratio('abcd', 'bcde'), 0.75);
  assert.equal(reworded.ratio('', ''), 1);
  assert.equal(reworded.ratio('private Thread currentThread;', 'private volatile Thread currentThread;').toFixed(6), '0.865672');
  const long = 'a b '.repeat(60), long2 = 'a b '.repeat(30) + 'x' + 'a b '.repeat(30);
  assert.equal(reworded.ratio(long, long2).toFixed(6), '0.498960');   // difflib's own answer: popular characters never start a match

  const d = mkdtempSync(join(tmpdir(), 'reworded-'));
  const old = "Click. The penlight's beam swings round a brick tunnel. Sweating pipes. To the left, an old iron gate.";
  const now = "Click. The penlight's beam swings round a brick tunnel. Sweating pipes, and up on the left a valve wheel.";
  const sc = clone(BASE);
  sc.objects.find((o) => o.id === 'lamp').interactions = [{ verb: 'look', when: [], then: [{ type: 'message', text: now }] }];
  const vdir = join(d, 'audio', 'voice');
  spawnSync('mkdir', ['-p', vdir]);
  writeFileSync(join(vdir, 'hole.mp3'), '');
  writeFileSync(join(vdir, 'retired.mp3'), '');
  writeFileSync(join(vdir, 'voices.json'), JSON.stringify({ [old]: 'audio/voice/hole.mp3', 'Tank nods.': 'audio/voice/retired.mp3' }));
  const p = reworded.pairs(sc, { [old]: 'audio/voice/hole.mp3' }, ['audio/voice/hole.mp3']);
  assert.equal(p.length, 1);
  assert.equal(p[0].now, now);
  writeFileSync(join(d, 'adventure.json'), JSON.stringify(sc));
  const r = spawnSync(process.execPath, [join(ROOT, 'tools/validate-adventure.mjs'), join(d, 'adventure.json'), '--no-media'], { encoding: 'utf8' });
  assert.match(r.stdout, /reworded: "…tunnel\. Sweating pipes\. To the left, an old iron gate\." \(clip audio\/voice\/hole\.mp3\) is now "…tunnel\. Sweating pipes, and up on the left a valve wheel\." \(\d+% alike\): revert the words, split the new words into their own line, or re-record/);
  assert.match(r.stdout, /1 voice clip\(s\) in audio\/voice\/ that no line uses .*retired\.mp3/);
  assert.doesNotMatch(r.stdout, /no line uses[^\n]*hole\.mp3/);
});

test('voice: a win card voiced through its epilogue parts is not a reason waiting for its take', () => {
  const d = mkdtempSync(join(tmpdir(), 'card-'));
  const sc = clone(BASE);
  const reason = 'Cocoa time!';
  const card = { type: 'game_over', result: 'win', reason, epilogue: [{ text: 'Grandpa waves.', voice: 'audio/voice/a.mp3' }] };
  sc.objects.find((o) => o.id === 'lamp').interactions = [{ verb: 'hand', when: [], then: [card] }];
  const vdir = join(d, 'audio', 'voice');
  spawnSync('mkdir', ['-p', vdir]);
  writeFileSync(join(vdir, 'a.mp3'), ''); writeFileSync(join(vdir, 'b.mp3'), '');
  writeFileSync(join(vdir, 'voices.json'), JSON.stringify({ [`${reason} Grandpa waves.`]: 'audio/voice/a.mp3', [reason]: 'audio/voice/b.mp3' }));
  const run = () => { writeFileSync(join(d, 'adventure.json'), JSON.stringify(sc)); return spawnSync(process.execPath, [join(ROOT, 'tools/validate-adventure.mjs'), join(d, 'adventure.json'), '--no-media'], { encoding: 'utf8' }).stdout; };
  assert.doesNotMatch(run(), /have a recorded take/);
  delete card.epilogue[0].voice;   // no part voiced: the reason's take is waiting to be attached
  assert.match(run(), /1 line\(s\) have a recorded take/);
});

// ── accepted warnings, by class and count (validate-adventure.mjs --strict) ─────────────────────
test('accept: a warning\'s class and count, and the judgement --strict makes', async () => {
  const A = await import('../lint/accept.mjs');
  assert.deepEqual(A.classify('choice voice: 16 dialogue choice(s) in a voiced game …'), { cls: 'choice-voice', count: 16 });
  assert.deepEqual(A.classify('portraits: Tank speaks 6 line(s) with no portrait'), { cls: 'portraits', count: 1 });
  assert.deepEqual(A.classify('showcase: 7 payoff line(s) unvoiced in a voiced game'), { cls: 'payoff-voice', count: 7 });
  assert.deepEqual(A.classify('showcase checklist: 1 item(s) fail: A hover loop for the card'), { cls: 'showcase-checklist', count: 1 });
  assert.deepEqual(A.classify('object lamp: hotspot (900,700) 100x100 exceeds 960x720'), { cls: 'off-canvas', count: 1 });
  assert.deepEqual(A.classify('cell › bunk: something odd'), { cls: 'other', count: 1 });
  const ws = ['choice voice: 16 dialogue choice(s) …', 'portraits: Tank speaks 6 line(s)'];
  const ok = { 'choice-voice': { count: 16, why: 'owner ask' }, portraits: { count: 1, why: 'owner ask' } };
  assert.deepEqual(A.judge(ws, ok).failures, []);
  // a new class fails; a count that rose fails; one that fell is a note; a stale entry fails (not a showcase-only one without --showcase)
  assert.ok(has(A.judge([...ws, 'flag "x" is read (y) but never set or initialised'], ok).failures, /unaccepted warning \[flags-never-set\]/));
  assert.ok(has(A.judge(['choice voice: 17 dialogue choice(s) …', ws[1]], ok).failures, /rose from 16 to 17/));
  const fell = A.judge(['choice voice: 3 dialogue choice(s) …', ws[1]], ok);
  assert.deepEqual(fell.failures, []); assert.ok(has(fell.notes, /lower its count to 3/));
  assert.ok(has(A.judge([ws[0]], ok).failures, /stale accepted warning: "portraits"/));
  const sc = { ...ok, 'payoff-voice': { count: 7, why: 'owner ask' } };
  assert.deepEqual(A.judge(ws, sc).failures, []);
  assert.ok(has(A.judge(ws, sc, { showcase: true }).failures, /stale accepted warning: "payoff-voice"/));
  assert.ok(has(A.acceptedList({ metadata: { lint: { accept: { x: { count: 2 } } } } }).bad, /needs a "why"/));
});

test('accept: validate-adventure.mjs --strict fails on an unaccepted warning, passes once it is accepted (file or --accept)', () => {
  const dir = mkdtempSync(join(tmpdir(), 'accept-'));
  const sc = clone(BASE);
  sc.objects.find((o) => o.id === 'lamp').interactions.unshift({ verb: 'look', when: [{ type: 'flag_is', flag: 'never_set' }], then: [{ type: 'message', text: 'Hm.' }] });
  const run = (scn, ...extra) => {
    writeFileSync(join(dir, 'adventure.json'), JSON.stringify(scn, null, 2));
    return spawnSync(process.execPath, [join(ROOT, 'tools/validate-adventure.mjs'), join(dir, 'adventure.json'), '--strict', ...extra], { encoding: 'utf8' });
  };
  let r = run(sc);
  assert.equal(r.status, 1, r.stdout);
  assert.match(r.stdout, /STRICT +unaccepted warning \[flags-never-set\]/);
  r = run(sc, '--accept', JSON.stringify({ 'flags-never-set': { count: 1, why: 'test' } }));
  assert.equal(r.status, 0, r.stdout);
  assert.match(r.stdout, /accepted flags-never-set 1: test/);
  const withMeta = clone(sc); withMeta.metadata.lint = { accept: { 'flags-never-set': { count: 1, why: 'test' }, portraits: { count: 1, why: 'gone' } } };
  r = run(withMeta);
  assert.equal(r.status, 1, r.stdout);
  assert.match(r.stdout, /stale accepted warning: "portraits"/);
});

test('repetition: a phrase across many lines and a "Nobody …" opener are tics; a reused line, names and allow are not', async () => {
  const rep = await import('../lint/repetition.mjs');
  const s = clone(BASE);
  const say = (text, speaker) => ({ type: 'message', text, ...(speaker ? { speaker } : {}) });
  const fold = ['bunk', 'sink', 'shelf', 'door'].map((o) => say(`I lean on the ${o}. It folds double: a screwdriver, if you squint.`));
  const W = ['cup', 'pan', 'rag', 'mop', 'pin', 'jar', 'box', 'peg', 'tin', 'key', 'cog', 'nib'];
  const nobody = W.map((w) => say(`A ${w} on the shelf. Nobody counts the ${w}s.`));
  const kroll = W.map((w) => say(`My ${w}. Kroll took a ${w} once, ask Kroll.`));
  const same = Array.from({ length: 5 }, () => say('The very same line, word for word, used in five places.'));
  s.objects.find((o) => o.id === 'lamp').interactions = [{ verb: 'look', when: [], then: [...fold, ...nobody, ...kroll, ...same] }];
  const { phrases, openers } = rep.find(s);
  assert.ok(phrases.some((p) => p.phrase.includes('a screwdriver if you squint') && p.lines.length === 4));
  assert.ok(openers.some((o) => o.word === 'nobody'));
  assert.ok(!openers.some((o) => o.word === 'kroll'), 'a name is not a tic');
  assert.ok(!phrases.some((p) => p.phrase.includes('very same line')), 'one line reused counts once');
  const ws = rep.check(s);
  assert.equal(ws.length, 1);
  assert.match(ws[0], /^repetition: 3 phrase/);   // the opener, its template, the fold
  s.metadata.lint = { repetition: { allow: ['if you squint', 'Nobody', 'on the shelf'] } };
  assert.deepEqual(rep.check(s), []);
  // another speaker's lines are counted apart
  s.metadata.lint = {};
  s.objects.find((o) => o.id === 'lamp').interactions[0].then = [...fold.slice(0, 2), ...fold.slice(2).map((m) => ({ ...m, speaker: 'Shoes' }))];
  assert.deepEqual(rep.find(s).phrases, []);
});

test('repetition: a sentence two things say word for word is a repeated sentence; one thing\'s variants are not', async () => {
  const rep = await import('../lint/repetition.mjs');
  const s = clone(BASE);
  const say = (text) => ({ type: 'message', text });
  const set = (id, verb, ...lines) => { s.objects.find((o) => o.id === id).interactions = [{ verb, when: [], then: lines.map(say) }]; };
  set('lamp', 'hand', 'Biscuit can have the lamp. I need it for the door.');
  set('gate', 'hand', 'Not the yo-yo, not after all that. I need it for the door.');
  let ws = rep.check(s);
  assert.equal(ws.length, 1);
  assert.match(ws[0], /^repeated sentence: 1 sentence\(s\).*"I need it for the door\."/);
  // the same thing's lines before and after a flag are variants
  s.objects.find((o) => o.id === 'gate').interactions = [];
  s.objects.find((o) => o.id === 'lamp').interactions = [
    { verb: 'hand', when: [{ type: 'flag_is', flag: 'x' }], then: [say('No way! I need it for the door.')] },
    { verb: 'hand', when: [], then: [say('It is warm. No way! I need it for the door.')] }];
  assert.deepEqual(rep.check(s), []);
  // allow keeps one on purpose
  set('lamp', 'hand', 'Biscuit can have the lamp. I need it for the door.');
  set('gate', 'hand', 'Not the yo-yo, not after all that. I need it for the door.');
  s.metadata.lint = { repetition: { allow: ['I need it for the door'] } };
  assert.deepEqual(rep.check(s), []);
});

test('reactions: a talk line where the thing reacts but nothing is shown or played', async () => {
  const re = await import('../lint/reactions.mjs');
  const s = clone(BASE);
  const lamp = s.objects.find((o) => o.id === 'lamp');
  lamp.interactions = [{ verb: 'talk', when: [], then: [{ type: 'message', text: '"Hello, lamp." It flickers. I think that\'s a yes.' }] }];
  let ws = re.check(s);
  assert.equal(ws.length, 1);
  assert.match(ws[0], /^reactions: 1 line\(s\).*lamp talk: "flickers"/);
  // a sound or an animation shows it
  lamp.interactions[0].then.push({ type: 'play_animation', object: 'lamp', animation: 'flicker' });
  assert.deepEqual(re.check(s), []);
  // looks describe; negations, conditions, quotes and the hero's own deeds are not reactions
  assert.deepEqual(re.reactionWords('It never blinks.'), []);
  assert.deepEqual(re.reactionWords('Nobody on the screen looks up.'), []);
  assert.deepEqual(re.reactionWords('when the watcher looks away, run'), []);
  assert.deepEqual(re.reactionWords('"IT WOBBLES," says the note.'), []);
  assert.deepEqual(re.reactionWords("I nod. I've closed his eyes."), []);
  assert.deepEqual(re.reactionWords('Biscuit sniffs it and closes her eyes.'), ['sniffs', 'closes her eyes']);
  // a flag a sprite's glow reads draws it
  lamp.interactions = [{ verb: 'talk', when: [], then: [{ type: 'set_flag', flag: 'lamp_flare' }, { type: 'message', text: 'It flickers.' }] }];
  assert.equal(re.check(s).length, 1);
  lamp.sprite = { sheet: 'x.png', glow: { color: '#fff', when: [{ type: 'flag_is', flag: 'lamp_flare' }] } };
  assert.deepEqual(re.check(s), []);
  delete lamp.sprite;
  lamp.interactions = [{ verb: 'look', when: [], then: [{ type: 'message', text: 'It flickers.' }] }];
  assert.deepEqual(re.check(s), []);
  lamp.interactions = [{ verb: 'talk', when: [], then: [{ type: 'message', text: 'It flickers.' }] }];
  s.metadata.lint = { reactions: { lamp: 'the lamp flickers in its sprite loop' } };
  assert.deepEqual(re.check(s), []);
});

test('reactions_strict: a sound answers a sound word, never a movement (the capuchin\'s flash)', async () => {
  const re = await import('../lint/reactions.mjs');
  const s = clone(BASE);
  const lamp = s.objects.find((o) => o.id === 'lamp');
  const line = { type: 'message', text: 'Give that back. He tilts the mirror and flashes me in the eye.' };
  lamp.interactions = [{ verb: 'talk', when: [], then: [{ type: 'play_sound', sound: 'audio/monkey.mp3' }, line] }];
  // off by default: the chatter counts, and "tilts" is not read
  assert.deepEqual(re.check(s), []);
  s.metadata.lint = { reactions_strict: true };
  const ws = re.check(s);
  assert.equal(ws.length, 1);
  assert.match(ws[0], /lamp talk: "tilts"/);
  // a sound word with its sound is fine under strict too
  lamp.interactions = [{ verb: 'talk', when: [], then: [{ type: 'play_sound', sound: 'audio/creak.mp3' }, { type: 'message', text: 'It creaks.' }] }];
  assert.deepEqual(re.check(s), []);
  // shown: a reaction pose
  lamp.interactions = [{ verb: 'talk', when: [], then: [{ type: 'play_pose', steps: [{ object: 'lamp', seconds: 1 }], hide_player: false }, line] }];
  assert.deepEqual(re.check(s), []);
  assert.deepEqual(re.reactionWords('He tilts the mirror.'), []);
  assert.deepEqual(re.reactionWords('He tilts the mirror and flashes me.', true), ['tilts', 'flashes me']);
});

test('reworded: a take for the reason and one epilogue part pairs with the split card', () => {
  const s = clone(BASE);
  s.objects.find((o) => o.id === 'lamp').interactions = [{ verb: 'hand', when: [], then: [{ type: 'game_over', result: 'win', reason: 'I walked out, and for once,',
    epilogue: [{ when: [{ type: 'flag_is', flag: 'abel' }], text: 'Abel won something.' }, { text: 'Preacher won something.' }] }] }];
  assert.ok(reworded.unvoicedLines(s).includes('I walked out, and for once, Preacher won something.'));
  const p = reworded.pairs(s, { 'I walked out, and for once, Preacher won something.': 'audio/voice/win.mp3' }, ['audio/voice/win.mp3']);
  assert.equal(p.length, 1);
  assert.equal(p[0].now, 'I walked out, and for once, Preacher won something.');
});

test('locale: one spelling, opt-in (metadata.lint.locale); -ize is fine in en-GB, ids and colour fields are not words', async () => {
  const { check, find } = await import('../lint/locale.mjs');
  const sc = clone(BASE);
  sc.objects.find((o) => o.id === 'lamp').interactions = [
    { verb: 'look', when: [], then: [{ type: 'message', text: 'A grey lamp, its color gone. I memorize the shape of its centre.' }] },
    { verb: 'hand', when: [], then: [{ type: 'message', text: 'Colors everywhere, and a gray rag.' }] }];
  sc.objects.find((o) => o.id === 'lamp').visual = { color: 'rgba(0,0,0,0)' };
  assert.deepEqual(check(sc), []);                                   // no locale set: no check
  sc.metadata.lint = { locale: 'en-GB' };
  const out = check(sc);
  assert.ok(has(out, /locale: 3 word\(s\) spelt the American way in an en-GB game.*"color" for "colour" ×2 \(lamp\).*"gray" for "grey" ×1/), out.join('\n'));
  sc.metadata.lint.locale = 'en-US';
  assert.deepEqual(find(sc).map((h) => [h.word, h.want, h.count]), [['grey', 'gray', 1], ['centre', 'center', 1]]);
  // hints and object names count; a word with two meanings (meter, story) is never flagged the wrong way
  sc.views[0].hints = [{ text: 'The meter by the theatre tells the story.' }];
  assert.ok(find(sc).some((h) => h.word === 'theatre'));
  assert.ok(!find(sc).some((h) => h.word === 'meter' || h.word === 'story'));
});

test('locale: inflected forms, hyphenated compounds, doubled l, -ise in en-US; one-way words never flagged in en-GB', async () => {
  const { find } = await import('../lint/locale.mjs');
  const sc = clone(BASE);
  const say = (text) => { sc.objects.find((o) => o.id === 'lamp').interactions = [{ verb: 'look', when: [], then: [{ type: 'message', text }] }]; };
  sc.metadata.lint = { locale: 'en-US' };
  say('Coffee-flavoured water, initialled and stencilled, a bald tyre, maths, the organisation synthesised it. A torch. I rise, I promise.');
  assert.deepEqual(find(sc).map((h) => [h.word, h.want]).sort(), [['flavour', 'flavor'], ['initialled', 'initialed'], ['maths', 'math'],
    ['organisation', 'organization'], ['stencilled', 'stenciled'], ['synthesise', 'synthesize'], ['tyre', 'tire']]);
  sc.metadata.lint.locale = 'en-GB';
  say('I tire of math and practice; the program traveled to the colored center, memorized.');
  assert.deepEqual(find(sc).map((h) => [h.word, h.want]).sort(), [['center', 'centre'], ['color', 'colour'], ['traveled', 'travelled']]);
});

test('locale: puzzle widgets are read (title, prompt, prompt_variants, fail_text, key labels), not key values or colours', async () => {
  const { find } = await import('../lint/locale.mjs');
  const sc = clone(BASE);
  sc.metadata.lint = { locale: 'en-US' };
  sc.puzzle_widgets = [{ id: 'lock', widget_type: 'keypad', config: {
    title: 'The grey lock', prompt: 'Four colours, in the right order.',
    prompt_variants: [{ when: [], prompt: 'Copy the coloured balloons!' }],
    fail_text: ['Wrong colour!'], keys: [{ value: 'Grey', label: 'Grey', color: '#888' }] } }];
  assert.deepEqual(find(sc).map((h) => [h.word, h.want, h.count, h.where[0]]).sort(),
    [['colour', 'color', 3, 'widget lock'], ['grey', 'gray', 2, 'widget lock']]);   // "coloured" counts under its stem
  assert.deepEqual(find(sc, { prefix: 'room' }), []);                // a --views scope leaves widgets out, like items
});

test('item blurbs: a description that repeats its name or is a tag; item_blurbs accepts one', async () => {
  const { check, problem } = await import('../lint/item-blurbs.mjs');
  assert.match(problem({ name: 'Steel Mirror', description: 'Steel mirror: a steel mirror the size of a paperback.' }), /opens with its own name/);
  assert.match(problem({ name: 'The Penlight', description: 'A penlight from the drop.' }), /opens with its own name/);
  assert.match(problem({ name: 'Key', description: 'A key.' }), /under four words/);
  assert.equal(problem({ name: 'Brass Key', description: 'Still warm from the drawer. Something here has a lock this small.' }), null);
  const sc = { items: [{ id: 'm', name: 'Mirror', description: 'Mirrors: shiny, flat, mine.' }], metadata: {} };
  assert.match(check(sc)[0], /^item blurbs: 1 item description/);
  sc.metadata.lint = { item_blurbs: { m: 'the joke is the name' } };
  assert.deepEqual(check(sc), []);
});

test('presence: a line that sees a person whose sprite is not in the room or may be hidden (opt-in)', async () => {
  const { find } = await import('../lint/presence.mjs');
  const look = (text, when = []) => ({ verb: 'look', when, then: [{ type: 'message', text }] });
  const s = {
    metadata: { lint: { presence: { Kroll: ['kroll'], Preacher: [] } } },
    views: [{ id: 'cell', objects: ['door', 'kroll', 'legs'] }, { id: 'yard', objects: ['fence'] }],
    objects: [
      { id: 'door', interactions: [look('Kroll, tapping his baton. Preacher, humming.'), look('Kroll stands there.', [{ type: 'object_visible', object: 'kroll' }])] },
      { id: 'kroll', visible_when: [{ type: 'flag_is', flag: 'day' }], interactions: [look('Kroll, scowling.')] },
      { id: 'legs', visible_with: 'kroll', interactions: [look('Kroll, shifting his weight.')] },
      { id: 'fence', interactions: [look('Kroll would love this. Kroll, pacing the wire.')] },
    ],
  };
  assert.deepEqual(find(s).map((f) => [f.object, f.why.split(' (')[0]]), [['door', 'may be hidden'], ['fence', 'not in this room']]);
  s.metadata.lint = {};
  assert.deepEqual(find(s), []);
});

test('widget verb: a Look or Talk that opens a widget; widget_verb accepts one', async () => {
  const { find } = await import('../lint/widget-verb.mjs');
  const w = { type: 'open_widget', widget: 'lock' };
  const s = { metadata: {}, objects: [
    { id: 'door', interactions: [{ verb: 'look', then: [{ type: 'message', text: 'A lock.' }, { type: 'conditional_effect', when: [], then: [w] }] }, { verb: 'hand', then: [w] }] },
    { id: 'queen', interactions: [{ verb: 'talk', then: [w] }] }] };
  assert.deepEqual(find(s), ['door.look', 'queen.talk']);
  s.metadata.lint = { widget_verb: { queen: 'the hum duel is the conversation' } };
  assert.deepEqual(find(s), ['door.look']);
});

test('item examine verb: an item examine on a verb no player can use on an item', async () => {
  const { find, check } = await import('../lint/item-examine-verb.mjs');
  const m = (text) => [{ type: 'message', text }];
  const s = { items: [
    { id: 'acorn', examine: [{ verb: 'look', then: m('An acorn.') }, { verb: 'hand', then: [{ type: 'add_item', item: 'cap' }] }] },
    { id: 'jar', examine: [{ verb: 'look', then: m('A jar.') }] }] };
  assert.deepEqual(find(s), ['acorn.hand']);
  assert.match(check(s)[0], /only Look examines one/);
  s.items[0].examine.pop();
  assert.deepEqual(check(s), []);
});

test('when not a list: a condition list written as one object', async () => {
  const { find, check } = await import('../lint/when-list.mjs');
  const c = { type: 'flag_is', flag: 'lit' };
  const s = { metadata: { lint: { music_when: {} } },
    objects: [{ id: 'lamp', visible_when: c, interactions: [{ verb: 'look', when: [c], then: [] }, { verb: 'hand', when: c, then: [] }] }],
    events: [{ id: 'e', trigger: c, then: [] }],
    setting: { tutorial: [{ text: 'Go', done_when: 'walked', when: [{ type: 'all_of', conditions: c }] }] } };
  assert.deepEqual(find(s), ['objects[0].visible_when', 'objects[0].interactions[1].when', 'setting.tutorial[0].when[0].conditions']);
  assert.match(check(s)[0], /wrap it in \[ \]/);
  s.objects[0].visible_when = [c]; s.objects[0].interactions[1].when = [c]; s.setting.tutorial[0].when[0].conditions = [c];
  assert.deepEqual(check(s), []);
});

test('meter condition without threshold: written with value or amount', async () => {
  const { find, check } = await import('../lint/meter-threshold.mjs');
  const s = { metadata: { lint: { x: { type: 'meter_below', meter: 'air', value: 3 } } },
    views: [{ id: 'deck', hints: [{ when: [{ type: 'meter_below', meter: 'air', value: 3 }], text: 'Air!' },
                                  { when: [{ type: 'any_of', conditions: [{ type: 'meter_above', meter: 'water', amount: 5 }] }], text: 'Full.' },
                                  { when: [{ type: 'meter_above', meter: 'water' }], text: 'Some.' },
                                  { when: [{ type: 'meter_below', meter: 'air', threshold: 3 }], text: 'Fine.' }] }] };
  assert.deepEqual(find(s).map((x) => [x.path, x.wrote]), [
    ['views[0].hints[0].when[0]', 'value'], ['views[0].hints[1].when[0].conditions[0]', 'amount'], ['views[0].hints[2].when[0]', null]]);
  assert.match(check(s)[0], /written with "value" or "amount"/);
  for (const h of s.views[0].hints) for (const c of [h.when[0], ...(h.when[0].conditions ?? [])]) if (c.type.startsWith('meter_')) { delete c.value; delete c.amount; c.threshold = 3; }
  assert.deepEqual(check(s), []);
});

test('action key: a reserved or malformed key on a setting.actions button', async () => {
  const { find } = await import('../lint/action-keys.mjs');
  const s = { setting: { actions: [{ id: 'off', key: 'B' }, { id: 'on', key: 'b' }, { id: 'lamp', key: 'J' }, { id: 'x', key: 'Bo' }, { id: 'y' }] } };
  assert.deepEqual(find(s), ['lamp: J is the player\'s own key', 'x: "Bo" is not one letter or digit']);
});

test('read-foley: a voiced narration line that only names the sound beside it', async () => {
  const { check } = await import('../lint/read-foley.mjs');
  const msg = (text, extra = {}) => ({ type: 'message', text, voice: 'audio/voice/x.mp3', ...extra });
  const snd = { type: 'play_sound', sound: 'slot_clank' };
  const s = { views: [{ id: 'cell', objects: ['door'] }], objects: [{ id: 'door', interactions: [
    { verb: 'hand', then: [{ type: 'sequence', beats: [{ effects: [msg('The door bangs.'), snd] }, { effects: [msg('"Shower, Mulvaney."', { speaker: 'Kroll' })] }] }] },
    { verb: 'look', then: [msg('I bang on the door.'), snd] },                       // first person: his own deed
    { verb: 'talk', then: [msg('The door bangs.')] },                               // no sound beside it
    { verb: 'move', then: [msg('The door bangs.', { voice: undefined }), snd] },     // not voiced
    { verb: 'use_item', item: 'mirror', then: [msg('Here! Over here!'), snd] },      // a shout at someone, not foley
  ] }] };
  const w = check(s, {});
  assert.equal(w.length, 1);
  assert.match(w[0], /1 voiced narration line/);
  assert.match(w[0], /door hand: "The door bangs\." \(with slot_clank\)/);
});

test('picture facts: an object crops its room, an item its icon, a file whole; bad entries say why', async () => {
  const pf = await import('../lint/picture-facts.mjs');
  const d = mkdtempSync(join(tmpdir(), 'pf-'));
  spawnSync('convert', ['-size', '960x720', 'xc:white', '-fill', 'red', '-draw', 'rectangle 100,100 300,200', join(d, 'room.png')]);
  const s = { metadata: { id: 'pf', lint: { picture_facts: {
    door: ['a red box'], 'item:key': ['a key'], 'room.png': ['white'], ghost: ['x'], 'item:none': ['y'] } } },
    views: [{ id: 'r', background_file: 'room.png', objects: ['door'] }],
    objects: [{ id: 'door', position: { x: 100, y: 100 }, size: { width: 200, height: 100 } }],
    items: [{ id: 'key', icon: 'key', icon_file: 'room.png' }] };
  const f = pf.facts(s, d);
  assert.deepEqual(f.find((e) => e.key === 'door').box, { x: 100, y: 100, w: 200, h: 100 });
  assert.equal(f.find((e) => e.key === 'item:key').file, 'room.png');
  assert.match(f.find((e) => e.key === 'ghost').error, /not an object id/);
  assert.match(f.find((e) => e.key === 'item:none').error, /no item/);
  const index = pf.writeSheet(f, d, join(d, 'out'));
  const md = readFileSync(index, 'utf8');
  assert.match(md, /!\[door\]\(door\.png\)/);
  assert.match(md, /- \[ \] a red box/);
});

test('deed before its pose: an add_item beside a play_pose shows in Items while he still climbs', async () => {
  const { find, check } = await import('../lint/deed-before-pose.mjs');
  const pose = { type: 'play_pose', steps: [{ object: 'climb', seconds: 1 }], then: [] };
  const s = { views: [{ id: 'morgue', objects: ['hook', 'climb'] }], objects: [
    { id: 'hook', interactions: [{ verb: 'hand', when: [], then: [pose, { type: 'add_item', item: 'hook' }, { type: 'hide_object', object: 'hook' }] }] },
    { id: 'climb', interactions: [] }] };
  assert.equal(find(s).length, 2);
  assert.match(check(s)[0], /^deed before its pose: 2 add_item\/hide_object/);
  // in the pose's then: right (and a next pose beside them there, climbing down, is fine)
  s.objects[0].interactions[0].then = [{ ...pose, then: [{ type: 'hide_object', object: 'hook' }, { ...pose }, { type: 'add_item', item: 'hook' }] }];
  assert.deepEqual(find(s), []);
  // another figure's pose standing in for what is hidden: staging
  s.objects[0].interactions[0].then = [{ type: 'traverse', path: [[0, 0], [1, 1]], seconds: 1 }, { type: 'hide_object', object: 'cat' }, { type: 'play_pose', hide_player: false, steps: [{ object: 'cat_run', seconds: 1 }] }];
  assert.deepEqual(find(s), []);
  s.metadata = { lint: { deed_before_pose: { 'hook hand': 'why' } } };
  s.objects[0].interactions[0].then = [pose, { type: 'add_item', item: 'hook' }];
  assert.deepEqual(find(s), []);
});

test('deed before its words: a charge hidden as the sequence starts, while its first line still describes it', async () => {
  const { find, check } = await import('../lint/deed-before-words.mjs');
  const say = (text) => ({ type: 'message', text });
  const climax = () => [{ type: 'hide_object', object: 'charge' }, { type: 'sequence', beats: [
    { effects: [say("Sully's hand freezes on the charge. He turns.")] },
    { after_voice: true, effects: [say('A long time, nothing. Then Sully lifts the charge off her plates.')] }] }];
  const s = { views: [{ id: 'stern', objects: ['hull', 'charge'] }], objects: [
    { id: 'hull', interactions: [{ verb: 'use_item', item: 'hammer', when: [], then: climax() }] },
    { id: 'charge', name: 'the charge', interactions: [] }],
    puzzle_widgets: [{ id: 'morse', on_solve: climax() }] };
  assert.equal(find(s).length, 2);
  assert.match(check(s)[0], /^deed before its words: 2 show_object\/hide_object/);
  // the deed in the beat that says it: right
  const right = [{ type: 'sequence', beats: [climax()[1].beats[0], { ...climax()[1].beats[1], effects: [...climax()[1].beats[1].effects, { type: 'hide_object', object: 'charge' }] }] }];
  s.objects[0].interactions[0].then = right;
  s.puzzle_widgets[0].on_solve = right;
  assert.deepEqual(find(s), []);
  // a thing the first beat sets moving (the deed is the start of what it says), or a first line that doesn't name it
  s.objects[0].interactions[0].then = climax();
  s.objects[0].interactions[0].then[1].beats[0].effects.push({ type: 'move_object', object: 'charge', path: [[0, 0]], seconds: 1 });
  s.puzzle_widgets[0].on_solve = climax();
  s.puzzle_widgets[0].on_solve[1].beats[0].effects = [say('I tap the last letter.')];
  assert.deepEqual(find(s), []);
  s.objects[0].interactions[0].then = climax();
  s.metadata = { lint: { deed_before_words: { 'hull use_item hammer': 'why' } } };
  assert.deepEqual(find(s), []);
});

test('camera count: a line naming more cameras than the security feed shows warns', async () => {
  const { find } = await import('../lint/cctv-count.mjs');
  const s = { views: [{ id: 'sec', objects: ['mon'], cctv: { cameras: [{ view: 'a' }, { view: 'b' }] } }],
    objects: [{ id: 'mon', description: 'Two camera feeds flicker.', interactions: [{ verb: 'look', then: [{ type: 'message', text: 'Three cameras watch the hold.' }] }] }] };
  assert.deepEqual(find(s).length, 1);
  assert.match(find(s)[0], /Three cameras/);
  s.views[0].cctv.cameras.push({ view: 'c' });
  assert.match(find(s)[0], /Two camera feeds/);
  delete s.views[0].cctv;
  assert.deepEqual(find(s), []);
});

test('a play_pose step\'s effects are walked like any nested list, before its then (util.children/deep)', async () => {
  const { deep } = await import('../lint/util.mjs');
  const es = [{ type: 'play_pose', steps: [{ object: 'reach', seconds: 1, at_frame: 3, effects: [{ type: 'add_item', item: 'magnet' }] }], then: [{ type: 'message', text: 'Got it.' }] }];
  assert.deepEqual(deep(es).map((e) => e.type), ['play_pose', 'add_item', 'message']);   // the deed lands first
});

test('day words: a line that says the day or time with nothing gating it, in a game with a day loop', async () => {
  const { check } = await import('../lint/day-words.mjs');
  const sc = clone(BASE);
  sc.metadata.lint = { day_words: true };
  sc.setting.fallbacks = { hand: ['Day one, and already bored.'] };                          // a catch-all: never gated
  const lamp = sc.objects.find((o) => o.id === 'lamp');
  lamp.interactions = [
    { verb: 'hand', when: [], then: [{ type: 'set_flag', flag: 'time', value: 'night' }] },
    { verb: 'talk', when: [], then: [{ type: 'set_flag', flag: 'time', value: 'morning' }, { type: 'message', text: 'Not today.' }] },
    { verb: 'look', when: [{ type: 'flag_is', flag: 'time', value: 'night' }], then: [{ type: 'message', text: 'Tonight it hums.' }] }];
  const out = check(sc);
  assert.ok(has(out, /day words: 2 line\(s\) .*\(time\)/), out.join('\n'));
  assert.ok(has(out, /setting\.fallbacks: "Day one"/) && has(out, /lamp talk: "today"/), out.join('\n'));
  sc.metadata.lint = { day_words: { allow: ['not today'] } };
  assert.equal(check(sc)[0].match(/(\d+) line/)[1], '1');
  delete sc.metadata.lint;                                                                    // opt-in
  assert.deepEqual(check(sc), []);
});

test('said twice: the same line twice on one way through an action, branches and choices apart', async () => {
  const { check } = await import('../lint/said-twice.mjs');
  const sc = clone(BASE);
  const lamp = sc.objects.find((o) => o.id === 'lamp');
  const line = { type: 'message', text: 'Danny would have laughed at this.' };
  lamp.interactions = [{ verb: 'look', when: [], then: [line, { type: 'sequence', beats: [{ effects: [{ type: 'message', text: 'Anyway.' }] }, { after_voice: true, effects: [line] }] }] }];
  assert.ok(has(check(sc), /said twice: 1 action.*lamp look: "Danny would/), check(sc).join('\n'));
  // the line in a branch or another branch: only one is ever shown
  lamp.interactions = [{ verb: 'look', when: [], then: [{ type: 'conditional_effect', when: [], then: [line], else: [line] },
    { type: 'show_dialogue', prompt: 'Well?', choices: [{ label: 'a', then: [line] }, { label: 'b', then: [line] }] }] }];
  assert.deepEqual(check(sc), []);
});

test('near-miss combinations: chain siblings and look-alikes with no entry (opt-in)', async () => {
  const { check, nearMisses } = await import('../lint/near-miss.mjs');
  const sc = clone(BASE);
  sc.items = ['thread', 'pawn', 'line', 'bent_spork', 'spork', 'hook'].map((id) => ({ id, name: id.replace('_', ' ') }));
  sc.combinations = [{ items: ['thread', 'pawn'], result: 'line' }, { items: ['line', 'bent_spork'], result: 'hook' },
    { items: ['thread', 'spork'], result: 'thread', then: [] }];   // a near miss already
  const pairs = nearMisses(sc).map((p) => `${p.a}+${p.b} ${p.why}`);
  assert.deepEqual(pairs.sort(), ['line+spork alike bent_spork', 'pawn+bent_spork chain', 'thread+bent_spork chain'].sort());
  assert.deepEqual(check(sc), []);                                   // opt-in
  sc.metadata.lint = { near_miss: { allow: ['line+spork'] } };
  assert.ok(has(check(sc), /near-miss combinations: 2 pair/), check(sc).join('\n'));
});

test('the showcase checklist: the winning route and the catch-alls voiced (pass/fail once route_voiced is set)', async () => {
  const { checklist } = await import('../lint/showcase-checklist.mjs');
  const room = { views: [{ id: 'attic', objects: [] }], phases: [], objects: [], metadata: {}, character: {},
    setting: { fallbacks: { look: [{ text: 'Dust.', voice: 'd.mp3' }], hand: ['Nope.'] } } };
  const routeVoices = { lines: [{ step: 1, text: 'Hi.', voice: 'hi.mp3' }, { step: 4, text: 'Grandpa? Is that you?', voice: null }] };
  const st = (rows, re) => rows.find((r) => re.test(r.item));
  let rows = checklist(room, { dir: tmpdir(), routeVoices });
  assert.equal(st(rows, /winning route is voiced \(scripts/).status, 'manual');              // not yet claimed: how far it is
  assert.match(st(rows, /winning route is voiced \(scripts/).detail, /1 of 2 route lines voiced/);
  room.metadata.lint = { route_voiced: true };
  rows = checklist(room, { dir: tmpdir(), routeVoices });
  assert.equal(st(rows, /winning route is voiced/).status, 'fail');
  assert.match(st(rows, /winning route is voiced/).detail, /step 4: "Grandpa\? Is that you\?"/);
  assert.equal(st(rows, /catch-alls are voiced/).status, 'fail');
  // the silent line is Grandpa's, whose take is with the owner; the catch-alls too
  room.phases = [{ id: 'p', on_enter: [{ type: 'message', text: 'Grandpa? Is that you?', speaker: 'Grandpa' }] }];
  room.metadata.lint.voice_pending = { Grandpa: 'his step', 'catch-alls': 'step 9' };
  rows = checklist(room, { dir: tmpdir(), routeVoices });
  assert.equal(st(rows, /winning route is voiced/).status, 'pass');
  assert.equal(st(rows, /catch-alls are voiced/).status, 'pass');
});

test('meter set_view: a meter whose on_empty moves him to another room', async () => {
  const { check } = await import('../lint/meter-empty-view.mjs');
  const sc = clone(BASE);
  sc.meters = [
    { id: 'water', max: 5, on_empty: [{ type: 'visual_cue', cue: 'fade_to_black' }, { type: 'delay_then', seconds: 2, then: [{ type: 'set_view', view: 'crash' }] }] },
    { id: 'energy', max: 5, on_empty: [{ type: 'message', text: 'I sit down.' }, { type: 'meter_set', meter: 'energy', value: 3 }] },
  ];
  const ws = check(sc);
  assert.equal(ws.length, 1);
  assert.ok(/meter "water" on_empty moves him to crash/.test(ws[0]), ws[0]);
  sc.metadata.lint = { meter_set_view: { water: 'a faint carries him home on purpose' } };
  assert.deepEqual(check(sc), []);
  const { lint } = await import('../lint/index.mjs');
  delete sc.metadata.lint;
  assert.ok(lint(sc).some((w) => w.startsWith('meter set_view:')));
});

test('covered hotspot: a small thing listed before the big thing on it, a nav_ box and a sprite over it', async () => {
  const { check } = await import('../lint/covered-hotspot.mjs');
  const say = (t) => [{ verb: 'look', then: [{ type: 'message', text: t }] }];
  const sc = {
    metadata: {}, items: [], events: [],
    views: [{ id: 'doorstep', objects: ['letterbox', 'door', 'knocker', 'nav_back', 'step', 'guard_spot', 'guard', 'flap', 'curtain'] }],
    objects: [
      { id: 'letterbox', position: { x: 432, y: 175 }, size: { width: 92, height: 45 }, interactions: say('A slot.') },
      { id: 'door', position: { x: 300, y: 20 }, size: { width: 360, height: 440 }, interactions: say('A door.') },
      { id: 'knocker', position: { x: 450, y: 100 }, size: { width: 40, height: 40 }, interactions: say('Brass.') },   // listed after: fine
      { id: 'step', position: { x: 300, y: 600 }, size: { width: 100, height: 60 }, interactions: say('A step.') },
      { id: 'nav_back', position: { x: 290, y: 590 }, size: { width: 200, height: 100 }, interactions: [{ verb: 'move', then: [{ type: 'set_view', view: 'lane' }] }] },
      { id: 'guard_spot', position: { x: 700, y: 300 }, size: { width: 60, height: 200 }, interactions: say('Him.') },
      { id: 'guard', position: { x: 730, y: 520 }, sprite: { file: 'g.png', frame_width: 40, frame_height: 160, scale: 2 }, interactions: say('Him.') },
      { id: 'flap', position: { x: 700, y: 100 }, size: { width: 20, height: 20 }, initially_visible: false, interactions: say('A flap.') },
      { id: 'curtain', position: { x: 680, y: 80 }, size: { width: 60, height: 60 }, interactions: say('Cloth.') },
    ],
  };
  let ws = check(sc);
  assert.ok(ws.some((w) => /`letterbox` can't be clicked in doorstep: `door` \(listed after it\) covers 100%/.test(w)), ws.join('\n'));
  assert.ok(ws.some((w) => /`step` .*`nav_back` \(a nav_ box/.test(w)), ws.join('\n'));
  assert.ok(!ws.some((w) => /`knocker`/.test(w)), 'listed after the door: on top');
  sc.objects[0].position.x = 290;   // the letterbox pokes out past the door's edge: 90% covered, a click at the edge reaches it
  assert.ok(check(sc).some((w) => /`letterbox` is all but covered in doorstep: `door` \(listed after it\) covers 89% of it, so only a click at its very edge/.test(w)), check(sc).join('\n'));
  // from 30% to under 80% it is partly covered: its own class, advisory (a note under --strict, never a failure)
  sc.objects[0].position.x = 245;   // 37 of its 92 units over the door: 40%
  ws = check(sc);
  assert.ok(ws.some((w) => /^partly covered hotspot: `letterbox` is 40% under `door` \(listed after it\) in doorstep: a click on that part of it goes to `door`/.test(w)), ws.join('\n'));
  assert.ok(!ws.some((w) => /^covered hotspot: `letterbox`/.test(w)));
  sc.objects[0].position.x = 230;   // 22 of 92: 24%, under the bar
  assert.ok(!check(sc).some((w) => /`letterbox`/.test(w)));
  {
    const A = await import('../lint/accept.mjs');
    const partly = 'partly covered hotspot: `tray` is 59% under `cell_door` (listed after it) in cell: a click on that part of it goes to `cell_door`.';
    const full = "covered hotspot: `letterbox` can't be clicked in doorstep: `door` (listed after it) covers 100% of it.";
    assert.equal(A.classify(partly).cls, 'partly-covered-hotspot');
    assert.equal(A.classify(full).cls, 'covered-hotspot');
    const j = A.judge([partly, full], {});
    assert.equal(j.failures.length, 1, j.failures.join('\n'));
    assert.match(j.failures[0], /unaccepted warning \[covered-hotspot\]/);
    assert.ok(j.notes.some((n) => /^advisory \[partly-covered-hotspot\]/.test(n)));
    // accepted, it counts like any class (and can go stale)
    assert.deepEqual(A.judge([partly], { 'partly-covered-hotspot': { count: 1, why: 'the tray sits in the slot' } }).failures, []);
    assert.ok(A.judge([partly, partly], { 'partly-covered-hotspot': { count: 1, why: 'x' } }).failures.some((f) => /rose from 1 to 2/.test(f)));
  }
  sc.objects[0].position.x = 432;
  ws = check(sc);
  assert.ok(!ws.some((w) => /`guard_spot`/.test(w)), 'the sprite answers the same: an alias');
  assert.ok(!ws.some((w) => /`flap`/.test(w)), 'never shown: no show_object');
  sc.objects[5].interactions = say('The spot he stands on.');
  ws = check(sc);
  assert.ok(ws.some((w) => /`guard_spot` .*`guard` \(its sprite is drawn over it\)/.test(w)), ws.join('\n'));
  sc.objects[6].sprite.pass_through = true;
  assert.ok(!check(sc).some((w) => /`guard_spot`/.test(w)), 'a pass_through sprite takes no clicks');
  // the door can go (hide_object): it isn't always there, so no warning
  sc.objects[1].interactions.push({ verb: 'hand', then: [{ type: 'hide_object', object: 'door' }] });
  assert.ok(!check(sc).some((w) => /`letterbox`/.test(w)));
  sc.objects[1].interactions.pop();
  sc.metadata.lint = { covered_hotspot: { letterbox: 'on purpose' } };
  assert.ok(!check(sc).some((w) => /`letterbox`/.test(w)));
  // flap shown by an effect: now it can show, and the curtain (listed after) covers it
  sc.objects[2].interactions.push({ verb: 'hand', then: [{ type: 'show_object', object: 'flap' }] });
  assert.ok(check(sc).some((w) => /`flap` .*`curtain`/.test(w)));
});

test('npc mouth: someone seen speaking voiced lines needs a sprite naming them with mouth art', async () => {
  const nm = await import('../lint/npc-mouth.mjs');
  const sc = clone(BASE);
  sc.character = { ...(sc.character || {}), name: 'Nell' };
  sc.setting = { ...(sc.setting || {}), speakers: { tito: { name: 'The old man', variants: [{ when: [], portrait: { image: 'p.png', name: 'Don Tito' } }] } } };
  const sprite = { file: 'sprites/tito.png', frame_width: 57, frame_height: 61, columns: 4, rows: 1, frame_rate: 1, scale: 2 };
  const say = (extra = {}) => ({ type: 'message', text: 'Boil it first.', voice: 'audio/voice/t.mp3', speaker: 'tito', ...extra });
  sc.views[0].objects.push('tito', 'tito_sprite');
  sc.objects.push(obj('tito', [{ verb: 'talk', when: [], then: [say(), say({ style: 'radio' }), say({ lip_sync: false })] }]),
    obj('tito_sprite', [], { name: 'Old man', sprite }));
  let ws = nm.check(sc);
  assert.ok(has(ws, /^npc mouth: tito says 1 voiced line\(s\) on screen in .*tito_sprite/));   // radio and lip_sync false don't count
  // mouth art but no speaker: it would move on the hero's lines
  sc.objects.find((o) => o.id === 'tito_sprite').sprite = { ...sprite, talk_overlay: { file: 'm.png', frame_width: 3, frame_height: 2, shapes: 3, anchor: [[27, 17]] } };
  assert.ok(has(nm.check(sc), /tito_sprite has mouth art but no sprite.speaker/));
  // named through a setting.speakers alias, it moves: fine
  sc.objects.find((o) => o.id === 'tito_sprite').sprite.speaker = ['Don Tito'];
  assert.deepEqual(nm.check(sc), []);
  // heard but not seen: no sprite draws them in that room
  delete sc.objects.find((o) => o.id === 'tito_sprite').sprite;
  assert.deepEqual(nm.check(sc), []);
  // a hero line and an accepted speaker never warn
  sc.objects.find((o) => o.id === 'tito_sprite').sprite = sprite;
  sc.metadata = { ...(sc.metadata || {}), lint: { npc_mouth: { 'The old man': 'seen from behind' } } };
  assert.deepEqual(nm.check(sc), []);
  delete sc.metadata.lint;
  sc.objects.find((o) => o.id === 'tito').interactions[0].then = [say({ speaker: 'Nell' })];
  assert.deepEqual(nm.check(sc), []);
  // a set_view before a line moves it: said in the room the staging goes to, where the sprite is
  sc.views.push({ id: 'boat', name: 'Boat', background_file: 'b.png', objects: ['tito_sprite'] });
  sc.views[0].objects = sc.views[0].objects.filter((x) => x !== 'tito_sprite');
  sc.objects.find((o) => o.id === 'tito').interactions[0].then = [say()];
  assert.deepEqual(nm.check(sc), []);   // heard, not seen, in the first room
  sc.objects.find((o) => o.id === 'tito').interactions[0].then = [{ type: 'traverse', then: [{ type: 'set_view', view: 'boat' }, { type: 'sequence', beats: [{ effects: [say()] }] }] }];
  assert.ok(has(nm.check(sc), /on screen in boat \(tito_sprite\)/));
});

test('traverse off the floor: a scripted walk across water, but not a climb, a door walk or a death walk', async () => {
  const { check, find } = await import('../lint/traverse-floor.mjs');
  const sc = clone(BASE);
  sc.views[0].walk_area = { floor: [[100, 500], [800, 500], [800, 700], [100, 700]] };
  const walkOn = (path, extra = {}) => [{ type: 'traverse', path, seconds: 2, sprite_set: 'walk', ...extra }];
  sc.objects[3].interactions.push({ verb: 'move', when: [], then: walkOn([[200, 600], [400, 300], [600, 600]]) });   // over the water
  assert.equal(find(sc).length, 1);
  assert.ok(/\(400, 300\) off the floor of hall/.test(check(sc)[0]), check(sc)[0]);
  const ok = [
    walkOn([[200, 600], [400, 300]], { sprite_set: 'climb' }),                                   // a climb set
    walkOn([[200, 600], [400, 300]], { then: go('yard') }),                                      // up the stair, out
    walkOn([[200, 600], [400, 300]], { then: [{ type: 'game_over', reason: 'Splash.' }] }),      // onto the rotten plank
    [...go('hall'), ...walkOn([[40, 300], [400, 600]])],                                           // in at a door
    walkOn([[200, 600], [300, 600]], { then: walkOn([[300, 600], [400, 300]]) }),                 // a staged beat
  ];
  for (const then of ok) { const t = clone(BASE); t.views[0].walk_area = sc.views[0].walk_area; t.objects[3].interactions.push({ verb: 'move', when: [], then }); assert.deepEqual(find(t), [], JSON.stringify(then)); }
  sc.metadata.lint = { traverse_floor: ['lamp'] };
  assert.deepEqual(check(sc), []);
  const { lint } = await import('../lint/index.mjs');
  delete sc.metadata.lint;
  assert.ok(lint(sc).some((w) => w.startsWith('traverse off the floor:')));
});

test('reach out of range: "I reach for" said a body length from the thing, with no pose on him (told deed, opt-in)', async () => {
  const { check, reachGap } = await import('../lint/told-deed.mjs');
  assert.equal(reachGap({ x: 480, y: 625 }, [262, 462, 378, 570]), 102);   // the Marguerite's crate, round 12's spot
  assert.equal(reachGap({ x: 440, y: 657 }, [262, 462, 378, 570]), 62);
  const sc = clone(BASE);
  sc.metadata.lint = { told_deed: true };
  const lamp = sc.objects[3];
  lamp.position = { x: 100, y: 400 }; lamp.size = { width: 60, height: 60 };
  lamp.walk_to = { x: 400, y: 600, facing: 'left' };
  const say = { type: 'message', text: 'I reach for the lamp and it bites.' };
  lamp.interactions.push({ verb: 'hand', when: [], then: [{ type: 'play_animation', object: 'lamp', frames: [1, 0] }, say] });
  assert.ok(check(sc).some((w) => /^reach out of range: 1 .*lamp hand \(240 units off\)/.test(w)), check(sc).join('\n'));
  // a pose only in the branch not taken (the second try's death) shows nothing on this way through
  lamp.interactions.at(-1).then = [{ type: 'conditional_effect', when: [], then: [say], else: [{ type: 'play_pose', steps: [{ sprite_set: 'die', seconds: 1 }] }] }];
  assert.equal(check(sc).filter((w) => w.startsWith('reach out of range')).length, 1);
  lamp.interactions.at(-1).then = [{ type: 'play_pose', steps: [{ sprite_set: 'grab', seconds: 1 }] }, say];
  assert.deepEqual(check(sc).filter((w) => w.startsWith('reach out of range')), []);
  lamp.interactions.at(-1).then = [say];
  lamp.walk_to = { x: 180, y: 560 };                                        // close enough: no pose needed
  assert.deepEqual(check(sc).filter((w) => w.startsWith('reach out of range')), []);
  lamp.walk_to = { x: 400, y: 600 };
  sc.metadata.lint = { told_deed: { lamp: 'its own reasons' } };
  assert.deepEqual(check(sc), []);
});

test('body deed told: "I hang off it for a pull-up" with nothing on him, no sound needed (told deed, opt-in)', async () => {
  const { check } = await import('../lint/told-deed.mjs');
  const sc = clone(BASE);
  const lamp = sc.objects[3];
  const say = { type: 'message', text: 'I hang off it for a pull-up. One.' };
  lamp.interactions.push({ verb: 'hand', when: [], then: [say] });
  assert.deepEqual(check(sc), []);                                          // off without the opt-in
  sc.metadata.lint = { told_deed: true };
  assert.ok(check(sc).some((w) => /^body deed told: 1 .*lamp hand/.test(w)), check(sc).join('\n'));
  lamp.interactions.at(-1).then = [{ type: 'play_pose', facing: 'up', steps: [{ sprite_set: 'take_up', seconds: 1.1 }], then: [say] }];
  assert.deepEqual(check(sc).filter((w) => w.startsWith('body deed told')), []);   // his hands up, then the line
  lamp.interactions.at(-1).then = [{ type: 'message', text: 'I splash my face.' }];
  assert.equal(check(sc).filter((w) => w.startsWith('body deed told')).length, 1);
  sc.metadata.lint = { told_deed: { lamp: 'its own reasons' } };
  assert.deepEqual(check(sc), []);
});

test('path through solid: a swim across the desk, a door walk-in through it, and a floor over it (opt-in)', async () => {
  const { check, find } = await import('../lint/path-solid.mjs');
  const sc = clone(BASE);
  sc.views[0].walk_area = { floor: [[100, 300], [800, 300], [800, 700], [100, 700]] };
  sc.objects[3].interactions.push({ verb: 'move', when: [], then: [{ type: 'traverse', path: [[150, 690], [500, 690]], seconds: 2 }] });
  assert.deepEqual(find(sc), []);                                   // no metadata.lint.solid: off
  sc.metadata.lint = { solid: { hall: [[200, 400, 200, 200]] } };
  // the floor holds the desk's middle
  assert.ok(find(sc).some((w) => /hall\.walk_area: the floor runs over solid/.test(w)));
  sc.views[0].walk_area.blocked = [[[200, 400], [400, 400], [400, 600], [200, 600]]];
  assert.deepEqual(find(sc), []);                                   // cut out: the path below it is fine
  // afloat, no set: across the desk's middle on a leg whose ends are both clear
  sc.objects[3].interactions.push({ verb: 'hand', when: [], then: [{ type: 'traverse', path: [[150, 500], [500, 500]], seconds: 2 }] });
  assert.ok(/lamp \[hand\]: \(2\d\d, 500\) through something solid in hall/.test(check(sc)[0]), check(sc)[0]);
  sc.objects[3].interactions.pop();
  // in at a door, the room set inside a conditional branch: its middle points count
  sc.objects[3].interactions.push({ verb: 'hand', when: [], then: [
    { type: 'conditional_effect', when: [], then: [{ type: 'set_view', view: 'hall' }] },
    { type: 'traverse', path: [[40, 300], [300, 500], [500, 690]], seconds: 2 }] });
  assert.equal(find(sc).length, 1);
  // a ladder set is staging: not checked
  sc.objects[3].interactions.at(-1).then[1].sprite_set = 'ladder';
  assert.deepEqual(find(sc), []);
  sc.objects[3].interactions.at(-1).then[1].sprite_set = 'walk';
  sc.metadata.lint.path_solid = ['lamp'];
  assert.deepEqual(check(sc), []);
  const { lint } = await import('../lint/index.mjs');
  delete sc.metadata.lint.path_solid;
  assert.ok(lint(sc).some((w) => w.startsWith('path through solid:')));
});

test('particle count: an emitter asking for more than the engine draws', async () => {
  const { check } = await import('../lint/particle-count.mjs');
  const sc = clone(BASE);
  sc.views[0].particles = [{ kind: 'drift', count: 420 }, { kind: 'drift', count: 160 }];
  const ws = check(sc);
  assert.equal(ws.length, 1);
  assert.ok(/hall\.particles\[0\] \(drift\) count 420/.test(ws[0]), ws[0]);
  sc.views[0].particles[0].count = 120;
  assert.deepEqual(check(sc), []);
});

test('hud words: an item tip that names a side of the screen (advisory unless opted in)', async () => {
  const { check } = await import('../lint/hud-words.mjs');
  const { classify, ADVISORY } = await import('../lint/accept.mjs');
  const sc = clone(BASE);
  sc.setting.item_tip = { text: 'My pockets are on the right: click an item, then the thing to use it on.' };
  const ws = check(sc);
  assert.equal(ws.length, 1);
  assert.ok(ws[0].startsWith('hud words advisory:') && /\(right\)/.test(ws[0]), ws[0]);
  assert.ok(ADVISORY.has(classify(ws[0]).cls), classify(ws[0]).cls);
  sc.metadata = { ...(sc.metadata || {}), lint: { ...((sc.metadata || {}).lint || {}), hud_words: true } };
  assert.ok(check(sc)[0].startsWith('hud words:'));
  sc.setting.item_tip = 'Whatever I carry goes in my pockets: right-click to put an item away.';
  assert.deepEqual(check(sc), []);
});

test('early hint: a hint that holds from the start, listed after conditional ones (opt-in)', async () => {
  const { check, find } = await import('../lint/early-hint.mjs');
  const sc = clone(BASE);
  sc.phases = [{ id: 'p', on_enter: [{ type: 'add_item', item: 'wet_matches' }] }];
  sc.views[0].hints = [
    { text: 'Look around.' },
    { text: 'Feed the cat.', when: [{ type: 'flag_is', flag: 'lamp_seen' }] },
    { text: 'Dry the matches.', when: [{ type: 'has_item', item: 'wet_matches' }] },
  ];
  assert.deepEqual(check(sc), []);                                 // off unless asked for
  sc.metadata.lint = { early_hint: true };
  const ws = check(sc);
  assert.equal(ws.length, 1);
  assert.ok(/hall\.hints\[2\] "Dry the matches\." holds from the start and follows 1 conditional hint/.test(ws[0]), ws[0]);
  sc.views[0].hints = [sc.views[0].hints[0], sc.views[0].hints[2], sc.views[0].hints[1]];   // listed first: fine
  assert.deepEqual(find(sc), []);
  sc.views[0].hints.push({ text: 'Wind it.', when: [{ type: 'meter_below', meter: 'x', threshold: 1 }] });
  assert.deepEqual(find(sc), []);                                  // undecided at the start: never warned
  sc.metadata.lint = { early_hint: { allow: ['hall'] } };
  sc.views[0].hints.push({ text: 'Not yet lit.', when: [{ type: 'flag_not', flag: 'lit' }] });
  assert.equal(find(sc).length, 1);
  assert.deepEqual(check(sc), []);                                 // allowed by view
});

test('pose outlasts line: a play_pose held for its voiced line without ends_with_line (opt-in)', async (t) => {
  if (spawnSync('ffmpeg', ['-version']).status !== 0) { t.skip('no ffmpeg'); return; }
  const { check } = await import('../lint/pose-outlasts-line.mjs');
  const dir = mkdtempSync(join(tmpdir(), 'pose-line-'));
  spawnSync('mkdir', ['-p', join(dir, 'audio')]);
  spawnSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=22050:cl=mono', '-t', '6', '-q:a', '9', join(dir, 'audio', 'l.mp3')]);
  const file = join(dir, 'adventure.json');
  const sc = clone(BASE);
  const pose = { type: 'play_pose', sprite_set: 'book', seconds: 7 };
  sc.objects[0].interactions = [{ verb: 'hand', when: [], then: [pose, { type: 'message', text: 'I thumb it.', voice: 'audio/l.mp3' }] }];
  assert.deepEqual(check(sc, { file }), []);                       // off unless asked for
  sc.metadata.lint = { pose_outlasts_line: true };
  const ws = check(sc, { file });
  assert.equal(ws.length, 1);
  assert.ok(/door_a\.hand\[0\] 7\.0 s against a 6\.\d s line/.test(ws[0]), ws[0]);
  pose.ends_with_line = true;
  assert.deepEqual(check(sc, { file }), []);                       // a skip ends it: fine
  delete pose.ends_with_line; pose.seconds = 1.5;
  assert.deepEqual(check(sc, { file }), []);                       // only the motion: fine
});

test('pose short of line: a deed pose that ends long before the line telling it (opt-in)', async (t) => {
  if (spawnSync('ffmpeg', ['-version']).status !== 0) { t.skip('no ffmpeg'); return; }
  const { check } = await import('../lint/pose-short-of-line.mjs');
  const dir = mkdtempSync(join(tmpdir(), 'pose-short-'));
  spawnSync('mkdir', ['-p', join(dir, 'audio')]);
  spawnSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=22050:cl=mono', '-t', '6', '-q:a', '9', join(dir, 'audio', 'l.mp3')]);
  const file = join(dir, 'adventure.json');
  const sc = clone(BASE);
  const said = { type: 'message', text: 'Down the tube, and up she comes.', voice: 'audio/l.mp3' };
  const pose = { type: 'play_pose', steps: [{ sprite_set: 'reach', seconds: 2.4 }], then: [{ type: 'add_item', item: 'key' }, said] };
  sc.objects[0].interactions = [{ verb: 'hand', when: [], then: [pose] }];
  assert.deepEqual(check(sc, { file }), []);                       // off unless asked for
  sc.metadata.lint = { pose_short_of_line: true };
  const ws = check(sc, { file });
  assert.equal(ws.length, 1);
  assert.ok(/door_a\.hand\[0\] 2\.4 s against a 6\.\d s line/.test(ws[0]), ws[0]);
  pose.then = [said]; pose.steps[0].effects = [{ type: 'add_item', item: 'key' }];
  assert.deepEqual(check(sc, { file }), []);                       // a grab, then a comment: its own beat
  sc.objects[0].interactions[0].then = [{ ...pose, then: [], steps: [{ sprite_set: 'fish', seconds: 5.6, effects: [{ type: 'add_item', item: 'key' }] }], ends_with_line: true }, said];
  assert.deepEqual(check(sc, { file }), []);                       // held for the line: fine
  sc.objects[0].interactions[0].then = [{ type: 'play_pose', steps: [{ sprite_set: 'reach', seconds: 1, effects: [{ type: 'show_object', object: 'x' }] }] }, said];
  assert.equal(check(sc, { file }).length, 1);                     // said beside a short deed pose
  sc.metadata.lint = { pose_short_of_line: { allow: ['door_a'] } };
  assert.deepEqual(check(sc, { file }), []);
});

test('stand spot (e): an arrival at the foot of something cut from the floor (opt-in), not at its back edge', async () => {
  const { atFootOfCut, check } = await import('../lint/stand-spot.mjs');
  // a floor with a fire ring cut out of it: a notch from y 400 down to 540 between x 300 and 400
  const area = { floor: [[100, 400], [300, 400], [300, 540], [400, 540], [400, 400], [800, 400], [800, 700], [100, 700]] };
  assert.equal(atFootOfCut(area, { x: 350, y: 556 }), true);    // boots on the ring's front stones
  assert.equal(atFootOfCut(area, { x: 350, y: 600 }), false);   // well in front of it
  assert.equal(atFootOfCut(area, { x: 600, y: 412 }), false);   // at the floor's back edge: nothing higher beside it
  const sc = clone(BASE);
  sc.character = { x: 500, y: 600, sprite_sets: {} };
  sc.views[1].walk_area = area; sc.views[1].character = { x: 500, y: 600 };
  sc.objects[0].interactions[0].then = [{ type: 'set_view', view: 'yard', at: { x: 350, y: 556 } }];
  assert.ok(!check(sc).some((w) => /cut out of the floor/.test(w)));
  sc.metadata.lint = { stand_spot_cut: true };
  assert.ok(check(sc).some((w) => /1 arrival spot\(s\) put his feet within 24 units below the foot of something cut out of the floor/.test(w)), check(sc).join('\n'));
  sc.metadata.lint.stand_spot = { 'arrive:yard:350,556': 'reads right' };
  assert.ok(!check(sc).some((w) => /cut out of the floor/.test(w)));
});

test('stand spot (e): the cut reach is a fifth of his drawn height there, not a fixed 24 units', async () => {
  const { atFootOfCut, cutReach, check } = await import('../lint/stand-spot.mjs');
  const area = { floor: [[100, 400], [300, 400], [300, 540], [400, 540], [400, 400], [800, 400], [800, 700], [100, 700]] };
  assert.equal(atFootOfCut(area, { x: 350, y: 580 }), false);           // 40 units below: past a fixed 24
  const sc = clone(BASE);
  sc.character = { x: 500, y: 600, sprite_sets: { idle: { frame_width: 40, frame_height: 87, scale: 2 } } };
  sc.views[1].walk_area = area; sc.views[1].character = { x: 500, y: 600 };
  const n = cutReach(sc, sc.views[1], { x: 350, y: 580 });
  assert.ok(Math.abs(n - 0.2 * 87 * 2 / 0.75) < 1e-9, String(n));      // 46.4 units for a 232-unit figure
  assert.equal(atFootOfCut(area, { x: 350, y: 580 }, n), true);
  sc.metadata.lint = { stand_spot_cut: true };
  sc.objects[0].interactions[0].then = [{ type: 'set_view', view: 'yard', at: { x: 350, y: 580 } }];
  assert.ok(check(sc).some((w) => /1 arrival spot\(s\) put his feet within 46 units below the foot of something cut/.test(w)), check(sc).join('\n'));
});

test('stand spot (f): an arrival inside a floor zone that an event reads to kill him', async () => {
  const { check, deathZoneFlags } = await import('../lint/stand-spot.mjs');
  const sc = clone(BASE);
  sc.character = { x: 500, y: 600, sprite_sets: {} };
  sc.views[1].walk_area = { floor: [[100, 400], [800, 400], [800, 700], [100, 700]],
    zones: [{ flag: 'bank', value: 'west', region: [[100, 540], [500, 540], [500, 580], [100, 580]] }] };
  sc.views[1].character = { x: 500, y: 650 };
  sc.events = [{ id: 'strike', trigger: { type: 'all_of', conditions: [{ type: 'view_is', view: 'yard' }, { type: 'flag_is', flag: 'bank', value: 'west' }] },
    effects: [{ type: 'play_pose', steps: [], then: [{ type: 'game_over', result: 'lose', reason: 'Eaten.' }] }] }];
  assert.deepEqual([...deathZoneFlags(sc)], ['bank=west']);
  sc.objects[0].interactions[0].then = [{ type: 'set_view', view: 'yard', at: { x: 300, y: 560 } }];
  assert.ok(check(sc).some((w) => /1 arrival spot\(s\) put him inside a floor zone .* in bank=west/.test(w)), check(sc).join('\n'));
  sc.objects[0].interactions[0].then = [{ type: 'set_view', view: 'yard', at: { x: 300, y: 600 } }];   // below the bank
  assert.ok(!check(sc).some((w) => /inside a floor zone/.test(w)));
  sc.objects[0].interactions[0].then = [{ type: 'set_view', view: 'yard', at: { x: 300, y: 560 } }];
  sc.events[0].effects = [{ type: 'message', text: 'Careful.' }];                                          // a warning only
  assert.ok(!check(sc).some((w) => /inside a floor zone/.test(w)));
});

test('the opening row: a FAIL is a warning, unless opening_legacy; opening sets its own bounds with a reason', async () => {
  const { openingRow } = await import('../lint/showcase-checklist.mjs');
  const sc = clone(BASE);
  sc.setting.intro_scenes = [{ background: 'a.png', duration: 40, lines: [] }];
  const r = openingRow(sc);
  assert.equal(r.status, 'fail'); assert.equal(r.warn, true);
  sc.metadata.lint = { opening_legacy: 'recorded before the rule' };
  const l = openingRow(sc);
  assert.equal(l.status, 'fail'); assert.equal(l.warn, false); assert.ok(/opening_legacy: recorded before the rule/.test(l.detail));
  const narr = (t) => ({ text: t, speaker: 'narrator' });
  const two = (n) => [{ background: 'a.png', duration: 1, transition: 'dissolve', lines: Array.from({ length: n }, (_, i) => narr(`Line ${i}.`)),
    sprites: [{ file: 's.png', move: { to: [1, 1] } }], sounds: [{ file: 'a.mp3' }] }, { background: 'b.png', duration: 1, transition: 'cut' }];
  sc.metadata.lint = {};
  sc.setting.intro_scenes = two(7);
  assert.ok(/7 narrator lines \(keep it to 3-6\)/.test(openingRow(sc).detail), openingRow(sc).detail);
  sc.metadata.lint = { opening: { reason: "the owner's ask", max_seconds: 120, max_lines: 7 } };
  assert.ok(!/narrator lines \(keep/.test(openingRow(sc).detail), openingRow(sc).detail);
});

test('wearable-anchor: a worn point on the face, off the figure or of a stale shape warns', async () => {
  const { createCanvas } = await import('canvas');
  const { mkdirSync } = await import('fs');
  const { check } = await import('../lint/wearable-anchor.mjs');
  const dir = mkdtempSync(join(tmpdir(), 'wearable-anchor-'));
  mkdirSync(join(dir, 'sprites'));
  const c = createCanvas(40, 20); const g = c.getContext('2d');
  g.fillStyle = '#c08040'; g.fillRect(6, 4, 8, 10); g.fillRect(26, 4, 8, 10);   // two frames, each a solid figure
  writeFileSync(join(dir, 'sprites', 'hero.png'), c.toBuffer('image/png'));
  const set = { file: 'sprites/hero.png', frame_width: 20, frame_height: 20, columns: 2, rows: 1,
    anchors: { head: [[[10, 5], [10, 5]]], chest: [[[10, 14], [10, 14]]] } };
  const s = { character: { sprite_sets: { swim: set } },
    items: [{ id: 'lamp', wearable: { slot: 'chest', anchor: 'chest', sprite_file: 'x.png', frame_width: 2, frame_height: 2 } }] };
  const file = join(dir, 'adventure.json');
  const run = () => { writeFileSync(file, JSON.stringify(s)); return check(s, { file }); };
  assert.deepEqual(run(), []);
  set.anchors.chest = [[[10, 7], [10, 14]]];                 // frame 0's lamp on the face
  assert.match(run().join('\n'), /chest point of sprite set swim \(worn by lamp\) sits on the head .* 0:0/);
  set.anchors.chest = [[[10, 14], [19, 19]]];                // frame 1's off the figure
  assert.match(run().join('\n'), /falls off the figure on 0:1/);
  set.anchors.chest = [[[10, 14]]];                          // one point for two frames: the sheet was redrawn
  assert.match(run().join('\n'), /does not match its sheet/);
  set.anchors.chest = [[[10, 7], [10, 7]]];
  s.metadata = { lint: { wearable_anchor: { lamp: 'worn on the helmet on purpose' } } };
  assert.deepEqual(run(), []);
});

test('wearable-anchor: a chest lamp drawn on the back (facing up, or the back half side-on) warns; an empty row passes', async () => {
  const { createCanvas } = await import('canvas');
  const { mkdirSync } = await import('fs');
  const { check } = await import('../lint/wearable-anchor.mjs');
  const dir = mkdtempSync(join(tmpdir(), 'wearable-back-'));
  mkdirSync(join(dir, 'sprites'));
  const c = createCanvas(20, 40); const g = c.getContext('2d');
  g.fillStyle = '#c08040'; g.fillRect(4, 4, 12, 20); g.fillRect(4, 24, 12, 20);   // two rows: side-on (right), away
  writeFileSync(join(dir, 'sprites', 'hero.png'), c.toBuffer('image/png'));
  const set = { file: 'sprites/hero.png', frame_width: 20, frame_height: 20, columns: 1, rows: 2, directions: ['right', 'up'],
    anchors: { chest: [[[13, 10]], [[10, 10]]] } };
  const s = { character: { sprite_sets: { walk: set } },
    items: [{ id: 'lamp', wearable: { slot: 'chest', anchor: 'chest', sprite_file: 'x.png', frame_width: 2, frame_height: 2 } }] };
  const file = join(dir, 'adventure.json');
  const run = () => { writeFileSync(file, JSON.stringify(s)); return check(s, { file }); };
  assert.match(run().join('\n'), /chest point of sprite set walk \(worn by lamp\) is drawn on the back .* row 1/);
  set.anchors.chest = [[[6, 10]], []];                 // facing away: not drawn; side-on: on her back half
  assert.match(run().join('\n'), /sits on the back half of the figure side-on .* 0:0/);
  set.anchors.chest = [[[13, 10]], []];                // on the front edge, nothing facing away
  assert.deepEqual(run(), []);
});

test('wearable-anchor: a thing held in the hand drawn up the arm, over the figure, warns; out from the fist passes', async () => {
  const { createCanvas } = await import('canvas');
  const { mkdirSync } = await import('fs');
  const { check } = await import('../lint/wearable-anchor.mjs');
  const dir = mkdtempSync(join(tmpdir(), 'wearable-held-'));
  mkdirSync(join(dir, 'sprites'));
  const c = createCanvas(20, 40); const g = c.getContext('2d');
  g.fillStyle = '#c08040'; g.fillRect(6, 4, 8, 34); g.fillRect(3, 22, 3, 4);  // one frame facing us: a body 8 wide, a fist
  writeFileSync(join(dir, 'sprites', 'hero.png'), c.toBuffer('image/png'));
  const t = createCanvas(2, 16); const tg = t.getContext('2d'); tg.fillStyle = '#402010'; tg.fillRect(0, 0, 2, 16);
  writeFileSync(join(dir, 'sprites', 'torch.png'), t.toBuffer('image/png'));    // a stick, its grip at its foot
  const set = { file: 'sprites/hero.png', frame_width: 20, frame_height: 40, columns: 1, rows: 1, directions: ['down'],
    anchors: { hand: [[[7, 24]]] } };
  const s = { character: { sprite_sets: { idle: set } },
    items: [{ id: 'torch', wearable: { slot: 'hand', anchor: 'hand', sprite_file: 'sprites/torch.png', frame_width: 2,
      frame_height: 16, pivot: [1, 15] } }] };
  const file = join(dir, 'adventure.json');
  const run = () => { writeFileSync(file, JSON.stringify(s)); return check(s, { file }); };
  assert.match(run().join('\n'), /hand point of sprite set idle \(worn by torch\) puts the held picture over the figure .* 0:0/);
  set.anchors.hand = [[[4, 24]]];                                               // the stick out beside the body
  assert.deepEqual(run(), []);
});

test('design opening (opt-in): design.md says the opening the game plays', async () => {
  const { check, compare, stated, openingSection } = await import('../lint/design-opening.mjs');
  const sc = clone(BASE);
  sc.setting = { ...(sc.setting || {}), intro_scenes: [
    { background: 'a.webp', lines: [{ text: 'One.' }, { text: 'Two.' }], transition: 'dissolve' },
    { background: 'b.webp', lines: [{ text: 'Three.' }], transition: 'cut' }] };
  const good = '# X\n\n## Story\nfour scenes of plot\n\n## The intro (about 12 s)\n\nTwo scenes and three lines:\n\n1. **A**\n2. **B**\n';
  assert.deepEqual(stated(openingSection(good)), { scenes: 2, listed: 2, lines: 3, seconds: 12 });
  assert.deepEqual(compare(good, sc), []);                 // "four scenes" under Story is not the opening's
  const stale = good.replace('Two scenes and three lines', 'three scenes joined by dissolves and five lines')
    .replace('about 12 s', 'about 40 s');
  const bad = compare(stale, sc);
  assert.equal(bad.length, 3, bad.join('\n'));
  assert.ok(bad.some((m) => /says 3 scenes, setting\.intro_scenes has 2/.test(m)));
  assert.ok(bad.some((m) => /says 5 lines, the scenes have 3/.test(m)));
  assert.ok(bad.some((m) => /says about 40 s, the opening runs about/.test(m)));
  // the check itself: off unless opted in; reads design.md beside the file
  const dir = mkdtempSync(join(tmpdir(), 'design-opening-'));
  writeFileSync(join(dir, 'design.md'), stale);
  const file = join(dir, 'adventure.json');
  assert.deepEqual(check(sc, { file }), []);
  sc.metadata = { ...(sc.metadata || {}), lint: { design_opening: true } };
  const ws = check(sc, { file });
  assert.equal(ws.length, 1);
  assert.ok(ws[0].startsWith('design opening: design.md is out of step'), ws[0]);
  writeFileSync(join(dir, 'design.md'), good);
  assert.deepEqual(check(sc, { file }), []);
  assert.ok(compare('# X\n## Story\n', sc)[0].includes('no "## …" section'));
});

test('end cards: every variant read whole, a word said 3+ times flagged, the clock ladder pruned', async () => {
  const { check, cards, implications, repeats } = await import('../lint/end-cards.mjs');
  const F = (flag) => ({ type: 'flag_is', flag, value: 'true' });
  const NF = (flag) => ({ type: 'flag_not', flag, value: 'true' });
  const sc = clone(BASE);
  sc.metadata.title = 'The Light at Halfmoon Ledge';
  sc.character = { name: 'Amos Pell' };
  // two ship stages on the clock (stage 4 implies stage 3), and a win card with a part for each and a quiet one
  sc.events = [3, 4].map((n) => ({ id: `ship_${n}`, one_shot: true,
    trigger: { type: 'all_of', conditions: [{ type: 'time_after', seconds: n * 100 }, NF('lit')] },
    effects: [{ type: 'set_flag', flag: `ship_${n}`, value: 'true' }] }));
  const win = { type: 'game_over', result: 'win', title: 'Home', reason: "The schooner's lantern swung away.",
    epilogue: [{ when: [F('ship_4')], text: 'The schooner had been in the white water.' },
               { when: [F('ship_3'), NF('ship_4')], text: 'She came near.' },
               { when: [NF('ship_3')], text: 'Her crew never knew.' },
               { text: 'I wrote of a schooner that turned.' }] };
  sc.objects.find((o) => o.id === 'lamp').interactions.push({ verb: 'hand', when: [], then: [{ type: 'set_flag', flag: 'lit', value: 'true' }, win] });
  assert.deepEqual([...(implications(sc).get('ship_4') || [])], ['ship_3']);
  const wins = cards(sc).filter((c) => c.result === 'win');
  assert.equal(wins.length, 3, wins.map((c) => c.variant).join(' | '));   // stage 4 with the quiet part is pruned
  assert.ok(wins.some((c) => c.variant === 'ship_4' && c.text.endsWith('turned.')));
  const ws = check(sc);
  assert.equal(ws.length, 1, ws.join('\n'));
  assert.ok(ws[0].startsWith('end card: 1 word(s) said 3+ times on the win card "Home" (ship_4): "schooner" ×3'), ws[0]);
  // the hero's and the game's names never count; possessives and plurals fold
  assert.deepEqual(repeats("Amos, Amos, Amos. The light, the light's, the lights.", { skip: new Set(['amos', 'light']) }), []);
  assert.deepEqual(check({ ...sc, objects: [obj('lamp', [{ verb: 'hand', when: [], then: [{ type: 'game_over', result: 'lose', title: 'X',
    reason: "Amos, Amos, Amos. The light, the light's, the lights." }] }])], views: [{ id: 'hall', objects: ['lamp'] }], events: [] }), []);
  assert.deepEqual(repeats("A cat. The cat's dish. Two cats.", { skip: new Set() }), [['cat', 3]]);
  // metadata.lint: allow a word, set the count, or switch it off; implies prunes what the ladder can't see
  sc.metadata.lint = { end_cards: { allow: ['schooner'] } };
  assert.deepEqual(check(sc), []);
  sc.metadata.lint = { end_cards: { times: 2 } };
  assert.ok(check(sc).length >= 2);
  sc.metadata.lint = { end_cards: false };
  assert.deepEqual(check(sc), []);
  delete sc.events;
  assert.equal(cards(sc).filter((c) => c.result === 'win').length, 4);    // no ladder: the unreachable card is read too
  sc.metadata.lint = { end_cards: { implies: { ship_4: ['ship_3'] } } };
  assert.equal(cards(sc).filter((c) => c.result === 'win').length, 3);
  // the validator's lint runs it, and the accept class is "end-card"
  sc.metadata.lint = {};
  sc.events = clone(BASE.events || []);
  const { classify } = await import('../lint/accept.mjs');
  const w = lint(sc, {}).find((x) => x.startsWith('end card:'));
  assert.ok(w);
  assert.deepEqual(classify(w), { cls: 'end-card', count: 1 });
});

test('end cards: the --showcase checklist prints every variant as a by-eye row', async () => {
  const { checklist } = await import('../lint/showcase-checklist.mjs');
  const sc = clone(BASE);
  sc.objects.find((o) => o.id === 'lamp').interactions.push({ verb: 'hand', when: [], then: [
    { type: 'game_over', result: 'win', title: 'Done', reason: 'You win.', epilogue: [{ when: [{ type: 'has_item', item: 'cat' }], text: 'The cat came too.' }] },
    { type: 'game_over', result: 'lose', title: 'Splash', reason: 'You fell in.' }] });
  const rows = checklist(sc, { dir: tmpdir() }).filter((r) => /^End card/.test(r.item));
  assert.deepEqual(rows.map((r) => r.status), ['manual', 'manual', 'manual']);
  assert.ok(rows.some((r) => r.item === 'End card, read whole: Done (holding cat)' && r.detail === 'You win. The cat came too.'));
  assert.ok(rows.some((r) => r.item === 'End card, read whole: Done (no conditional part)' && r.detail === 'You win.'));
  assert.ok(rows.some((r) => r.item === 'End cards with no epilogue, read whole (1)' && r.detail === 'Splash: You fell in.'));
});

test('stage sprites together: two stages of one thing that can show at once', async () => {
  const { find, check } = await import('../lint/stage-sprites.mjs');
  const F = (flag) => ({ type: 'flag_is', flag }), NF = (flag) => ({ type: 'flag_not', flag });
  const spr = { frame_width: 15, frame_height: 12, scale: 2 };
  const s = {
    views: [{ id: 'room', objects: ['ship_1', 'ship_2', 'ship_away', 'lamp'] }],
    objects: [
      { id: 'ship_1', position: { x: 100, y: 100 }, sprite: spr, visible_when: [F('s1'), NF('lit')] },
      { id: 'ship_2', position: { x: 102, y: 104 }, sprite: spr, visible_when: [F('s2'), NF('lit')] },
      { id: 'ship_away', position: { x: 100, y: 100 }, sprite: spr, initially_visible: false },
      { id: 'lamp', position: { x: 500, y: 300 }, interactions: [{ verb: 'hand', when: [], then: [
        { type: 'show_object', object: 'ship_away' }, { type: 'set_flag', flag: 'lit', value: 'true' }] }] },
    ],
    events: [{ id: 'a', trigger: { type: 'time_after', seconds: 10 }, one_shot: true, effects: [{ type: 'set_flag', flag: 's1', value: 'true' }] },
             { id: 'b', trigger: { type: 'time_after', seconds: 20 }, one_shot: true, effects: [{ type: 'set_flag', flag: 's2', value: 'true' }] }],
  };
  // stage 1 has no flag_not for stage 2, and the payoff shows its ship before it sets `lit`
  assert.deepEqual(find(s).map((f) => `${f.a}+${f.b}`).sort(), ['ship_1+ship_2', 'ship_1+ship_away', 'ship_2+ship_away']);
  assert.match(check(s)[0], /^stage sprites together: in room/);
  s.objects[0].visible_when.push(NF('s2'));
  s.objects[3].interactions[0].then.reverse();      // lit first, then the turned ship
  assert.deepEqual(find(s), []);
  s.objects[0].visible_when.pop();
  s.metadata = { lint: { stage_sprites: { 'ship_1+ship_2': 'a wake trailing her' } } };
  assert.deepEqual(check(s), []);
});

test('pose-hands: a pose whose hands miss the thing it works is reported; opt-in', async () => {
  const poseHands = await import('../lint/pose-hands.mjs');
  const s = {
    setting: { pixel_art: { width: 480, height: 270 } },
    character: { scale: 2, frame_width: 10, frame_height: 20, sprite_sets: {
      wind: { file: 'w.png', frame_width: 10, frame_height: 20, scale: 2, columns: 2, rows: 1, directions: ['right'],
        anchors: { hands: [[[8, 5], [8, 15]]] } } } },
    objects: [{ id: 'crank', walk_to: { x: 100, y: 400, facing: 'right' },
      interactions: [{ verb: 'hand', then: [{ type: 'play_pose', steps: [{ sprite_set: 'wind', seconds: 1 }] }] }] }],
    metadata: { lint: {} },
  };
  assert.deepEqual(poseHands.check(s), [], 'off unless listed');
  // feet (100, 400): left edge at game x 45, feet at row 150; point (8, 5) lands at game (53.5, 135.5)
  const [x, y] = poseHands.placePoint(s, s.character.sprite_sets.wind, 0, [8, 5], [100, 400], false);
  assert.equal(x, 107); assert.ok(Math.abs(y - 361.33) < 0.01);
  s.metadata.lint.pose_hands = { wind: { target: [107, 361.3], within: 4 } };
  const w = poseHands.check(s);
  assert.equal(w.length, 1);
  assert.match(w[0], /pose hands: sprite set wind, played from crank .* on frame 1 \(/);
  // mirrored when played facing the other way: x from the frame's other side
  const [mx] = poseHands.placePoint(s, s.character.sprite_sets.wind, 0, [8, 5], [100, 400], true);
  assert.equal(mx, 93);
  s.objects[0].walk_to.facing = 'left';
  assert.equal(poseHands.check(s).length, 1, 'both frames miss when mirrored away from the target');
  assert.match(poseHands.check({ ...s, metadata: { lint: { pose_hands: { nope: { target: [0, 0] } } } } })[0], /doesn't have/);
});

test('move near: a run that ends on the hero, or a pose turned from what she acts on (opt-in)', async () => {
  const { check, find } = await import('../lint/move-near.mjs');
  const sc = clone(BASE);
  sc.character = { sprite_sets: { idle: { frame_width: 40, frame_height: 80, scale: 2 } } };
  sc.objects.push(obj('boat', [], { sprite: { file: 'b.png', frame_width: 100, frame_height: 45, scale: 2, pass_through: true } }));
  const fire = sc.objects[3];                                                                      // the lamp stands in for the fire
  fire.walk_to = { x: 360, y: 560, facing: 'right' };
  fire.position = { x: 420, y: 420 }; fire.size = { width: 200, height: 160 };
  const run = (end) => ({ type: 'move_object', object: 'boat', path: [[600, 300], end], seconds: 3, size: [0.2, 1.0] });
  fire.interactions.push({ verb: 'use_item', item: 'leaves', when: [], then: [run([420, 420])] });   // behind her head
  assert.deepEqual(find(sc), []);                                                                  // opt-in
  sc.metadata.lint = { move_near: true };
  assert.equal(find(sc).length, 1);
  assert.ok(/lamp use_item leaves: boat ends at \(420, 420\) over her at \(360, 560\)/.test(check(sc)[0]), check(sc)[0]);
  // she walks off to a mark first: the run ends clear of where she stands
  fire.interactions[1].then = [{ type: 'traverse', path: [[150, 560]], sprite_set: 'walk', from_here: true }, run([420, 420])];
  assert.deepEqual(find(sc), []);
  // a pose turned from what she acts on (the thing's box is to her right); a death's own staging is not counted
  fire.interactions[1].then = [{ type: 'play_pose', steps: [{ sprite_set: 'kneel', seconds: 1 }], facing: 'left' }];
  assert.ok(/lamp use_item leaves: play_pose faces left with the thing at x 520 the other way/.test(find(sc)[0]), find(sc)[0]);
  fire.interactions[1].then = [{ type: 'traverse', path: [[700, 500]], sprite_set: 'walk', facing: 'left',
    then: [{ type: 'play_pose', steps: [{ sprite_set: 'bitten', seconds: 2 }], facing: 'left', then: [{ type: 'game_over', reason: 'Bitten.' }] }] }];
  assert.deepEqual(find(sc), []);
  // a way out and an accepted one are skipped
  fire.interactions[1].then = [run([420, 420]), ...go('yard')];
  assert.deepEqual(find(sc), []);
  fire.interactions[1].then = [run([420, 420])];
  sc.metadata.lint = { move_near: { accept: { 'lamp use_item leaves': 'it docks behind her on purpose' } } };
  assert.deepEqual(find(sc), []);
});

test('stand over: a thing used twice under the hero at its own stand spot (the Marguerite\'s tin), opt-in', async () => {
  const { check, heroBox } = await import('../lint/stand-over.mjs');
  const use = (item, eff) => ({ verb: 'use_item', item, then: [eff, { type: 'message', text: 'Done.' }] });
  const sc = {
    metadata: { lint: { stand_over: true } },
    character: { frame_width: 58, frame_height: 95, scale: 2, sprite_sets: { idle: { file: 'i.png', frame_width: 58, frame_height: 95, scale: 2 } } },
    views: [{ id: 'boiler', walk_area: { floor: [[396, 322], [396, 328], [882, 328], [882, 322]] }, objects: ['tin', 'grating'] }],
    objects: [
      { id: 'tin', position: { x: 612, y: 326 }, sprite: { file: 't.png', frame_width: 10, frame_height: 10, scale: 2 },
        walk_to: { x: 570, y: 326, facing: 'right' },
        interactions: [use('knife', { type: 'set_state', object: 'tin', state: 'open' }), use('oilskin', { type: 'add_item', item: 'cyl' })] },
      // used once: the click is already made by the time he stands there
      { id: 'grating', position: { x: 440, y: 326 }, sprite: { file: 'g.png', frame_width: 10, frame_height: 10, scale: 2 },
        walk_to: { x: 440, y: 326 }, interactions: [use('crowbar', { type: 'set_state', object: 'grating', state: 'off' })] },
    ],
  };
  let ws = check(sc);
  assert.equal(ws.length, 1, ws.join('\n'));
  assert.match(ws[0], /^stand over: `tin` in boiler: at its stand spot \(570, 326\) the hero's click box covers 100% of it/);
  sc.objects[0].walk_to.x = 538;          // his frame (116 wide) ends at 596, short of the tin's left edge at 602
  assert.deepEqual(check(sc), []);
  sc.objects[0].walk_to.x = 570;
  sc.objects[0].position.y = 340;         // feet nearer than his: the tin is drawn over him
  assert.deepEqual(check(sc), []);
  sc.objects[0].position.y = 326;
  sc.metadata.lint.stand_over = { tin: 'the second use is from the ledge step' };
  assert.deepEqual(check(sc), []);
  delete sc.metadata.lint.stand_over;     // opt-in: off unless metadata.lint.stand_over is set
  assert.deepEqual(check(sc), []);
  // a set hitbox is his click box, mirrored facing left
  const b = heroBox(sc.character, { frame_width: 100, frame_height: 60, scale: 2, hitbox: { x: 0, y: 0, width: 40, height: 30 } }, 500, 600, 1, 'left');
  assert.deepEqual([b.x, b.w], [520, 80]);
});

test('reaction hidden: a tenant whose own reaction plays under the hero standing at its stand spot', async () => {
  const { check } = await import('../lint/stand-over.mjs');
  const sc = {
    metadata: { lint: { stand_over: true } },
    character: { frame_width: 58, frame_height: 95, scale: 2, sprite_sets: {
      idle: { file: 'i.png', frame_width: 58, frame_height: 95, scale: 2 },
      // prone afloat: the body is the top half of a wide frame
      float: { file: 'f.png', frame_width: 162, frame_height: 98, scale: 2, walk: 'swim', hitbox: { x: 2, y: 3, width: 106, height: 49 } } } },
    views: [{ id: 'bridge', walk_area: { floor: [[100, 300], [700, 300], [700, 700], [100, 700]] }, objects: ['crab'] }],
    objects: [{ id: 'crab', position: { x: 322, y: 338 }, sprite: { file: 'c.png', frame_width: 16, frame_height: 13, scale: 2 },
      walk_to: { x: 320, y: 610, facing: 'up' },
      interactions: [{ verb: 'hand', then: [{ type: 'play_animation', object: 'crab', frames: [0, 0] }, { type: 'message', text: 'Up go both claws.' }] }] }],
  };
  assert.deepEqual(check(sc), []);          // below the wheel: his body is clear of the crab
  sc.objects[0].walk_to = { x: 250, y: 450, facing: 'right' };   // afloat there her glove lies on it (as meant); standing he is beside it
  assert.deepEqual(check(sc), []);
  sc.objects[0].walk_to = { x: 320, y: 610, facing: 'up' };
  sc.objects[0].walk_to.y = 450;            // up level with it: the prone body lies over the crab
  const ws = check(sc);
  assert.equal(ws.length, 1, ws.join('\n'));
  assert.match(ws[0], /^reaction hidden: `crab` in bridge: its reaction plays under the hero, whose idle set at its stand spot \(320, 450\)/);
  sc.metadata.lint.stand_over = { crab: 'he climbs out from under her' };
  assert.deepEqual(check(sc), []);
});

test('pose before cue: a pose that ends before the sequence beat it stages plays its cue', async () => {
  const { find, firstShow, check } = await import('../lint/pose-before-cue.mjs');
  const clip = (v) => ({ 'audio/l.mp3': 7.4 }[v]);
  const said = { type: 'message', text: 'Tilt the mirror till the spot sits on him.', voice: 'audio/l.mp3' };
  const flash = { type: 'visual_cue', cue: 'flash', seconds: 0.6 };
  const seq = (b2) => ({ type: 'sequence', beats: [{ effects: [said] }, { ...b2, effects: [flash, { type: 'show_object', object: 'launch' }] }] });
  const pose = (secs, s) => ({ type: 'play_pose', steps: [{ object: 'aim', seconds: secs, effects: [s] }] });
  const sc = clone(BASE);
  // the flash waits for the 7.4 s line, the mirror is down at 2.6 s: reported (in a step's effects)
  sc.objects[0].interactions = [{ verb: 'hand', when: [], then: [pose(2.6, seq({ after_voice: true }))] }];
  const f = find(sc, {}, clip);
  assert.equal(f.length, 1);
  assert.deepEqual([f[0].where, f[0].at, f[0].beat], ['door_a.hand[0]', 7.4, 1]);
  // beside the pose, timed by a mark inside the line, and the pose held through it: fine
  sc.objects[0].interactions = [{ verb: 'hand', when: [], then: [pose(8.0, seq({ at_voice: 7.0 }))] }];
  assert.deepEqual(find(sc, {}, clip), []);
  sc.objects[0].interactions = [{ verb: 'hand', when: [], then: [{ type: 'play_pose', steps: [{ object: 'aim', seconds: 2 }] }, seq({ at_voice: 7.0 })] }];
  assert.equal(find(sc, {}, clip).length, 1);
  // a beat that only shows an object (the world answering after) is not the pose's cue
  const showOnly = { type: 'sequence', beats: [{ effects: [said] }, { after_voice: true, effects: [{ type: 'show_object', object: 'fish' }] }] };
  assert.equal(firstShow(showOnly, clip), null);
  // a beat that stages its own walk first (at any depth) ends the pose's claim
  const walked = { type: 'sequence', beats: [{ effects: [said] }, { after_voice: true, effects: [{ type: 'conditional_effect', when: [], then: [{ type: 'traverse', path: [[1, 1]], seconds: 1 }] }] }, { wait: 1, effects: [flash] }] };
  assert.equal(firstShow(walked, clip), null);
  // a line with no known length: no check; off by metadata
  assert.equal(firstShow(seq({ after_voice: true }), () => undefined), null);
  sc.metadata.lint = { pose_before_cue: false };
  assert.deepEqual(check(sc, { file: '/nonexistent/adventure.json' }), []);
});

test('deed facing: a chop facing away from the thing it acts on warns; facing it, under it or accepted passes', () => {
  const nest = (walkX, poseFacing, file, extra = {}) => ({
    objects: [
      { id: 'nest', position: { x: 600, y: 150 }, size: { width: 60, height: 100 }, walk_to: { x: walkX, y: 520 },
        interactions: [{ verb: 'use_item', item: 'machete', then: [{ type: 'play_pose', ...(poseFacing ? { facing: poseFacing } : {}),
          steps: [{ object: 'nest_chop', seconds: 1 }] }] }] },
      { id: 'nest_chop', position: { x: walkX, y: 520 }, sprite: { file } },
    ],
    ...extra,
  });
  const w = deedFacing.find(nest(560, null, 'sprites/nell_chop_up_l.png'));
  assert.equal(w.length, 1);
  assert.match(w[0], /^nest \(use_item machete\): nest_chop faces left, the thing is to her right/);
  assert.match(deedFacing.check(nest(560, null, 'sprites/nell_chop_up_l.png'))[0], /^deed facing away:/);
  assert.equal(deedFacing.find(nest(560, null, 'sprites/nell_chop_up_r.png')).length, 0);       // faces it
  assert.equal(deedFacing.find(nest(700, null, 'sprites/nell_chop_up_l.png')).length, 0);       // spot right of it
  assert.equal(deedFacing.find(nest(625, null, 'sprites/nell_chop_up_l.png')).length, 0);       // under it
  assert.equal(deedFacing.find(nest(560, 'right', 'sprites/nell_chop_up_l.png')).length, 0);    // the pose's facing
  assert.equal(deedFacing.find(nest(560, null, 'sprites/nell_chop_up_l.png',
    { metadata: { lint: { deed_facing: { nest: 'chops a root behind her' } } } })).length, 0);
});

test('walk through a sprite: a scripted walk, a walk to a death too, through or onto a sprite standing in the room warns (opt-in)', async () => {
  const wt = await import('../lint/walk-through.mjs');
  const room = (path, extra = {}) => ({
    metadata: { lint: { walk_through: true } },
    views: [{ id: 'river', objects: ['heap', 'snake'], walk_area: { floor: [[0, 400], [960, 400], [960, 720], [0, 720]] } }],
    objects: [
      { id: 'snake', position: { x: 684, y: 486 }, size: { width: 90, height: 40 }, sprite: { file: 'sprites/snake.png', frame_width: 45, frame_height: 12, scale: 2 } },
      { id: 'heap', position: { x: 420, y: 415 }, size: { width: 220, height: 170 }, walk_to: { x: 365, y: 555, facing: 'right' },
        interactions: [{ verb: 'hand', then: [{ type: 'traverse', path, sprite_set: 'walk', ...extra,
          then: [{ type: 'play_pose', instead_of: ['snake'], steps: [{ sprite_set: 'bitten', seconds: 1 }], then: [{ type: 'game_over', reason: 'Bitten.' }] }] }] }],
      },
    ],
  });
  // the round 24 bug: the walk to the death stopped on the snake (a walk to a death is not exempt)
  const onto = wt.find(room([[712, 491]], { from_here: true }));
  assert.equal(onto.length, 1);
  assert.match(onto[0], /^heap \[hand\]: ends on snake in river/);
  assert.match(wt.check(room([[712, 491]], { from_here: true }))[0], /^walk through a sprite: 1 scripted walk/);
  // a path through its foot and on past it
  assert.match(wt.find(room([[600, 484], [800, 484]]))[0], /walks through snake/);
  // in front of it (below its feet), behind it, or stopping short: fine
  assert.deepEqual(wt.find(room([[600, 520], [800, 520]])), []);
  assert.deepEqual(wt.find(room([[600, 440], [800, 440]])), []);
  assert.deepEqual(wt.find(room([[740, 507]], { from_here: true })), []);
  // another set (a climb, a slide) or along a line: staged on purpose
  assert.deepEqual(wt.find(room([[712, 491]], { sprite_set: 'slide' })), []);
  // hidden before the walk: not there
  const hid = room([[712, 491]]);
  hid.objects[1].interactions[0].then.unshift({ type: 'hide_object', object: 'snake' });
  assert.deepEqual(wt.find(hid), []);
  // accepted, or not opted in
  const acc = room([[712, 491]]); acc.metadata.lint.walk_through = { accept: { heap: 'why' } };
  assert.deepEqual(wt.find(acc), []);
  const off = room([[712, 491]]); off.metadata.lint = {};
  assert.deepEqual(wt.check(off), []);
});

test('walk through a sprite: an in_place walk from every start, and her figure across the thing the action is about (round 25)', async () => {
  const wt = await import('../lint/walk-through.mjs');
  const kneel = { type: 'play_pose', steps: [{ sprite_set: 'kneel', seconds: 1, effects: [{ type: 'play_animation', object: 'snake', frames: [11, 12] }] }] };
  const room = (then, inPlace = true) => ({
    metadata: { lint: { walk_through: true } },
    character: { sprite_sets: { idle: { frame_width: 45, frame_height: 89, scale: 2 } } },
    views: [{ id: 'river', objects: ['heap', 'snake', 'fruit'], character: { x: 220, y: 540, facing: 'right', sprite_set: 'idle' },
      walk_area: { floor: [[150, 480], [960, 480], [960, 700], [150, 700]] } },
    { id: 'passage', objects: ['door'] }],
    objects: [
      { id: 'snake', position: { x: 684, y: 486 }, sprite: { file: 'sprites/snake.png', frame_width: 45, frame_height: 22, scale: 2 } },
      { id: 'fruit', position: { x: 330, y: 476 }, sprite: { file: 'sprites/fruit.png', frame_width: 13, frame_height: 12, scale: 2 } },
      { id: 'heap', position: { x: 420, y: 415 }, size: { width: 220, height: 170 }, walk_to: { x: 900, y: 600, facing: 'left' },
        interactions: [{ verb: 'hand', ...(inPlace ? { in_place: true } : {}), then }] },
      { id: 'door', position: { x: 0, y: 0 }, size: { width: 10, height: 10 },
        interactions: [{ verb: 'move', then: [{ type: 'set_view', view: 'river', at: { x: 220, y: 540 } }] }] },
    ],
  });
  // Follow the Water before round 25: answered in place, a from_here walk to the coil's far side; from the heap's
  // stand spot it is clear, but from the river's way in her torso crosses the snake she is reaching for
  const old = [{ type: 'traverse', path: [[748, 517]], sprite_set: 'walk', from_here: true, then: [kneel] }];
  const f = wt.find(room(old));
  assert.equal(f.length, 1);
  assert.match(f[0], /^heap \[hand\]: her figure crosses snake in river from the arrival \(220, 540\)/);
  assert.deepEqual(wt.find(room(old, false)), []);           // not in place: she starts at the stand spot only
  // round 25: round in front of the heap to the coil's near side, kneeling short of it: clear from every start
  const fixed = [{ type: 'traverse', path: [[560, 652]], sprite_set: 'walk', from_here: true,
    then: [{ type: 'traverse', path: [[560, 652], [590, 628]], sprite_set: 'walk', then: [kneel] }] }];
  assert.deepEqual(wt.find(room(fixed)), []);
  // walking in front of something the action isn't about (a fruit on the way) is ordinary depth
  const past = [{ type: 'traverse', path: [[330, 560]], sprite_set: 'walk', from_here: true }];
  assert.deepEqual(wt.find(room(past)), []);
  const about = [{ type: 'traverse', path: [[330, 560]], sprite_set: 'walk', from_here: true }, { type: 'hide_object', object: 'fruit' }];
  assert.match(wt.find(room(about))[0], /crosses fruit/);
});

test('walk through a sprite: a detour to the stand spot before an action\'s own walk warns; in place passes (round 26)', async () => {
  const wt = await import('../lint/walk-through.mjs');
  const kneel = { type: 'play_pose', steps: [{ sprite_set: 'kneel', seconds: 1 }], then: [{ type: 'game_over', reason: 'Bitten.' }] };
  const round = [{ type: 'traverse', path: [[480, 656]], sprite_set: 'walk', from_here: true,
    then: [{ type: 'traverse', path: [[480, 656], [600, 598]], sprite_set: 'walk', then: [kneel] }] }];
  const room = (inPlace) => ({
    metadata: { lint: { walk_through: true } },
    character: { sprite_sets: { idle: { frame_width: 45, frame_height: 89, scale: 2 } } },
    views: [{ id: 'river', objects: ['heap', 'cane'], character: { x: 220, y: 540, facing: 'right', sprite_set: 'idle' },
      walk_area: { floor: [[150, 480], [960, 480], [960, 700], [150, 700]] } }],
    objects: [
      // the heap's stand spot is its far (left) end; the second try's walk ends at its right end
      { id: 'heap', position: { x: 420, y: 415 }, size: { width: 220, height: 170 }, walk_to: { x: 365, y: 555, facing: 'right' },
        interactions: [{ verb: 'hand', ...(inPlace ? { in_place: true } : {}), then: round }] },
      { id: 'cane', position: { x: 740, y: 30 }, size: { width: 220, height: 520 }, walk_to: { x: 676, y: 560, facing: 'right' },
        interactions: [{ verb: 'look', then: [{ type: 'message', text: 'Cane.' }] }] },
    ],
  });
  // Follow the Water before round 26: not in place, so from the cane she walked to the heap's left end first
  const f = wt.find(room(false));
  assert.equal(f.length, 1);
  assert.match(f[0], /^heap \[hand\]: detours from cane's stand spot to heap's stand spot \(365, 555\)/);
  // answered in place: SNAKE_ROUND walks her straight round from wherever she stands
  assert.deepEqual(wt.find(room(true)), []);
});

test('walk through a sprite: an in_place walk away to a waypoint and back warns; one walk on the floor passes (round 28)', async () => {
  const wt = await import('../lint/walk-through.mjs');
  const kneel = { type: 'play_pose', steps: [{ sprite_set: 'kneel', seconds: 1 }] };
  const vee = [{ type: 'traverse', path: [[480, 656]], sprite_set: 'walk', from_here: true,
    then: [{ type: 'traverse', path: [[480, 656], [600, 598]], sprite_set: 'walk', then: [kneel] }] }];
  const direct = [{ type: 'traverse', path: [[600, 598]], sprite_set: 'walk', from_here: true, then: [kneel] }];
  const room = (warn, bite) => ({
    metadata: { lint: { walk_through: true } },
    character: { sprite_sets: { idle: { frame_width: 45, frame_height: 89, scale: 2 } } },
    views: [{ id: 'river', objects: ['heap'], character: { x: 220, y: 540, facing: 'right', sprite_set: 'idle' },
      walk_area: { floor: [[150, 480], [960, 480], [960, 700], [150, 700]] } }],
    objects: [
      { id: 'heap', position: { x: 420, y: 415 }, size: { width: 220, height: 170 }, walk_to: { x: 365, y: 555, facing: 'right' },
        interactions: [
          // the first try warns and leaves her kneeling at the snake; the second, from there, walks again
          { verb: 'hand', in_place: true, when: [{ type: 'flag_not', flag: 'warned' }], then: [{ type: 'set_flag', flag: 'warned' }, ...warn] },
          { verb: 'hand', in_place: true, then: [...bite, { type: 'game_over', reason: 'Bitten.' }] }] },
    ],
  });
  // Follow the Water before round 28: from where the warning left her, down and left under the heap and back
  const f = wt.find(room(vee, vee));
  assert.equal(f.length, 1);
  assert.match(f[0], /^heap \[hand\]: walks away and back from where heap \[hand\] leaves her \(600, 598\): by \(480, 656\)/);
  // one from_here walk to the kneel: the floor's own path
  assert.deepEqual(wt.find(room(direct, direct)), []);
});

test('showcase walk-out row: the win follows a move, and a dip to black that fades back up before the card fails it', async () => {
  const { winFinale } = await import('../lint/showcase-checklist.mjs');
  const win = { type: 'game_over', result: 'win', title: 'Home' };
  const fade = (k) => ({ type: 'visual_cue', cue: 'fade_to_black', seconds: 1.2, hold: 3.0, ...k });
  const said = { type: 'message', text: 'Hold on!', voice: 'audio/voice/hold.mp3' };
  const ride = { type: 'move_object', object: 'launch', path: [[300, 450]], seconds: 3 };
  const seq = (...beats) => [{ type: 'sequence', beats }];
  // Follow the Water before round 24: the fade on the clock after the boatman's voiced line
  let r = winFinale([seq({ effects: [said, ride] }, { wait: 3.6, effects: [fade({ fade_back: 0.8 })] }, { wait: 1.5, effects: [win] })]);
  assert.equal(r.moves, true);
  assert.equal(r.fadeBack.length, 1);
  assert.match(r.fadeBack[0], /timed by the clock/);
  // after the line, and the card inside the black: fine
  r = winFinale([seq({ effects: [said, ride] }, { after_voice: true, wait: 1, effects: [fade({ fade_back: 0.8 })] }, { wait: 1.4, effects: [win] })]);
  assert.deepEqual({ moves: r.moves, fadeBack: r.fadeBack }, { moves: true, fadeBack: [] });
  // round 29: its line isn't lock_input, so the closing isn't a locked moment (a click on her is answered over it)
  assert.deepEqual(r.unlocked, ['"Hold on!…" (1 line(s))']);
  r = winFinale([seq({ effects: [{ ...said, lock_input: true }, ride] }, { after_voice: true, wait: 1, effects: [fade({ fade_back: 0.8 })] }, { wait: 1.4, effects: [win] })]);
  assert.deepEqual(r.unlocked, []);
  // a win with no closing sequence has no moment to lock
  assert.deepEqual(winFinale([[said, win]]).unlocked, []);
  // the card waits past the black: fails
  r = winFinale([seq({ effects: [ride] }, { after_voice: true, effects: [fade({ fade_back: 0.8 })] }, { wait: 5, effects: [win] })]);
  assert.match(r.fadeBack[0], /card's beat waits 5 s/);
  // no fade back: fine; a delay_then holding the win past the black: fails
  assert.deepEqual(winFinale([seq({ effects: [ride] }, { effects: [fade({ fade_back: 0 })] }, { wait: 9, effects: [win] })]).fadeBack, []);
  // round 30: the dip on the clock after the boatman's line, its wait outlasting his clip (measured): the card can't
  // find his line still being said; shorter than the clip, or unmeasured, it still fails
  const timed = seq({ effects: [{ ...said, lock_input: true }, ride] }, { wait: 6.2, effects: [fade({ fade_back: 0.8 })] }, { wait: 1.4, effects: [win] });
  assert.deepEqual(winFinale([timed], () => 4.1).fadeBack, []);
  assert.equal(winFinale([timed], () => 7.0).fadeBack.length, 1);
  assert.equal(winFinale([timed], () => null).fadeBack.length, 1);
  assert.equal(winFinale([timed]).fadeBack.length, 1);
  assert.equal(winFinale([[ride, fade({ fade_back: 1 }), { type: 'delay_then', seconds: 6, then: [win] }]]).fadeBack.length, 1);
  // nothing brought in before the win: moves false (a walk alone, or a run off, is not it)
  assert.equal(winFinale([[said, win]]).moves, false);
  assert.equal(winFinale([[{ type: 'traverse', path: [[1, 1]] }, win]]).moves, false);
  assert.equal(winFinale([[{ ...ride, hide_at_end: true }, win]]).moves, false);
});

test('stray-row: a band in a frame\'s top rows cut off from the figure warns; joined to it, or accepted, passes', async () => {
  const { createCanvas } = await import('canvas');
  const { mkdirSync } = await import('fs');
  const { check } = await import('../lint/stray-row.mjs');
  const dir = mkdtempSync(join(tmpdir(), 'stray-row-'));
  mkdirSync(join(dir, 'sprites'));
  const draw = (bar) => {
    const c = createCanvas(40, 40); const g = c.getContext('2d');
    g.fillStyle = '#c08040'; g.fillRect(6, 3, 8, 34); g.fillRect(26, 3, 8, 34);   // two frames, a figure each
    if (bar) { g.fillStyle = '#18141e'; g.fillRect(...bar); }
    writeFileSync(join(dir, 'sprites', 'walk.png'), c.toBuffer('image/png'));
  };
  const s = { character: { sprite_sets: { walk: { file: 'sprites/walk.png', frame_width: 20, frame_height: 40, columns: 2, rows: 1 } } } };
  const file = join(dir, 'adventure.json');
  writeFileSync(file, JSON.stringify(s));
  draw(null);
  assert.deepEqual(check(s, { file }), []);
  draw([24, 0, 13, 1]);                              // frame 1: a boot sole wrapped round to its top row (Follow the Water's round 28)
  assert.match(check(s, { file }).join('\n'), /stray row above the head: sprite set walk .* 0:1 \(rows 0-0, 13 px\)/);
  draw([27, 0, 2, 3]);                               // joined to the figure (a torch held up): no gap, no warning
  assert.deepEqual(check(s, { file }), []);
  draw([24, 0, 13, 1]);
  s.metadata = { lint: { stray_row: { walk: 'a halo, on purpose' } } };
  writeFileSync(file, JSON.stringify(s));
  assert.deepEqual(check(s, { file }), []);
});

test('key-blue: the key\'s own navy in a hero frame warns (an advisory class); her outline colour, a faint fringe, or accepted, passes (round 30)', async () => {
  const { createCanvas } = await import('canvas');
  const { mkdirSync } = await import('fs');
  const { check } = await import('../lint/key-blue.mjs');
  const A = await import('../lint/accept.mjs');
  const dir = mkdtempSync(join(tmpdir(), 'key-blue-'));
  mkdirSync(join(dir, 'sprites'));
  const draw = (cap, fill = '#000047') => {
    const c = createCanvas(40, 40); const g = c.getContext('2d');
    g.fillStyle = '#c08040'; g.fillRect(6, 3, 8, 34); g.fillRect(26, 3, 8, 34);
    if (cap) { g.fillStyle = fill; g.fillRect(...cap); }
    writeFileSync(join(dir, 'sprites', 'walk_torch.png'), c.toBuffer('image/png'));
  };
  const s = { character: { sprite_sets: { walk_torch: { file: 'sprites/walk_torch.png', frame_width: 20, frame_height: 40, columns: 2, rows: 1 } } } };
  const file = join(dir, 'adventure.json');
  writeFileSync(file, JSON.stringify(s));
  draw(null);
  assert.deepEqual(check(s, { file }), []);
  draw([27, 2, 5, 1]);                               // frame 1: a 5-cell cap of #000047 on her hair (Follow the Water's round 30)
  const w = check(s, { file });
  assert.match(w.join('\n'), /key blue in the hero: sprite set walk_torch .* 5 opaque pixel\(s\).* 0:1 \(5 px\)/);
  assert.equal(A.classify(w[0]).cls, 'key-blue-in-the-hero');
  assert.deepEqual(A.judge(w, {}).failures, []);    // advisory: a note under --strict until the games it names are looked at
  draw([27, 2, 5, 1], '#18141e');                    // her hair outline: no warning
  assert.deepEqual(check(s, { file }), []);
  draw([27, 2, 5, 1], 'rgba(0, 0, 71, 0.2)');        // a faint fringe nobody sees: no warning
  assert.deepEqual(check(s, { file }), []);
  draw([27, 2, 5, 1]);
  s.metadata = { lint: { key_blue: { walk_torch: 'a navy cap, on purpose' } } };
  writeFileSync(file, JSON.stringify(s));
  assert.deepEqual(check(s, { file }), []);
});

test('walk through a sprite: a deadly thing\'s warning or death at a far stand spot warns; in place passes (round 29)', async () => {
  const wt = await import('../lint/walk-through.mjs');
  const warnLine = { type: 'message', text: "I don't." };
  const stagedWarn = [{ type: 'traverse', path: [[600, 598]], sprite_set: 'walk', from_here: true,
    then: [{ type: 'set_flag', flag: 'warned' }, warnLine] }];
  const room = (warn, inPlace, walkTo = { x: 365, y: 555, facing: 'right' }) => ({
    metadata: { lint: { walk_through: true } },
    character: { sprite_sets: { idle: { frame_width: 45, frame_height: 89, scale: 2 } } },
    views: [{ id: 'river', objects: ['snake'], character: { x: 220, y: 540, facing: 'right', sprite_set: 'idle' },
      walk_area: { floor: [[150, 480], [960, 480], [960, 700], [150, 700]] } }],
    objects: [
      { id: 'snake', position: { x: 684, y: 486 }, size: { width: 70, height: 30 }, walk_to: walkTo,
        interactions: [
          { verb: 'look', then: [{ type: 'message', text: 'A snake.' }] },
          { verb: 'hand', ...(inPlace ? { in_place: true } : {}), when: [{ type: 'flag_not', flag: 'warned' }], then: warn },
          { verb: 'hand', in_place: true, when: [{ type: 'flag_is', flag: 'warned' }], then: stagedWarn.map((t) => ({ ...t, then: [{ type: 'game_over', result: 'lose', reason: 'Bitten.' }] })) }] },
    ],
  });
  // Follow the Water before round 29: the first Hand walked her to the heap's far stand spot to say "I don't"
  const f = wt.find(room([{ type: 'set_flag', flag: 'warned' }, warnLine], false));
  assert.equal(f.length, 1);
  assert.match(f[0], /^snake \[hand\]: its warning walks her to snake's stand spot \(365, 555\), \d+ units \([\d.]+ figure widths\) from it/);
  // staged where the snake is, in place (snake_warn_stage), or a stand spot beside it: no finding
  assert.deepEqual(wt.find(room(stagedWarn, true)), []);
  assert.deepEqual(wt.find(room([{ type: 'set_flag', flag: 'warned' }, warnLine], false, { x: 640, y: 540, facing: 'right' })), []);
});

test('pose mouth: a voiced hero line over a pose set with no mouth art (advisory unless opted in)', async () => {
  const { check } = await import('../lint/pose-mouth.mjs');
  const sc = clone(BASE);
  sc.character = { name: 'Amos', sprite_sets: { idle: { talk: 'talk' }, reach: {}, wind: { talk_overlay: { file: 'm.png' } } } };
  const line = { type: 'message', text: 'I open the little door.', voice: 'audio/voice/a.mp3' };
  sc.objects.find((o) => o.id === 'lamp').interactions.push(
    { verb: 'hand', when: [], then: [{ type: 'play_pose', steps: [{ sprite_set: 'reach', seconds: 2 }], ends_with_line: true }, line] },
    { verb: 'move', when: [], then: [{ type: 'play_pose', steps: [{ sprite_set: 'wind', seconds: 2 }] }, line] },
    { verb: 'talk', when: [], then: [{ type: 'play_pose', hide_player: false, steps: [{ object: 'cat_react', seconds: 2 }] }, line] });
  let w = check(sc);
  assert.equal(w.length, 1);
  assert.match(w[0], /^pose mouth advisory: the hero speaks over his pose "reach"/);
  sc.metadata.lint = { pose_mouth: true };
  w = check(sc);
  assert.match(w[0], /^pose mouth: /);
  sc.metadata.lint = { pose_mouth: { allow: ['reach'] } };
  assert.deepEqual(check(sc), []);
  // another speaker's line, or an unvoiced one, moves no hero mouth: no finding
  sc.metadata.lint = {};
  sc.objects.find((o) => o.id === 'lamp').interactions[1].then[1] = { type: 'message', text: 'Hm.', voice: 'x.mp3', speaker: 'Teo' };
  sc.objects.find((o) => o.id === 'lamp').interactions[2].then[1] = { type: 'message', text: 'Hm.' };
  sc.objects.find((o) => o.id === 'lamp').interactions[1].then[0].steps[0].sprite_set = 'reach';
  assert.equal(check(sc).length, 1);   // still only the ends_with_line pose on 'hand'
  // a line in a later step's own effects is said from that step on: a climb with no mouth before it is no finding,
  // a mouthless step after it is (Tilly's reach, said on the hold step, Dec 28 2026)
  const s2 = clone(BASE);
  s2.character = { name: 'Amos', sprite_sets: { reach: {}, hold: { talk_overlay: { file: 'm.png' } } } };
  const pose = { type: 'play_pose', steps: [{ sprite_set: 'reach', seconds: 1 }, { sprite_set: 'hold', seconds: 2, effects: [line] }] };
  s2.objects.find((o) => o.id === 'lamp').interactions.push({ verb: 'hand', when: [], then: [pose] });
  assert.deepEqual(check(s2), []);
  pose.steps.push({ sprite_set: 'reach', seconds: 1 });
  assert.equal(check(s2).length, 1);
});

test('climax hold: a win after staging no locked sequence holds (advisory unless opted in)', async () => {
  const { check, find } = await import('../lint/climax-hold.mjs');
  const win = { type: 'game_over', result: 'win', title: 'T', reason: 'R' };
  const sc = clone(BASE);
  const lamp = sc.objects.find((o) => o.id === 'lamp');
  lamp.interactions.push({ verb: 'hand', when: [], then: [{ type: 'play_pose', steps: [{ sprite_set: 'strike', seconds: 1 }], then: [win] }] });
  let w = check(sc);
  assert.equal(w.length, 1);
  assert.match(w[0], /^climax hold advisory: 1 win\(s\) .*lamp hand \(after a play_pose\)/);
  // inside a sequence marked lock_input: held
  lamp.interactions[1].then = [{ type: 'sequence', lock_input: true, beats: [{ effects: lamp.interactions[1].then }] }];
  assert.deepEqual(find(sc), []);
  // a sequence that says a lock_input line holds it too
  lamp.interactions[1].then = [{ type: 'sequence', beats: [{ effects: [{ type: 'message', text: 'Lit.', lock_input: true }] }, { wait: 1, effects: [win] }] }];
  assert.deepEqual(find(sc), []);
  // an immediate win (no staging) is never flagged; a later unlocked beat is
  lamp.interactions[1].then = [win];
  assert.deepEqual(find(sc), []);
  lamp.interactions[1].then = [{ type: 'sequence', beats: [{ effects: [] }, { wait: 2, effects: [win] }] }];
  sc.metadata.lint = { climax_hold: true };
  assert.match(check(sc)[0], /^climax hold: .*after a later sequence beat/);
});

test('climax hold: a delay_then chain written as one effect is walked, not a crash', async () => {
  const { find } = await import('../lint/climax-hold.mjs');
  const win = { type: 'game_over', result: 'win', title: 'T', reason: 'R' };
  const sc = clone(BASE);
  const lamp = sc.objects.find((o) => o.id === 'lamp');
  // The Harvest writes some chains as a single effect object, not a list (the lint crashed on it in CI)
  lamp.interactions.push({ verb: 'hand', when: [], then: [{ type: 'delay_then', seconds: 1, then: [], chain: { type: 'message', text: 'x' } }] });
  assert.deepEqual(find(sc), []);
  lamp.interactions[1].then[0].chain = win;
  assert.equal(find(sc).length, 1);
});

test('walk then shuffle: a reach walk that starts away from the stand spot', async () => {
  const { find, check } = await import('../lint/walk-shuffle.mjs');
  const reach = (x, y, extra = {}) => ({ type: 'traverse', from_here: true, path: [[x, y]], sprite_set: 'walk', ...extra });
  const s = { objects: [
    { id: 'ball', walk_to: { x: 694, y: 608 }, interactions: [{ verb: 'hand', then: [reach(764, 608)] }] },
    { id: 'tray', walk_to: { x: 760, y: 610 }, interactions: [{ verb: 'hand', then: [reach(764, 608)] }] },   // within 30
    { id: 'door', walk_to: { x: 700, y: 600 }, walk_to_variants: [{ when: [], walk_to: { x: 760, y: 630 } }],
      interactions: [{ verb: 'use_item', item: 'stamps', then: [{ type: 'conditional_effect', when: [], then: [reach(757, 634)] }] }] },
    { id: 'bunk', walk_to: { x: 350, y: 660 }, interactions: [
      { verb: 'use_item', item: 'spork', in_place: true, then: [reach(388, 714)] },            // straight there
      { verb: 'hand', then: [{ type: 'play_pose', then: [reach(300, 700)] }] },                // a step after the deed
      { verb: 'move', then: [reach(100, 600)] },                                               // a way out
      { verb: 'hand', then: [reach(100, 600, { then: [{ type: 'set_view', view: 'x' }] })] },  // walks out of the room
      { verb: 'hand', then: [reach(100, 600, { sprite_set: 'swim' })] }] },                    // a passage, not a reach
    { id: 'shelf', walk_to: false, interactions: [{ verb: 'hand', then: [reach(10, 10)] }] }] };
  assert.deepEqual(find(s).map((x) => [x.object, x.d]), [['ball', 70]]);
  assert.match(check(s)[0], /^walk then shuffle advisory: 1 /);
  s.metadata = { lint: { walk_shuffle: true } };
  assert.match(check(s)[0], /^walk then shuffle: 1 .*ball \(hand, 70 units\)/);
  s.metadata.lint.walk_shuffle = { ball: 'why' };
  assert.deepEqual(check(s), []);
});

test('state line with no state: a catch-all naming a state the thing may not be in', async () => {
  const { check, find } = await import('../lint/state-line.mjs');
  const st = (state) => ({ type: 'object_state', object: 'ring', state });
  const say = (text) => [{ type: 'message', text }];
  const s = { objects: [{ id: 'ring', initial_state: 'bare', interactions: [
    { verb: 'hand', when: [st('lit')], then: say('Warm.') },
    { verb: 'hand', when: [], then: say("It's laid. Now a spark.") },
    { verb: 'use_item', item: 'pot', when: [st('lit')], then: say('Boils.') },
    { verb: 'use_item', item: 'pot', when: [st('bare')], then: say('No fire.') },
    { verb: 'use_item', item: 'pot', when: [], then: say("It's laid, not lit. A spark first.") },   // reached only laid
    { verb: 'look', when: [], then: say("It's laid.") },                                            // no state sibling
  ] }], views: [{ id: 'v', objects: ['ring'] }],
    events: [{ id: 'e', trigger: [], then: [{ type: 'set_state', object: 'ring', state: 'laid' }, { type: 'set_state', object: 'ring', state: 'lit' }] }] };
  assert.deepEqual(find(s).map((f) => [f.key, f.missed]), [['ring hand', ['bare']]]);
  assert.match(check(s)[0], /^state line with no state: ring hand/);
  s.objects[0].interactions[1].when = [st('laid')];   // gated: passes
  assert.deepEqual(check(s), []);
  s.objects[0].interactions[1].when = [];
  s.metadata = { lint: { state_line: { 'ring hand': 'it is laid by the time anyone can reach it' } } };
  assert.deepEqual(check(s), []);
});

test('item promise: a thing that asks for an item it then refuses (the lane strip under the fallen tops)', () => {
  const s = clone(BASE);
  s.items = [{ id: 'machete', name: 'Machete' }, { id: 'tube_creek', name: 'Creek water' }];
  s.objects[3].interactions = [{ verb: 'hand', when: [], then: [{ type: 'message', text: "Tops across the lane. I'd have to cut my way through." }] },
    { verb: 'look', when: [], then: [{ type: 'message', text: 'Water finds the quick way down; I need the slow one.' }] }];
  let w = itemPromise.check(s);
  assert.equal(w.length, 1, w.join('\n'));
  assert.ok(/^item promise advisory: 1 thing.*\[hand\] "I'd have to cut my way through\." → machete/.test(w[0]), w[0]);
  assert.ok(ADVISORY.has(acceptClassify(w[0]).cls), acceptClassify(w[0]).cls);
  s.objects[3].interactions.push({ verb: 'use_item', item: 'machete', when: [], then: [{ type: 'message', text: 'Chop.' }] });
  assert.deepEqual(itemPromise.check(s), []);
});

test('pose-end: a pose whose last frame\'s feet end away from where he stands after it warns (advisory until opted in); at his feet, faded out, or accepted, passes (Tilly round 9)', async () => {
  const { createCanvas } = await import('canvas');
  const { mkdirSync } = await import('fs');
  const { check } = await import('../lint/pose-end.mjs');
  const A = await import('../lint/accept.mjs');
  const dir = mkdtempSync(join(tmpdir(), 'pose-end-'));
  mkdirSync(join(dir, 'sprites'));
  // two 40x40 frames; frame 1 (the last) a kneeling figure whose feet sit at x `fx` of the frame, on its bottom row
  const draw = (fx) => {
    const c = createCanvas(80, 40); const g = c.getContext('2d');
    g.fillStyle = '#c08040'; g.fillRect(16, 4, 8, 36); g.fillRect(40 + fx - 4, 20, 8, 20);
    writeFileSync(join(dir, 'sprites', 'kneel.png'), c.toBuffer('image/png'));
  };
  const pose = { id: 'kneel', position: { x: 400, y: 600 }, sprite: { file: 'sprites/kneel.png', frame_width: 40, frame_height: 40, columns: 2, frame_rate: 2, loop: false, scale: 3 } };
  const crack = { id: 'crack', walk_to: { x: 400, y: 600 }, interactions: [{ verb: 'hand', then: [{ type: 'play_pose', object: 'kneel', seconds: 1 }] }] };
  const s = { character: { sprite_sets: {} }, views: [{ id: 'attic', objects: ['crack', 'kneel'] }], objects: [crack, pose] };
  const file = join(dir, 'adventure.json');
  writeFileSync(file, JSON.stringify(s));
  draw(20);                                          // the feet at the frame's centre: where she stands
  assert.deepEqual(check(s, { file }), []);
  draw(36);                                          // 16 frame px right, x3: 48 units off
  let w = check(s, { file });
  assert.match(w.join('\n'), /^pose end advisory: 1 pose\(s\) .* kneel \(crack, hand, in attic\) ends with its feet at \(448, 600\), 48 units from crack's walk_to/);
  assert.equal(A.classify(w[0]).cls, 'pose-end-advisory');
  assert.ok(A.ADVISORY.has('pose-end-advisory'));
  s.metadata = { lint: { pose_end: true } };
  w = check(s, { file });
  assert.equal(A.classify(w[0]).cls, 'pose-end');
  // walked to the pose's feet first (the pose in a from_here traverse's then): it ends where she stands
  crack.interactions[0].then = [{ type: 'traverse', path: [[448, 600]], from_here: true, then: [{ type: 'play_pose', object: 'kneel', seconds: 1 }] }];
  assert.deepEqual(check(s, { file }), []);
  crack.interactions[0].then = [{ type: 'play_pose', object: 'kneel', seconds: 1 }];
  pose.sprite.fade_out = 0.25;                       // a fade, one figure at a time: by design
  assert.deepEqual(check(s, { file }), []);
  delete pose.sprite.fade_out;
  s.metadata = { lint: { pose_end: { kneel: 'why' } } };
  assert.deepEqual(check(s, { file }), []);
});
