// tools/playthrough/audio_facts.py: every voice clip a line can play is found, however deep its effect sits (the
// panel's round 12: clips played from a sequence beat inside a traverse's `then`, a start_hiding chain and a
// conditional were listed as "not used by any line").
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'child_process';
import { join, dirname } from 'path';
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
