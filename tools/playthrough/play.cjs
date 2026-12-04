#!/usr/bin/env node
// Plays a scenario through the real game in a browser, the way a player would, and records everything:
// every action, the lines it printed, a dialogue's choices, and a screenshot after each step. A step that leaves two
// heroes on screen (the character and one of his poses, or two poses) is a route error.
// The review panel reads the result (log.md + shots/), so a persona judges what a player sees.
//
//   node tools/playthrough/play.cjs <scenario-id> <out-dir> [route.json] [--settle ms] [--base http://localhost:5173]
//
// route.json defaults to scenarios/<id>/scripts/playthrough/route.json. Needs the dev server (cd client && npm run dev)
// and Playwright with Chromium. --settle: ms the game runs after loading before the first step (default 3000).
// Exits 1 if the route had errors or ended anywhere but a win.
// The route format is documented in tools/playthrough/README.md; in short, a JSON list of steps:
//   {"do": "interact", "obj": "toilet", "verb": "hand", "item": "styrofoam_cup"}   (item optional; verb use_item with an item)
//   {"do": "choose", "label": "words from the choice"}                         a dialogue choice
//   {"do": "combine", "a": "item", "b": "item"}
//   {"do": "examine", "item": "kite"}
//   {"do": "back"}                                                             the close-up's back button
//   {"do": "note", "text": "Day 2: the showers"}                               a heading in the log
//   {"do": "wait", "ms": 6000, "text": "the intro plays"}                       stand still; logs what was said
//   {"do": "waitcycle", "cycle": "camera_sweep", "phase": "away"}               wait (up to 20 s) for a cycle's phase
//   {"do": "keypad", "keys": ["Red", "Yellow", "Blue", "Green"]}               press the open keypad's buttons (data-key)
//   {"do": "closewidget", "within": 5000}                                      close an open puzzle widget the way a player
//                                                                              does (its Step away button, else Escape);
//                                                                              waits up to `within` ms for one to open first
// Optional on any step: "wait" (ms after it, default 900; poses and delays need more), "shot": false.
const fs = require('fs');
const path = require('path');
const { parseArgs, scenarioInfo, defaultFile, load } = require('./common.cjs');

/** Wait until the player could act: no line holding the picture (lock_input), no timed line waiting its turn, no walk,
 *  traverse or cinematic, for 300 ms running (a lock that starts a moment after load is caught). Returns false if
 *  `maxMs` passes first. Unlike common.idle it ignores pending delays (a looping event would never let it rest). */
async function inputFree(page, maxMs) {
  const t0 = Date.now(); let freeSince = 0;
  while (Date.now() - t0 < maxMs) {
    const busy = await page.evaluate(() => {
      const e = window.__engine;
      return !e || !!(window.__inputLocked && window.__inputLocked()) || (e.getQueuedLines ? e.getQueuedLines().length > 0 : false)
        || !!(window.__uiBusy && window.__uiBusy());
    });
    if (busy) freeSince = 0;
    else if (!freeSince) freeSince = Date.now();
    else if (Date.now() - freeSince >= 300) return true;
    await page.waitForTimeout(50);
  }
  return false;
}

const USAGE = 'usage: node tools/playthrough/play.cjs <scenario-id> <out-dir> [route.json] [--settle ms] [--base http://localhost:5173]';

async function main(argv) {
  const { pos, opts, base } = parseArgs(argv, USAGE, { settle: 3000 });
  const id = pos[0];
  const out = pos[1] || path.join('playthrough-out', id, 'play');
  const routeFile = pos[2] || defaultFile(id, 'route.json');
  const { title } = scenarioInfo(id);
  const route = JSON.parse(fs.readFileSync(routeFile, 'utf8'));
  fs.mkdirSync(path.join(out, 'shots'), { recursive: true });

  const { chromium } = require('playwright');
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await load(page, base, id, false, opts.settle);
  // a dev-server hot reload mid-run restarts the game and garbles the rest of the route: count it, say so
  let reloads = 0;
  page.on('load', () => { reloads += 1; });

  const log = [`# ${title} playthrough`, '', `Route: ${path.basename(routeFile)}, ${route.length} steps.`, ''];
  const state = () => page.evaluate(() => {
    const e = window.__engine;
    const d = e.getDialogue();
    return {
      view: e.getCurrentView().id, messages: e.getMessages(), items: e.getInventoryIds(), score: e.getScore(),
      dialogue: d ? { prompt: d.prompt, choices: d.choices.map((c) => c.label) } : null,
      over: e.isGameOver() ? (({ won, title, text }) => ({ result: won ? 'win' : 'lose', title, reason: text }))(e.getGameOverResult()) : null,
    };
  });
  const logOver = (st) => { if (st.over) log.push(`> **GAME OVER (${st.over.result}): ${st.over.title || ''}** ${st.over.reason || ''}`); };
  const opening = await state();
  log.push(`**Start** in \`${opening.view}\`: ${opening.messages.join(' ') || '(no line)'}`, '');
  await page.screenshot({ path: path.join(out, 'shots', '000-start.png') });

  let n = 0, failures = 0;
  let lastLogged = opening.messages.slice();   // a line still on screen from the step before isn't logged twice
  const fresh = (ms) => { const o = ms.filter((m) => !lastLogged.includes(m)); lastLogged = ms.slice(); return o; };
  // {"do": "answers", "map": {"prompt prefix": "choice words"}}: from then on, a dialogue whose prompt starts with a
  // prefix is answered with that choice before the next step (a route that answers on purpose without a step each)
  let answers = {};
  const ACTS = new Set(['interact', 'combine', 'examine', 'back']);
  for (const step of route) {
    n += 1;
    const sid = String(n).padStart(3, '0');
    if (step.do === 'answers') { answers = { ...answers, ...(step.map || {}) }; n -= 1; continue; }
    // Never act before the player could: the opening (or the step before) may still hold the picture with a line
    // that locks input, have timed lines waiting, or be walking. Wait until the game is at rest before every step
    // (the first one too: an opening's lock_input sequence can start a moment after load).
    if (!(await inputFree(page, step.maxWait ?? 45000))) log.push(`*(still busy after ${Math.round((step.maxWait ?? 45000) / 1000)} s: input locked or lines waiting; acting anyway)*`, '');
    // A real player can't act while a dialogue is open (it is modal): answer it from the map, else the step is a
    // route error, so a conversation that opened in the wrong room, or was never answered, can't pass unnoticed.
    if (ACTS.has(step.do) || step.do === 'keypad') {
      let open = await state();
      const key = open.dialogue && Object.keys(answers).find((k) => open.dialogue.prompt.toLowerCase().startsWith(k.toLowerCase()));
      if (key) {
        const picked = await page.evaluate((label) => {
          const e = window.__engine; const d = e.getDialogue();
          const i = d ? d.choices.findIndex((c) => c.label.toLowerCase().includes(label.toLowerCase())) : -1;
          if (i < 0) return null;
          const l = d.choices[i].label; e.selectDialogueChoice(i); window.__bump && window.__bump(); return l;
        }, answers[key]);
        log.push(`*(answers "${open.dialogue.prompt}" with ${picked ? `"${picked}"` : 'nothing: no such choice'})*`, '');
        if (!picked) failures += 1;
        await page.waitForTimeout(900);
        open = await state();
      }
      if (open.dialogue) {
        failures += 1;
        log.push(`**${sid}. ${step.do}${step.obj ? ` ${step.obj}` : ''}** (in \`${open.view}\`)`,
          `> ROUTE ERROR: step ${sid}: dialogue "${open.dialogue.prompt}" is open in ${open.view}; answer it first (a "choose" step, or an "answers" map)`, '');
        continue;
      }
    }
    if (step.do === 'note') { log.push('', `## ${step.text}`, ''); continue; }
    if (step.do === 'waitcycle') {
      try {
        await page.waitForFunction(([c, ph]) => window.__engine.getCyclePhase(c) === ph, [step.cycle, step.phase], { timeout: step.timeout ?? 20000, polling: 100 });
      } catch {
        failures += 1; log.push(`> ROUTE ERROR: the ${step.cycle} never reached ${step.phase}`, ''); continue;
      }
      await page.waitForTimeout(400);
      log.push(`*(waits until the ${step.cycle} is ${step.phase})*`, '');
      continue;
    }
    if (step.do === 'wait') {
      await page.waitForTimeout(step.ms ?? 3000);
      const st = await state();
      log.push(`**${sid}. waits ${((step.ms ?? 3000) / 1000).toFixed(1)} s${step.text ? `: ${step.text}` : ''}** (in \`${st.view}\`)`);
      for (const m of fresh(st.messages)) log.push(`> ${m}`);
      logOver(st);
      log.push('');
      if (step.shot !== false) await page.screenshot({ path: path.join(out, 'shots', `${sid}.png`) });
      if (st.over && st.over.result !== 'win') { log.push('Stopped: the route died.'); break; }
      continue;
    }
    if (step.do === 'closewidget') {
      // a widget that opens after a line (Look on a locked door) may still be on its way: wait for it
      const open = await page.waitForFunction(() => !!window.__engine.getActiveWidget(), null, { timeout: step.within ?? 5000, polling: 100 })
        .then(() => true, () => false);
      let how = 'nothing was open';
      if (open) {
        if (step.shot !== false) await page.screenshot({ path: path.join(out, 'shots', `${sid}a-widget.png`) });
        const btn = page.locator('[data-keypad-close]').first();
        if (await btn.count()) { await btn.click(); how = 'Step away'; } else { await page.keyboard.press('Escape'); how = 'Escape'; }
        await page.waitForTimeout(300);
        if (await page.evaluate(() => !!window.__engine.getActiveWidget())) { failures += 1; how += ' (ROUTE ERROR: it stayed open)'; }
      }
      await page.waitForTimeout(step.wait ?? 600);
      const st = await state();
      log.push(`**${sid}. closes the puzzle widget: ${how}** (in \`${st.view}\`)`);
      for (const m of fresh(st.messages)) log.push(`> ${m}`);
      log.push('');
      if (step.shot !== false) await page.screenshot({ path: path.join(out, 'shots', `${sid}.png`) });
      continue;
    }
    if (step.do === 'keypad') {
      const pressed = [];
      let err = null;
      for (const k of step.keys) {
        const btn = page.locator(`[data-key="${k}"]`).first();
        if (!(await btn.count())) { err = `no keypad button "${k}" on screen`; break; }
        await btn.click();
        pressed.push(k);
        await page.waitForTimeout(350);
      }
      if (step.shotBefore !== false && !err) await page.screenshot({ path: path.join(out, 'shots', `${sid}a-keypad.png`) });
      await page.waitForTimeout(step.wait ?? 1500);
      const st = await state();
      const fb = await page.evaluate(() => { const el = document.querySelector('[data-keypad-look]'); return el ? el.innerText.replace(/\s+/g, ' ').trim() : null; });
      log.push(`**${sid}. presses the keypad: ${pressed.join(', ')}** (in \`${st.view}\`)`);
      if (err) { failures += 1; log.push(`> ROUTE ERROR: ${err}`); }
      log.push(fb ? `> *Keypad still open, it reads:* ${fb}` : '> *Keypad closed.*');
      for (const m of fresh(st.messages)) log.push(`> ${m}`);
      logOver(st);
      log.push('');
      if (step.shot !== false) await page.screenshot({ path: path.join(out, 'shots', `${sid}.png`) });
      continue;
    }
    const result = await page.evaluate((s) => {
      const e = window.__engine;
      e.dismissMessages();
      let r;
      try {
        if (s.do === 'interact') r = e.interact(s.obj, s.verb, s.item);
        else if (s.do === 'combine') r = e.combineItems(s.a, s.b);
        else if (s.do === 'examine') r = e.examineItem(s.item, s.verb || 'look');
        else if (s.do === 'back') { if (!e.canGoBack()) return { error: 'no back button here' }; e.navigateBack(); r = {}; }
        else if (s.do === 'choose') {
          const d = e.getDialogue();
          if (!d) return { error: 'no dialogue open' };
          const i = d.choices.findIndex((c) => c.label.toLowerCase().includes(s.label.toLowerCase()));
          if (i < 0) return { error: `no choice containing "${s.label}" in: ${d.choices.map((c) => c.label).join(' | ')}` };
          e.selectDialogueChoice(i);
          r = {};
        } else return { error: `unknown step "do": ${JSON.stringify(s.do)}` };
      } catch (err) { return { error: String(err) }; }
      window.__bump && window.__bump();
      return { ok: true, handled: r && r.handled, said: e.getMessages() };
    }, step);
    // the step's own wait, then (below) as long as a player would have to: every line said meanwhile is collected
    const heard = [];
    const listen = () => page.evaluate(() => {
      const e = window.__engine;
      return { locked: !!(window.__inputLocked && window.__inputLocked()), queued: e.getQueuedLines ? e.getQueuedLines().length : 0, lines: e.getMessages() };
    }).then((b) => { for (const m of b.lines) if (!heard.includes(m)) heard.push(m); return b; });
    for (let t0 = Date.now(); Date.now() - t0 < (step.wait ?? 900);) { await listen(); await page.waitForTimeout(250); }
    // Wait like a player: while a line the player must hear holds the picture (lock_input) or timed lines are still
    // waiting their turn, a real player can't act (or would hear them first), so neither does the route. Every line
    // said meanwhile is collected for the log. (Capped, so a stuck lock is a slow step, not a hung run.)
    for (let t0 = Date.now(); Date.now() - t0 < (step.maxWait ?? 45000);) {
      const busy = await listen();
      if (!busy.locked && !busy.queued) break;
      await page.waitForTimeout(250);
    }
    const st = await state();
    st.heard = heard;
    const what = step.do === 'interact' ? `${step.verb}${step.item ? ` ${step.item} on` : ''} ${step.obj}`
      : step.do === 'combine' ? `combine ${step.a} + ${step.b}` : step.do === 'examine' ? `look at ${step.item}`
      : step.do === 'back' ? 'back to the room' : step.do === 'choose' ? `choose "${step.label}"` : String(step.do);
    log.push(`**${sid}. ${what}** (in \`${st.view}\`)`);
    if (result.error) { failures += 1; log.push(`> ROUTE ERROR: ${result.error}`); }
    // One hero at a time: the character drawn while one of his poses shows, or two poses at once, is a double hero
    const heroes = await page.evaluate(() => {
      const e = window.__engine;
      const poses = e.getHeroPosesShown ? e.getHeroPosesShown() : [];
      // the character counts when the game draws him: not hiding, and his element is on screen and not faded out
      let el = document.querySelector('[data-character]'), seen = !!el && !e.isHiding() && el.getBoundingClientRect().width > 0;
      for (let n = el; seen && n && n !== document.body; n = n.parentElement) { const cs = getComputedStyle(n); if (cs.visibility === 'hidden' || cs.display === 'none' || Number(cs.opacity) === 0) seen = false; }
      return { poses: poses.filter((id) => e.getVisibleObjects().some((o) => o.id === id)), drawn: seen };
    });
    if (heroes.poses.length + (heroes.drawn ? 1 : 0) > 1) {
      failures += 1;
      log.push(`> ROUTE ERROR: two heroes on screen (${heroes.drawn ? 'the character, ' : ''}${heroes.poses.join(', ')})`);
    }
    lastLogged = [];
    for (const m of fresh([...new Set([...(result.said || []), ...st.heard, ...st.messages])])) log.push(`> ${m}`);
    lastLogged = st.messages.slice();
    if (st.dialogue) log.push(`> *Dialogue:* ${st.dialogue.prompt}`, ...st.dialogue.choices.map((c) => `>   - ${c}`));
    logOver(st);
    log.push('');
    if (step.shot !== false) await page.screenshot({ path: path.join(out, 'shots', `${sid}.png`) });
    if (st.over && st.over.result !== 'win') { log.push('Stopped: the route died.'); break; }
  }
  const end = await state();
  log.push('', `**End:** view \`${end.view}\`, score ${end.score}, ${end.over ? `game over (${end.over.result})` : 'still playing'}.`);
  log.push(`Route errors: ${failures}. Page errors: ${errors.length ? errors.join(' | ') : 'none'}.`);
  if (reloads) log.push(`The page reloaded ${reloads} time(s) during the run (a dev-server hot reload after a file changed?): the game restarted, so the steps after it are not a real playthrough. Run it again.`);
  fs.writeFileSync(path.join(out, 'log.md'), log.join('\n') + '\n');
  console.log(`${id}: steps ${n}, route errors ${failures}, page errors ${errors.length}, end ${end.over ? end.over.result : end.view}`
    + (reloads ? `, PAGE RELOADED ${reloads}x mid-run (hot reload?): run it again` : ''));
  await browser.close();
  return { failures: failures + reloads, pageErrors: errors.length, reloads, won: !!(end.over && end.over.result === 'win') };
}

module.exports = { main };
if (require.main === module) {
  main(process.argv.slice(2)).then((r) => { process.exitCode = r.failures || !r.won ? 1 : 0; })
    .catch((e) => { console.error(e); process.exit(1); });
}
