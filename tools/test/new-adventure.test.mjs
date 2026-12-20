// tools/new-adventure.mjs: a fresh scaffold is a good start. The plain one validates clean with its placeholder room;
// the showcase one passes the showcase bar with only the card's hover loop failing (it is filmed from the finished
// game), so an agent starting from it isn't handed a checklist of the scaffold's own gaps. (~30 s: it draws the
// stand-in art and sound.)
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, existsSync, readFileSync, readdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
// stdout is returned; stderr is kept in `log`, so a scaffold step that fails on one machine (a missing tool, a
// different ffmpeg or ImageMagick) says why in the assertion message instead of failing later on a missing file
let log = '';
const run = (args) => {
  const r = spawnSync('node', args, { cwd: root, encoding: 'utf8', maxBuffer: 1 << 26 });
  log += `$ node ${args.join(' ')}\n${r.stderr}`;
  if (r.status !== 0) throw new Error(`node ${args.join(' ')} exited ${r.status}\n${r.stderr}${r.stdout.slice(-2000)}`);
  return r.stdout;
};

test('new-adventure: the plain scaffold validates with no errors, a placeholder room, a locale and no author', () => {
  log = '';
  const out = mkdtempSync(join(tmpdir(), 'scaf-plain-'));
  run(['tools/new-adventure.mjs', 'scaf-plain', '--title', 'Scaf Plain', '--out-dir', out]);
  const dir = join(out, 'scaf-plain');
  const s = JSON.parse(readFileSync(join(dir, 'adventure.json'), 'utf8'));
  assert.equal(s.metadata.author, undefined);
  assert.equal(s.metadata.lint.locale, 'en-US');
  assert.ok(s.views[0].background_file && existsSync(join(dir, s.views[0].background_file)),
    `the placeholder room picture is written\n${log.slice(-3000)}`);
  assert.match(run(['tools/validate-adventure.mjs', join(dir, 'adventure.json')]), /^0 error\(s\)/m);
  assert.match(readFileSync(join(dir, 'design.md'), 'utf8'), /## Deaths\n\nNone yet\. Every death needs a warning/);
  run(['tools/new-adventure.mjs', 'scaf-young', '--title', 'Scaf Young', '--audience', 'young', '--out-dir', out]);
  assert.match(readFileSync(join(out, 'scaf-young', 'design.md'), 'utf8'), /## Deaths\n\nNone, ever: this game is for young players/);
});

test('new-adventure --template showcase: only the hover loop and the opening (the builder\'s to make) fail the showcase checklist', { timeout: 180000 }, () => {
  log = '';
  const out = mkdtempSync(join(tmpdir(), 'scaf-show-'));
  run(['tools/new-adventure.mjs', 'scaf-show', '--title', 'Scaf Show', '--template', 'showcase', '--out-dir', out]);
  const report = run(['tools/validate-adventure.mjs', join(out, 'scaf-show', 'adventure.json'), '--showcase']);
  assert.match(report, /^0 error\(s\)/m, report.slice(-2000));
  const fails = [...report.matchAll(/checklist: \d+ item\(s\) fail: (.*)/g)].map((m) => m[1]);
  // the opening is the builder's (its story, its pictures): since round 11 a missing one fails --strict
  assert.deepEqual(fails, ['A narrated animated opening; A hover loop for the card'], `${log.slice(-4000)}\n${report.slice(-1500)}`);
  // what the template is meant to show a builder: catch-alls that can be recorded, paper grain, a win card that
  // remembers how it was played and is said in turn
  const sc = JSON.parse(readFileSync(join(out, 'scaf-show', 'adventure.json'), 'utf8'));
  assert.doesNotMatch(JSON.stringify(sc.setting.fallbacks), /\{(object|item|a|b)\}/i);
  assert.ok(sc.setting.sprite_grain > 0);
  const win = JSON.stringify(sc).match(/\{"type":"game_over","result":"win"[^]*?"voice_parts":true\}/);
  assert.ok(win && /"epilogue":\[\{"text"/.test(win[0]), 'the win card has epilogue parts and voice_parts');
  // every script it wrote compiles (a JS template's "\n" once became a real newline inside a Python string)
  const scripts = join(out, 'scaf-show', 'scripts');
  const pys = readdirSync(scripts).filter((f) => f.endsWith('.py')).map((f) => join(scripts, f));
  const c = spawnSync('python3', ['-m', 'py_compile', ...pys], { encoding: 'utf8' });
  assert.equal(c.status, 0, c.stderr);
});
