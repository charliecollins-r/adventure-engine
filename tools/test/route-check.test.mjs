// tools/playthrough/route-check.mjs: a route.json replayed through the engine in Node, failing at the first step a
// player couldn't take and when the route doesn't win.   node --test tools/test/route-check.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync, mkdirSync } from 'fs';
import { tmpdir } from 'os';
import { spawnSync } from 'child_process';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const TOOL = join(ROOT, 'tools', 'playthrough', 'route-check.mjs');
const obj = (id, interactions, extra = {}) => ({ id, name: id, description: `A ${id}.`, position: { x: 100, y: 100 }, size: { width: 50, height: 50 },
  visual: { color: '#fff', label: id }, initial_state: 'default', initially_visible: true, interactions, ...extra });
const msg = (text) => ({ type: 'message', text });

/** A cell with a guard who sells a key (a dialogue), a hidden note the key's use shows, a door that wins with it. */
function adventure() {
  return {
    schema_version: '1.0', metadata: { id: 'rc', title: 'Route check' },
    setting: { initial_view: 'cell' }, flags: {},
    items: [{ id: 'key', name: 'Key', description: 'A key.' }, { id: 'coin', name: 'Coin', description: 'A coin.' }],
    views: [{ id: 'cell', background_key: 'cell', objects: ['guard', 'door', 'note'] }],
    objects: [
      obj('guard', [{ verb: 'talk', when: [], then: [{ type: 'show_dialogue', prompt: 'Well?', choices: [
        { id: 'buy', label: 'Sell me the key.', then: [msg('Fine.'), { type: 'add_item', item: 'key' }] },
        { label: 'Never mind.', then: [msg('Suit yourself.')] },
      ] }] }]),
      obj('note', [{ verb: 'look', when: [], then: [msg('ESCAPE')] }], { initially_visible: false }),
      obj('door', [
        { verb: 'use_item', item: 'key', when: [], then: [{ type: 'delay_then', seconds: 3, effects: [{ type: 'show_object', object: 'note' }] }] },
        { verb: 'move', when: [{ type: 'flag_is', flag: 'never' }], then: [] },
        { verb: 'hand', when: [], then: [{ type: 'conditional_effect', when: [{ type: 'object_state', object: 'note', state: 'default' }],
          then: [{ type: 'game_over', result: 'win', title: 'Out', reason: 'Free.' }] }] },
      ]),
    ],
  };
}
const WIN = [
  { do: 'note', text: 'The cell' },
  { do: 'interact', obj: 'guard', verb: 'talk' },
  { do: 'choose', label: 'Sell me' },                                   // a label prefix
  { do: 'interact', obj: 'door', verb: 'use_item', item: 'key' },
  { do: 'wait', ms: 4000 },
  { do: 'interact', obj: 'note', verb: 'look' },                        // shown by the delay, applied at once
  { do: 'interact', obj: 'door', verb: 'hand' },
];

function run(route, mutate = (s) => s, extra = []) {
  const d = mkdtempSync(join(tmpdir(), 'route-check-'));
  mkdirSync(join(d, 'scripts', 'playthrough'), { recursive: true });
  writeFileSync(join(d, 'adventure.json'), JSON.stringify(mutate(adventure())));
  writeFileSync(join(d, 'scripts', 'playthrough', 'route.json'), JSON.stringify(route));
  return spawnSync(process.execPath, [TOOL, d, ...extra], { encoding: 'utf8' });
}

test('route-check: a route that wins passes', () => {
  const r = run(WIN);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.match(r.stdout, /rc: 7 steps, wins \("Out"\)/);
});

test('route-check: fails at the first step a player could not take', () => {
  // a choice that no longer exists: the closest labels are named
  let r = run(WIN.map((s) => (s.do === 'choose' ? { ...s, label: 'Give me the key.' } : s)));
  assert.equal(r.status, 1);
  assert.match(r.stdout, /step 3 \(choose "Give me the key\."\) fails: choice not found/);
  assert.match(r.stdout, /dialogue open: "Well\?": "Sell me the key\.", "Never mind\."/);
  // a hidden object (the browser's engine.interact would have run it anyway)
  r = run(WIN.filter((s) => s.do !== 'wait'), (s) => { s.objects[2].interactions[0].then = [msg('Nothing.')]; return s; });
  assert.equal(r.status, 1);
  assert.match(r.stdout, /step 5 \(look note\) fails: note is not shown in cell/);
  // an item not held
  r = run([WIN[0], WIN[3]]);
  assert.match(r.stdout, /step 2 \(use_item key on door\) fails: not holding key/);
  // a verb nothing answers now (only the fallback line)
  r = run([{ do: 'interact', obj: 'door', verb: 'move' }]);
  assert.match(r.stdout, /step 1 \(move door\) fails: nothing on door answers move now/);
  // acting with a dialogue still open
  r = run([WIN[1], WIN[3]]);
  assert.match(r.stdout, /step 2 .* fails: a dialogue is still open \("Well\?"\)/);
  // an answers map answers it
  r = run([{ do: 'answers', map: { 'Well': 'Sell me the key.' } }, WIN[1], ...WIN.slice(3)]);
  assert.equal(r.status, 0, r.stdout);
});

test('route-check: a route that ends without a win fails', () => {
  const r = run(WIN.slice(0, 4));
  assert.equal(r.status, 1);
  assert.match(r.stdout, /the route ends without a win \(in cell, holding key\)/);
});

test('route-check: a "reach" step ends a route that proves a part of the game', () => {
  let r = run([...WIN.slice(0, 4), { do: 'reach', view: 'cell', when: [{ type: 'has_item', item: 'key' }] }]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.match(r.stdout, /rc: 5 steps, reaches cell \(a part of the game\)/);
  r = run([...WIN.slice(0, 2), { do: 'reach', when: [{ type: 'has_item', item: 'coin' }] }]);
  assert.equal(r.status, 1);
  assert.match(r.stdout, /step 3 \(reach \) fails: its conditions don't hold/);
  r = run([{ do: 'reach', view: 'cell' }, WIN[1]]);
  assert.match(r.stdout, /must be the route's last/);
});

test('route-check --state: a route ending in a "reach" step prints the state there', () => {
  const r = run([...WIN.slice(0, 4), { do: 'reach', view: 'cell' }], undefined, ['--state']);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  const effects = JSON.parse(r.stdout);
  assert.ok(effects.some((e) => e.type === 'add_item' && e.item === 'key'), r.stdout);
});

test('route-check: the showcases\' routes (Tilly) replay to a win', () => {
  const r = spawnSync(process.execPath, [TOOL, 'tilly-and-the-attic-door'], { encoding: 'utf8', cwd: ROOT });
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.match(r.stdout, /wins/);
});

test('route-check: a start step starts from a password, a dev_skip milestone or the skipped opening', () => {
  const withStarts = (s) => {
    s.setting.dev_skip = [{ label: 'Skip: key bought', effects: [{ type: 'add_item', item: 'key' }] }];
    s.setting.passwords = [{ id: 'key', title: 'The key', code: 'KEYS', from_dev_skip: 0 }];
    return s;
  };
  const LATE = [WIN[3], WIN[4], WIN[5], WIN[6]];   // from the key on
  let r = run([{ do: 'start', password: 'key' }, ...LATE], withStarts);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  r = run([{ do: 'note', text: 'Late' }, { do: 'start', dev_skip: 0 }, ...LATE], withStarts);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  r = run([{ do: 'start', opening: 'skip' }, ...WIN], withStarts);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  // without it the late route can't start: no key
  r = run(LATE, withStarts);
  assert.match(r.stdout, /not holding key/);
  // an unknown password, a start after an action
  r = run([{ do: 'start', password: 'nope' }, ...LATE], withStarts);
  assert.equal(r.status, 1);
  assert.match(r.stdout, /no setting\.passwords "nope" \(ids: key\)/);
  r = run([WIN[1], { do: 'start', dev_skip: 0 }], withStarts);
  assert.match(r.stdout, /a "start" step must come before every action/);
});

test('route-check: a password that starts on another day than the route has where its code is shown fails', () => {
  const days = (day) => (s) => {
    s.flags = { day: '1' };
    s.objects[0].interactions[0].then[0].choices[0].then.push({ type: 'set_flag', flag: 'day', add: 1 });   // buying the key ends the day
    s.setting.passwords = [{ id: 'key', title: 'Day 2: the key', code: 'KEYS', reveal_when: [{ type: 'has_item', item: 'key' }],
      effects: [{ type: 'add_item', item: 'key' }, { type: 'set_flag', flag: 'day', value: day }] }];
    return s;
  };
  let r = run(WIN, days('2'));
  assert.equal(r.status, 0, r.stdout + r.stderr);
  r = run(WIN, days('3'));
  assert.equal(r.status, 1);
  assert.match(r.stdout, /password "key" starts with day = 3, but the route has day = 2 at step 3, where its code is shown/);
});

test('route-check: a rhythm step plays the open rhythm widget right (its on_solve), and fails with none open', () => {
  // the door, handled, opens a song; solving it wins
  const song = (s) => {
    s.puzzle_widgets = [{ id: 'song', widget_type: 'rhythm', config: { phrases: ['SLS'] }, on_solve: [{ type: 'game_over', result: 'win', title: 'Sung', reason: 'Free.' }] }];
    s.objects.find((o) => o.id === 'door').interactions = [{ verb: 'hand', when: [], then: [{ type: 'open_widget', widget: 'song' }] }];
    return s;
  };
  let r = run([{ do: 'interact', obj: 'door', verb: 'hand' }, { do: 'rhythm' }], song);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.match(r.stdout, /wins \("Sung"\)/);
  r = run([{ do: 'rhythm' }], song);
  assert.equal(r.status, 1);
  assert.match(r.stdout, /no rhythm widget is open/);
});

test('route-check: a secret the winning route finds is flagged (a failure with metadata.lint.secrets_off_route)', () => {
  const secrets = (rule) => (s) => {
    s.setting.secrets = [{ id: 'chatty', title: 'Chatty', when: [{ type: 'has_item', item: 'key' }] },
      { id: 'rich', title: 'Rich', when: [{ type: 'has_item', item: 'coin' }] }];
    if (rule !== undefined) s.metadata.lint = { secrets_off_route: rule };
    return s;
  };
  let r = run(WIN, secrets());
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.match(r.stdout, /warning: secret on the winning route, found on every first play: chatty/);
  r = run(WIN, secrets(true));
  assert.equal(r.status, 1, r.stdout);
  assert.match(r.stdout, /route-check: secret on the winning route.*chatty/);
  r = run(WIN, secrets(['chatty']));     // a listed id may stay on the route
  assert.equal(r.status, 0, r.stdout);
  assert.doesNotMatch(r.stdout, /on the winning route/);
});
