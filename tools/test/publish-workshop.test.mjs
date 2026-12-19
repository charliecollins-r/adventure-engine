// tools/publish-workshop.mjs: the gates (validator, proof, pack, the app's own folder check) refuse before Steam is
// touched; a dry run sends nothing; an upload sends only the staged package (plus proof.json) with the right title,
// tags, visibility and preview, records the new item, updates it the next time, and says when Valve's Workshop
// agreement is still to be accepted. Steam, the validator, the search and the packer are fakes here.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, readdirSync, existsSync, rmSync, statSync } from 'node:fs';
import { join, dirname, relative } from 'node:path';
import { tmpdir } from 'node:os';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { publish, parseArgs, workshopTags, itemText, unzipPackage } from '../publish-workshop.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const { zipSync } = createRequire(import.meta.url)(join(ROOT, 'client', 'node_modules', 'fflate'));
const SAMPLE = JSON.parse(readFileSync(join(ROOT, '.claude/skills/adventure-builder/examples/snowbound-observatory/adventure.json'), 'utf8'));
const PNG = Buffer.from('89504e470d0a1a0a0000000d4948445200000001000000010806000000', 'hex');

/** An adventure folder in a temp dir (with tags and a cover), and the package files the fake packer zips. */
function fixture(edit = {}) {
  const dir = mkdtempSync(join(tmpdir(), 'publish-test-'));
  const s = structuredClone(SAMPLE);
  s.metadata.id = 'snowbound-test';
  s.metadata.tags = ['theme: mountain, observatory', 'feature: keypad', 'Mystery', 'mystery', 'style: a tag far longer than twenty-four characters', 5];
  s.metadata.cover = 'covers/cover.png';
  s.metadata.version = '1.2';
  Object.assign(s, edit.adventure || {});
  writeFileSync(join(dir, 'adventure.json'), JSON.stringify(s));
  const files = { 'snowbound-test/adventure.json': Buffer.from(JSON.stringify(s)), 'snowbound-test/covers/cover.png': PNG, ...(edit.extra || {}) };
  return { dir, files };
}

/**
 * A fake run(): the validator answers `validator` (exit), the search writes `summary`, the packer zips `files`.
 * It records every call.
 */
function fakeRun({ validator = 0, summary, files, packExit = 0 }) {
  const calls = [];
  const run = (cmd, args) => {
    const tool = args.find((a) => a.endsWith('.mjs')) || cmd;
    calls.push(tool.split(/[\\/]/).pop());
    if (tool.endsWith('validate-adventure.mjs')) return { status: validator, out: validator ? 'ERROR: something' : 'ok' };
    if (tool.endsWith('softlock-search.mjs')) {
      const out = args[args.indexOf('--summary-json') + 1];
      if (summary) writeFileSync(out, JSON.stringify(summary));
      return { status: summary && !summary.fail ? 0 : 1, out: '' };
    }
    if (tool.endsWith('pack-adventure.mjs')) {
      if (packExit) return { status: packExit, out: 'pack failed' };
      writeFileSync(args[args.indexOf('--out') + 1], zipSync(Object.fromEntries(Object.entries(files).map(([k, v]) => [k, new Uint8Array(v)]))));
      return { status: 0, out: '' };
    }
    return { status: 1, out: 'not faked' };
  };
  return { run, calls };
}

const GOOD = { states: 412, exhaustive: true, capped: false, locked: 0, canWin: true, timedOut: false };

/** A fake steamworks.js: createItem / updateItemWithCallback, recording what was sent and what the content held. */
function fakeSteam({ agreement = false, fail = null } = {}) {
  const f = { inits: [], created: 0, updates: [] };
  f.steamworks = {
    init: (appId) => {
      f.inits.push(appId);
      return {
        workshop: {
          createItem: async () => { f.created++; return { itemId: 777000111n, needsToAcceptAgreement: agreement }; },
          updateItemWithCallback: (id, details, appId, ok, err, progress) => {
            const listing = [];
            const walk = (d) => { for (const e of readdirSync(d, { withFileTypes: true })) { const p = join(d, e.name); if (e.isDirectory()) walk(p); else listing.push(relative(details.contentPath, p).split('\\').join('/')); } };
            walk(details.contentPath);
            f.updates.push({ id, details, appId, listing: listing.sort(), preview: details.previewPath && existsSync(details.previewPath) ? statSync(details.previewPath).size : null });
            progress({ status: 3, progress: 50n, total: 100n });
            if (fail) err(new Error(fail)); else ok({ itemId: id, needsToAcceptAgreement: false });
          },
        },
      };
    },
  };
  return f;
}

const quiet = () => { const lines = []; return { log: (m) => lines.push(String(m)), lines }; };

test('arguments', () => {
  assert.equal(parseArgs(['adventures/x']).visibility, null);
  assert.equal(parseArgs(['adventures/x', '--visibility', 'unlisted', '--item', '123']).item, '123');
  for (const bad of [[], ['a', 'b'], ['x', '--item', '0'], ['x', '--item', 'abc'], ['x', '--visibility', 'secret'], ['x', '--nope'], ['x', '--proof-args', '{"a":1}'], ['x', '--app-id', 'x']]) {
    assert.throws(() => parseArgs(bad));
  }
});

test('tags and words', () => {
  assert.deepEqual(workshopTags(['theme: prison break', 'feature: day loop', 'Plain', 'plain', 'x'.repeat(30), 'a, b', 7]), ['Prison break', 'Day loop', 'Plain', 'A b']);
  assert.equal(workshopTags(Array.from({ length: 20 }, (_, i) => `t${i}`)).length, 10);
  const t = itemText({ metadata: { title: 'T'.repeat(200), description: 'D', tagline: 'D', credits: 'C', version: 3 } }, 'fixed the door');
  assert.equal(t.title.length, 128);
  assert.match(t.description, /^D\n\nC\n\nAn adventure for Adventure Engine/);
  assert.equal(t.changeNote, 'Version 3: fixed the door');
});

test('a package entry that climbs out is refused', () => {
  const dir = mkdtempSync(join(tmpdir(), 'publish-zip-'));
  const zip = join(dir, 'p.zip');
  writeFileSync(zip, zipSync({ 'top/adventure.json': new Uint8Array([123, 125]), 'top/../../evil.txt': new Uint8Array([1]) }));
  mkdirSync(join(dir, 'out'));
  assert.throws(() => unzipPackage(zip, join(dir, 'out')), /bad path|outside/);
  assert.equal(existsSync(join(dir, 'evil.txt')), false);
  rmSync(dir, { recursive: true, force: true });
});

test('the gates refuse before Steam is touched', async () => {
  const cases = [
    ['the validator fails', { validator: 1, summary: GOOD }, ['validate-adventure.mjs']],
    ['the proof is capped', { summary: { ...GOOD, exhaustive: false, capped: true } }, ['validate-adventure.mjs', 'softlock-search.mjs']],
    ['the proof finds a soft-lock', { summary: { ...GOOD, locked: 3, fail: true } }, ['validate-adventure.mjs', 'softlock-search.mjs']],
    ['the proof ran out of time', { summary: { ...GOOD, timedOut: true } }, ['validate-adventure.mjs', 'softlock-search.mjs']],
    ['a milestone segment is not proven', { summary: { segments: [{ label: 'a', result: GOOD }, { label: 'b', result: { ...GOOD, canWin: false } }] } }, ['validate-adventure.mjs', 'softlock-search.mjs']],
    ['no proof summary at all', {}, ['validate-adventure.mjs', 'softlock-search.mjs']],
    ['packing fails', { summary: GOOD, packExit: 1 }, ['validate-adventure.mjs', 'softlock-search.mjs', 'pack-adventure.mjs']],
  ];
  for (const [what, knobs, expectCalls] of cases) {
    const { dir, files } = fixture();
    const { run, calls } = fakeRun({ files, ...knobs });
    const steam = fakeSteam();
    const q = quiet();
    const code = await publish([dir], { run, steamworks: steam.steamworks, log: q.log });
    assert.equal(code, 1, `${what}: refused`);
    assert.deepEqual(calls, expectCalls, `${what}: stops at that gate`);
    assert.equal(steam.inits.length, 0, `${what}: Steam never touched`);
    assert.ok(q.lines.some((l) => l.startsWith('REFUSED')), `${what}: says REFUSED`);
    assert.ok(!existsSync(join(dir, 'workshop.json')));
    rmSync(dir, { recursive: true, force: true });
  }
});

test('a package the app would refuse is not uploaded (scripts, bad JSON, climbing out)', async () => {
  const bad = {
    'a script': { 'snowbound-test/evil.js': Buffer.from('alert(1)') },
    'a page': { 'snowbound-test/sub/index.html': Buffer.from('<script>') },
    'bad adventure.json': { 'snowbound-test/adventure.json': Buffer.from('{ nope') },
    'a path out': { 'snowbound-test/../../x.png': PNG },
  };
  for (const [what, extra] of Object.entries(bad)) {
    const { dir, files } = fixture({ extra });
    const { run } = fakeRun({ files, summary: GOOD });
    const steam = fakeSteam();
    const q = quiet();
    assert.equal(await publish([dir], { run, steamworks: steam.steamworks, log: q.log }), 1, what);
    assert.equal(steam.inits.length, 0, `${what}: Steam never touched`);
    rmSync(dir, { recursive: true, force: true });
  }
});

test('a dry run passes every gate and sends nothing', async () => {
  const { dir, files } = fixture();
  const { run, calls } = fakeRun({ files, summary: GOOD });
  const steam = fakeSteam();
  const q = quiet();
  assert.equal(await publish([dir, '--dry-run'], { run, steamworks: steam.steamworks, log: q.log }), 0);
  assert.deepEqual(calls, ['validate-adventure.mjs', 'softlock-search.mjs', 'pack-adventure.mjs']);
  assert.equal(steam.inits.length, 0);
  const text = q.lines.join('\n');
  assert.match(text, /a new item/);
  assert.match(text, /visibility: {2}private/);
  assert.match(text, /tags: {8}Mountain observatory, Keypad, Mystery/);
  assert.match(text, /Dry run: nothing was sent/);
  rmSync(dir, { recursive: true, force: true });
});

test('a milestone game is proven with its proof cache', async () => {
  const { dir, files } = fixture({ adventure: { setting: { ...SAMPLE.setting, dev_skip: [{ label: 'x', effects: [] }] } } });
  let proofArgs = null;
  const base = fakeRun({ files, summary: { segments: [{ label: 'start → x', result: { ...GOOD, cached: true } }, { label: 'x → win', result: GOOD }] } });
  const run = (cmd, args) => { if (args.some((a) => a.endsWith('softlock-search.mjs'))) proofArgs = args; return base.run(cmd, args); };
  assert.equal(await publish([dir, '--dry-run'], { run, log: () => {} }), 0);
  assert.ok(proofArgs.includes('--milestones') && proofArgs[proofArgs.indexOf('--cache') + 1].endsWith(join('scripts', 'proof_cache.json')));
  rmSync(dir, { recursive: true, force: true });
});

test('an upload sends only the package, records the item, and the next run updates it', async () => {
  const { dir, files } = fixture();
  writeFileSync(join(dir, 'secret.txt'), 'not in the package'); // on disk beside the adventure, never uploaded
  const { run } = fakeRun({ files, summary: GOOD });
  const steam = fakeSteam({ agreement: true });
  const q = quiet();
  assert.equal(await publish([dir, '--change-note', 'first'], { run, steamworks: steam.steamworks, log: q.log }), 0);
  assert.deepEqual(steam.inits, [480]);
  assert.equal(steam.created, 1);
  const u = steam.updates[0];
  assert.equal(u.id, 777000111n);
  assert.deepEqual(u.listing, ['adventure.json', 'covers/cover.png', 'proof.json'], 'only the packed files and proof.json');
  assert.equal(u.details.visibility, 2, 'a new item is private');
  assert.equal(u.details.title, SAMPLE.metadata.title);
  assert.deepEqual(u.details.tags, ['Mountain observatory', 'Keypad', 'Mystery']);
  assert.equal(u.details.changeNote, 'Version 1.2: first');
  assert.equal(u.preview, PNG.length, 'the cover is the preview');
  assert.ok(!u.details.previewPath.startsWith(u.details.contentPath), 'the preview is not in the content folder');
  const rec = JSON.parse(readFileSync(join(dir, 'workshop.json'), 'utf8'));
  assert.equal(rec.item_id, '777000111');
  assert.equal(rec.app_id, 480);
  assert.ok(q.lines.some((l) => l.includes('workshoplegalagreement')), 'says to accept the Workshop agreement');
  assert.ok(q.lines.some((l) => l.includes('filedetails/?id=777000111')));

  // the next run updates the same item and leaves its visibility alone
  const again = fakeSteam();
  assert.equal(await publish([dir], { run, steamworks: again.steamworks, log: () => {} }), 0);
  assert.equal(again.created, 0);
  assert.equal(again.updates[0].id, 777000111n);
  assert.equal('visibility' in again.updates[0].details, false);
  const shown = fakeSteam();
  assert.equal(await publish([dir, '--visibility', 'unlisted'], { run, steamworks: shown.steamworks, log: () => {} }), 0);
  assert.equal(shown.updates[0].details.visibility, 3);
  rmSync(dir, { recursive: true, force: true });
});

test('a Steam failure is reported, exit 3', async () => {
  const { dir, files } = fixture();
  const { run } = fakeRun({ files, summary: GOOD });
  const steam = fakeSteam({ fail: 'k_EResultAccessDenied' });
  const q = quiet();
  assert.equal(await publish([dir, '--item', '42'], { run, steamworks: steam.steamworks, log: q.log }), 3);
  assert.equal(steam.created, 0, 'an --item is updated, not created');
  assert.ok(q.lines.some((l) => /upload failed.*AccessDenied/.test(l)));
  assert.ok(!existsSync(join(dir, 'workshop.json')));
  const broken = await publish([dir], { run, steamworks: { init: () => { throw new Error('Steam is not running'); } }, log: q.log });
  assert.equal(broken, 3);
  rmSync(dir, { recursive: true, force: true });
});
