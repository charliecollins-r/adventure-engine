#!/usr/bin/env node
/**
 * Tests for how the soft-lock search keeps events in the state: only the bit the engine reads ("fired" for a one_shot
 * event, "trigger held" for a repeatable one). Each fixture is searched that way (the default) and with
 * --keep-event-bits (both bits of every event): the answers (can the start win, the dooming actions, the deaths, the
 * shortest win) must be the same, and the default must never have more states. Also with --no-por, so the reduction's
 * bookkeeping of events (a move that changes an event is never reused) is crossed with it.
 *
 *   node --test tools/test/softlock-search-events.test.mjs
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { obj, door, pickup, adventure, run, msg, flagIs, has, setFlag, removeItem, hide, win } from './softlock-search-fixtures.mjs';

const flagNot = (flag, value = 'true') => ({ type: 'flag_not', flag, value });
const die = (reason) => ({ type: 'game_over', result: 'lose', reason });
const states = (out) => Number((out.match(/explored (\d+) states/) || [])[1] ?? NaN);
/** The answers, without the counts of states and soft-locked states (those are of the smaller graph). */
const answers = (out) => out.split('\n').filter((l) => !/^search: |^partial-order reduction:|^explored |^SOFT-LOCKED states|^layers: |^  … /.test(l)).join('\n');

function same(sc, ...args) {
  const runs = [run(sc, ...args), run(sc, ...args, '--keep-event-bits'), run(sc, ...args, '--no-por'), run(sc, ...args, '--keep-event-bits', '--no-por')];
  for (const r of runs) assert.equal(r.code, 0, `exit ${r.code}\n${r.out}\n${r.err}`);
  const [a, b, c, d] = runs;
  assert.equal(answers(a.out), answers(b.out), `only the read bits and both bits differ\n--- read bits\n${a.out}\n--- both bits\n${b.out}`);
  assert.equal(answers(a.out), answers(c.out), `the read bits with and without the reduction differ\n${c.out}`);
  assert.equal(answers(b.out), answers(d.out));
  assert.equal(states(a.out), states(c.out));
  assert.equal(states(b.out), states(d.out));
  assert.ok(states(a.out) <= states(b.out), `never more states (${states(a.out)} against ${states(b.out)})`);
  const locked = (o) => /SOFT-LOCKED states: 0\b/.test(o);
  assert.equal(locked(a.out), locked(b.out), 'a soft-lock is found either way');
  return { a, b };
}

// A cold hall: a draft (repeatable: every time he walks in) chills him; the coat on the hook in the first room warms him
// again. The door out needs the lamp and to be warm. The draft's "fired" bit is never read: keeping it splits every
// state after his first visit to the hall from the same state before it.
const coldHall = ({ oneShot = false, wasteful = false } = {}) => {
  const sc = adventure({
    views: [{ id: 'a', objects: ['door', 'coat', 'lamp', 'out', ...(wasteful ? ['fire'] : [])] }, { id: 'hall', objects: ['back', 'shelf'] }],
    items: ['lamp', 'oil'],
    objects: [
      door('door', 'hall'), door('back', 'a'), pickup('lamp', 'lamp'), pickup('shelf', 'oil'),
      obj('coat', [{ verb: 'hand', when: [flagIs('cold')], then: [setFlag('cold', 'false'), msg('Warm.')] }]),
      obj('out', [{ verb: 'hand', when: [has('lamp'), has('oil'), flagNot('cold')], then: [win] }]),
      ...(wasteful ? [obj('fire', [{ verb: 'use_item', item: 'oil', then: [removeItem('oil'), msg('Whoosh.')] }])] : []),
    ],
  });
  sc.flags = { cold: 'false' };
  sc.events = [{ id: 'draft', one_shot: oneShot, trigger: { type: 'view_is', view: 'hall' }, effects: [setFlag('cold'), msg('A draft.')] }];
  return sc;
};

test('a repeatable event: its "fired" bit is left out, fewer states, the same answers', () => {
  const { a, b } = same(coldHall(), '--goal', 'win');
  assert.match(a.out, /start state can win: YES/);
  assert.match(a.out, /SOFT-LOCKED states: 0/);
  assert.ok(states(a.out) < states(b.out), `fewer states (${states(a.out)} against ${states(b.out)})\n${a.out}\n${b.out}`);
});

test('a repeatable event with a soft-lock: the same dooming action either way', () => {
  const { a } = same(coldHall({ wasteful: true }), '--goal', 'win');
  assert.match(a.out, /dooming action: USE oil ON fire/);
});

test('a one_shot event: "fired" is kept, its "held" bit always equals it (checked on every move)', () => {
  const { a, b } = same(coldHall({ oneShot: true }), '--goal', 'win');
  assert.doesNotMatch(a.out + a.err, /internal: one_shot event/);
  assert.equal(states(a.out), states(b.out), 'nothing to leave out: the held bit always equals the fired bit');
});

test('a repeatable event that kills: deaths are the same either way', () => {
  // the alarm sounds every time he walks into the vault once it is armed
  const sc = adventure({
    views: [{ id: 'lobby', objects: ['button', 'cash', 'vault_door', 'reset'] }, { id: 'vault', objects: ['gold', 'out'] }],
    items: ['cash'],
    objects: [
      obj('button', [{ verb: 'hand', then: [setFlag('armed')] }]), obj('reset', [{ verb: 'hand', then: [setFlag('armed', 'false')] }]),
      pickup('cash', 'cash'), door('vault_door', 'vault'), door('out', 'lobby'),
      obj('gold', [{ verb: 'hand', when: [has('cash')], then: [win] }]),
    ],
  });
  sc.events = [
    { id: 'alarm', trigger: { type: 'all_of', conditions: [{ type: 'view_is', view: 'vault' }, flagIs('armed')] }, effects: [die('The alarm.')] },
    { id: 'hum', trigger: { type: 'view_is', view: 'vault' }, effects: [hide('cash')] },
  ];
  const { a } = same(sc, '--goal', 'win');
  assert.match(a.out, /☠ .*The alarm\./);
});

test('an item an event gives can be used: its use_item moves are not pruned as unobtainable', () => {
  // walking into the hall gives the key (an event); the key opens the chest, which wins
  const sc = adventure({
    views: [{ id: 'yard', objects: ['to_hall'] }, { id: 'hall', objects: ['chest'] }],
    items: ['key'],
    objects: [door('to_hall', 'hall'), obj('chest', [{ verb: 'use_item', item: 'key', then: [win] }])],
  });
  sc.events = [{ id: 'gift', one_shot: true, trigger: { type: 'view_is', view: 'hall' }, effects: [{ type: 'add_item', item: 'key' }] }];
  const r = run(sc, '--goal', 'win');
  assert.equal(r.code, 0, `${r.out}\n${r.err}`);
  assert.match(r.out, /start state can win: YES/);
  assert.match(r.out, /SOFT-LOCKED states: 0\b/);
  // the same item given only by the start (a dev_skip shortcut): usable too
  const sc2 = adventure({ views: [{ id: 'hall', objects: ['chest'] }], items: ['key'], objects: [obj('chest', [{ verb: 'use_item', item: 'key', then: [win] }])],
    devSkip: [{ label: 'Skip: key', effects: [{ type: 'add_item', item: 'key' }] }] });
  const r2 = run(sc2, '--goal', 'win', '--from-dev-skip');
  assert.match(r2.out, /start state can win: YES/, `${r2.out}\n${r2.err}`);
});
