// Browser test: the game clock and the cataloguer patrol (adventure.patrols).
// A hunter drone sweeps: Stasis Hold 0-5 s, corridor 5-10, feeding station 10-15, archive 15-20 of every 45-second sweep. The search
// starts when the Curator finds the empty pod (curator_glimpsed), the first sweep 20 s later. fresh() starts it at 0:40, so the first
// sweep is at 1:00 and the later ones at 1:45, 2:30, 3:15.
const L = require('./lib.cjs');
let failures = 0; const fail = (m) => { failures++; console.log('  FAIL', m); }; const ok = (m) => console.log('ok   ' + m);
const SHOTS = process.env.SHOTS || null;

// grace: false = the drone's one free pass (drone_grace) is already used, so the first catch is a real one
async function fresh({ search = true, grace = false } = {}) {
  const g = await L.start({ patrols: true });
  if (search) await g.p.evaluate((grace) => { const e = window.__engine; e.advanceClock(40 - e.getClock());
    e.runEffects([{ type: 'set_flag', flag: 'curator_glimpsed', value: 'true' }, { type: 'set_flag', flag: 'curator_seen_in_hold', value: 'true' }]
      .concat(grace ? [] : [{ type: 'set_flag', flag: 'drone_grace', value: 'true' }])); e.advanceClock(0.001); window.__bump(); }, grace);
  // the clock only runs once he is in control (after the wake-up's stand) and not while a voice plays: wait for it to tick
  { const t0 = Date.now(); let c = await g.p.evaluate(() => window.__engine.getClock());
    while (Date.now() - t0 < 25000) { await g.p.waitForTimeout(300); const n = await g.p.evaluate(() => window.__engine.getClock()); if (n > c) break; c = n; } }
  await unheld(g);
  // the jump to 0:40 fires the Hold's early atmosphere beat (pod_fluid_drains, due at 0:10) late: click it away, as a
  // player would, or the drone's warning waits behind it (timed lines wait their turn)
  await L.dismiss(g);
  await g.p.evaluate(() => { window.__plays = []; const orig = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function () { window.__plays.push(this.src.split('/').pop()); return orig.call(this).catch(() => {}); }; });
  return g;
}
// setting.clock.hold_for_voice: the clock waits while a voiced line plays (the wake-up line, a voiced warning): wait it out
const unheld = async (g, ms = 20000) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (!(await g.p.evaluate(() => window.__engine.isClockHeld()))) return; await g.p.waitForTimeout(200); } };
// the clock is hidden (setting.clock.show false: no stopwatch in a horror game), so read it from the engine
const clockNow = (g) => g.p.evaluate(() => window.__engine.getClock());
const clockChip = (g) => g.p.evaluate(() => !!document.querySelector('[data-clock]'));
const setClock = (g, t) => g.p.evaluate((t) => { const e = window.__engine; e.advanceClock(t - e.getClock()); window.__bump(); }, t);
const bot = (g) => g.p.evaluate(() => !!document.querySelector('[data-patrol="hunter_patrol"]'));
const over = (g) => g.p.evaluate(() => window.__engine.isGameOver());
const page = (g) => g.p.evaluate(() => document.body.innerText);

(async () => {
  // 1. The clock runs (unseen); the first warning comes at 0:51 in the Stasis Hold (9 s ahead), the bot at 1:00; the first
  //    time it finds him it lets him go (drone_grace), the next sweep catches him, and Undo gives him room
  let g = await fresh({ grace: true });
  await L.dismiss(g); await unheld(g);   // a voiced line (the Hold's lines are being voiced) holds the clock: wait it out
  // the Hold is fully voiced, so a timed line (the pod draining, a specimen stirring) can start inside the window and
  // hold the clock again: measure again after it, a few times, before calling the clock stopped
  let t0, t1;
  for (let i = 0; i < 4; i++) {
    await unheld(g); await L.dismiss(g);
    t0 = await clockNow(g); await g.p.waitForTimeout(2200); t1 = await clockNow(g);
    if (t1 > t0) break;
  }
  if (!(t1 > t0)) fail(`clock not running: ${t0} -> ${t1}`); else ok(`clock runs (${t0.toFixed(1)} -> ${t1.toFixed(1)} s)`);
  if (await clockChip(g)) fail('a time chip is on screen (setting.clock.show is false)'); else ok('no time chip on screen');
  await setClock(g, 54);
  // a timed warning waits for the line being said (ADVENTURE_SCHEMA: Timed lines wait their turn), so poll for it
  for (let i = 0; i < 20 && !/hunter drone,? searching/.test(await page(g)); i++) await g.p.waitForTimeout(400);
  if (!/hunter drone,? searching/.test(await page(g))) fail('no warning in the Stasis Hold'); else ok('warned before it comes in');
  if (!(await g.p.evaluate(() => window.__plays)).includes('patrol_skitter.mp3')) fail('no skitter sound'); else ok('the skitter sound plays');
  if ((await g.p.evaluate(() => document.querySelector('[data-screen-cue]')?.dataset.screenCue)) !== 'on') fail('no screen jiggle and red pulse with the warning'); else ok('the picture jiggles and pulses red with the warning');
  if (SHOTS) await L.shot(g, `${SHOTS}/patrol_warning`);
  { const c = await g.p.evaluate(() => window.__engine.getClock()); if (c < 59.9 && await bot(g)) fail(`bot drawn before it arrives (clock ${c})`); }
  await unheld(g); await setClock(g, 60.2); await g.p.waitForTimeout(500);
  if (!(await bot(g))) fail('bot not drawn in the Stasis Hold'); else ok('the hunter drone walks through the Stasis Hold');
  if (SHOTS) await L.shot(g, `${SHOTS}/patrol_stasis`);
  await g.p.waitForTimeout(700);   // it notices you in half a second; its line waits for the warning being said
  const graceLine = await L.waitLine(g, /leaking specimen/);
  if (await over(g) || !/leaking specimen/.test(graceLine)) fail('the first catch was not the grace'); else ok('the first time it finds him, it lets him go');
  await g.p.waitForTimeout(3000);
  if (await over(g)) fail('caught again on the same visit'); else ok('and it does not catch him again on that visit');
  await setClock(g, 105.5); await g.p.waitForTimeout(800);   // the next sweep comes in at 1:45
  if (!(await over(g)) || (await g.p.evaluate(() => window.__engine.getGameOverResult()?.title)) !== 'Caught') fail('standing in its way did not get you caught'); else ok('next sweep, standing in its way: caught');
  if (SHOTS) await L.shotFull(g, `${SHOTS}/patrol_death`);
  if (!(await g.p.$('[data-undo]'))) fail('no Undo on the patrol death'); else {
    await g.p.click('[data-undo]'); await g.p.waitForTimeout(400);
    const c0 = await g.p.evaluate(() => window.__engine.getClock());
    await setClock(g, c0 + 14); await g.p.waitForTimeout(600);
    if (await over(g) || await bot(g)) fail('Undo dropped him back into the same sweep'); else ok('Undo on the patrol death gives him room (no drone for 14 s)');
  }
  await g.b.close();

  // 2. Hiding in the pod: it passes you by
  g = await fresh();
  // just after the 9 s warning (0:51): at his walk pace (walk_speed 107) the pod is up to 5 s away, so a click at 0:55
  // got him caught on the way, as it would a player
  await setClock(g, 51.5);
  await g.p.waitForTimeout(2000); await L.dismiss(g);   // the warning comes first (voiced: it holds the clock): click it away, as a player would
  const hide = await L.A(g, 'hand', 'broken_pod');
  if (!/Hold still/.test(hide || '')) fail(`pod hiding: ${hide}`); else ok('HAND the pod while it comes: you hide');
  await L.dismiss(g);
  // he walks to the pod first (the line comes on arrival), then he is in: give the walk and the climb a few seconds
  // (data-keep-sheet: the 1 px copy of his sheets heroSheets.ts keeps painted while he is out of sight)
  const hidden = await g.p.waitForFunction(() => window.__engine.isHiding() && ![...document.querySelectorAll('div:not([data-keep-sheet])')].some((d) => /character_idle/.test(d.style.backgroundImage)), null, { timeout: 8000 }).then(() => true, () => false);
  if (!hidden) fail('not hidden (or still drawn) after climbing into the pod'); else ok('he is hidden and not drawn');
  await setClock(g, 61);
  await g.p.waitForTimeout(2500);
  if (await over(g)) fail('caught while hiding'); else ok('hidden in the pod: it passes');
  if (SHOTS) await L.shot(g, `${SHOTS}/patrol_stasis_hidden`);
  await g.b.close();

  // 3. Getting out of its way: corridor -> processing lab
  g = await fresh();
  await L.go(g, 'act1_containment_corridor');
  await setClock(g, 56.5);   // the corridor's warning (its stop is 0:05-0:10 of the sweep, warned 9 s ahead): time to walk to the lab door
  await g.p.waitForTimeout(800);
  if (!/ticking up from the Stasis Hold/.test(await page(g))) fail('no corridor warning'); else ok('corridor warning');
  await L.dismiss(g);
  await L.A(g, 'move', 'nav_act1_containment_corridor_to_act1_processing_lab');
  // he walks to the door first: be through it before the clock jumps (on a busy machine the walk starts late)
  await g.p.waitForFunction(() => window.__engine.currentViewId === 'act1_processing_lab', null, { timeout: 30000 }).catch(() => {});
  await setClock(g, 71);
  await g.p.waitForTimeout(1500);
  const v = await g.p.evaluate(() => window.__engine.currentViewId);
  if (await over(g) || v !== 'act1_processing_lab') fail(`escape to the lab failed (view ${v})`); else ok('ducking into the lab: it passes the corridor');
  await g.b.close();

  // 3b. Next door you hear it pass, and are told so: from the Processing Lab (and its terminal close-up) while it walks the corridor
  // (in a close-up the clock waits, setting.clock.hold_in_closeups: reading the terminal never gets him caught)
  g = await fresh();
  await L.go(g, 'act1_processing_lab'); await L.dismiss(g);
  await g.p.evaluate(() => window.__engine.navigateToView('act1_lab_terminal_closeup')); await unheld(g, 3000);
  { const c0 = await g.p.evaluate(() => window.__engine.getClock()); await g.p.waitForTimeout(1500); const c1 = await g.p.evaluate(() => window.__engine.getClock());
    if (c1 !== c0) fail(`the clock runs in the terminal close-up (${c0} -> ${c1})`); else ok('the clock waits while he is in a close-up'); }
  await g.b.close();
  for (const [room, closeup] of [['act1_processing_lab', null], ['act1_security_hub', null]]) {
    g = await fresh();
    await L.go(g, room); await L.dismiss(g);
    if (closeup) { await g.p.evaluate((v) => window.__engine.navigateToView(v), closeup); }
    await unheld(g); await setClock(g, 64.5); await g.p.evaluate(() => { window.__plays = []; });
    await g.p.waitForTimeout(1200); // it comes into the corridor at 65
    const heard = await g.p.evaluate(() => window.__plays);
    const where = closeup || room;
    if (!heard.includes('patrol_skitter_far.mp3')) fail(`not heard from ${where}: ${heard}`);
    else if (!/Out in the corridor, metal legs tick past the door/.test(await page(g))) fail(`no "out in the corridor" line in ${where}`);
    else ok(`heard and told from ${where}`);
    if (await over(g)) fail(`caught in ${where}`);
    await g.b.close();
  }

  // 4. It is drawn on its route in each room (screenshots), and the timer stops on the death screen
  g = await fresh();
  for (const [view, t] of [['act1_containment_corridor', 202.5], ['act1_feeding_station', 207], ['act1_specimen_archive', 213.5]]) {
    await L.go(g, view); await L.dismiss(g);
    await g.p.evaluate(() => window.__engine.restore({ ...window.__engine.snapshot(), clock: 0 }));
    await g.p.evaluate((view) => window.__engine.navigateToView(view), view);
    await unheld(g); await setClock(g, t); await g.p.waitForTimeout(300);
    if (!(await bot(g))) fail(`bot not drawn in ${view}`); else ok(`bot drawn in ${view}`);
    if (SHOTS) await L.shot(g, `${SHOTS}/patrol_${view.replace('act1_', '')}`);
    await g.p.waitForTimeout(2000);
    if (!(await over(g))) fail(`not caught in ${view}`);
    const a = await clockNow(g); await g.p.waitForTimeout(1500); const b = await clockNow(g);
    if (a !== b) fail('clock runs on the death screen');
    await g.b.close(); g = await fresh();
  }
  ok('the clock stops on the death screen');
  await g.b.close();

  // 4b. No search until the Curator has found the empty pod
  g = await fresh({ search: false });
  await setClock(g, 125); await g.p.waitForTimeout(1500);
  if (await bot(g) || await over(g) || /coming this way/.test(await page(g))) fail('the drone patrols before the Curator has found the pod'); else ok('no patrol before the Curator finds the empty pod');
  await g.b.close();

  // 5. After the alarm the hunters take over: no sweep (checked from the Feeding Station, the one room the alarm leaves open)
  g = await fresh();
  await L.go(g, 'act1_feeding_station'); await L.dismiss(g);
  await g.p.evaluate(() => { window.__engine.restore({ ...window.__engine.snapshot(), flags: { ...window.__engine.getFlags(), alarm_hunters_out: 'true' } }); });
  await setClock(g, 61); await g.p.waitForTimeout(2500);
  if (await bot(g) || await over(g)) fail('patrol runs during the alarm'); else ok('no patrol once the hunters are out');
  await g.b.close();

  // 6. The Security Hub's feeds show the sweep: the drone crosses camera 1 (corridor) at 1:05-1:10, camera 2 (cages) at 1:10-1:15
  g = await fresh();
  await L.go(g, 'act1_security_hub'); await L.dismiss(g);
  await L.A(g, 'hand', 'security_console'); await g.p.waitForTimeout(500);
  const feed = () => g.p.evaluate(() => [document.querySelector('[data-cctv]')?.dataset.cctv, !!document.querySelector('[data-cctv] [data-patrol="hunter_patrol"]')]);
  let f = await feed();
  if (f[0] !== 'act1_containment_corridor') fail(`the monitor doesn't open the corridor feed (${f[0]})`); else ok('the security monitor opens the live corridor feed');
  await setClock(g, 67); await g.p.waitForTimeout(400); f = await feed();
  if (!f[1]) fail('no drone on the corridor feed at 1:07'); else ok('the drone crosses the corridor feed at 1:07');
  await g.p.click('[data-cctv-next]'); await g.p.waitForTimeout(400); f = await feed();
  if (f[0] !== 'act1_feeding_station' || f[1]) fail(`camera 2 at 1:07: ${JSON.stringify(f)}`); else ok('camera 2 shows the cages, still empty at 1:07');
  await setClock(g, 72); await g.p.waitForTimeout(400); f = await feed();
  if (!f[1]) fail('no drone on the cages feed at 1:12'); else ok('then the drone crosses the cages feed at 1:12');
  if (await over(g)) fail('caught while watching the feeds'); else ok('watching the feeds is safe');
  await g.b.close();

  console.log(failures ? `\n${failures} FAILURE(S)` : '\nall patrol checks passed');
  process.exit(failures ? 1 : 0);
})();
