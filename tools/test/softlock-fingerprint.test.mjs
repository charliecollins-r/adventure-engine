#!/usr/bin/env node
/**
 * Tests for the soft-lock proof's logic fingerprint (tools/softlock-fingerprint.mjs, read by softlock-search.mjs
 * --cache and --cache-status): what can't change a move keeps it (lines, positions, look-only things, presentation),
 * what the search reads changes it (conditions, items, flags, nested deeds, references).
 *
 *   node --test tools/test/softlock-fingerprint.test.mjs
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'fs';
import { createHash } from 'crypto';
import { logicFingerprint, inertObjects, LEGACY_TOOLS, legacyLogicFingerprint, legacyEffectsForm } from '../softlock-fingerprint.mjs';
import { adventure, run, obj, door, pickup, has, flagIs, setFlag, addItem, hide, go, msg, win, tmpFile } from './softlock-search-fixtures.mjs';

const pose = (then = [], steps = [{ sprite_set: 'kneel', seconds: 1 }]) => ({ type: 'play_pose', steps, then });
// hall: a key opens the study; study: a lever (knelt to) opens the vault; vault: the chest wins
const game = (tweak = () => {}) => {
  const sc = adventure({
    views: [{ id: 'hall', objects: ['key', 'study_door'] }, { id: 'study', objects: ['lever', 'vault_door', 'hall_door'] }, { id: 'vault', objects: ['chest', 'study_back'] }],
    items: ['brass_key'],
    objects: [
      pickup('key', 'brass_key'),
      door('study_door', 'study', [has('brass_key')]),
      obj('lever', [{ verb: 'look', then: [msg('A lever.')] }, { verb: 'hand', then: [pose([setFlag('lever'), msg('Clunk.')])] }]),
      door('vault_door', 'vault', [flagIs('lever')]),
      door('hall_door', 'hall'),
      obj('chest', [{ verb: 'hand', then: [win] }]),
      door('study_back', 'study'),
    ],
    devSkip: [{ label: 'Skip: key', effects: [addItem('brass_key'), hide('key'), go('hall')] }],
  });
  sc.character = { sprite_sets: { kneel: { sheet: 'sprites/kneel.png', frame_width: 10, frame_height: 10, columns: 2, loop: false } } };
  tweak(sc);
  return sc;
};
const fp = (tweak) => logicFingerprint(game(tweak));
const BASE = fp();
const find = (sc, id) => sc.objects.find((o) => o.id === id);

test('a reworded line, a new voice, a moved hotspot and a new walk_to keep the fingerprint', () => {
  assert.equal(fp((sc) => { find(sc, 'lever').interactions[1].then[0].then[1].text = 'It goes down with a CLUNK.'; }), BASE);
  assert.equal(fp((sc) => { find(sc, 'lever').interactions[0].then[0].voice = 'audio/voice/lever.mp3'; }), BASE);
  assert.equal(fp((sc) => { find(sc, 'key').position = { x: 300, y: 200 }; find(sc, 'key').size = { width: 9, height: 9 }; }), BASE);
  assert.equal(fp((sc) => { find(sc, 'chest').walk_to = { x: 400, y: 600 }; find(sc, 'chest').sprite = { sheet: 'sprites/chest.png', frame_width: 20 }; }), BASE);
  assert.equal(fp((sc) => { sc.views[0].hints = [{ when: [], text: 'Try the key.' }]; }), BASE, 'hints are read only by --hint-trail');
});

test('a look-only object, or one that only talks, poses and animates itself, keeps the fingerprint', () => {
  const mirror = obj('mirror_right', [{ verb: 'look', when: [], then: [msg('A gilt mirror.')] }]);
  assert.equal(fp((sc) => { sc.objects.push(mirror); sc.views[1].objects.push('mirror_right'); }), BASE);
  const crab = obj('crab', [
    { verb: 'look', then: [msg('A crab.'), { type: 'play_sound', sound: 'click' }] },
    { verb: 'hand', then: [{ type: 'play_animation', object: 'crab', frames: [1, 2] }, { type: 'hide_object', object: 'crab' }, { type: 'camera_zoom', zoom: 2 }] },
    { verb: 'talk', then: [{ type: 'sequence', beats: [{ effects: [msg('Click.')] }, { effects: [{ type: 'visual_cue', cue: 'shake' }] }] }] },
  ]);
  crab.leave = { to: [900, 600] };
  assert.equal(fp((sc) => { sc.objects.push(crab); sc.views[2].objects.push('crab'); }), BASE);
  assert.deepEqual([...inertObjects(game((sc) => { sc.objects.push(crab); }))], ['crab']);
});

test('a new presentation-only interaction on a thing that counts keeps the fingerprint only where first match allows', () => {
  // a Talk on the lever that only speaks: nothing before it answers Talk, so it shadows nothing
  assert.equal(fp((sc) => { find(sc, 'lever').interactions.push({ verb: 'talk', then: [msg('Levers don\'t talk.'), pose()] }); }), BASE);
  // the same line put FIRST for Hand shadows the deed: that is logic
  assert.notEqual(fp((sc) => { find(sc, 'lever').interactions.unshift({ verb: 'hand', then: [msg('Not yet.')] }); }), BASE);
  // a Look in front of the lever's own Look: both only speak, so it changes nothing
  assert.equal(fp((sc) => { find(sc, 'lever').interactions.splice(1, 0, { verb: 'look', when: [flagIs('lever')], then: [msg('Down now.')] }); }), BASE);
  // but a Hand line that keeps Hand from falling back to a legacy take counts, wherever the take is listed
  const taken = (more) => fp((sc) => { find(sc, 'chest').interactions.unshift({ verb: 'take', then: [addItem('brass_key')] }); more?.(sc); });
  assert.notEqual(taken((sc) => { find(sc, 'chest').interactions = [find(sc, 'chest').interactions[0], { verb: 'hand', then: [msg('Heavy.')] }]; }),
    taken((sc) => { find(sc, 'chest').interactions = [find(sc, 'chest').interactions[0]]; }));
  // and an in_place line keeps its place (it decides whether he gets up)
  assert.notEqual(fp((sc) => { find(sc, 'lever').interactions.push({ verb: 'talk', in_place: true, then: [msg('Hm.')] }); }), BASE);
});

test('a changed condition, add_item or set_flag changes the fingerprint, nested in a pose too', () => {
  assert.notEqual(fp((sc) => { find(sc, 'vault_door').interactions[0].when = [flagIs('lever', 'down')]; }), BASE);
  assert.notEqual(fp((sc) => { find(sc, 'chest').interactions.unshift({ verb: 'look', then: [addItem('brass_key')] }); }), BASE);
  assert.notEqual(fp((sc) => { find(sc, 'lever').interactions[1].then[0].then[0] = setFlag('lever', 'down'); }), BASE, 'a set_flag in a pose\'s then');
  assert.notEqual(fp((sc) => { find(sc, 'lever').interactions[0].then.push(pose([setFlag('looked')])); }), BASE, 'a look that now sets a flag inside a pose');
  assert.notEqual(fp((sc) => { find(sc, 'lever').interactions[0].then.push({ type: 'play_pose', steps: [{ sprite_set: 'kneel', seconds: 1, effects: [addItem('brass_key')] }] }); }), BASE, 'a step\'s effects');
  assert.notEqual(fp((sc) => { find(sc, 'lever').interactions[0].then.push({ type: 'delay_then', seconds: 2, effects: [setFlag('later')] }); }), BASE);
  assert.notEqual(fp((sc) => { find(sc, 'lever').interactions[0].then.push({ type: 'add_score', points: 1 }); }), BASE, 'add_score counts (when in doubt, include)');
});

test('an object stops being inert once anything that counts names it', () => {
  const mirror = obj('mirror', [{ verb: 'look', then: [msg('A mirror.')] }]);
  const withMirror = (more) => fp((sc) => { sc.objects.push(structuredClone(mirror)); sc.views[1].objects.push('mirror'); more?.(sc); });
  assert.equal(withMirror(), BASE);
  assert.notEqual(withMirror((sc) => { find(sc, 'chest').interactions[0].when = [{ type: 'object_visible', object: 'mirror' }]; }), BASE, 'read by a condition');
  assert.notEqual(withMirror((sc) => { find(sc, 'mirror').interactions.push({ verb: 'hand', then: [setFlag('vain')] }); }), BASE, 'a deed of its own');
  assert.notEqual(withMirror((sc) => { find(sc, 'mirror').hiding_spot = true; }), BASE, 'a key a plain hotspot doesn\'t have');
  assert.notEqual(withMirror((sc) => { find(sc, 'mirror').interactions[0].then.push({ type: 'set_state', object: 'chest', state: 'open' }); }), BASE);
});

test('in a game with floor zones, positions and walk_to count', () => {
  const zoned = (tweak) => fp((sc) => { sc.views[1].walk_area = { polygon: [[0, 0], [960, 0], [960, 720]], zones: [{ flag: 'near', value: 'true', region: [[0, 0], [100, 0], [100, 100]] }] }; tweak?.(sc); });
  const Z = zoned();
  assert.notEqual(Z, BASE);
  assert.notEqual(zoned((sc) => { find(sc, 'lever').walk_to = { x: 50, y: 50 }; }), Z);
  assert.equal(zoned((sc) => { find(sc, 'lever').interactions[0].then[0].text = 'Reworded.'; }), Z);
  // a Hand on anything walks him to its stand spot there, so even a look-only thing counts
  assert.notEqual(zoned((sc) => { sc.objects.push(obj('mirror', [{ verb: 'look', then: [msg('A mirror.')] }])); sc.views[1].objects.push('mirror'); }), Z);
});

test('--cache-status: the Marguerite case: a look-only object added keeps a proven segment proven', () => {
  const cache = tmpFile('cache.json');
  const a = run(game(), '--milestones', '--cache', cache);
  assert.equal(a.code, 0, a.out + a.err);
  const mirrored = game((sc) => { sc.objects.push(obj('mirror_right', [{ verb: 'look', then: [msg('A gilt mirror.')] }])); sc.views[1].objects.push('mirror_right'); });
  const ok = run(mirrored, '--milestones', '--cache', cache, '--cache-status');
  assert.match(ok.out, /^proof status: 2 of 2 segments proven/m, ok.out + ok.err);
  const deed = game((sc) => { find(sc, 'chest').interactions[0].when = [has('brass_key')]; });
  const stale = run(deed, '--milestones', '--cache', cache, '--cache-status');
  assert.match(stale.out, /STALE \(logic changed since its last pass\)/);
});

test('--cache-status: a proof recorded under the previous fingerprint (a run still going when it changed) still counts', () => {
  const cache = tmpFile('cache.json');
  const sc = game();
  assert.equal(run(sc, '--milestones', '--cache', cache).code, 0);
  // rewrite each entry as the previous tool wrote it: the old logic form, the old shortcut forms, the old tool hash
  const disk = JSON.parse(readFileSync(cache, 'utf8'));
  const sha = (x) => createHash('sha256').update(x).digest('hex').slice(0, 16);
  const skip = (e) => `skip:${legacyEffectsForm(e)}`;
  const out = {};
  for (const c of Object.values(disk.segments)) {
    const parts = { ...c.parts, logic: legacyLogicFingerprint(sc), tool: [...LEGACY_TOOLS][0],
      start: c.parts.start === 'start' ? 'start' : legacyEffectsForm(sc.setting.dev_skip[0].effects), goal: c.parts.goal.startsWith('skip:') ? skip(sc.setting.dev_skip[0].effects) : c.parts.goal };
    out[sha(JSON.stringify(parts))] = { ...c, parts };
  }
  writeFileSync(cache, JSON.stringify({ ...disk, segments: out }));
  assert.match(run(sc, '--milestones', '--cache', cache, '--cache-status').out, /^proof status: 2 of 2 segments proven/m);
  // but not once the logic changed since
  assert.match(run(game((x) => { find(x, 'chest').interactions[0].when = [has('brass_key')]; }), '--milestones', '--cache', cache, '--cache-status').out, /0 of 2 segments proven/);
});
