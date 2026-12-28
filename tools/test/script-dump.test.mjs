// tools/playthrough/script_dump.py: the ending is in the dump (its reason and every epilogue part), and lines inside
// effects that carry others (play_pose, traverse, start_hiding then) are walked. Runs on Tilly, which ends in a staged win.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');

test('script_dump: the win, its epilogue parts and nested then lines are listed', () => {
  const out = join(mkdtempSync(join(tmpdir(), 'dump-')), 'dump.md');
  execFileSync('python3', [join(root, 'tools/playthrough/script_dump.py'), 'tilly-and-the-attic-door', out], { stdio: 'pipe' });
  const md = readFileSync(out, 'utf8');
  const win = md.match(/^\| win \| (\d+) \|/m);
  assert.ok(win && Number(win[1]) > 0, 'the kinds table counts the win');
  assert.match(md, /\[win\][^\n]*\[epilogue\]/, 'epilogue parts are listed as win rows');
  assert.match(md, /\[play_pose then\]/, 'lines in a pose\'s then are walked');
});

test('script_dump: an adventure.json path reads the same as its id (the validator\'s argument works here too)', () => {
  const dir = mkdtempSync(join(tmpdir(), 'dump-'));
  const byId = join(dir, 'id.md'), byPath = join(dir, 'path.md');
  execFileSync('python3', [join(root, 'tools/playthrough/script_dump.py'), 'tilly-and-the-attic-door', byId], { stdio: 'pipe' });
  execFileSync('python3', [join(root, 'tools/playthrough/script_dump.py'), join(root, 'adventures/tilly-and-the-attic-door/adventure.json'), byPath], { stdio: 'pipe' });
  assert.equal(readFileSync(byPath, 'utf8'), readFileSync(byId, 'utf8'));
});

test('script_dump and audio_facts refuse to write their report over an adventure.json (a wrapper given the shared arguments)', () => {
  const dir = mkdtempSync(join(tmpdir(), 'dump-'));
  const target = join(dir, 'adventure.json');
  writeFileSync(target, '{"keep": true}\n');
  for (const tool of ['tools/playthrough/script_dump.py', 'tools/playthrough/audio_facts.py']) {
    assert.throws(() => execFileSync('python3', [join(root, tool), 'tilly-and-the-attic-door', target], { stdio: 'pipe' }));
    assert.equal(readFileSync(target, 'utf8'), '{"keep": true}\n', `${tool} left the file alone`);
  }
  // Tilly's own wrapper adds the id itself: the shared tools' two arguments make its report path the adventure.json
  const wrapper = join(root, 'adventures/tilly-and-the-attic-door/scripts/playthrough/script_dump.py');
  const game = join(root, 'adventures/tilly-and-the-attic-door/adventure.json');
  const before = readFileSync(game, 'utf8');
  assert.throws(() => execFileSync('python3', [wrapper, 'tilly-and-the-attic-door', game], { stdio: 'pipe' }));
  assert.equal(readFileSync(game, 'utf8'), before, 'the wrapper left the game alone');
});
