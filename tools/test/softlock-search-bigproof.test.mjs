#!/usr/bin/env node
/**
 * Tests for the softlock-search.mjs options that make a big game's proof fit an agent's run: --cache (a segment whose
 * logic fingerprint matches a past exhaustive pass is skipped; each is saved as it finishes; --cache-status reads it without searching), --time-budget (a clean partial report), --profile and
 * --compare (which variables make the states), --emit-skip (a setting.dev_skip entry from a goal) and --emit-route
 * (the shortest route as tools/playthrough route.json steps).
 *
 *   node --test tools/test/softlock-search-bigproof.test.mjs
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync, writeFileSync, readdirSync } from 'fs';
import { spawn } from 'child_process';
import { dirname, basename } from 'path';
import { adventure, run, TOOL, obj, door, pickup, has, flagIs, setFlag, addItem, hide, go, msg, win, tmpFile } from './softlock-search-fixtures.mjs';

// hall: a key opens the study; study: a lever opens the vault; vault: the chest wins (with a dev_skip after the key)
const vaultGame = ({ words = '', leverHint = 'Clunk.', keyAt = 10, extraLever = false } = {}) => {
  const sc = adventure({
    views: [{ id: 'hall', objects: ['key', 'study_door'] }, { id: 'study', objects: ['lever', 'vault_door', 'hall_door'] }, { id: 'vault', objects: ['chest', 'study_back'] }],
    items: ['brass_key'],
    objects: [
      pickup('key', 'brass_key'),
      door('study_door', 'study', [has('brass_key')]),
      obj('lever', [{ verb: 'hand', then: [setFlag('lever'), msg(leverHint + words), ...(extraLever ? [setFlag('lever_twice')] : [])] }]),
      door('vault_door', 'vault', [flagIs('lever'), ...(extraLever ? [flagIs('lever_twice')] : [])]),
      door('hall_door', 'hall'),
      obj('chest', [{ verb: 'hand', then: [win] }]),
      door('study_back', 'study'),
    ],
    devSkip: [{ label: 'Skip: key', effects: [addItem('brass_key'), hide('key'), go('hall')] }],
  });
  sc.objects[0].position = { x: keyAt, y: 10 };
  return sc;
};
const rows = (out) => [...out.matchAll(/^\| (\d+) +\| (.+?) +\| ([\d,]+) +\|.*\| (.+?) +\|$/gm)].map((m) => ({ seg: m[2], states: m[3], result: m[4] }));

test('without the new options the output has none of their lines', () => {
  const r = run(vaultGame(), '--goal', 'win');
  assert.equal(r.code, 0);
  assert.doesNotMatch(r.out, /profile|cached|OUT OF TIME|dev_skip "|route:/);
  const m = run(vaultGame(), '--milestones');
  assert.match(m.out, /^2 segments, 1 at a time$/m);
});

test('--cache: a rerun skips proven segments; new words and positions keep the fingerprint, new logic does not', () => {
  const cache = tmpFile('cache.json');
  const a = run(vaultGame(), '--milestones', '--cache', cache);
  assert.equal(a.code, 0, a.out + a.err);
  assert.match(a.out, /--cache: 2 segments recorded/);
  assert.ok(rows(a.out).every((x) => x.result === 'ok'));
  const b = run(vaultGame(), '--milestones', '--cache', cache);
  assert.equal(b.code, 0);
  assert.match(b.out, /2 segments \(2 cached\)/);
  assert.ok(rows(b.out).every((x) => /^cached \(proved \d{4}-\d\d-\d\d\)$/.test(x.result)), b.out);
  assert.match(b.out, /all 2 segments proven/);
  // reworded lines and a moved hotspot: still the same logic
  const c = run(vaultGame({ words: ' The vault door groans.', keyAt: 300 }), '--milestones', '--cache', cache);
  assert.match(c.out, /2 segments \(2 cached\)/);
  // the lever now needs two pulls: the logic changed, so every segment is searched again and says why
  const d = run(vaultGame({ extraLever: true }), '--milestones', '--cache', cache);
  assert.match(d.out, /2 segments \(0 cached\)/);
  assert.match(d.err, /not cached: logic changed since its last pass/);
  assert.ok(rows(d.out).every((x) => x.result === 'ok'));
  const kept = JSON.parse(readFileSync(cache, 'utf8'));
  assert.equal(Object.keys(kept.segments).length, 2, 'a segment\'s older pass is replaced, not kept');
});

test('--cache: each segment is saved as it finishes, so a run killed part way keeps it', async () => {
  const cache = tmpFile('cache.json'), p = tmpFile('vault.json');
  writeFileSync(p, JSON.stringify(vaultGame()));
  // run the proof, and kill it (the whole process group) the moment the first segment says ok
  const seen = await new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [TOOL, p, '--milestones', '--cache', cache], { stdio: ['ignore', 'ignore', 'pipe'], detached: true });
    let err = '', got = null;
    child.stderr.on('data', (d) => {
      err += d;
      if (got || !/\[1\] the start → 0: key: ok,/.test(err)) return;
      got = { running: child.exitCode === null, cache: existsSync(cache) ? JSON.parse(readFileSync(cache, 'utf8')) : null };
      try { process.kill(-child.pid, 'SIGKILL'); } catch { /* already gone */ }
    });
    child.on('close', () => (got ? resolve(got) : reject(new Error(`no first segment:\n${err}`))));
  });
  assert.ok(seen.running, 'the run was still going when the first segment was checked');
  assert.ok(seen.cache, 'the cache file was written before the run ended');
  assert.deepEqual(Object.values(seen.cache.segments).map((c) => c.label), ['the start → 0: key']);
  assert.deepEqual(readdirSync(dirname(cache)).filter((f) => f.startsWith(basename(cache) + '.')), [], 'no temp file left behind');
  // the rerun skips it and records the other
  const b = run(vaultGame(), '--milestones', '--cache', cache);
  assert.equal(b.code, 0, b.out);
  assert.match(b.out, /2 segments \(1 cached\)/);
  assert.match(b.err, /\[1\] the start → 0: key: cached \(proved \d{4}-\d\d-\d\d\)/);
  assert.match(b.out, /--cache: 1 segment recorded/);
  assert.equal(Object.keys(JSON.parse(readFileSync(cache, 'utf8')).segments).length, 2);
});

test('--cache-status: proven (date) or STALE per segment, nothing searched, the cache untouched', () => {
  const cache = tmpFile('cache.json');
  const none = run(vaultGame(), '--milestones', '--cache', cache, '--cache-status');
  assert.equal(none.code, 0, none.out + none.err);
  assert.match(none.out, /\[1\] the start → 0: key: STALE \(never proven\)/);
  assert.match(none.out, /^proof status: 0 of 2 segments proven, 2 stale/m);
  assert.ok(!existsSync(cache), 'a status run writes no cache');
  run(vaultGame(), '--milestones', '--cache', cache);
  const before = readFileSync(cache, 'utf8');
  const ok = run(vaultGame({ words: ' Reworded.' }), '--milestones', '--cache', cache, '--cache-status');
  assert.match(ok.out, /\[2\] 0: key → win: proven \(\d{4}-\d\d-\d\d, [\d,]+ states\)/);
  assert.match(ok.out, /^proof status: 2 of 2 segments proven \(\d{4}-\d\d-\d\d\)$/m);
  assert.doesNotMatch(ok.out, /\| 1 +\|/, 'no table: nothing was searched');
  const stale = run(vaultGame({ extraLever: true }), '--milestones', '--cache', cache, '--cache-status');
  assert.match(stale.out, /STALE \(logic changed since its last pass\)/);
  assert.match(stale.out, /0 of 2 segments proven, 2 stale/);
  assert.equal(readFileSync(cache, 'utf8'), before);
  assert.equal(run(vaultGame(), '--goal', 'win', '--cache-status').code, 2, '--cache-status needs --milestones and --cache');
});

test('--cache: a changed shortcut only re-proves the segments it starts or ends', () => {
  const cache = tmpFile('cache.json');
  run(vaultGame(), '--milestones', '--cache', cache);
  const sc = vaultGame(); sc.setting.dev_skip.push({ label: 'Skip: lever', effects: [addItem('brass_key'), hide('key'), setFlag('lever'), go('study')] });
  const r = run(sc, '--milestones', '--order', 'start,0,1', '--cache', cache);
  assert.equal(r.code, 0, r.out);
  const res = rows(r.out);
  assert.deepEqual(res.map((x) => x.seg), ['the start → 0: key', '0: key → 1: lever', '1: lever → win']);
  assert.match(res[0].result, /^cached/, 'the start → the key is the same segment');
  assert.equal(res[1].result, 'ok'); assert.equal(res[2].result, 'ok');
});

test('--cache is not used with --hint-trail, and a failing segment is never recorded', () => {
  const cache = tmpFile('cache.json');
  run(vaultGame(), '--milestones', '--cache', cache);
  const h = run(vaultGame(), '--milestones', '--cache', cache, '--hint-trail', tmpFile('trail.md'));
  assert.match(h.out, /not used with --hint-trail/);
  assert.doesNotMatch(h.out, /recorded in/);
  assert.match(h.out, /2 segments \(0 cached\)/);
  const bad = vaultGame(); bad.objects.find((o) => o.id === 'chest').interactions = [{ verb: 'hand', when: [has('crown')], then: [win] }];
  const c2 = tmpFile('cache.json');
  const r = run(bad, '--milestones', '--cache', c2);
  assert.equal(r.code, 1);
  assert.match(r.out, /--cache: 1 segment recorded/, 'only the start → key segment passed');
});

test('--time-budget: a clean partial report, stats in --summary-json, exit 3 under --milestones; --resume says it is not supported', () => {
  const f = tmpFile('summary.json');
  const r = run(vaultGame(), '--goal', 'win', '--time-budget', '0.001', '--summary-json', f);
  assert.match(r.out, /explored \d+ states \(OUT OF TIME after the --time-budget of 0\.001 s, in layer \d+ .*still to expand — results are a lower bound\)/);
  const s = JSON.parse(readFileSync(f, 'utf8'));
  assert.equal(s.timedOut, true); assert.equal(s.exhaustive, false); assert.ok(s.frontier >= 1); assert.equal(typeof s.expanded, 'number');
  const cache = tmpFile('cache.json');
  const m = run(vaultGame(), '--milestones', '--time-budget', '0.001', '--cache', cache);
  assert.equal(m.code, 3, m.out);
  assert.match(m.out, /OUT OF TIME: 2 of 2 segments/);
  assert.ok(!existsSync(cache), 'an unfinished segment is not recorded');
  const x = run(vaultGame(), '--goal', 'win', '--resume', f);
  assert.equal(x.code, 2);
  assert.match(x.err, /--resume is not supported/);
});

// a dial with n settings (any order), and a door that opens on the last one: the dial multiplies every state by n
const dialGame = (n) => adventure({
  views: [{ id: 'room', objects: ['dial', 'coin', 'exit'] }],
  items: ['coin'],
  objects: [
    { ...obj('dial', Array.from({ length: n }, (_, i) => ({ verb: 'hand', when: [{ type: 'object_state', object: 'dial', state: `s${i}` }], then: [{ type: 'set_state', object: 'dial', state: `s${(i + 1) % n}` }] }))), initial_state: 's0' },
    pickup('coin', 'coin'),
    obj('exit', [{ verb: 'move', when: [{ type: 'object_state', object: 'dial', state: `s${n - 1}` }, has('coin')], then: [win] }]),
  ],
});

test('--profile names the variables with the most values; --compare says which grew', () => {
  const f = tmpFile('old.json');
  const a = run(dialGame(2), '--goal', 'win', '--profile', '--summary-json', f);
  assert.match(a.out, /profile \(\d+ stored states\): the variables with the most distinct values/);
  const old = JSON.parse(readFileSync(f, 'utf8'));
  assert.equal(old.profile.all['state:dial'].values, 2);
  const b = run(dialGame(5), '--goal', 'win', '--compare', f);
  assert.match(b.out, /^ {2}state:dial +5 values/m, 'the dial tops the list');
  assert.match(b.out, /pairs that multiply most[^\n]*\n[\s\S]*state:dial × item:coin: 10 combinations of 5 × 2 values/);
  assert.match(b.out, /compared with .*:\n {2}states \d+ → \d+/);
  assert.match(b.out, /grew: state:dial: 2 → 5 values/);
});

test('--profile and --compare under --milestones, segment by segment', () => {
  const f = tmpFile('ms.json');
  run(vaultGame(), '--milestones', '--profile', '--summary-json', f);
  const s = JSON.parse(readFileSync(f, 'utf8'));
  assert.equal(s.segments.length, 2); assert.ok(s.segments[0].result.profile);
  const r = run(vaultGame({ extraLever: true }), '--milestones', '--compare', f);
  assert.match(r.out, /--- segment 2: 0: key → win ---[\s\S]*compared with[\s\S]*grew: flag:lever_twice: new in the state/);
});

// the study opens with the key or a coin: at the lever, which one the player holds depends on the route
const twoWays = () => adventure({
  views: [{ id: 'hall', objects: ['key', 'coin', 'study_door'] }, { id: 'study', objects: ['lever', 'hall_door'] }],
  items: ['brass_key', 'coin'],
  objects: [
    pickup('key', 'brass_key'), pickup('coin', 'coin'),
    door('study_door', 'study', [{ type: 'any_of', conditions: [has('brass_key'), has('coin')] }]),
    obj('lever', [{ verb: 'hand', then: [setFlag('lever'), setFlag('lore_read')] }]),
    door('hall_door', 'hall'),
  ],
});

test('--emit-skip: the values every route shares become effects; route-specific and untracked ones are left out', () => {
  const f = tmpFile('summary.json');
  const r = run(twoWays(), '--goal', 'flag:lever=true', '--emit-skip', 'Skip: lever', '--summary-json', f);
  assert.equal(r.code, 0, r.out);
  const s = JSON.parse(readFileSync(f, 'utf8')).emitSkip;
  assert.equal(s.skip.label, 'Skip: lever');
  assert.deepEqual(s.skip.effects, [{ type: 'set_flag', flag: 'lever', value: 'true' }, { type: 'set_view', view: 'study' }]);
  assert.deepEqual(s.varies.map((x) => x.name).sort(), ['item:brass_key', 'item:coin', 'shown:coin', 'shown:key']);
  assert.deepEqual(s.outside.map((x) => x.effect), [{ type: 'set_flag', flag: 'lore_read', value: 'true' }]);
  assert.match(r.out, /dev_skip "Skip: lever": the tracked variables that hold one value in all \d+ states where the goal is first met/);
  assert.match(r.out, /left out, route-specific \(different on different routes\): item:brass_key \((true, false|false, true)\)/);
  assert.match(r.out, /left out, outside the search[^\n]*\n {4}\{"type":"set_flag","flag":"lore_read","value":"true"\}/);
  // a win has no state to set up
  const w = run(twoWays(), '--goal', 'win', '--emit-skip', 'x');
  assert.equal(w.code, 2);
});

test('--emit-skip writes a shortcut the milestones can use', () => {
  const r = run(vaultGame(), '--goal', 'flag:lever=true', '--emit-skip', 'Skip: lever', '--summary-json', tmpFile('s.json'));
  const skip = JSON.parse(r.out.match(/dev_skip "Skip: lever"[^\n]*\n([\s\S]*?\n {2}\})/)[1]);
  assert.deepEqual(skip.effects, [{ type: 'set_flag', flag: 'lever', value: 'true' }, { type: 'add_item', item: 'brass_key' }, { type: 'hide_object', object: 'key' }, { type: 'set_view', view: 'study' }]);
  const sc = vaultGame(); sc.setting.dev_skip.push(skip);
  const m = run(sc, '--milestones');
  assert.equal(m.code, 0, m.out);
  assert.match(m.out, /all 3 segments proven/);
});

test('--emit-route writes the shortest route as play.cjs steps', () => {
  const f = tmpFile('route.json');
  const sc = adventure({
    views: [{ id: 'room', objects: ['drawer', 'safe', 'door'] }],
    items: ['note', 'gold'],
    combinations: [],
    widgets: [{ id: 'pad', widget_type: 'keypad', presentation: 'overlay', config: { keys: ['1', '2', '3'], solution: ['3', '1'] }, on_solve: [setFlag('open')], on_fail: [msg('No.')] }],
    objects: [
      pickup('drawer', 'note'),
      obj('safe', [{ verb: 'use_item', item: 'note', then: [{ type: 'open_widget', widget: 'pad' }] }]),
      obj('door', [{ verb: 'move', when: [flagIs('open')], then: [win] }]),
    ],
  });
  const r = run(sc, '--goal', 'win', '--emit-route', f);
  assert.match(r.out, /route: 4 steps → /);
  const steps = JSON.parse(readFileSync(f, 'utf8'));
  assert.equal(steps[0].do, 'note');
  assert.deepEqual(steps.slice(1), [
    { do: 'interact', obj: 'drawer', verb: 'hand' },
    { do: 'interact', obj: 'safe', verb: 'use_item', item: 'note' },
    { do: 'keypad', keys: ['3', '1'] },
    { do: 'interact', obj: 'door', verb: 'move' },
  ]);
});
