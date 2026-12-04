#!/usr/bin/env node
/**
 * Tests for the soft-lock search's exact reductions: folded first-time flags (a warning the player may or may not have
 * heard yet) and inlined dialogues and keypads (a conversation in progress is not kept as a state). Each fixture is
 * searched with them (the default) and without (--no-fold --no-inline); the answers must agree: whether the start can
 * win, whether anything soft-locks, the shortest win, the deaths. Only the number of states may differ (fewer).
 *
 *   node --test tools/test/softlock-search-reductions.test.mjs
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { obj, door, pickup, scenario, run, msg, flagIs, has, setFlag, addItem, removeItem, hide, win } from './softlock-search-fixtures.mjs';

const flagNot = (flag, value = 'true') => ({ type: 'flag_not', flag, value });
const die = (reason) => ({ type: 'game_over', result: 'lose', reason });
const num = (out, re) => { const m = out.match(re); return m ? Number(m[1].replace(/,/g, '')) : null; };
const parse = (r) => ({
  ...r,
  states: num(r.out, /explored (\d+) states/), canWin: /start state can win: YES/.test(r.out), exhaustive: /\(exhaustive\)/.test(r.out),
  shortest: num(r.out, /shortest win \((\d+) /),
  locked: Number((r.out.match(/SOFT-LOCKED states: (\d+)/) || [])[1]),
  deaths: Number((r.out.match(/deaths reachable \((\d+)\)/) || [])[1]),
  folded: (r.out.match(/folded \d+ first-time flags[^:]*: (.*)/) || [])[1]?.split(', ') ?? [],
  route: (r.out.match(/shortest win \(\d+[^\n]*\n((?:  .*\n?)*)/) || [])[1]?.trim().split(/\n\s*/) ?? [],
});
/** Search with and without the reductions; they must agree on everything but the number of states. */
function compare(sc, ...args) {
  const a = parse(run(sc, ...args)), b = parse(run(sc, ...args, '--no-fold', '--no-inline'));
  for (const k of ['canWin', 'shortest', 'deaths', 'exhaustive']) assert.deepEqual(a[k], b[k], `reduced and full disagree on ${k}\n--- reduced\n${a.out}\n--- full\n${b.out}`);
  assert.equal(a.locked > 0, b.locked > 0, `reduced and full disagree on whether anything soft-locks\n--- reduced\n${a.out}\n--- full\n${b.out}`);
  assert.ok(a.states <= b.states, `the reductions never add states (${a.states} > ${b.states})`);
  return { a, b };
}

// A cell: a vent to crawl into once a dummy is in the bunk. Trying it before warns once ("they'd see the empty bunk");
// after the warning, crawling with no dummy is a death. A kroll at the door warns before a fatal insult (a dialogue).
const cell = ({ throwable = false, warnAlsoGives = false, readElsewhere = false } = {}) => scenario({
  views: [{ id: 'cell', objects: ['vent', 'bunk', 'pillow', 'kroll', ...(throwable ? ['toilet'] : []), ...(readElsewhere ? ['bell'] : [])] }],
  items: ['pillow_item', 'coin'],
  objects: [
    obj('vent', [
      { verb: 'move', when: [flagNot('dummy'), flagNot('vent_warned')], then: [msg('They would see the empty bunk.'), setFlag('vent_warned'), ...(warnAlsoGives ? [addItem('coin')] : [])] },
      { verb: 'move', when: [flagNot('dummy')], then: [die('The count found the empty bunk.')] },
      { verb: 'move', when: [], then: [win] },
    ]),
    obj('bunk', [{ verb: 'use_item', item: 'pillow_item', then: [removeItem('pillow_item'), setFlag('dummy'), msg('A dummy.')] }]),
    pickup('pillow', 'pillow_item', [flagIs('knows_count')]),   // he takes the pillow once he knows when the count is
    obj('kroll', [{ verb: 'talk', then: [{ type: 'show_dialogue', prompt: '"What?"', choices: [
      { label: 'Ask about the count', then: [msg('"Two a.m."'), setFlag('knows_count')] },
      { label: 'Insult him', then: [{ type: 'conditional_effect', when: [flagNot('jab_warned')], then: [msg('Better not.'), setFlag('jab_warned')], else: [die('Kroll did not like that.')] }] },
    ] }] }]),
    ...(throwable ? [obj('toilet', [{ verb: 'use_item', item: 'pillow_item', then: [removeItem('pillow_item'), msg('Flushed.')] }])] : []),
    ...(readElsewhere ? [obj('bell', [{ verb: 'hand', when: [flagIs('vent_warned')], then: [setFlag('dummy')] }])] : []),
  ],
});

test('a warning flag is folded, and the answers are the same', () => {
  const { a, b } = compare(cell(), '--goal', 'win');
  assert.ok(a.canWin); assert.equal(a.locked, 0);
  assert.ok(a.folded.includes('vent_warned'), a.out);
  assert.ok(a.folded.includes('jab_warned'), 'a warning under a dialogue choice whose other branch is a death');
  assert.ok(a.states < b.states, `${a.states} < ${b.states}`);
  assert.equal(a.deaths, 2);
});

test('a soft-lock is still found with the reductions on', () => {
  const { a } = compare(cell({ throwable: true }), '--goal', 'win');
  assert.ok(a.locked > 0);
  assert.match(a.out, /dooming action: USE pillow_item ON toilet/);
});

test('a "warning" that also does something that counts is not folded', () => {
  const { a } = compare(cell({ warnAlsoGives: true }), '--goal', 'item:coin');
  assert.ok(!a.folded.includes('vent_warned'), a.out);
});

test('a flag read anywhere but its warning is not folded', () => {
  const { a } = compare(cell({ readElsewhere: true }), '--goal', 'win');
  assert.ok(!a.folded.includes('vent_warned'), a.out);
});

test('the printed route plays in the real game: a warned click is said twice', () => {
  // the only way out is through the warning: try the vent (warned), then crawl after the dummy... here, no dummy needed
  const sc = scenario({
    views: [{ id: 'room', objects: ['hatch'] }],
    objects: [obj('hatch', [
      { verb: 'move', when: [flagNot('hatch_warned')], then: [msg('Careful: it is a long drop.'), setFlag('hatch_warned')] },
      { verb: 'move', when: [], then: [win] },
    ])],
  });
  const { a, b } = compare(sc, '--goal', 'win');
  assert.ok(a.folded.includes('hatch_warned'));
  assert.deepEqual(a.route, ['MOVE hatch', 'MOVE hatch']);
  assert.equal(a.shortest, b.shortest);
});

// Dialogues: a guard who gives the key, a choice that throws it away again (a soft-lock), nested dialogues
const guard = (throwAway) => scenario({
  views: [{ id: 'yard', objects: ['guard', 'gate'] }],
  items: ['key'],
  objects: [
    obj('guard', [{ verb: 'talk', then: [{ type: 'show_dialogue', prompt: 'Yes?', choices: [
      { label: 'The key, please', when: [flagNot('keyless')], then: [addItem('key')] },
      { label: 'Tell me more', then: [{ type: 'show_dialogue', prompt: 'About what?', choices: [
        { label: 'The weather', then: [msg('Grey.')] },
        { label: 'Your mother', then: [die('Wrong subject.')] },
        ...(throwAway ? [{ label: 'Take the key back', then: [removeItem('key'), setFlag('keyless')] }] : []),
      ] }] },
    ] }] }]),
    obj('gate', [{ verb: 'use_item', item: 'key', then: [win] }]),
  ],
});

test('dialogues are inlined: fewer states, the same answers, every click counted in the route', () => {
  const { a, b } = compare(guard(false), '--goal', 'win');
  assert.ok(a.states < b.states, `${a.states} < ${b.states}`);
  assert.equal(a.shortest, 3);   // TALK guard, CHOOSE the key, USE key ON gate
  assert.deepEqual(a.route, ['TALK guard', 'CHOOSE "The key, please"', 'USE key ON gate']);
  assert.equal(a.deaths, 1);
});

test('a soft-lock made inside a nested dialogue is still found', () => {
  const { a } = compare(guard(true), '--goal', 'win');
  assert.ok(a.locked > 0, a.out);
  assert.match(a.out, /dooming action: .*CHOOSE "Take the key back"/);
});

test('a warning choice and the fatal choice it unlocks (offered once warned) fold too', () => {
  const sc = scenario({
    views: [{ id: 'cell', objects: ['kroll', 'door'] }],
    objects: [
      obj('kroll', [{ verb: 'talk', then: [{ type: 'show_dialogue', prompt: '"Well?"', choices: [
        { label: 'Tell him what you think', when: [flagNot('jab_warned')], then: [msg('Careful.'), setFlag('jab_warned')] },
        { label: 'Tell him all of it', when: [flagIs('jab_warned')], then: [die('Kroll did not like that.')] },
        { label: 'Ask to go out', then: [setFlag('out')] },
      ] }] }]),
      obj('door', [{ verb: 'move', when: [flagIs('out')], then: [win] }]),
    ],
  });
  const { a } = compare(sc, '--goal', 'win');
  assert.ok(a.folded.includes('jab_warned'), a.out);
  assert.equal(a.deaths, 1);
});

// A first line said on the way through a door (the Harvest's "… that's what I'm calling them. The Choir."): the door
// moves you either way, and the first time it also sets the flag
const corridor = (elseGives) => scenario({
  views: [{ id: 'hold', objects: ['arch', 'locker'] }, { id: 'hall', objects: ['back', 'hatch'] }],
  items: ['coin'],
  objects: [
    obj('arch', [{ verb: 'move', then: [{ type: 'set_view', view: 'hall' }, { type: 'conditional_effect', when: [flagNot('choir_named')],
      then: [msg('A choir that never stops. The Choir.'), setFlag('choir_named')], else: [msg('The humming corridor.'), ...(elseGives ? [addItem('coin')] : [])] }] }]),
    obj('back', [{ verb: 'move', then: [{ type: 'set_view', view: 'hold' }] }]),
    pickup('locker', 'coin'),
    obj('hatch', [{ verb: 'use_item', item: 'coin', then: [win] }]),
  ],
});

test('a first line said on the way through a door folds, though the door also moves you', () => {
  const { a, b } = compare(corridor(false), '--goal', 'win');
  assert.ok(a.folded.includes('choir_named'), a.out);
  assert.ok(a.states < b.states, `${a.states} < ${b.states}`);
});

test('a first line whose other branch does something that counts is not folded', () => {
  const { a } = compare(corridor(true), '--goal', 'win');
  assert.ok(!a.folded.includes('choir_named'), a.out);
});
