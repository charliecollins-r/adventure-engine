// tools/new-adventure.mjs: a fresh scaffold is a good start. The plain one validates clean with its placeholder room;
// the showcase one is the house style (480x270 pixel art, a narrated opening, the hero talking to camera, a staged
// death, secrets, a password) and passes the showcase bar with only the card's hover loop failing (it is filmed from
// the finished game), so an agent starting from it isn't handed a checklist of the scaffold's own gaps. Neither
// touches the Play page's manifest unless --register asks. (~60 s: it draws the stand-in art and sound.)
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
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
  writeFileSync(join(out, 'manifest.json'), '[]\n');
  run(['tools/new-adventure.mjs', 'scaf-plain', '--title', 'Scaf Plain', '--out-dir', out]);
  assert.deepEqual(JSON.parse(readFileSync(join(out, 'manifest.json'), 'utf8')), [], 'no menu entry without --register');
  const dir = join(out, 'scaf-plain');
  const s = JSON.parse(readFileSync(join(dir, 'adventure.json'), 'utf8'));
  assert.equal(s.metadata.author, undefined);
  assert.equal(s.metadata.lint.locale, 'en-US');
  assert.ok(s.views[0].background_file && existsSync(join(dir, s.views[0].background_file)),
    `the placeholder room picture is written\n${log.slice(-3000)}`);
  assert.match(run(['tools/validate-adventure.mjs', join(dir, 'adventure.json')]), /^0 error\(s\)/m);
  assert.match(readFileSync(join(dir, 'design.md'), 'utf8'), /## Deaths\n\nNone yet\. Every death needs a warning/);
  run(['tools/new-adventure.mjs', 'scaf-young', '--title', 'Scaf Young', '--audience', 'young', '--out-dir', out]);
  assert.match(readFileSync(join(out, 'scaf-young', 'design.md'), 'utf8'), /## Deaths\n\nNone, ever: this is a gentle game/);
  run(['tools/new-adventure.mjs', 'scaf-listed', '--out-dir', out, '--register']);
  assert.deepEqual(JSON.parse(readFileSync(join(out, 'manifest.json'), 'utf8')), ['scaf-listed'], '--register adds it');
});

test('new-adventure --template showcase: the house style, and only the hover loop (filmed last) fails the showcase checklist', { timeout: 240000 }, () => {
  log = '';
  const out = mkdtempSync(join(tmpdir(), 'scaf-show-'));
  writeFileSync(join(out, 'manifest.json'), '[]\n');
  run(['tools/new-adventure.mjs', 'scaf-show', '--title', 'Scaf Show', '--template', 'showcase', '--out-dir', out]);
  assert.deepEqual(JSON.parse(readFileSync(join(out, 'manifest.json'), 'utf8')), [], 'no menu entry without --register');
  const file = join(out, 'scaf-show', 'adventure.json');
  const report = run(['tools/validate-adventure.mjs', file, '--showcase']);
  assert.match(report, /^0 error\(s\)/m, report.slice(-2000));
  const fails = [...report.matchAll(/checklist: \d+ item\(s\) fail: (.*)/g)].map((m) => m[1]);
  assert.deepEqual(fails, ['A hover loop for the card'], `${log.slice(-4000)}\n${report.slice(-1500)}`);
  assert.match(report, /\[pass\] A narrated animated opening/);
  // what the template is meant to show a builder
  const sc = JSON.parse(readFileSync(file, 'utf8'));
  assert.deepEqual(sc.setting.pixel_art, { width: 480, height: 270 });
  assert.equal(sc.setting.sprite_grain, undefined, 'no paper grain in a pixel-art game');
  assert.ok(sc.views.length >= 4, 'four screens at least');
  assert.ok(sc.setting.intro_scenes.length >= 2 && sc.setting.intro_scenes.at(-1).transition === 'cut');
  assert.equal(sc.character.lip_sync, 'always');
  assert.equal(sc.character.talk_facing, 'camera');
  assert.equal(sc.setting.hover_names, true);
  assert.ok(sc.setting.secrets.length >= 3 && sc.setting.passwords.length >= 1);
  assert.equal(sc.metadata.made_prompt, undefined, 'no prompt on the card');
  assert.equal(sc.metadata.made_by, undefined, 'no maker line on the card');
  assert.doesNotMatch(JSON.stringify(sc.setting.fallbacks), /\{(object|item|a|b)\}/i);
  const win = JSON.stringify(sc).match(/\{"type":"game_over","result":"win"[^]*?"voice_parts":true\}/);
  assert.ok(win && /"epilogue":\[\{"text"/.test(win[0]) && /"narrator":true/.test(win[0]),
    'the win card has epilogue parts, the narrator\'s last word and voice_parts');
  // nothing is spent before the concept is approved: the caps start at 0, and the narrator is David
  const caps = JSON.parse(readFileSync(join(out, 'scaf-show', 'scripts', 'caps.json'), 'utf8'));
  assert.equal(caps.pictures_usd, 0);
  assert.equal(caps.voice_credits, 0);
  const rb = JSON.parse(readFileSync(join(out, 'scaf-show', 'scripts', 'runbook.json'), 'utf8'));
  assert.equal(rb.steps.find((st) => st.id === 'narrator_voice').voice_id, 'ppLqTilh7rH7fbUVlXsf');
  // pixel art in whole game pixels, and the route wins in the real engine
  const px = spawnSync('python3', ['tools/check-pixel-art.py', file], { cwd: root, encoding: 'utf8' });
  assert.equal(px.status, 0, px.stdout + px.stderr);
  assert.match(run(['tools/playthrough/route-check.mjs', file]), /wins/);
  // every script it wrote compiles (a JS template's "\n" once became a real newline inside a Python string)
  const scripts = join(out, 'scaf-show', 'scripts');
  const pys = readdirSync(scripts).filter((f) => f.endsWith('.py')).map((f) => join(scripts, f));
  const c = spawnSync('python3', ['-m', 'py_compile', ...pys], { encoding: 'utf8' });
  assert.equal(c.status, 0, c.stderr);
});
