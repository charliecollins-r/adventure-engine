#!/usr/bin/env node
/**
 * Tests for the soft-lock search's partial-order reduction (a move that commutes with the move that reached a state is
 * not run again: its result is read off the sibling) and for events being part of the state. Each fixture is searched
 * with the reduction (the default), without it (--no-por), and with --check-por (the skipped moves run anyway and must
 * land where their siblings said). The reduction skips running moves, never edges: the output must be the same line for
 * line, but for the timing and the reduction's own line.
 *
 *   node --test tools/test/softlock-search-por.test.mjs
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { obj, door, pickup, adventure, run, msg, flagIs, has, setFlag, addItem, removeItem, hide, win } from './softlock-search-fixtures.mjs';

const flagNot = (flag, value = 'true') => ({ type: 'flag_not', flag, value });
const die = (reason) => ({ type: 'game_over', result: 'lose', reason });
const go = (view) => ({ type: 'set_view', view });
const skipped = (out) => Number((out.match(/partial-order reduction: ([\d,]+) of/) || [])[1]?.replace(/,/g, '') ?? NaN);
const strip = (out) => out.split('\n').filter((l) => !/^search: |^partial-order reduction:/.test(l)).join('\n');

/** Search with the reduction, without it, and checked; all three must print the same answers. */
function same(sc, ...args) {
  const a = run(sc, ...args), b = run(sc, ...args, '--no-por'), c = run(sc, ...args, '--check-por');
  for (const r of [a, b, c]) assert.equal(r.code, 0, `exit ${r.code}\n${r.out}\n${r.err}`);
  assert.equal(strip(a.out), strip(b.out), `with and without the reduction differ\n--- with\n${a.out}\n--- without\n${b.out}`);
  assert.equal(strip(c.out), strip(b.out), `--check-por and --no-por differ\n--- check\n${c.out}`);
  assert.match(c.out, /--check-por: [\d,]+ run anyway, every one landed where its sibling said/);
  assert.doesNotMatch(b.out, /^partial-order reduction:/m);
  return { a, b, c, skipped: skipped(a.out) };
}

// A workshop: four things to pick up in any order, a lamp to look at (a Look changes nothing), a drawer that takes the
// key and gives the gear, and a machine that needs the gear, the spring and the oil can.
const workshop = ({ wasteful = false } = {}) => adventure({
  views: [{ id: 'shop', objects: ['key', 'spring', 'oil', 'rag', 'lamp', 'drawer', 'machine', ...(wasteful ? ['stove'] : [])] }],
  items: ['key', 'spring', 'oil', 'rag', 'gear'],
  objects: [
    pickup('key', 'key'), pickup('spring', 'spring'), pickup('oil', 'oil'), pickup('rag', 'rag'),
    obj('lamp', [{ verb: 'look', then: [msg('A lamp.')] }, { verb: 'hand', when: [has('rag')], then: [msg('Polished.'), setFlag('polished')] }]),
    obj('drawer', [{ verb: 'use_item', item: 'key', then: [removeItem('key'), addItem('gear'), msg('The gear.')] }]),
    obj('machine', [{ verb: 'hand', when: [has('gear'), has('spring'), has('oil'), flagIs('polished')], then: [win] }]),
    ...(wasteful ? [obj('stove', [{ verb: 'use_item', item: 'oil', then: [removeItem('oil'), msg('Whoosh.')] }])] : []),
  ],
});

test('independent pickups: moves are reused, and every answer is the plain search\'s', () => {
  const { a, skipped: n } = same(workshop(), '--goal', 'win');
  assert.match(a.out, /start state can win: YES/);
  assert.match(a.out, /SOFT-LOCKED states: 0/);
  assert.ok(n > 0, `some moves are read off a sibling\n${a.out}`);
});

test('a soft-lock is still found, with the same dooming action', () => {
  const { a } = same(workshop({ wasteful: true }), '--goal', 'win');
  assert.match(a.out, /dooming action: USE oil ON stove/);
});

test('removing an item that is not held does not commute with taking it', () => {
  // the bin throws the coin away whether or not it is held; picking the coin up after or before differ
  const sc = adventure({
    views: [{ id: 'room', objects: ['coin', 'bin', 'slot'] }],
    items: ['coin'],
    objects: [
      obj('coin', [{ verb: 'hand', when: [flagNot('coin_taken')], then: [addItem('coin'), setFlag('coin_taken')] }]),
      obj('bin', [{ verb: 'hand', then: [removeItem('coin'), msg('Emptied.')] }]),
      obj('slot', [{ verb: 'use_item', item: 'coin', then: [win] }]),
    ],
  });
  const { a } = same(sc, '--goal', 'win');
  assert.match(a.out, /dooming action: HAND bin/);
});

test('a conversation inlined into its choices is reused as one move; deaths and wins inside it stay', () => {
  const sc = adventure({
    views: [{ id: 'cell', objects: ['kroll', 'cup', 'spoon', 'grate'] }],
    items: ['cup', 'spoon'],
    objects: [
      pickup('cup', 'cup'), pickup('spoon', 'spoon'),
      obj('kroll', [{ verb: 'talk', then: [{ type: 'show_dialogue', prompt: '"What?"', choices: [
        { label: 'Ask about the count', then: [msg('"Two a.m."'), setFlag('knows_count')] },
        { label: 'Insult him', then: [die('Kroll did not like that.')] },
        { label: 'Bribe him', when: [has('cup')], then: [removeItem('cup'), setFlag('bribed')] },
      ] }] }]),
      obj('grate', [{ verb: 'use_item', item: 'spoon', when: [flagIs('knows_count'), flagIs('bribed')], then: [win] }]),
    ],
  });
  const { a, skipped: n } = same(sc, '--goal', 'win');
  assert.match(a.out, /deaths reachable \(1\)/);
  assert.match(a.out, /start state can win: YES/);
  assert.ok(n > 0, a.out);
});

test('keypads, rooms and Back: moves that change the room are never reused, and the answers still agree', () => {
  const sc = adventure({
    views: [{ id: 'hall', objects: ['note', 'safe_door', 'study_door', 'pen'] }, { id: 'study', objects: ['desk', 'hall_door'] },
      { id: 'safe', back_label: 'Back', objects: ['dial'] }],
    items: ['pen', 'deed'],
    widgets: [{ id: 'dial', type: 'keypad', config: { solution: '417' }, on_solve: [addItem('deed'), msg('Click.')] }],
    objects: [
      obj('note', [{ verb: 'look', then: [msg('417.'), setFlag('read_note')] }]),
      pickup('pen', 'pen'),
      door('safe_door', 'safe'), door('study_door', 'study'), door('hall_door', 'hall'),
      obj('dial', [{ verb: 'hand', then: [{ type: 'open_widget', widget: 'dial' }] }]),
      obj('desk', [{ verb: 'use_item', item: 'pen', when: [has('deed')], then: [win] }]),
    ],
  });
  same(sc, '--goal', 'win');
});

// Events: the engine runs them after every move; whether one has fired is part of the state, so a branch that took
// another way round still sets it off.
const lampRoom = (oneShot = true) => {
  const sc = adventure({
    views: [{ id: 'a', objects: ['door', 'lamp'] }, { id: 'hall', objects: ['exit', 'back'] }],
    items: ['lamp'],
    objects: [door('door', 'hall'), door('back', 'a'), pickup('lamp', 'lamp'), obj('exit', [{ verb: 'hand', when: [flagIs('lit'), has('lamp')], then: [win] }])],
  });
  sc.events = [{ id: 'light', one_shot: oneShot, trigger: { type: 'view_is', view: 'hall' }, effects: [setFlag('lit')] }];
  return sc;
};

test('a one-shot event fires in every branch that reaches it (it used to fire once for the whole search)', () => {
  const { a } = same(lampRoom(), '--goal', 'win');
  assert.match(a.out, /SOFT-LOCKED states: 0/, a.out);   // taking the lamp first, then the hall, still lights it
  assert.match(a.out, /start state can win: YES/);
});

test('an event that ends the game makes what its trigger reads count, and kills in every branch', () => {
  // the alarm kills you in the vault once it is armed; the cone must track "armed" though no interaction reads it
  const sc = adventure({
    views: [{ id: 'lobby', objects: ['button', 'cash', 'vault_door'] }, { id: 'vault', objects: ['gold', 'out'] }],
    items: ['cash', 'gold'],
    objects: [
      obj('button', [{ verb: 'hand', then: [setFlag('armed')] }]), pickup('cash', 'cash'),
      door('vault_door', 'vault'), door('out', 'lobby'),
      obj('gold', [{ verb: 'hand', when: [has('cash')], then: [win] }]),
    ],
  });
  sc.events = [{ id: 'alarm', trigger: { type: 'all_of', conditions: [{ type: 'view_is', view: 'vault' }, flagIs('armed')] }, effects: [die('The alarm.')] }];
  const { a } = same(sc, '--goal', 'win');
  assert.match(a.out, /cone of influence: 1 flags/, a.out);
  assert.match(a.out, /☠ .*The alarm\./);
  assert.match(a.out, /SOFT-LOCKED states: [1-9]/, 'pressing the button before taking the cash dooms the game');
  assert.match(a.out, /dooming action: HAND button/);
});

test('with meters the reduction is off and says why', () => {
  const sc = workshop();
  sc.meters = [{ id: 'breath', max: 50, start: 50, cost_per_move: 1, on_empty: [die('Out of breath.')] }];
  const r = run(sc, '--goal', 'win');
  assert.match(r.out, /partial-order reduction: off \(meters change on every move/);
});

test('a move that saves a checkpoint (a copy of the whole state) runs, and is never reused', () => {
  const sc = workshop();
  sc.objects.find((o) => o.id === 'spring').interactions[0].then.push({ type: 'set_checkpoint', id: 'spring', text: 'The spring' });
  const { a } = same(sc, '--goal', 'win');
  assert.doesNotMatch(a.out, /ENGINE THREW/);
  assert.match(a.out, /SOFT-LOCKED states: 0/);
});
