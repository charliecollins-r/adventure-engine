// tools/new-scenario.mjs: a fresh scaffold is a good start. The plain one validates clean with its placeholder room;
// the showcase one passes the showcase bar with only the card's hover loop failing (it is filmed from the finished
// game), so an agent starting from it isn't handed a checklist of the scaffold's own gaps. (~30 s: it draws the
// stand-in art and sound.)
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, existsSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const run = (args) => execFileSync('node', args, { cwd: root, encoding: 'utf8', stdio: 'pipe', maxBuffer: 1 << 26 });

test('new-scenario: the plain scaffold validates with no errors, a placeholder room, a locale and no author', () => {
  const out = mkdtempSync(join(tmpdir(), 'scaf-plain-'));
  run(['tools/new-scenario.mjs', 'scaf-plain', '--title', 'Scaf Plain', '--out-dir', out]);
  const dir = join(out, 'scaf-plain');
  const s = JSON.parse(readFileSync(join(dir, 'scenario.json'), 'utf8'));
  assert.equal(s.metadata.author, undefined);
  assert.equal(s.metadata.lint.locale, 'en-US');
  assert.ok(existsSync(join(dir, s.views[0].background_file)), 'the placeholder room picture is written');
  assert.match(run(['tools/validate-scenario.mjs', join(dir, 'scenario.json')]), /^0 error\(s\)/m);
});

test('new-scenario --template showcase: only the hover loop fails the showcase checklist', { timeout: 180000 }, () => {
  const out = mkdtempSync(join(tmpdir(), 'scaf-show-'));
  run(['tools/new-scenario.mjs', 'scaf-show', '--title', 'Scaf Show', '--template', 'showcase', '--out-dir', out]);
  const report = run(['tools/validate-scenario.mjs', join(out, 'scaf-show', 'scenario.json'), '--showcase']);
  assert.match(report, /^0 error\(s\)/m, report.slice(-2000));
  const fails = [...report.matchAll(/checklist: \d+ item\(s\) fail: (.*)/g)].map((m) => m[1]);
  assert.deepEqual(fails, ['A hover loop for the card'], report.slice(-2000));
});
