#!/usr/bin/env node
/**
 * Tests for the soft-lock search's "warn, then kill" fold: a hazard whose first careless try only warns (a line and
 * the flag set) and whose second plays the death and the lose card. The search starts with the warning heard; the
 * answers (whether the start can win, soft-locks, the shortest win, the deaths) must match --no-fold-warn and --no-fold,
 * with fewer states. And --then reaches every --milestones segment.
 *
 *   node --test tools/test/softlock-search-fold-warn.test.mjs
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { obj, adventure, run, msg, flagIs, setFlag, go, win } from './softlock-search-fixtures.mjs';

const flagNot = (flag, value = 'true') => ({ type: 'flag_not', flag, value });
const lose = (reason) => ({ type: 'game_over', result: 'lose', reason });
const num = (out, re) => { const m = out.match(re); return m ? Number(m[1].replace(/,/g, '')) : null; };
const parse = (r) => ({
  ...r,
  states: num(r.out, /explored (\d+) states/), canWin: /start state can win: YES/.test(r.out), exhaustive: /\(exhaustive\)/.test(r.out),
  shortest: num(r.out, /shortest win \((\d+) /),
  locked: Number((r.out.match(/SOFT-LOCKED states: (\d+)/) || [])[1]),
  deaths: Number((r.out.match(/deaths reachable \((\d+)\)/) || [])[1]),
  folded: (r.out.match(/folded \d+ first-time flags[^:]*: (.*)/) || [])[1]?.split(', ') ?? [],
});
/** A hazard as the Marguerite writes it: warn and set the flag, else stage the death and show the card. */
const hazard = (flag, warn, death) => ({ type: 'conditional_effect', when: [flagNot(flag)], then: [setFlag(flag), msg(warn)], else: death });
const posed = (reason) => [{ type: 'visual_cue', cue: 'shake' }, { type: 'play_pose', steps: [{ sprite_set: 'collapse', seconds: 1.4 }], then: [lose(reason)] }];

// The deck: a grouper (Hand warns, then bites; Hand also says hello, as Talk does) and a boots-off button (warns, then
// she shoots to the surface). The hatch opens once she has met the grouper, and the hold's chest wins.
const deck = ({ talkGated = false, elseCounts = false } = {}) => {
  const sc = adventure({
    views: [{ id: 'deck', objects: ['grouper', 'hatch'] }, { id: 'hold', objects: ['chest'] }],
    objects: [
      obj('grouper', [
        { verb: 'talk', when: talkGated ? [flagIs('hatch_seen')] : [], then: [setFlag('met'), msg('He gulps at me.')] },
        { verb: 'hand', then: [setFlag('met'), { type: 'play_sound', sound: 'grouper.mp3' },
          hazard('grouper_warned', 'He snaps an inch from my glove.', [...(elseCounts ? [setFlag('hatch_seen')] : []), ...posed('He keeps the glove.')])] },
      ]),
      obj('hatch', [
        { verb: 'look', then: [setFlag('hatch_seen'), msg('A hatch.')] },
        { verb: 'move', when: [flagIs('met')], then: [go('hold')] },
      ]),
      obj('chest', [{ verb: 'hand', then: [win] }]),
    ],
  });
  sc.character = { name: 'Ida', sprite_sets: { idle: { image: 'idle.png', frame_width: 10, frame_height: 10 }, collapse: { image: 'collapse.png', frame_width: 10, frame_height: 10 } } };
  sc.setting.actions = [{ id: 'boots_off', label: 'Boots off', when: [{ type: 'view_is', view: 'deck' }],
    effects: [hazard('corked', 'Boots on in open water!', [{ type: 'traverse', path: [[480, -120]], seconds: 1.6, hide_at_end: true, then: [lose('Up like a cork.')] }])] }];
  return sc;
};
const three = (sc, ...args) => [parse(run(sc, ...args)), parse(run(sc, ...args, '--no-fold-warn')), parse(run(sc, ...args, '--no-fold'))];
const same = (a, b) => { for (const k of ['canWin', 'shortest', 'deaths', 'exhaustive']) assert.deepEqual(a[k], b[k], `${k} differs\n--- a\n${a.out}\n--- b\n${b.out}`); assert.equal(a.locked > 0, b.locked > 0); };

test('a staged hazard, one in a player action and one whose move also says hello, fold: fewer states, the same answers', () => {
  const [a, older, none] = three(deck(), '--goal', 'win', '--all-deaths');
  assert.ok(a.canWin && a.exhaustive, a.out);
  assert.deepEqual([...a.folded].sort(), ['corked', 'grouper_warned'], a.out);
  assert.ok(!older.folded.includes('corked') && !older.folded.includes('grouper_warned'), older.out);
  same(a, older); same(a, none);
  assert.equal(a.deaths, 2, 'both deaths stay reachable and reported');
  assert.ok(a.states * 2 <= older.states, `the fold at least halves the states: ${a.states} vs ${older.states}`);
});

test('a hazard whose extra flag no unconditional answer sets, or whose death does something that counts, stays unfolded', () => {
  const [gated, gOlder] = three(deck({ talkGated: true }), '--goal', 'win', '--all-deaths');
  assert.ok(!gated.folded.includes('grouper_warned'), gated.out);
  assert.ok(gated.folded.includes('corked'), gated.out);
  same(gated, gOlder);
  const [counts, cOlder] = three(deck({ elseCounts: true, talkGated: true }), '--goal', 'win', '--all-deaths');
  assert.ok(!counts.folded.includes('grouper_warned'), counts.out);
  same(counts, cOlder);
});

test('--milestones passes --then to every segment, the start included', () => {
  const sc = deck();
  sc.setting.dev_skip = [{ label: 'Skip: in the hold', effects: [setFlag('met'), go('hold')] }];
  // --then opens a second hold door only a segment that ran it can use; without it the hatch needs the grouper first
  const then = JSON.stringify([setFlag('met')]);
  const r = run(sc, '--milestones', '--order', 'start,0', '--then', then);
  assert.equal(r.code, 0, r.out + r.err);
  const first = r.out.match(/^\| 1 +\| .+? +\| [\d,]+ +\| \d+ +\| \w+ +\| (\S+) +\|/m);
  assert.equal(first?.[1], '1', `with met set by --then the start segment is one move (through the hatch)\n${r.out}`);
  const plain = run(sc, '--milestones', '--order', 'start,0');
  assert.equal(plain.out.match(/^\| 1 +\| .+? +\| [\d,]+ +\| \d+ +\| \w+ +\| (\S+) +\|/m)?.[1], '2', plain.out);
});

test('a warning choice folds when the choice it warns about stages the death in a pose (the card in its then)', () => {
  // Blackmarsh's Kroll: "Tell him what you think" only warns the first time; once warned, "All of it." plays Gus's
  // idle steps (Kroll at the window, a shake) and the card in the pose's then. The staging must not stop the fold.
  const staged = (reason) => [{ type: 'play_pose', steps: [{ sprite_set: 'idle', seconds: 1.2, effects: [{ type: 'visual_cue', cue: 'shake' }] }], then: [lose(reason)] }];
  const sc = adventure({
    views: [{ id: 'cell', objects: ['door', 'grille'] }],
    objects: [
      obj('door', [{ verb: 'talk', then: [{ type: 'show_dialogue', prompt: 'Kroll waits.', choices: [
        { label: 'Tell him what you think.', when: [flagNot('jab_warned')], then: [msg('"Nothing, Sergeant."'), setFlag('jab_warned')] },
        { label: 'Tell him what you think. All of it.', when: [flagIs('jab_warned')], then: staged('Extended Stay') },
        { label: 'Never mind.', then: [] },
      ] }] }]),
      obj('grille', [{ verb: 'hand', then: [win] }]),
    ],
  });
  sc.character = { name: 'Gus', sprite_sets: { idle: { image: 'idle.png', frame_width: 10, frame_height: 10 } } };
  const [a, , none] = three(sc, '--goal', 'win', '--all-deaths');
  assert.ok(a.canWin && a.exhaustive, a.out);
  assert.ok(a.folded.includes('jab_warned'), a.out);
  assert.ok(!none.folded.length, none.out);
  same(a, none);
  assert.equal(a.deaths, 1, 'the staged death stays reachable and reported');
});
