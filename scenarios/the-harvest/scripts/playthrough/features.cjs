// Browser test: the audit's toys and set pieces (orchid, hologram, cat, ring, score, alarm lights, the Keth-Vari in the ducts).
const L = require('./lib.cjs');
let failures = 0; const fail = (m) => { failures++; console.log('  FAIL', m); }; const ok = (m) => console.log('ok   ' + m);
(async () => {
  const g = await L.start();
  const visible = (id) => g.p.evaluate((id) => !!document.querySelector(`[data-object-id="${id}"]`), id);
  const score = () => g.p.evaluate(() => { const m = document.body.innerText.match(/Score: (\d+) of (\d+)/); return m ? [+m[1], +m[2]] : null; });

  const s0 = await score(); if (!s0 || s0[0] !== 0) fail(`score at start: ${JSON.stringify(s0)}`); else ok(`score shown: ${s0[0]} of ${s0[1]}`);

  // The orchid opens over three TALKs and gives you a spore (+2)
  await L.go(g, 'act1_cataloguer_closeup'); await L.dismiss(g);
  let last = '';
  for (let i = 0; i < 3; i++) { last = await L.A(g, 'talk', 'specimen_tank_right'); await L.dismiss(g); }
  if (!/glowing spore/.test(last || '')) fail(`orchid third talk: ${last}`); else ok('the orchid opens and gives you a spore');
  const s1 = await score(); if (!s1 || s1[0] !== 2) fail(`score after spore: ${JSON.stringify(s1)}`); else ok('spore scores 2 points');
  await L.A(g, 'talk', 'specimen_tank_right'); await L.dismiss(g);
  if ((await score())[0] !== 2) fail('spore scored twice'); else ok('points are awarded once');

  // The hologram spins like a slot machine
  await L.go(g, 'act1_specimen_archive'); await L.dismiss(g);
  const spin = await L.A(g, 'hand', 'holographic_display'); await L.dismiss(g);
  if (!/slot machine/.test(spin || '')) fail(`hologram: ${spin}`); else ok('the hologram spins');

  // The cat turns up on the security console after you pet it
  await L.go(g, 'act1_containment_corridor'); await L.dismiss(g);
  // the status panel reads green until the patrol starts (the Curator glimpse on the Security Hub monitors)
  const calm = await L.A(g, 'look', 'corridor_emergency_panel'); await L.dismiss(g);
  if (!/calm green/.test(calm || '')) fail(`status panel before the patrol: ${calm}`); else ok('the corridor panel is green before the patrol');
  // the feeding station doesn't play it; walking into the Security Hub does, on its monitors
  await L.A(g, 'move', 'nav_act1_containment_corridor_to_act1_feeding_station');
  if (await L.clearCutaways(g)) fail('the Curator glimpse plays in the feeding station'); else ok('no Curator glimpse in the feeding station');
  await L.dismiss(g); await L.A(g, 'move', 'nav_act1_feeding_station_to_act1_containment_corridor'); await L.dismiss(g);
  await L.A(g, 'move', 'nav_act1_containment_corridor_to_act1_security_hub');
  // he walks in and looks around first; the camera pushes in on the Stasis Hold monitor, then the feed plays
  const zoomed = await g.p.waitForFunction(() => document.querySelector('[data-camera-zoom]')?.dataset.cameraZoom === 'in', null, { timeout: 20000 })   // 8 s missed it on a busy machine
   .then(() => true).catch(() => false);
  if (!zoomed) fail('the camera never pushes in on the monitor before the sighting'); else ok('he looks around, then the camera pushes in on the monitor');
  await g.p.waitForSelector('[data-intro-cinematic]', { timeout: 8000 }).catch(() => {});
  if (!(await L.clearCutaways(g))) fail('walking into the Security Hub did not wake the monitors (no Curator glimpse)'); else ok('the Security Hub monitors wake as he walks in: the Curator finds the empty pod');
  if (!(await g.p.evaluate(() => window.__engine.getFlags().curator_glimpsed === 'true'))) fail('curator_glimpsed not set'); else ok('the hunt begins (curator_glimpsed)');
  await L.dismiss(g);
  // the two big monitors show their rooms live; Look on one opens that camera
  const feeds = await g.p.evaluate(() => [...document.querySelectorAll('[data-screen-feed]')].map((d) => d.getAttribute('data-screen-feed')).sort().join(','));
  if (feeds !== 'act1_containment_corridor,act1_feeding_station,act1_stasis_hold') fail(`live monitors in the Security Hub: ${feeds}`); else ok('three live monitors: the Stasis Hold, the Feeding Station, the corridor');
  for (const [id, view] of [['hub_screen_center', 'act1_stasis_hold'], ['hub_screen_middle', 'act1_feeding_station'], ['hub_screen_right', 'act1_containment_corridor']]) {
    if ((await g.p.evaluate(() => window.__engine.getCurrentView().id)) !== 'act1_security_hub') { await L.go(g, 'act1_security_hub'); await L.dismiss(g); }
    await g.p.waitForSelector(`[data-object-id="${id}"]`, { timeout: 4000 }).catch(() => {}); await g.p.waitForTimeout(300);
    await L.A(g, 'look', id);
    await g.p.waitForFunction(() => window.__engine.getCurrentView().id === 'act1_security_cctv' && document.querySelector('[data-cctv]'), null, { timeout: 4000 }).catch(() => {});
    const cam = await g.p.evaluate(() => document.querySelector('[data-cctv]')?.getAttribute('data-cctv'));
    if (cam !== view) fail(`Look on ${id} opened camera ${cam} (view ${await g.p.evaluate(() => window.__engine.getCurrentView().id)})`); else ok(`Look on ${id} opens the live feed of ${view}`);
    await L.dismiss(g); await g.p.evaluate(() => window.__engine.navigateBack()); await g.p.waitForTimeout(400);
  }
  await L.dismiss(g); await L.A(g, 'move', 'nav_act1_security_hub_to_act1_containment_corridor'); await L.dismiss(g);
  // the cat appears on your second return to the corridor
  for (let i = 0; i < 2; i++) {
    await L.A(g, 'move', 'nav_act1_containment_corridor_to_act1_feeding_station'); await L.clearCutaways(g); await L.dismiss(g);
    await L.A(g, 'move', 'nav_act1_feeding_station_to_act1_containment_corridor'); await L.dismiss(g);
  }
  const red = await L.A(g, 'look', 'corridor_emergency_panel'); await L.dismiss(g);
  if (!/pulses red/.test(red || '')) fail(`status panel after the patrol starts: ${red}`); else ok('the corridor panel turns red once the patrol starts');
  if (!(await visible('black_cat'))) fail('no cat in the corridor on the second visit'); else {
    const items0 = await g.p.evaluate(() => window.__engine.getInventoryIds().length);
    const pet = await L.A(g, 'hand', 'black_cat'); await L.dismiss(g);
    const items1 = await g.p.evaluate(() => window.__engine.getInventoryIds().length);
    const petted = await g.p.evaluate(() => window.__engine.getFlags().cat_petted);
    if (!/purring/.test(pet || '') || petted !== 'true') fail(`petting the cat: ${pet}`); else ok('HAND pets the cat: it purrs, and remembers you');
    if (items1 !== items0) fail('petting the cat still gives an item'); else ok('no cat hair any more');
  }
  await L.go(g, 'act1_security_hub'); await L.dismiss(g);
  if (!(await visible('security_black_cat'))) fail('no cat on the security console'); else {
    const c = await L.A(g, 'hand', 'security_black_cat'); await L.dismiss(g);
    if (!/stylus/.test(c || '')) fail(`security cat: ${c}`); else ok('the cat is on the security console, knocking things off it');
  }

  // A wedding ring in the morgue
  await L.go(g, 'act1_morgue'); await L.dismiss(g);
  await L.A(g, 'hand', 'human_body'); await L.dismiss(g);
  const r = await L.A(g, 'hand', 'human_body'); await L.dismiss(g);
  if (!/gold ring/.test(r || '')) fail(`ring: ${r}`); else ok('the dead man\'s ring');
  await L.openInv(g);
  if (!(await g.p.$('button[title^="Wedding Ring"]'))) fail('ring not in inventory'); else ok('ring in the inventory');

  // Promise the prisoner freedom, press the override: alarm lights and the Keth-Vari waves from the junction
  await L.go(g, 'act1_feeding_station'); await L.dismiss(g);
  await L.A(g, 'talk', 'caged_prisoner'); await L.talkChoose(g, 'caged_prisoner', "We're both prisoners here"); await L.dismiss(g);
  await L.A(g, 'talk', 'caged_prisoner'); await L.talkChoose(g, 'caged_prisoner', "I'll find a way"); await L.dismiss(g);
  await L.go(g, 'act1_lab_terminal_closeup'); await L.A(g, 'hand', 'lab_terminal_keypad'); await g.p.waitForTimeout(300);
  for (const k of ['fern', 'curl', 'sprout', 'sprout']) { await g.p.click(`button[data-key="${k}"]`); await g.p.waitForTimeout(80); }
  await g.p.waitForTimeout(700); await L.dismiss(g);
  // the override waits until you carry what the ducts and the airlock demand
  await g.p.evaluate(() => window.__engine.applyEffects(['surgical_probe', 'containment_key_card'].map((item) => ({ type: 'add_item', item }))));
  await g.p.evaluate(() => { window.__engine.runEffects([{ type: 'set_flag', flag: 'curator_glimpsed', value: 'true' }]); }); await L.go(g, 'act1_security_hub'); await L.A(g, 'hand', 'hub_override_button'); await L.dismiss(g); const press0 = await L.A(g, 'hand', 'hub_override_button'); const press = press0 + '\n' + await L.waitLine(g, /A blur\. Gone\./); await L.dismiss(g);
  if (!/Long limbs\. A blur\. Gone\./.test(press || '')) fail('override: no prisoner on the feed'); else ok('override: the prisoner escapes on the security feed');
  // v6: a kind player's Keth-Vari waits in the Warren's dwellings and scratches the torn half onto the map
  await g.p.evaluate(() => window.__engine.applyEffects([{ type: 'set_flag', flag: 'keth_path', value: 'ally' }, { type: 'set_flag', flag: 'in_thin_air', value: 'true' }]));
  await L.go(g, 'act1_v6_warren_dwellings'); await L.dismiss(g); await L.A(g, 'look', 'v6_workers'); await L.dismiss(g);
  if (!(await visible('v6_keth'))) fail('no Keth-Vari in the Warren dwellings'); else {
    const w = await L.A(g, 'talk', 'v6_keth'); await L.dismiss(g);
    // the Warren's breathing cycle can replace the line on screen the moment it is spoken, so check what it did (the map is marked)
    if ((await g.p.evaluate(() => window.__engine.getFlags().keth_marks)) !== 'true') fail(`Keth-Vari marks: ${w}`); else ok('the Keth-Vari marks the torn half on your map');
  }
  const sEnd = await score(); ok(`score now ${sEnd[0]} of ${sEnd[1]}`);

  console.log(failures ? `\n${failures} FAILURE(S)` : '\nALL FEATURE TESTS PASSED');
  await g.b.close(); process.exit(failures ? 1 : 0);
})();
