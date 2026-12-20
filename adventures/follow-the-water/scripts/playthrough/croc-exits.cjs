// The old reservoir's ways out never trip the crocodile (round 16, the owner: "if you're leaving the crocodile area
// ... you get bit, no matter what you do"). From three spots on the path, before and after the bank's first warning
// and with the crocodile lured off, leave by the way back to the ruin with the real mouse: a Move click, a Hand click,
// a double-click, and a floor click by the door followed by the door; with the crocodile lured, also go over by the
// old wall and by the steps. Every case must reach the next room with no death and with `croc_edge` never set while
// she walks (polled every 100 ms). A deliberate walk onto the bank still warns: checked last, once.
// Usage: node adventures/follow-the-water/scripts/playthrough/croc-exits.cjs [base] [--only <label part>]   (dev server running; exit 1 on a failure)
const { chromium } = require('playwright');
const args = process.argv.slice(2);
const ONLY = args.includes('--only') ? args[args.indexOf('--only') + 1] : null;   // run the cases whose label holds this
const BASE = args.find((a, i) => !a.startsWith('--') && args[i - 1] !== '--only') || 'http://localhost:5173';
const SPOTS = [{ x: 300, y: 598, facing: 'right' }, { x: 540, y: 600, facing: 'left' }, { x: 620, y: 586, facing: 'left' }];
const STATES = { plain: [], warned: [{ type: 'set_flag', flag: 'croc_warned', value: 'true' }],
  lured: [{ type: 'set_flag', flag: 'croc_lured', value: 'true' }] };
const DOOR = [45, 540];   // aguada_to_ruin's box (0,440 90x200), in 960x720
const CASES = [
  ['Move on the door', [['key', '2'], ['click', ...DOOR]], 'ruin'],
  ['Hand on the door', [['key', '3'], ['click', ...DOOR]], 'ruin'],
  ['double-click the door', [['key', '1'], ['dbl', ...DOOR]], 'ruin'],
  ['floor by the door, then the door', [['key', '1'], ['click', 300, 590], ['wait', 2500], ['key', '2'], ['click', ...DOOR]], 'ruin'],
  ['top-left floor, then the door', [['key', '3'], ['click', 285, 570], ['wait', 2500], ['key', '2'], ['click', ...DOOR]], 'ruin'],
];
const LURED = [
  ['over by the old wall', [['key', '2'], ['click', 650, 350]], 'aguada_hill'],
  ['over by the steps', [['key', '2'], ['click', 475, 260]], 'aguada_hill'],
];

async function open(b, spot, effects) {
  const p = await b.newPage({ viewport: { width: 1280, height: 860 } });
  await p.goto(`${BASE}/?play=follow-the-water&view=aguada&skipIntro&framed&noPatrols`);
  await p.waitForFunction(() => window.__engine && window.__playerClick, null, { timeout: 30000 });
  await p.waitForTimeout(2500);
  await p.evaluate(([a, fx]) => {
    const e = window.__engine; e.dismissMessages?.(); e.cancelDelays?.();
    if (fx.length) e.runEffects(fx);
    e.setCharacterPosition(a); window.__bump?.();
  }, [spot, effects]);
  await p.waitForTimeout(400);
  return p;
}
const state = (p) => p.evaluate(() => {
  const e = window.__engine;
  return { over: e.isGameOver() ? e.getGameOverResult().title : null, view: e.currentViewId, edge: e.snapshot().flags.croc_edge,
           warned: e.snapshot().flags.croc_warned };
});

async function play(p, steps, until) {
  const box = await (await p.$('[data-game-view]')).boundingBox();
  const k = box.width / 960, at = (x, y) => [box.x + x * k, box.y + y * 0.75 * k];
  let edge = false, r = null;
  const watch = async (ms) => {
    for (let t = 0; t < ms / 100; t++) {
      await p.waitForTimeout(100);
      r = await state(p);
      if (r.edge && r.edge !== 'false') edge = r.edge;
      if (r.over || (until && r.view === until)) return true;
    }
    return false;
  };
  await p.mouse.move(...at(480, 100));
  for (const [kind, a, b2] of steps) {
    if (kind === 'key') await p.keyboard.press(a);
    else if (kind === 'click') await p.mouse.click(...at(a, b2));
    else if (kind === 'dbl') await p.mouse.dblclick(...at(a, b2));
    else if (kind === 'wait' && await watch(a)) break;
  }
  await watch(20000);   // generous: a loaded machine (proofs running) once took longer than 12 s to walk the path
  return { ...r, edge };
}

(async () => {
  const b = await chromium.launch();
  let bad = 0, runs = 0;
  const report = (fail, what) => { runs++; if (fail) bad++; console.log(`${fail ? 'FAIL' : 'ok  '} ${what}`); };
  for (const [sname, fx] of Object.entries(STATES)) for (const spot of SPOTS) {
    for (const [name, steps, to] of [...CASES, ...(sname === 'lured' ? LURED : [])]) {
      if (ONLY && !`${sname}, from (${spot.x},${spot.y}): ${name}`.includes(ONLY)) continue;
      const p = await open(b, spot, fx);
      const r = await play(p, steps, to);
      report(!!r.over || !!r.edge || r.view !== to,
        `${sname}, from (${spot.x},${spot.y}): ${name}: view ${r.view}${r.edge ? `, croc_edge ${r.edge} on the way` : ''}${r.over ? `, DEAD "${r.over}"` : ''}`);
      await p.close();
    }
  }
  if (ONLY) { await b.close(); console.log(`${bad} of ${runs} failed`); process.exit(bad ? 1 : 0); }
  // the bank still bites: a deliberate step onto it warns first, the second kills
  const p = await open(b, SPOTS[1], []);
  const first = await play(p, [['key', '3'], ['click', 480, 560]]);
  report(!!first.over || first.warned !== 'true', `a Hand on the water's edge warns first: warned ${first.warned}${first.over ? `, DEAD "${first.over}"` : ''}`);
  await p.waitForTimeout(4000);
  const second = await play(p, [['key', '3'], ['click', 480, 560]]);
  report(second.over !== 'Water Lily', `the second time it kills: ${second.over || 'alive'}`);
  await p.close();
  await b.close();
  console.log(`${bad} of ${runs} failed`);
  process.exit(bad ? 1 : 0);
})();
