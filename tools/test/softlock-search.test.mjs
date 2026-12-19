#!/usr/bin/env node
/**
 * Tests for tools/softlock-search.mjs: tiny adventures with known answers, each searched with the layered search (the
 * default) and the plain one (--no-layers). Both must agree exactly: the same states, transitions, soft-locks and
 * shortest win.
 *
 *   node --test tools/test/softlock-search.test.mjs
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'child_process';
import { mkdtempSync, writeFileSync } from 'fs';
import { tmpdir } from 'os';
import { join, dirname, resolve } from 'path';
import { fileURLToPath } from 'url';

const TOOL = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'softlock-search.mjs');
const dir = mkdtempSync(join(tmpdir(), 'softlock-test-'));
let n = 0;

// ---- building tiny adventures ------------------------------------------------
const msg = (text) => ({ type: 'message', text });
const flagIs = (flag, value = 'true') => ({ type: 'flag_is', flag, value });
const flagNot = (flag, value = 'true') => ({ type: 'flag_not', flag, value });
const has = (item) => ({ type: 'has_item', item });
const hasNot = (item) => ({ type: 'not_has_item', item });
const setFlag = (flag, value = 'true') => ({ type: 'set_flag', flag, value });
const addItem = (item) => ({ type: 'add_item', item });
const removeItem = (item) => ({ type: 'remove_item', item });
const hide = (object) => ({ type: 'hide_object', object });
const go = (view) => ({ type: 'set_view', view });
const win = { type: 'game_over', result: 'win', reason: 'You win.' };
const die = (reason) => ({ type: 'game_over', result: 'lose', reason });
const obj = (id, interactions) => ({ id, name: id, description: id, position: { x: 10, y: 10 }, size: { width: 50, height: 50 }, initial_state: 'default', initially_visible: true, interactions });
const door = (id, to, when = []) => obj(id, [{ verb: 'move', when, then: [go(to)] }]);
const pickup = (id, item) => obj(id, [{ verb: 'hand', then: [addItem(item), hide(id)] }]);
function adventure({ views, objects, items = [], combinations = [], widgets = [], start = views[0].id }) {
  return {
    schema_version: '1.0', metadata: { id: 'fixture', title: 'Fixture' },
    setting: { initial_view: start, ambient_text: '' },
    views: views.map((v) => ({ name: v.id, background_key: v.id, ...v })),
    flags: {}, items: items.map((id) => ({ id, name: id, description: id })), combinations, objects, puzzle_widgets: widgets,
  };
}
function run(sc, ...args) {
  const p = join(dir, `s${n++}.json`);
  writeFileSync(p, JSON.stringify(sc));
  const out = execFileSync(process.execPath, [TOOL, p, ...args], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], env: { ...process.env, ...(run.env || {}) } });
  const num = (re) => { const m = out.match(re); return m ? Number(m[1].replace(/,/g, '')) : null; };
  return {
    out,
    states: num(/explored (\d+) states/), exhaustive: /\(exhaustive\)/.test(out), capped: /CAPPED/.test(out),
    locked: num(/SOFT-LOCKED states: (\d+)/), canWin: /start state can win: YES/.test(out),
    shortest: num(/shortest win \((\d+) /), transitions: num(/search: [\d.]+ s, ([\d,]+) transitions/),
    dooming: [...out.matchAll(/dooming action: (.*)/g)].map((m) => m[1]).sort(),
    oneWay: num(/layers: (\d+) one-way/),
  };
}
/** Search both ways and check they agree on everything; return the layered result. */
function both(sc, ...args) {
  const a = run(sc, ...args), b = run(sc, ...args, '--no-layers');
  for (const k of ['states', 'exhaustive', 'capped', 'locked', 'canWin', 'shortest', 'transitions', 'dooming']) assert.deepEqual(a[k], b[k], `layered and plain disagree on ${k}\n--- layered\n${a.out}\n--- plain\n${b.out}`);
  return a;
}

// ---- fixtures -----------------------------------------------------------------
// Two rooms; a key in the hall opens the study door, and the desk in the study wins.
const keyAndDoor = (throwable) => adventure({
  views: [{ id: 'hall', objects: ['key', 'study_door', ...(throwable ? ['well'] : [])] }, { id: 'study', objects: ['desk', 'hall_door'] }],
  items: ['brass_key'],
  objects: [
    pickup('key', 'brass_key'),
    door('study_door', 'study', [has('brass_key')]),
    ...(throwable ? [obj('well', [{ verb: 'use_item', item: 'brass_key', then: [removeItem('brass_key'), msg('Plop.')] }])] : []),
    obj('desk', [{ verb: 'hand', then: [win] }]),
    door('hall_door', 'hall'),
  ],
});

test('a winnable game has no soft-locks', () => {
  const r = both(keyAndDoor(false), '--goal', 'win');
  assert.ok(r.exhaustive); assert.ok(r.canWin); assert.equal(r.locked, 0);
  assert.equal(r.shortest, 3);   // take the key, go through, open the desk
  assert.ok(r.oneWay >= 2, 'the key and its hotspot are one-way');
});

test('throwing away the only key is found as a soft-lock', () => {
  const r = both(keyAndDoor(true), '--goal', 'win');
  assert.ok(r.canWin); assert.ok(r.locked > 0);
  assert.deepEqual(r.dooming, ['USE brass_key ON well']);
});

// Six pickups in one room, all needed, in any order: 2^6 subsets, every order commutes.
test('independent pickups: every subset is a state, and layering keeps them all', () => {
  const ids = ['a', 'b', 'c', 'd', 'e', 'f'];
  const sc = adventure({
    views: [{ id: 'room', objects: [...ids.map((i) => 'p_' + i), 'exit'] }],
    items: ids,
    objects: [...ids.map((i) => pickup('p_' + i, i)), obj('exit', [{ verb: 'hand', when: ids.map(has), then: [win] }])],
  });
  const r = both(sc, '--goal', 'win');
  assert.equal(r.states, 2 ** ids.length + 1);   // + the shared win state
  assert.equal(r.locked, 0); assert.equal(r.shortest, ids.length + 1);
  assert.ok(r.out.includes('at most'));
});

// The shortest win goes through a one-way lever (a higher layer); the long way stays in layer 0. The layered search
// explores layer 0 completely first, so this checks its distances are still true shortest paths.
test('the shortest win is exact across layers', () => {
  const rooms = ['r0', 'r1', 'r2', 'r3', 'r4', 'r5'];
  const sc = adventure({
    views: rooms.map((id, i) => ({ id, objects: [...(i ? ['back_' + id] : ['lever', 'shortcut']), ...(i < rooms.length - 1 ? ['next_' + id] : ['goal'])] })),
    objects: [
      obj('lever', [{ verb: 'hand', then: [setFlag('lever')] }]),
      obj('shortcut', [{ verb: 'hand', when: [flagIs('lever')], then: [win] }]),
      ...rooms.slice(0, -1).map((id, i) => door('next_' + id, rooms[i + 1])),
      ...rooms.slice(1).map((id, i) => door('back_' + id, rooms[i])),
      obj('goal', [{ verb: 'hand', then: [win] }]),
    ],
  });
  const r = both(sc, '--goal', 'win');
  assert.equal(r.shortest, 2);
  assert.equal(r.locked, 0);
});

test('a keypad widget, a dialogue and a death', () => {
  const sc = adventure({
    views: [{ id: 'cell', objects: ['guard', 'lock', 'gate', 'bars'] }],
    widgets: [{ id: 'pad', widget_type: 'keypad', presentation: 'overlay', config: { keys: ['1', '2', '3'], solution: ['3', '1'] }, on_solve: [setFlag('unlocked')], on_fail: [msg('No.')] }],
    objects: [
      obj('guard', [{ verb: 'talk', then: [{ type: 'show_dialogue', prompt: 'Well?', choices: [
        { label: 'Ask for the code', then: [setFlag('told')] },
        { label: 'Insult him', then: [die('He did not like that.')] },
      ] }] }]),
      obj('lock', [{ verb: 'hand', when: [flagIs('told')], then: [{ type: 'open_widget', widget: 'pad' }] }]),
      obj('gate', [{ verb: 'move', when: [flagIs('unlocked')], then: [win] }]),
      obj('bars', [{ verb: 'hand', when: [flagNot('unlocked')], then: [msg('Solid.')] }]),
    ],
  });
  const r = both(sc, '--goal', 'win');
  assert.ok(r.canWin); assert.equal(r.locked, 0);
  assert.match(r.out, /deaths reachable \(1\)/);
});

test('a capped search says so and counts only states whose whole future it saw', () => {
  const r = both(keyAndDoor(true), '--goal', 'win', '--max', '2');
  assert.ok(r.capped);
});

test('a variable the scan wrongly thinks is one-way is dropped, and the answer is unchanged', () => {
  // the lamp toggles; force it in as one-way: the search must notice the first move that turns it back off
  const sc = adventure({
    views: [{ id: 'room', objects: ['lamp', 'door'] }],
    objects: [
      obj('lamp', [{ verb: 'hand', when: [flagNot('lit')], then: [setFlag('lit')] }, { verb: 'hand', when: [flagIs('lit')], then: [setFlag('lit', 'false')] }]),
      obj('door', [{ verb: 'move', when: [flagIs('lit')], then: [win] }]),
    ],
  });
  run.env = { SOFTLOCK_TEST_FORCE_ONE_WAY: 'flag:lit=true' };
  try {
    const r = run(sc, '--goal', 'win');
    assert.match(r.out, /flag:lit is not one-way after all/);
    const plain = run(sc, '--goal', 'win', '--no-layers');
    assert.equal(r.states, plain.states); assert.equal(r.locked, 0); assert.equal(r.shortest, plain.shortest);
  } finally { run.env = undefined; }
});

test('the other goal kinds', () => {
  const sc = keyAndDoor(false);
  assert.equal(both(sc, '--goal', 'item:brass_key').shortest, 1);
  assert.equal(both(sc, '--goal', 'view:study').shortest, 2);
  assert.ok(both(sc, '--goal', 'state:key=default').canWin);
});

// move_object: the run and its `then` apply at once; hide_at_end hides the object in the state
test('move_object: its then applies at once, and a run with hide_at_end can take away what is needed', () => {
  const sc = (scared) => adventure({
    views: [{ id: 'hall', objects: ['cat', 'gate'] }],
    items: ['collar_key'],
    objects: [
      obj('cat', [
        { verb: 'hand', then: [addItem('collar_key'), msg('A key on its collar.')] },
        { verb: 'talk', then: [{ type: 'move_object', object: 'cat', path: [[900, 600]], seconds: 2, ...(scared ? { hide_at_end: true } : {}), then: [setFlag('cat_ran')] }] },
      ]),
      obj('gate', [{ verb: 'use_item', item: 'collar_key', when: [flagIs('cat_ran')], then: [win] }]),
    ],
  });
  const ok = both(sc(false), '--goal', 'win');
  assert.ok(ok.exhaustive); assert.ok(ok.canWin); assert.equal(ok.locked, 0);
  assert.equal(ok.shortest, 3);   // take the key, shoo the cat (then: cat_ran), open the gate
  const bad = both(sc(true), '--goal', 'win');
  assert.ok(bad.canWin); assert.ok(bad.locked > 0, 'the cat ran off before its key was taken');
  assert.equal(bad.dooming.length, 1);
  assert.match(bad.dooming[0], /cat/);
});

test('--all-deaths: a warned death off the goal\'s way is searched too, the answers unchanged', () => {
  // the pond's first careless try warns, the second drowns; nothing about the pond helps the win
  const sc = adventure({
    views: [{ id: 'yard', objects: ['key_spot', 'pond', 'gate'] }],
    objects: [
      pickup('key_spot', 'key'),
      obj('pond', [
        { verb: 'move', when: [flagIs('pond_warned')], then: [die('Drowned.')] },
        { verb: 'move', then: [setFlag('pond_warned'), msg('Deep. Better not.'), setFlag('pond_looked')] },
      ]),
      obj('gate', [{ verb: 'move', when: [has('key')], then: [win] }]),
    ],
    items: ['key'],
  });
  const plain = run(sc, '--goal', 'win'), all = run(sc, '--goal', 'win', '--all-deaths');
  assert.match(plain.out, /deaths reachable \(0\) on the way to the goal/);
  assert.match(plain.out, /\+ 1 move\(s\) that can end the game left outside the search.*pond move.*--all-deaths/);
  assert.match(all.out, /deaths reachable \(1\), every death searched/);
  assert.match(all.out, /☠ .*MOVE pond — Drowned\./);
  assert.equal(all.canWin, plain.canWin);
  assert.equal(all.locked, plain.locked);
  assert.equal(all.shortest, plain.shortest);
});
