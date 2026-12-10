// tools/playthrough/audio_facts.py: every voice clip a line can play is found, however deep its effect sits (the
// panel's round 12: clips played from a sequence beat inside a traverse's `then`, a start_hiding chain and a
// conditional were listed as "not used by any line").
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'child_process';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';

const HERE = join(dirname(fileURLToPath(import.meta.url)), '..', 'playthrough');

test('audio facts: clips inside beats, branches, traverse.then, start_hiding and epilogue parts are all used', () => {
  const say = (text, voice) => ({ type: 'message', text, voice });
  const scn = {
    setting: { sounds: {} },
    views: [{ id: 'cell', on_enter: [] }],
    patrols: [{ id: 'round', warn_voice: 'audio/voice/warn.mp3', warning: 'Boots.' }],
    objects: [{ id: 'gate', interactions: [{ verb: 'hand', then: [
      { type: 'traverse', path: [[0, 0], [1, 1]], then: [{ type: 'delay_then', seconds: 1, effects: [
        { type: 'sequence', beats: [{ effects: [say('First.', 'audio/voice/beat_1.mp3')] }, { effects: [
          { type: 'conditional_effect', when: [], then: [say('Then.', 'audio/voice/branch_then.mp3')], else: [
            { type: 'start_hiding', object: 'bunk', then: [say('Else.', 'audio/voice/branch_else.mp3')] }] }] }] },
        { type: 'game_over', reason: 'Free.', voice: 'audio/voice/win.mp3', epilogue: [{ text: 'Abel won.', voice: 'audio/voice/abel.mp3' }] }] }] },
      say('Plain, no clip.'),
    ] }] }],
  };
  const py = `import json, sys; sys.path.insert(0, ${JSON.stringify(HERE)}); import audio_facts
where, voices, unvoiced = audio_facts.collect(json.loads(sys.stdin.read()))
print(json.dumps({"voices": sorted(voices), "unvoiced": [t for _, t in unvoiced]}))`;
  const r = spawnSync('python3', ['-c', py], { input: JSON.stringify(scn), encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  const out = JSON.parse(r.stdout);
  assert.deepEqual(out.voices, ['abel', 'beat_1', 'branch_else', 'branch_then', 'warn', 'win'].map((n) => `audio/voice/${n}.mp3`));
  assert.deepEqual(out.unvoiced, ['Plain, no clip.']);
});
