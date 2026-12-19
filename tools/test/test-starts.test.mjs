// tools/test-starts.mjs: the ☰ menu's testing list (a way into every room) from route-check's --states output.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { exitsByView, planStarts, compactSnap, describeStep, buildFor } from '../test-starts.mjs';

const go = (view) => ({ verb: 'move', then: [{ type: 'set_view', view }] });
const adventure = {
  views: [
    { id: 'hall', name: 'Hall', objects: ['to_yard', 'to_shed_closeup'] },
    { id: 'yard', name: 'Yard', objects: ['to_hall', 'to_well'] },
    { id: 'well', name: 'Well', objects: ['to_deep'] },
    { id: 'deep', name: 'Deep', objects: [] },
    { id: 'shed_closeup', name: 'Shed', objects: [] },
    { id: 'intro_pic', name: 'Hall', objects: [] },
  ],
  objects: [
    { id: 'to_yard', name: 'Door', initial_state: 'shut', initially_visible: true, interactions: [go('yard')] },
    { id: 'to_shed_closeup', name: 'Shed', initial_state: 'default', initially_visible: true,
      interactions: [{ verb: 'look', then: [{ type: 'conditional_effect', if: [], then: [{ type: 'show_dialogue', choices: [{ label: 'x', effects: [go('shed_closeup').then[0]] }] }] }] }] },
    { id: 'to_hall', name: 'Back', initial_state: 'default', initially_visible: true, interactions: [go('hall')] },
    { id: 'to_well', name: 'Well', initial_state: 'default', initially_visible: false, interactions: [go('well')] },
    { id: 'to_deep', name: 'Rope', initial_state: 'default', initially_visible: true, interactions: [go('deep')] },
  ],
  items: [{ id: 'key', name: 'Key' }],
};
const snap = (view, extra = {}) => ({ view, flags: {}, objectStates: { to_yard: 'shut', to_shed_closeup: 'default', to_hall: 'default', to_well: 'default', to_deep: 'default' },
  objectVisibility: { to_yard: true, to_shed_closeup: true, to_hall: true, to_well: false, to_deep: true }, inventory: [], viewHistory: [], posHistory: [], characterPos: null, ...extra });

test('exits: set_view anywhere in a room\'s objects, nested in conditionals and dialogue choices', () => {
  const ex = exitsByView(adventure);
  assert.deepEqual([...ex.get('hall')].sort(), ['shed_closeup', 'yard']);
  assert.deepEqual([...ex.get('yard')].sort(), ['hall', 'well']);
  assert.deepEqual([...ex.get('deep')], []);
});

test('plan: route rooms first, then rooms reached from the soonest neighbour (and from those), endings last', () => {
  const states = {
    route_steps: 9,
    visits: [{ view: 'hall', step: 0, snap: snap('hall') }, { view: 'yard', step: 4, snap: snap('yard', { inventory: ['key'] }) }],
    last_click: { step: 8, snap: snap('yard') },
    win: { step: 9, snap: snap('yard'), then: [{ type: 'game_over', result: 'win', reason: 'Done.' }] },
  };
  const route = [{ do: 'note' }, ...Array(6).fill({ do: 'wait' }), { do: 'interact', verb: 'use_item', item: 'key', obj: 'to_yard' }, { do: 'choose', label: 'Yes' }];
  const { starts, report } = planStarts(adventure, states, route);
  assert.deepEqual(starts.map((s) => s.view), ['hall', 'yard', 'shed_closeup', 'well', 'deep', 'yard', 'yard']);
  // a duplicate room name is told apart by its id; the opening-only picture nothing leads into is left out
  assert.equal(starts[0].label, 'Hall (hall)');
  assert.deepEqual(report.left, ['intro_pic']);
  assert.equal(report.fromRoute, 2); assert.equal(report.fromNeighbour, 3); assert.equal(report.endings, 2);
  // a close-up reached from the hall: back goes to the hall
  const shed = starts[2];
  assert.equal(shed.snap.view, 'shed_closeup');
  assert.deepEqual(shed.snap.viewHistory, ['hall']);
  // the well comes from the yard (with the yard's items); the deep from the well, a round later
  assert.deepEqual(starts[3].snap.inventory, ['key']);
  assert.match(starts[4].hint, /from Well/);
  assert.equal(starts[5].label, 'Ending: the last step');
  assert.equal(starts[5].hint, 'then: use the Key on Door, then choose “Yes”');
  assert.equal(starts[6].label, 'Ending: the win card');
  assert.equal(starts[6].then[0].type, 'game_over');
});

test('compact snapshots keep only what differs from the adventure\'s start', () => {
  const s = compactSnap(adventure, snap('hall', { objectStates: { ...snap('hall').objectStates, to_yard: 'open' }, objectVisibility: { ...snap('hall').objectVisibility, to_well: true },
    checkpoint: { id: 'c', label: 'c', noUndo: false, snap: snap('hall') } }));
  assert.deepEqual(s.objectStates, { to_yard: 'open' });
  assert.deepEqual(s.objectVisibility, { to_well: true });
  assert.deepEqual(s.checkpoint.snap.objectStates, {});
  assert.equal(s.compact, true);
  assert.equal(describeStep(adventure, { do: 'interact', verb: 'hand', obj: 'to_well' }), 'hand Well');
});

test('route-check --states: Halfmoon Ledge\'s route gives a state in each of its four rooms and both endings', () => {
  const r = buildFor('halfmoon-ledge');   // replays the route; writes nothing
  assert.equal(r.error, undefined);
  assert.deepEqual(r.report, { fromRoute: 4, fromNeighbour: 0, left: [], endings: 2, winRooms: [] });
  assert.deepEqual(r.file.starts.map((s) => s.view).slice(0, 4), ['room', 'watch_room', 'lamp_room', 'gallery']);
  const win = r.file.starts.at(-1);
  assert.equal(win.then[0].type, 'game_over');
  assert.equal(win.snap.gameOver, null);
});
