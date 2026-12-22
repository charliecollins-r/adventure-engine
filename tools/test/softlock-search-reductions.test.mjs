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
import { spawnSync } from 'child_process';
import { writeFileSync } from 'fs';
import { join } from 'path';
import { obj, door, pickup, adventure, run, msg, flagIs, has, setFlag, addItem, removeItem, hide, win, TOOL, dir } from './softlock-search-fixtures.mjs';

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
  const a = parse(run(sc, ...args)), b = parse(run(sc, ...args, '--no-fold', '--no-inline', '--no-retire'));
  for (const k of ['canWin', 'shortest', 'deaths', 'exhaustive']) assert.deepEqual(a[k], b[k], `reduced and full disagree on ${k}\n--- reduced\n${a.out}\n--- full\n${b.out}`);
  assert.equal(a.locked > 0, b.locked > 0, `reduced and full disagree on whether anything soft-locks\n--- reduced\n${a.out}\n--- full\n${b.out}`);
  assert.ok(a.states <= b.states, `the reductions never add states (${a.states} > ${b.states})`);
  return { a, b };
}

// A cell: a vent to crawl into once a dummy is in the bunk. Trying it before warns once ("they'd see the empty bunk");
// after the warning, crawling with no dummy is a death. A kroll at the door warns before a fatal insult (a dialogue).
const cell = ({ throwable = false, warnAlsoGives = false, readElsewhere = false } = {}) => adventure({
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
  const sc = adventure({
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
const guard = (throwAway) => adventure({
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
  const sc = adventure({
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
const corridor = (elseGives) => adventure({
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

// Retired variables (with king: a chess piece to take off the board and drop in a box, that the saw needs while the grille
// is bolted and nothing asks about after). Preacher's cover counts only while the grille is still bolted (sawing without it is a death).
// Once the grille is cut nothing reads it again, so whether he still covers is dropped from the state. The player can
// ask him to cover and to stop as often as he likes, and flush the toilet, so the plain state space has every mix.
const setState = (object, state) => ({ type: 'set_state', object, state });
const stateIs = (object, state) => ({ type: 'object_state', object, state });
const grille = ({ unguardedRead = false, rebolt = false, king = false } = {}) => adventure({
  views: [{ id: 'cell', objects: ['grille', 'preacher', 'toilet', ...(unguardedRead ? ['bell'] : []), ...(king ? ['board', 'box'] : [])] }],
  items: ['blade', 'king'],
  objects: [
    obj('grille', [
      { verb: 'use_item', item: 'blade', when: [stateIs('grille', 'bolted'), flagIs('cover'), ...(king ? [has('king')] : [])], then: [setState('grille', 'cut')] },
      { verb: 'use_item', item: 'blade', when: [stateIs('grille', 'bolted')], then: [die('The saw rang down the tier.')] },
      { verb: 'move', when: [stateIs('grille', 'cut')], then: [win] },
      ...(rebolt ? [{ verb: 'hand', when: [stateIs('grille', 'cut')], then: [setState('grille', 'bolted')] }] : []),
    ]),
    obj('preacher', [{ verb: 'talk', then: [{ type: 'show_dialogue', prompt: '"Son?"', choices: [
      { label: 'Cover me tonight', then: [setFlag('cover')] },
      { label: 'Never mind the cover', then: [setFlag('cover', 'false')] },
      { label: 'A blade?', then: [addItem('blade')] },
    ] }] }]),
    obj('toilet', [
      { verb: 'hand', when: [stateIs('toilet', 'dry')], then: [setState('toilet', 'full')] },
      { verb: 'hand', when: [stateIs('toilet', 'full')], then: [setState('toilet', 'dry')] },
    ]),
    ...(king ? [obj('board', [{ verb: 'hand', then: [addItem('king')] }]), obj('box', [{ verb: 'hand', then: [removeItem('king')] }])] : []),
    ...(unguardedRead ? [obj('bell', [{ verb: 'hand', when: [flagIs('cover')], then: [{ type: 'set_view', view: 'cell' }, addItem('blade')] }])] : []),
  ],
});
grille.prep = (sc) => { for (const o of sc.objects) o.initial_state = o.id === 'grille' ? 'bolted' : o.id === 'toilet' ? 'dry' : 'default'; return sc; };
const retiredOf = (out) => (out.match(/retiring: \d+ variables[^(]*\((.*)\)/) || [])[1]?.split(', ') ?? [];
const compareRetire = (sc, ...args) => {
  const a = parse(run(sc, ...args)), b = parse(run(sc, ...args, '--no-retire'));
  for (const k of ['canWin', 'shortest', 'deaths', 'exhaustive']) assert.deepEqual(a[k], b[k], `retired and full disagree on ${k}\n--- retired\n${a.out}\n--- full\n${b.out}`);
  assert.equal(a.locked > 0, b.locked > 0, `retired and full disagree on whether anything soft-locks\n--- retired\n${a.out}\n--- full\n${b.out}`);
  assert.ok(a.states <= b.states, `retiring never adds states (${a.states} > ${b.states})`);
  return { a, b };
};

test('a variable read only behind a guard that can never come back retires: fewer states, the same answers', () => {
  const { a, b } = compareRetire(grille.prep(grille()), '--goal', 'win');
  assert.deepEqual(retiredOf(a.out), ['cover'], a.out);
  assert.ok(a.states < b.states, `${a.states} < ${b.states}`);
  assert.ok(a.canWin); assert.equal(a.locked, 0); assert.equal(a.deaths, 1);
});

test('a variable read with no such guard does not retire', () => {
  const { a } = compareRetire(grille.prep(grille({ unguardedRead: true })), '--goal', 'win');
  assert.ok(!retiredOf(a.out).includes('cover'), a.out);
});

test('a guard that can come back (the grille bolted again) retires nothing', () => {
  const { a, b } = compareRetire(grille.prep(grille({ rebolt: true })), '--goal', 'win');
  assert.ok(!retiredOf(a.out).includes('cover') || a.states === b.states, a.out);
});

test('a value graph that is wrong is caught on the move and dropped, and the answers stay the same', () => {
  const sc = grille.prep(grille({ rebolt: true }));
  const p = join(dir, 'rebolt.json'); writeFileSync(p, JSON.stringify(sc));
  const r = spawnSync(process.execPath, [TOOL, p, '--goal', 'win'], { encoding: 'utf8', env: { ...process.env, SOFTLOCK_TEST_HIDE_WRITE: 's:grille=bolted' } });
  assert.match(r.stdout, /s:grille moved where its value graph says it can't: searching again without its graph/, r.stdout);
  const a = parse({ out: r.stdout }), b = parse(run(sc, '--goal', 'win', '--no-retire'));
  for (const k of ['canWin', 'shortest', 'deaths', 'exhaustive', 'states']) assert.deepEqual(a[k], b[k], k);
});

test('a line that only says something does not count as a read; a game_over text does', () => {
  const sc = grille.prep(grille());
  // the toilet's look says one thing or another depending on the cover: said, never asked
  sc.objects.find((o) => o.id === 'toilet').interactions.push({ verb: 'hand', when: [], then: [{ type: 'conditional_effect', when: [flagIs('cover')], then: [msg('Ssh.')], else: [msg('Flush.')] }] });
  assert.deepEqual(retiredOf(run(sc, '--goal', 'win').out), ['cover']);
  // a death that depends on the cover keeps it (a read with no guard)
  sc.views[0].objects.push('bell');
  sc.objects.push(obj('bell', [{ verb: 'hand', then: [{ type: 'conditional_effect', when: [flagIs('cover')], then: [die('Preacher sang too loud.')], else: [msg('Ding.'), addItem('blade')] }] }]));
  const { a } = compareRetire(sc, '--goal', 'win');
  assert.ok(!retiredOf(a.out).includes('cover'), a.out);
});

test('an item that only conditions ask about (nothing uses it) retires too', () => {
  const { a, b } = compareRetire(grille.prep(grille({ king: true })), '--goal', 'win');
  assert.ok(retiredOf(a.out).includes('king'), a.out);
  assert.ok(a.states < b.states, `${a.states} < ${b.states}`);
});

// A yard: Shoes says his first line once, with a reaction (play_animation, a nod); the gate lets you out while the
// guard is away. Shoes's own visibility is in the state (the slot closes on him), so the reaction folds only because it
// plays on the thing clicked (his second answer, the pass, is what puts the line's flag in the state): showing what is already shown changes nothing. A reaction that shows the hidden guard
// does change what can happen (the gate is deadly with him there), so that first line stays in the state.
const yard = ({ reactOn = 'shoes' } = {}) => {
  const o = obj('guard', []); o.initially_visible = false;
  return adventure({
    views: [{ id: 'yard', objects: ['shoes', 'slot', 'guard', 'gate'] }],
    items: ['pass'],
    objects: [
      obj('shoes', [
        { verb: 'talk', when: [flagNot('heard')], then: [{ type: 'play_animation', object: reactOn, frames: [1, 2, 1], fps: 4 }, msg('"I owe you, D-14."'), setFlag('heard')] },
        { verb: 'talk', when: [], then: [msg('"Here. Go on, then."'), addItem('pass')] },
      ]),
      obj('slot', [{ verb: 'hand', when: [], then: [hide('shoes')] }]),
      o,
      obj('gate', [
        { verb: 'move', when: [{ type: 'object_visible', object: 'guard' }], then: [die('The guard was right there.')] },
        { verb: 'move', when: [{ type: 'object_visible', object: 'shoes' }, has('pass')], then: [win] },
        { verb: 'move', when: [], then: [msg('Not without a word from Shoes.')] },
      ]),
    ],
  });
};

test('a first line with a reaction on the thing clicked folds: the same answers', () => {
  const { a, b } = compare(yard(), '--goal', 'win');
  assert.ok(a.folded.includes('heard'), a.out);
  assert.ok(a.canWin); assert.equal(a.locked > 0, b.locked > 0);
  assert.ok(a.states < b.states, `${a.states} < ${b.states}`);
});

test('a first line whose reaction shows a hidden thing that matters is not folded', () => {
  const { a } = compare(yard({ reactOn: 'guard' }), '--goal', 'win');
  assert.ok(!a.folded.includes('heard'), a.out);
});
