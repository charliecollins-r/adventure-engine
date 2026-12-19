const L = require('./lib.cjs');
const { chromium } = require('playwright');
(async () => {
  // Intro (no dev mode)
  { const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1400, height: 900 } });
    await p.goto(require('./lib.cjs').BASE + '/'); await p.waitForTimeout(3500); await p.screenshot({ path: 'shots/00_intro.png' });
    await p.mouse.click(700, 450); await p.waitForTimeout(2500); await p.screenshot({ path: 'shots/00b_wake.png' }); await b.close(); }
  const g = await L.start(); await g.p.click('button:text-is("Debug ON")');
  const shot = async (n) => { await L.dismiss(g); await g.p.waitForTimeout(300); await g.p.screenshot({ path: `shots/${n}.png`, clip: { x: g.vp.x, y: g.vp.y, width: 960, height: 540 } }); };
  for (const v of ['act1_vent_scald', 'act1_vent_gas_chamber', 'act1_gut_bridge', 'act1_gut_queen', 'act1_core_heart', 'act1_core_root', 'act1_airlock_bay']) { try { await L.go(g, v); await shot(`maze_${v.slice(5)}`); } catch (e) {} }
  await g.b.close();
})();
