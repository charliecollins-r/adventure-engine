// tools/playthrough/audio_facts.py: every voice clip a line can play is found, however deep its effect sits (the
// panel's round 12: clips played from a sequence beat inside a traverse's `then`, a start_hiding chain and a
// conditional were listed as "not used by any line").
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'child_process';
import { join, dirname } from 'path';
import { mkdtempSync } from 'fs';
import { tmpdir } from 'os';
import { fileURLToPath } from 'url';

const HERE = join(dirname(fileURLToPath(import.meta.url)), '..', 'playthrough');

test('audio facts: clips inside beats, branches, traverse.then, start_hiding, epilogue parts and meters are all used', () => {
  const say = (text, voice) => ({ type: 'message', text, voice });
  const scn = {
    setting: { sounds: {} },
    views: [{ id: 'cell', on_enter: [] }],
    patrols: [{ id: 'round', warn_voice: 'audio/voice/warn.mp3', warning: 'Boots.' }],
    meters: [{ id: 'air', on_empty: [{ type: 'sequence', beats: [{ effects: [say('Breathe!', 'audio/voice/pump.mp3')] }] }] }],
    objects: [{ id: 'gate', interactions: [{ verb: 'hand', then: [
      { type: 'traverse', path: [[0, 0], [1, 1]], then: [{ type: 'delay_then', seconds: 1, effects: [
        { type: 'sequence', beats: [{ effects: [say('First.', 'audio/voice/beat_1.mp3')] }, { effects: [
          { type: 'conditional_effect', when: [], then: [say('Then.', 'audio/voice/branch_then.mp3')], else: [
            { type: 'start_hiding', object: 'bunk', then: [say('Else.', 'audio/voice/branch_else.mp3')] }] }] }] },
        { type: 'game_over', reason: 'Free.', voice: 'audio/voice/win.mp3', epilogue: [{ text: 'Abel won.', voice: 'audio/voice/abel.mp3' }] }] }] },
      say('Plain, no clip.'),
      { type: 'random_message', messages: ['One.', 'Two.', 'Three.'], voices: ['audio/voice/r1.mp3', null] },
    ] }] }],
  };
  const py = `import json, sys; sys.path.insert(0, ${JSON.stringify(HERE)}); import audio_facts
where, voices, unvoiced = audio_facts.collect(json.loads(sys.stdin.read()))
print(json.dumps({"voices": sorted(voices), "unvoiced": [t for _, t in unvoiced]}))`;
  const r = spawnSync('python3', ['-c', py], { input: JSON.stringify(scn), encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  const out = JSON.parse(r.stdout);
  assert.deepEqual(out.voices, ['abel', 'beat_1', 'branch_else', 'branch_then', 'pump', 'r1', 'warn', 'win'].map((n) => `audio/voice/${n}.mp3`));
  assert.deepEqual(out.unvoiced, ['Plain, no clip.', 'Two.', 'Three.']);   // a random line with no clip of its own
});

test('audio facts: catch-all fallbacks count, recorded ({text, voice}) or not, at every level', () => {
  const scn = {
    setting: { sounds: {}, fallbacks: { use_item: [{ text: "That won't help there.", voice: 'audio/voice/fb_1.mp3' }, 'Plain catch-all.'], look: "Nothing there." } },
    views: [{ id: 'hold', fallbacks: { hand: { text: 'Bolted down.', voice: 'audio/voice/fb_2.mp3' } } }],
    objects: [{ id: 'teo', interactions: [], fallbacks: { use_item: { text: "Keep it, Ida." } } }],
    items: [{ id: 'spoon', fallback: { text: 'It just flashes.', voice: 'audio/voice/fb_3.mp3' } }],
  };
  const py = `import json, sys; sys.path.insert(0, ${JSON.stringify(HERE)}); import audio_facts
where, voices, unvoiced = audio_facts.collect(json.loads(sys.stdin.read()))
print(json.dumps({"voices": sorted(voices), "unvoiced": sorted(t for _, t in unvoiced)}))`;
  const r = spawnSync('python3', ['-c', py], { input: JSON.stringify(scn), encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  const out = JSON.parse(r.stdout);
  assert.deepEqual(out.voices, ['fb_1', 'fb_2', 'fb_3'].map((n) => `audio/voice/${n}.mp3`));
  assert.deepEqual(out.unvoiced, ["Keep it, Ida.", 'Nothing there.', 'Plain catch-all.']);
});

test('audio facts: a room\'s own footsteps (walk_area and its variant floors) are listed with the room named', () => {
  const scn = {
    setting: { sounds: {} },
    character: { footsteps: { sounds: ['audio/steps/wood_1.mp3'], volume: 0.35 } },
    views: [
      { id: 'room' },
      { id: 'gallery', walk_area: { polygon: [], footsteps: { sounds: ['audio/steps/grate_1.mp3', 'audio/steps/grate_2.mp3'], volume: 0.35 } } },
      { id: 'deck', walk_area: { polygon: [], footsteps: false },
        walk_area_variants: [{ when: [], walk_area: { polygon: [], footsteps: { sounds: ['audio/steps/plank_1.mp3'] } } }] },
    ],
  };
  const py = `import json, sys; sys.path.insert(0, ${JSON.stringify(HERE)}); import audio_facts
where, voices, unvoiced = audio_facts.collect(json.loads(sys.stdin.read()))
print(json.dumps(where))`;
  const r = spawnSync('python3', ['-c', py], { input: JSON.stringify(scn), encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  const where = JSON.parse(r.stdout);
  assert.deepEqual(where['audio/steps/wood_1.mp3'], ['footstep (volume 0.35)']);
  assert.deepEqual(where['audio/steps/grate_2.mp3'], ['footstep in gallery (volume 0.35)']);
  assert.deepEqual(where['audio/steps/plank_1.mp3'], ['footstep in deck (variant floor) (volume 1)']);   // footsteps: false lists nothing
  assert.equal(Object.keys(where).length, 4);
});

test('script dump facts: the sentences that place or count the same item sit side by side', () => {
  const py = `import json, sys; sys.path.insert(0, ${JSON.stringify(HERE)}); import script_dump
s = {"items": [{"id": "tag", "name": "Specimen Tag"}, {"id": "jar", "name": "Jar"}]}
rows = [("line", "a.hand", "", "I snap the tag free. On the back, seven marks in a ring."),
        ("line", "tag.look", "", "Four characters on the back. On the front, a ring of seven marks."),
        ("line", "b.look", "", "A plain jar."), ("hint", "hall", "", "The tag is useful.")]
print(json.dumps(script_dump.facts(s, rows)))`;
  const r = spawnSync('python3', ['-c', py], { encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  const out = JSON.parse(r.stdout);
  assert.equal(out.length, 1);                                  // the jar has no fact sentence; the tag has three
  assert.equal(out[0][0], 'Specimen Tag');
  assert.deepEqual(out[0][1].map((x) => x[1]), ['On the back, seven marks in a ring.', 'Four characters on the back.', 'On the front, a ring of seven marks.']);   // the pickup's second sentence counts: its line names the tag
});

test('audio facts: footstep sets (the character\'s, each floor\'s and variant floor\'s) and their loudness as heard', () => {
  const scn = {
    character: { footsteps: { sounds: ['audio/steps/wood_1.mp3', 'audio/steps/wood_2.mp3'], volume: 0.35 } },
    views: [
      { id: 'room' },
      { id: 'lamp_room', walk_area: { footsteps: { sounds: ['audio/steps/plate_1.mp3'], volume: 0.5 } } },
      { id: 'deck', walk_area: { footsteps: false }, walk_area_variants: [{ when: [], walk_area: { footsteps: { sounds: ['audio/steps/plank_1.mp3'] } } }] },
    ],
  };
  const py = `import json, sys; sys.path.insert(0, ${JSON.stringify(HERE)}); import audio_facts
sets = audio_facts.footstep_sets(json.loads(sys.stdin.read()))
print(json.dumps({"sets": sets, "heard": round(audio_facts.heard([-24.0, -26.0, float("-inf")], 0.5), 2),
                  "none": [audio_facts.heard([], 0.5), audio_facts.heard([-24.0], 0)]}))`;
  const r = spawnSync('python3', ['-c', py], { input: JSON.stringify(scn), encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  const out = JSON.parse(r.stdout);
  assert.deepEqual(out.sets, [
    ['the character (floors without their own)', ['audio/steps/wood_1.mp3', 'audio/steps/wood_2.mp3'], 0.35],
    ['lamp_room', ['audio/steps/plate_1.mp3'], 0.5],
    ['deck (variant floor 1)', ['audio/steps/plank_1.mp3'], 1],
  ]);
  assert.equal(out.heard, -31.02);            // mean -25 (the silent reading left out) + 20 log10 0.5
  assert.deepEqual(out.none, [null, null]);
});

test('audio facts: a 0.2 s footstep is measured looped, never "too short"', (t) => {
  if (spawnSync('ffmpeg', ['-version']).status !== 0) return t.skip('no ffmpeg');
  const dir = mkdtempSync(join(tmpdir(), 'facts-'));
  const clip = join(dir, 'step.mp3');
  const ff = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'sine=frequency=300:duration=0.2', '-ac', '1', clip]);
  assert.equal(ff.status, 0, String(ff.stderr));
  const py = `import json, sys; sys.path.insert(0, ${JSON.stringify(HERE)}); import audio_facts
secs, lufs, looped, peak = audio_facts.measure(${JSON.stringify(clip)})
print(json.dumps({"secs": secs, "lufs": lufs, "looped": looped}))`;
  const r = spawnSync('python3', ['-c', py], { encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  const out = JSON.parse(r.stdout);
  assert.ok(out.secs < 0.4, `a short clip (${out.secs} s)`);
  assert.equal(out.looped, true);
  assert.ok(Number.isFinite(out.lufs) && out.lufs > -40 && out.lufs < 0, `a real loudness, not -inf (${out.lufs})`);
});

test('audio facts and script dump take an adventure.json path, a folder or an id; nothing climbs out of adventures/', () => {
  const py = `import json, sys, os; sys.path.insert(0, ${JSON.stringify(HERE)}); import _scn
root = _scn.ROOT
f = os.path.join(root, 'adventures', 'tilly-and-the-attic-door', 'adventure.json')
by_id, by_path, by_dir = _scn.locate('tilly-and-the-attic-door'), _scn.locate(f), _scn.locate(os.path.dirname(f) + os.sep)
bad = []
for arg in ('..', '.', 'no-such-adventure', 'missing/adventure.json'):
    try: _scn.locate(arg); bad.append(arg + ': found')
    except SystemExit as e: bad.append(str(e))
print(json.dumps({"same": by_id == by_path == by_dir, "file": by_id[1] == f, "title": _scn.load(f)[2], "bad": bad}))`;
  const r = spawnSync('python3', ['-c', py], { encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  const out = JSON.parse(r.stdout);
  assert.equal(out.same, true);
  assert.equal(out.file, true);
  assert.equal(out.title, 'Tilly and the Attic Door');
  assert.deepEqual(out.bad, ["not an adventure id or path: '..'", "not an adventure id or path: '.'",
    'no adventure at adventures/no-such-adventure/adventure.json', 'no adventure at missing/adventure.json']);
});

test('audio facts: setting.music_variants are listed with the music they play', () => {
  const scn = { setting: { sounds: {}, music: 'audio/room.mp3', music_variants: [{ when: [], music: 'audio/finale.mp3' }, { when: [], music: null }] }, views: [] };
  const py = `import json, sys; sys.path.insert(0, ${JSON.stringify(HERE)}); import audio_facts
where, voices, unvoiced = audio_facts.collect(json.loads(sys.stdin.read()))
print(json.dumps(where))`;
  const r = spawnSync('python3', ['-c', py], { input: JSON.stringify(scn), encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  const where = JSON.parse(r.stdout);
  assert.deepEqual(where['audio/finale.mp3'], ['music variant 1 (while its condition holds)']);
  assert.equal(Object.keys(where).length, 2);   // a variant with music null (silence) names no file
});

test('audio facts: a clip used only by setting.item_tip.voice is used; an unvoiced tip is a silent line', () => {
  const run = (tip) => {
    const py = `import json, sys; sys.path.insert(0, ${JSON.stringify(HERE)}); import audio_facts
where, voices, unvoiced = audio_facts.collect(json.loads(sys.stdin.read()))
print(json.dumps({"voices": voices, "unvoiced": unvoiced}))`;
    const r = spawnSync('python3', ['-c', py], { input: JSON.stringify({ setting: { sounds: {}, item_tip: tip }, views: [] }), encoding: 'utf8' });
    assert.equal(r.status, 0, r.stderr);
    return JSON.parse(r.stdout);
  };
  const voiced = run({ text: 'My things are on the right.', voice: 'audio/voice/nell_tip.mp3' });
  assert.deepEqual(voiced.voices, { 'audio/voice/nell_tip.mp3': ['setting.item_tip', 'My things are on the right.'] });
  assert.deepEqual(run('Click an item, then a thing.').unvoiced, [['setting.item_tip', 'Click an item, then a thing.']]);
  assert.deepEqual(run(true), { voices: {}, unvoiced: [] });
});
