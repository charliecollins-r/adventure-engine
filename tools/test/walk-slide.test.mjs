// walk slide: the footfall against the drawn stride, odd walk columns. Run: node --test tools/test/walk-slide.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, writeFileSync } from 'fs';
import { tmpdir } from 'os';
import { join } from 'path';
import { check, walkSets } from '../lint/walk-slide.mjs';

const hero = (walk, extra = {}) => ({ character: { walk_speed: 130, scale: 0.39, sprite_sets: { idle: { file: 'sprites/idle.png', columns: 4, rows: 1 }, walk: { file: 'sprites/walk.png', columns: 6, rows: 1, directions: ['right'], ...walk } }, ...extra } });

test('walk slide: a declared stride the footfall matches is quiet; one far off names the frame_rate that fits', () => {
  assert.deepEqual(check(hero({ frame_rate: 7.5, walk_stride: 51.5 })), []);          // Tilly: 130 × 3 / 7.5 = 52
  const w = check(hero({ frame_rate: 12, walk_stride: 51.5 }));                       // 32.5 a step: legs run
  assert.equal(w.length, 1);
  assert.match(w[0], /walk slide: character\.sprite_sets\.walk moves 32\.5 units a step .* 37% off, the planted foot skates backwards .*; frame_rate 7\.6 keeps it planted/);
  assert.match(check(hero({ frame_rate: 4, walk_stride: 51.5 }))[0], /skids forwards/);
  // the fit would run the legs past 3.35 steps a second: pace wins, ask for longer strides
  assert.match(check(hero({ frame_rate: 10, walk_stride: 20 }))[0], /pace wins, so ask for longer strides .*frame_rate 10/);
  // no stride declared: nothing to compare; an up-only set is not judged on the stride
  assert.deepEqual(check(hero({ frame_rate: 12 })), []);
  assert.deepEqual(check(hero({ frame_rate: 12, walk_stride: 51.5, directions: ['up'] })), []);
});

test('walk slide: odd walk columns warn; sets named by `walk` count; sidecars give the stride', () => {
  assert.match(check(hero({ frame_rate: 7, columns: 5 }))[0], /5 columns; footsteps play every columns\/2 frames/);
  const s = hero({ frame_rate: 7 });
  s.character.sprite_sets.eva = { file: 'e.png', columns: 2, rows: 1, walk: 'drift' };
  s.character.sprite_sets.drift = { file: 'e.png', columns: 3, rows: 1, frame_rate: 1 };
  assert.deepEqual(walkSets(s.character).map(([k]) => k).sort(), ['drift', 'walk']);
  assert.ok(check(s).some((w) => /sprite_sets\.drift has 3 columns/.test(w)));
  // sprites/hero.json (the real sheets) and the stand-in's sprites/standin/hero.json
  const dir = mkdtempSync(join(tmpdir(), 'walk-slide-'));
  mkdirSync(join(dir, 'sprites', 'standin'), { recursive: true });
  writeFileSync(join(dir, 'sprites', 'hero.json'), JSON.stringify({ sets: { walk: { file: 'sprites/walk.png', stride_px: 132 } } }));
  const file = join(dir, 'adventure.json');
  assert.deepEqual(check(hero({ frame_rate: 7.5 }), { file }), []);
  assert.match(check(hero({ frame_rate: 12 }), { file })[0], /sprites\/hero\.json stride_px 132 × scale 0\.39/);
  writeFileSync(join(dir, 'sprites', 'standin', 'hero.json'), JSON.stringify({ files: { walk: 'hero_walk.png' }, stride_px: 60 }));
  assert.match(check(hero({ file: 'sprites/standin/hero_walk.png', frame_rate: 12 }), { file })[0], /standin\/hero\.json stride_px 60/);
});
