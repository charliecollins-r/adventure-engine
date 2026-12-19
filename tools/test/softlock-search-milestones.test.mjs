#!/usr/bin/env node
/**
 * Tests for softlock-search.mjs --milestones and --goal skip:N: a three-room game with two setting.dev_skip shortcuts
 * listed out of play order.
 *
 *   node --test tools/test/softlock-search-milestones.test.mjs
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'fs';
import { adventure, run, obj, door, pickup, has, flagIs, setFlag, addItem, removeItem, hide, go, msg, win, tmpFile } from './softlock-search-fixtures.mjs';

// hall: a key opens the study; study: a lever opens the vault; vault: the chest wins. Shortcuts listed latest first.
const vaultGame = ({ well = false, cheat = false } = {}) => adventure({
  views: [{ id: 'hall', objects: ['key', 'study_door', ...(well ? ['well'] : [])] }, { id: 'study', objects: ['lever', 'vault_door', 'hall_door'] }, { id: 'vault', objects: ['chest', 'study_back'] }],
  items: ['brass_key'],
  objects: [
    pickup('key', 'brass_key'),
    door('study_door', 'study', [has('brass_key')]),
    ...(well ? [obj('well', [{ verb: 'use_item', item: 'brass_key', then: [removeItem('brass_key'), msg('Plop.')] }])] : []),
    obj('lever', [{ verb: 'hand', then: [setFlag('lever')] }]),
    door('vault_door', 'vault', [flagIs('lever')]),
    door('hall_door', 'hall'),
    obj('chest', [{ verb: 'hand', then: [win] }]),
    door('study_back', 'study'),
  ],
  devSkip: [
    { label: 'Skip: vault open', effects: [addItem('brass_key'), hide('key'), setFlag('lever'), ...(cheat ? [setFlag('cheat')] : []), go('study')] },
    { label: 'Skip: key', effects: [addItem('brass_key'), hide('key'), go('hall')] },
  ],
});
const table = (out) => [...out.matchAll(/^\| (\d+) +\| (.+?) +\| ([\d,]+) +\| (\d+) +\| (yes|no) +\| (\S+) +\|.*\| (.+?) +\|$/gm)]
  .map((m) => ({ seg: m[2], states: Number(m[3].replace(/,/g, '')), locked: Number(m[4]), exhaustive: m[5] === 'yes', shortest: m[6] === '-' ? null : Number(m[6]), result: m[7] }));

test('--from-password starts from a password state, built as the player gets it (from_dev_skip and its own effects)', () => {
  const sc = vaultGame({ well: true });
  sc.setting.passwords = [
    { id: 'study', title: 'In the study', code: 'STUDY', from_dev_skip: 1, effects: [go('study')], reveal_when: [{ type: 'view_is', view: 'study' }] },
    { id: 'lost', title: 'Key lost', code: 'WELL', effects: [hide('key'), go('hall')] },
  ];
  const r = run(sc, '--from-password', 'study', '--goal', 'win');
  assert.equal(r.code, 0, r.out + r.err);
  assert.match(r.out, /starting from setting.passwords "study": study/);
  assert.match(r.out, /SOFT-LOCKED states: [1-9]/);   // he can still go back and drop the key down the well
  assert.match(r.out, /shortest win \(3 goal-relevant actions\)/);   // the lever, through, the chest
  const lost = run(sc, '--from-password', 'lost', '--goal', 'win');
  assert.match(lost.out, /start state can win: NO/);   // a password whose state can't win shows up at once
  const none = run(sc, '--from-password', 'nope', '--goal', 'win');
  assert.equal(none.code, 1);
  assert.match(none.err, /no setting.passwords entry "nope" \(ids: study, lost\)/);
});

test('the shortcuts are put in play order and every segment is proven', () => {
  const r = run(vaultGame(), '--milestones');
  assert.equal(r.code, 0, r.out + r.err);
  assert.match(r.out, /order start,1,0\)/);
  const rows = table(r.out);
  assert.deepEqual(rows.map((x) => x.seg), ['the start → 1: key', '1: key → 0: vault open', '0: vault open → win']);
  assert.deepEqual(rows.map((x) => x.shortest), [1, 2, 2]);   // take the key | through, pull the lever | through, open
  assert.ok(rows.every((x) => x.exhaustive && x.locked === 0 && x.result === 'ok'));
  assert.match(r.out, /all 3 segments proven/);
});

test('--order sets the segments; a segment with a soft-lock fails the run', () => {
  const r = run(vaultGame({ well: true }), '--milestones', '--order', 'start,1');
  assert.equal(r.code, 1);
  const rows = table(r.out);
  assert.deepEqual(rows.map((x) => x.seg), ['the start → 1: key', '1: key → win']);
  assert.equal(rows[0].locked, 0, 'taking the key in the hall is the milestone itself');
  assert.ok(rows[1].locked > 0, 'after it, throwing the key down the well dooms the game');
  assert.match(r.out, /dooming action: USE brass_key ON well/);
  assert.match(r.out, /FAILED: 1 of 2 segments/);
});

test('a goal no player can reach fails the segment and names the missing fact', () => {
  const sc = vaultGame();
  sc.objects.find((o) => o.id === 'lever').interactions = [{ verb: 'hand', when: [has('crowbar')], then: [setFlag('lever')] }];   // no crowbar anywhere
  const r = run(sc, '--milestones', '--order', '1,0', '--goal', 'view:vault');
  assert.equal(r.code, 1);
  assert.match(r.out, /GOAL UNREACHABLE/);
  assert.match(r.out, /goal facts never true in any explored state: flag:lever=true/);
});

test('--goal skip:N: the facts of a shortcut, and those only the shortcut can set are left out', () => {
  const r = run(vaultGame({ cheat: true }), '--goal', 'skip:0');
  assert.match(r.out, /goal: the state of setting\.dev_skip 0 "Skip: vault open": 3 facts \(flag:lever=true, item:brass_key, view:study\)/);
  assert.match(r.out, /left out of the goal .*: flag:cheat=true/);
  assert.match(r.out, /shortest win \(3 /);
  assert.match(r.out, /SOFT-LOCKED states: 0/);
});

test('--summary-json and the memory line', () => {
  const f = tmpFile('summary.json');
  const r = run(vaultGame(), '--goal', 'win', '--summary-json', f);
  const s = JSON.parse(readFileSync(f, 'utf8'));
  assert.equal(s.canWin, true); assert.equal(s.locked, 0); assert.equal(s.shortest, 5); assert.equal(s.exhaustive, true);
  assert.ok(s.peakBytes > s.startBytes);
  assert.match(r.out, /peak memory [\d.]+ GB/);
});

test('an adventure without shortcuts says so', () => {
  const sc = vaultGame(); delete sc.setting.dev_skip;
  const r = run(sc, '--milestones');
  assert.equal(r.code, 1);
  assert.match(r.err, /no setting\.dev_skip/);
});

test('--goal skip:N: an item fact holds while the player has what the item turns into, or has spent it', () => {
  // hall: a rope and a hook make a grapple (a combination); the grapple is swapped for a pass at the guard, which the
  // gate takes (setting "through"). The shortcut holds the rope: making the grapple first, or trading it, or using
  // the pass, is the same progress, not a missed milestone.
  const sc = adventure({
    views: [{ id: 'hall', objects: ['rope', 'hook', 'guard', 'gate'] }, { id: 'yard', objects: ['exit'] }],
    items: ['rope_coil', 'iron_hook', 'grapple', 'pass'],
    combinations: [{ items: ['rope_coil', 'iron_hook'], result: 'grapple', consumes: true }],
    objects: [
      pickup('rope', 'rope_coil'), pickup('hook', 'iron_hook'),
      obj('guard', [{ verb: 'use_item', item: 'grapple', then: [removeItem('grapple'), addItem('pass')] }]),
      obj('gate', [{ verb: 'use_item', item: 'pass', then: [removeItem('pass'), setFlag('through'), go('yard')] }]),
      obj('exit', [{ verb: 'hand', when: [flagIs('through')], then: [win] }]),
    ],
    devSkip: [{ label: 'Skip: rope', effects: [addItem('rope_coil'), hide('rope'), go('hall')] }],
  });
  const r = run(sc, '--goal', 'skip:0');
  assert.match(r.out, /item facts also met by what they turn into or are spent on: rope_coil \(or grapple, pass, through=true\)/);
  assert.match(r.out, /SOFT-LOCKED states: 0/);
});
