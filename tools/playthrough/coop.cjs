#!/usr/bin/env node
// Plays an adventure's winning route as a co-op game: a host tab and a guest tab in one browser, joined over the
// loopback transport (BroadcastChannel, ?coop=host|join&room=…). The route's steps alternate between the two
// players, each going through the co-op session as a click would; a keypad's keys go round all the players, and every
// screen must show the same shared entry after each key; (window.__coop in AdventurePlayer: a guest's click
// is a request to the host, the host checks it and sends a numbered command, both games apply it). After every step
// both games must come to rest on the same command number with the same state hash; at the end both must show the win.
//
//   node tools/playthrough/coop.cjs <adventure-id> [route.json] [--lag ms] [--base http://localhost:5173] [--guests N] [--mode driver|free]
//
// --lag: the loopback's one-way delay in ms, with jitter (default 0). --guests: 1-3 extra players (default 1); the
// route's steps go round all of them. --mode driver (the default): one player drives, so the host passes the wheel to
// whoever plays the next step (or key) first and every screen must show it; --mode free: the host lets everyone drive. Needs the dev server (cd client && npm run dev) and Playwright with Chromium.
// A step is settled when every game is at rest on the same command and state AND has no timed work left (a delay, a
// beat, a walk, a fade to black): a player waits for the morning before he acts, as play.cjs does. Then every screen
// must SHOW the same thing (the room, where the hero stands, what is drawn and on which frame where a condition picks
// it, the subtitle, a dialogue or close-up, the items, the status chip); a difference still there 1.5 s later is a
// visual mismatch, and both tabs are screenshot into --out (default playthrough-out/coop-<id>-<mode>). At the end
// every screen must have played the end card's voice clips in the same order, none twice.
// Exits 1 on a refused step, a drift that doesn't heal, a visual mismatch, or a route that doesn't end in a win on every screen.
const path = require('path');
const { chromium } = require('playwright');
const { parseArgs, adventureInfo, defaultFile, harnessTag } = require('./common.cjs');

const USAGE = 'usage: node tools/playthrough/coop.cjs <adventure-id> [route.json] [--lag ms] [--guests N] [--mode driver|free] [--base url]';
// --mode takes a word (parseArgs reads numbers only), so it is taken out first
const argv = process.argv.slice(2);
const mi = argv.indexOf('--mode');
const mode = mi >= 0 ? argv.splice(mi, 2)[1] : 'driver';
const oi = argv.indexOf('--out');
const outArg = oi >= 0 ? argv.splice(oi, 2)[1] : null;
const { pos, opts, base } = parseArgs(argv, USAGE, { lag: 0, guests: 1 });
opts.mode = mode;
if (opts.mode !== 'driver' && opts.mode !== 'free') { console.error(USAGE); process.exit(2); }
const id = pos[0];
adventureInfo(id);
const routeFile = pos[1] || defaultFile(id, 'route.json');
const route = require(path.resolve(routeFile));
const fs = require('fs');
const outDir = path.resolve(outArg || path.join(__dirname, '..', '..', 'playthrough-out', `coop-${id}-${mode}`));
fs.mkdirSync(outDir, { recursive: true });

/** What one screen shows, read from its page (the DOM where it draws, the engine for the rest). */
function shows() {
  const e = window.__engine;
  // a sprite's frame counts where the game picks it (a frame_when that holds now): a looping sheet (Dunleavy's smoke
  // once he is bribed) runs on each screen's own timer, and a cycle's on each screen's clock
  const picked = new Set(e.getVisibleObjects().filter((o) => o.sprite && o.sprite.frame_when && o.sprite.frame_when.some((f) => e.evaluateConditions(f.when))).map((o) => o.id));
  const sprites = [...document.querySelectorAll('[data-sprite-object],[data-object-hotspot][data-object-id][data-frame]')]
    .map((el) => { const oid = el.getAttribute('data-sprite-object') || el.getAttribute('data-object-id'); return picked.has(oid) ? `${oid}#${el.getAttribute('data-frame')}` : oid; })
    .sort().join(' ');
  const feet = document.querySelector('[data-character]')?.getAttribute('data-feet') || '';
  // the lines on screen (the engine's: the subtitle box also carries this player's own co-op notes)
  const sub = e.getMessages().join(' / ');
  const d = e.getDialogue();
  const over = e.getGameOverResult();
  return {
    view: e.currentViewId, feet, sprites, sub,
    poses: e.getHeroPosesShown().join(' '),
    dialogue: d ? `${d.prompt} :: ${d.choices.map((c) => c.label).join(' | ')}` : '',
    closeup: e.getCloseupImage() || '', items: e.getInventoryIds().join(' '),
    chip: document.querySelector('[data-status-line]')?.textContent || '',
    over: over ? `${over.won ? 'won' : 'lost'}: ${over.title || ''}` : '',
  };
}
/** Two screens show the same thing (the hero's feet within 4 units). */
function sameShown(a, b) {
  const bad = [];
  for (const k of Object.keys(a)) {
    if (k === 'feet') {
      const [ax, ay] = a.feet.split(',').map(Number), [bx, by] = b.feet.split(',').map(Number);
      if (!a.feet !== !b.feet || (a.feet && (Math.abs(ax - bx) > 4 || Math.abs(ay - by) > 4))) bad.push(k);
    } else if (a[k] !== b[k]) bad.push(k);
  }
  return bad;
}
const ACTS = new Set(['interact', 'combine', 'examine', 'back', 'choose', 'keypad', 'rhythm', 'closewidget']);

function norm(t) { return String(t ?? '').toLowerCase().replace(/\s+/g, ' ').trim(); }
function pickChoice(labels, want) {
  const w = norm(want); const ls = labels.map(norm);
  let i = ls.indexOf(w);
  if (i < 0) i = ls.findIndex((l) => l.startsWith(w));
  if (i < 0) { const hits = ls.map((l, k) => (l.includes(w) ? k : -1)).filter((k) => k >= 0); if (hits.length === 1) i = hits[0]; }
  return i;
}

(async () => {
  const browser = harnessTag(await chromium.launch(), 'coop');
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });   // one context: tabs share BroadcastChannel
  const room = `t${Date.now().toString(36)}`;
  const lag = opts.lag ? `&lag=${opts.lag}` : '';
  const pages = [];
  const errors = [];
  const open = async (q, name) => {
    const p = await ctx.newPage();
    // every voice clip a screen starts, in order (the end card's parts must play once each, in turn, everywhere)
    await p.addInitScript(() => {
      window.__voicesPlayed = [];
      const play = HTMLMediaElement.prototype.play;
      HTMLMediaElement.prototype.play = function () {
        const src = this.currentSrc || this.src || '';
        if (/\/audio\/voice\//.test(src)) window.__voicesPlayed.push({ src: src.replace(/^.*\/audio\/voice\//, ''), at: performance.now(), over: !!(window.__engine && window.__engine.getGameOverResult()) });
        return play.apply(this, arguments);
      };
    });
    p.on('pageerror', (e) => errors.push(`${name}: ${e.message}`));
    await p.goto(`${base}/?play=${encodeURIComponent(id)}&noPatrols&coop=${q}&room=${room}&name=${name}${lag}`);
    await p.waitForFunction(() => window.__engine && window.__coop, null, { timeout: 20000 });
    pages.push({ p, name });
    return p;
  };
  const nGuests = Math.max(1, Math.min(3, opts.guests));
  // the host waits for its guests, as a lobby game does: the opening plays on every screen together (none joins late)
  await open(`host&expect=${Array.from({ length: nGuests }, (_, i) => `Guest${i + 1}`).join(',')}`, 'Host');
  for (let g = 1; g <= nGuests; g++) await open('join', `Guest${g}`);
  for (const { p, name } of pages.slice(1)) {
    await p.waitForFunction(() => window.__coop.state().joined, null, { timeout: 20000 })
      .catch(() => { throw new Error(`${name} never joined the host`); });
  }
  await pages[0].p.waitForFunction((n) => window.__coop.state().players === n, nGuests + 1, { timeout: 10000 });
  console.log(`joined: ${pages.map((x) => x.name).join(', ')} in room ${room}${opts.lag ? `, ${opts.lag} ms lag` : ''}`);
  // the host's game plays its whole opening first (co-op never skips it); the route starts once it's over everywhere
  for (const { p, name } of pages) {
    await p.waitForFunction(() => window.__coop.state().started && !window.__coop.state().opening, null, { timeout: 90000 })
      .catch(() => { throw new Error(`${name}: the opening never finished`); });
  }

  const state = (p) => p.evaluate(() => window.__coop.state());
  /** Driver mode: the host hands the wheel to this player, and every screen must show who drives. */
  async function wheelTo(player) {
    if (opts.mode !== 'driver') return;
    const slot = (await state(player.p)).slot;
    if ((await state(pages[0].p)).control?.driver === slot) return;
    await pages[0].p.evaluate((s) => window.__coop.pass(s), slot);
    const ok = await Promise.all(pages.map(({ p }) => p.waitForFunction((s) => window.__coop.state().control?.driver === s, slot, { timeout: 5000, polling: 50 })
      .then(() => true, () => false)));
    if (ok.includes(false)) throw new Error(`the wheel never reached ${player.name} on every screen`);
  }
  if (opts.mode === 'free') {
    await pages[0].p.evaluate(() => window.__coop.mode('free'));
    await Promise.all(pages.map(({ p }) => p.waitForFunction(() => window.__coop.state().control?.mode === 'free', null, { timeout: 5000 })));
  }
  console.log(`mode: ${opts.mode}`);
  /** Both (all) games at rest on the same command number and state hash; waits for drift to heal (needsync → sync). */
  // long enough for a voiced four-line answer or a spoken nudge to finish (both run past 45 s)
  const AGREE_MS = 90000;
  async function agree(label, maxMs = AGREE_MS) {
    const t0 = Date.now();
    let last = null;
    let stable = null;
    while (Date.now() - t0 < maxMs) {
      const ss = await Promise.all(pages.map(({ p }) => state(p)));
      last = ss;
      // at rest (the session's own test: no line, pose, walk or chain; a far-off timer like a nudge doesn't count)
      // on the same command with the same state, twice in a row 300 ms apart
      // and nothing timed still to come on any screen (the night's delays before the morning: a player waits them out)
      const busy = await Promise.all(pages.map(({ p }) => p.evaluate(() => window.__engine.isBusy({ lines: false }) || !!(window.__uiBusy && window.__uiBusy()))));
      if (ss.every((s, i) => (s.over || ((s.atRest || s.widget || s.dialogue) && !busy[i])) && s.seq === ss[0].seq && s.hash === ss[0].hash)) {
        if (stable && stable === `${ss[0].seq}:${ss[0].hash}`) return ss[0];
        stable = `${ss[0].seq}:${ss[0].hash}`;
      } else stable = null;
      await pages[0].p.waitForTimeout(300);
    }
    throw new Error(`${label}: the games never agreed: ${JSON.stringify(last.map((s, i) => ({ who: pages[i].name, seq: s.seq, hash: s.hash, view: s.view, atRest: s.atRest })))}`);
  }

  /** Every screen shows the same as the host's (checked again 1.5 s later; screenshots of all on a mismatch). */
  const mismatches = [];
  async function sameScreens(label) {
    let diff = [];
    let seen = null;
    for (let tries = 0; tries < 3; tries++) {
      seen = await Promise.all(pages.map(({ p }) => p.evaluate(shows)));
      diff = seen.slice(1).map((s, i) => ({ who: pages[i + 1].name, keys: sameShown(seen[0], s) })).filter((d) => d.keys.length);
      if (!diff.length) return null;
      await pages[0].p.waitForTimeout(750);
    }
    const tag = label.replace(/[^a-z0-9]+/gi, '-');
    for (const { p, name } of pages) await p.screenshot({ path: path.join(outDir, `${tag}-${name}.png`) }).catch(() => {});
    const detail = diff.map((d) => `${d.who}: ${d.keys.map((k) => `${k} host[${String(seen[0][k]).slice(0, 140)}] ${d.who}[${String(seen[pages.findIndex((x) => x.name === d.who)][k]).slice(0, 140)}]`).join('; ')}`).join(' || ');
    mismatches.push(`${label}: ${detail}`);
    return detail;
  }

  let actor = 0;
  let failures = 0;
  let n = 0;
  await agree('start');
  // a guest that took the host's state had drifted, however briefly: every one after the start is reported
  const healsSeen = await Promise.all(pages.map(({ p }) => p.evaluate(() => window.__coop.state().heals.length)));
  async function newHeals(label) {
    const out = [];
    for (const [i, { p, name }] of pages.entries()) {
      const hs = await p.evaluate(() => window.__coop.state().heals);
      for (const h of hs.slice(healsSeen[i])) out.push(`${name} took the host's state (${h.why || 'asked'}): ${h.healed.join('; ') || '(no difference: timed work only)'}`);
      healsSeen[i] = hs.length;
    }
    if (out.length) mismatches.push(`${label}: ${out.join(' || ')}`);
    return out.join(' || ');
  }
  for (const step of route) {
    // a cycle's phase the next step needs (the yard camera looking away): the host's game keeps time, so its screen says
    if (step.do === 'waitcycle') {
      // from the start of the phase: one already under way may end before the next step's walk and click land (the
      // camera turned back while he raised the mirror)
      const phaseIs = (want) => pages[0].p.waitForFunction(([s, want]) => (window.__engine.getCyclePhase(s.cycle) === s.phase) === want, [step, want], { timeout: step.within ?? 60000, polling: 50 }).catch(() => {});
      await phaseIs(false);
      await phaseIs(true);
      continue;
    }
    if (!ACTS.has(step.do)) continue;   // notes, waits, start (co-op starts with the opening skipped)
    n += 1;
    const who = pages[actor % pages.length];
    actor += 1;
    let err = null;
    try { if (step.do !== 'keypad') await wheelTo(who); } catch (e) { err = e.message; }
    // a player only uses what their own screen shows: the items in hand, the thing in the room (a face that comes to
    // the door window a few seconds after he wakes, an item a pose hands over as it ends)
    const need = [step.item, step.a, step.b].filter(Boolean);
    if (!err && ['interact', 'combine', 'examine'].includes(step.do) && (need.length || step.obj)) {
      const shown = await who.p.waitForFunction(({ need, obj }) => {
        const e = window.__engine;
        return need.every((i) => e.getInventoryIds().includes(i)) && (!obj || e.getVisibleObjects().some((o) => o.id === obj));
      }, { need, obj: step.obj }, { timeout: step.within ?? 30000, polling: 50 }).then(() => true, () => false);
      if (!shown) {
        // what the screens say instead (the line the last step got), and how they look
        const said = await Promise.all(pages.map(({ p }) => p.evaluate(() => window.__engine.getMessages().join(' / ').slice(0, 160)).catch(() => '?')));
        for (const { p, name } of pages) await p.screenshot({ path: path.join(outDir, `step-${n}-unseen-${name}.png`) }).catch(() => {});
        err = `${who.name}'s screen never showed ${[...need, step.obj].filter(Boolean).join(', ')} (${pages.map((x, i) => `${x.name}: "${said[i]}"`).join('; ')})`;
      }
    }
    // a close-up still up from an earlier step covers the room: a player's click there closes it first (the route
    // acts through the engine, as play.cjs does, so close it the way that click would, a command of its own)
    if (!err && step.do === 'interact' && await who.p.evaluate(() => !!window.__engine.getCloseupImage())) {
      const was = (await state(who.p)).seq;
      await who.p.evaluate(() => window.__coop.closeup());
      const closed = await who.p.waitForFunction((b) => window.__coop.state().seq > b && !window.__engine.getCloseupImage(), was, { timeout: 8000, polling: 50 })
        .then(() => true, () => false);
      if (!closed) err = `${who.name} couldn't close the close-up`;
      else { try { await agree(`step ${n} (close-up closed)`); } catch (e) { err = e.message; } }
    }
    const before = (await state(who.p)).seq;
    if (step.do === 'interact') {
      await who.p.evaluate((s) => window.__coop.click(s.obj, s.item ? 'use_item' : s.verb, s.item), step);
    } else if (step.do === 'combine') {
      await who.p.evaluate((s) => window.__coop.combine(s.a, s.b), step);
    } else if (step.do === 'examine') {
      await who.p.evaluate((s) => window.__coop.examine(s.item), step);
    } else if (step.do === 'back') {
      await who.p.evaluate(() => window.__coop.back());
    } else if (step.do === 'choose') {
      const labels = (await state(who.p)).dialogue;
      const i = labels ? pickChoice(labels, step.label ?? step.id) : -1;
      if (i < 0) err = `choice "${step.label}" not offered (${JSON.stringify(labels)})`;
      else await who.p.evaluate((i) => window.__coop.choose(i), i);
    } else if (step.do === 'keypad') {
      // the keypad is shared: the keys go round the players (each presses one), and after every key every screen
      // must show the same entry, in the order pressed, each key marked with who pressed it
      const pressedBy = [];
      for (const [j, k] of step.keys.entries()) {
        const presser = pages[(actor - 1 + j) % pages.length];
        try { await wheelTo(presser); } catch (e) { err = e.message; break; }
        const btn = presser.p.locator(`[data-key="${k}"]`).first();
        if (!(await btn.count())) { err = `no keypad button "${k}" on ${presser.name}'s screen`; break; }
        await btn.click();
        pressedBy.push((await state(presser.p)).slot);
        if (j === step.keys.length - 1) break;   // the last key submits: the widget may close
        const want = JSON.stringify(pressedBy);
        const same = await Promise.all(pages.map(({ p }) => p.waitForFunction((w) => JSON.stringify((window.__coop.state().pad ?? []).map((x) => x.slot)) === w, want, { timeout: 5000, polling: 50 })
          .then(() => true, () => false)));
        if (same.includes(false)) { err = `after key ${j + 1} the keypads differ: ${JSON.stringify(await Promise.all(pages.map(({ p }) => state(p).then((s) => s.pad))))}`; break; }
      }
    } else if (step.do === 'rhythm') {
      // a rhythm widget: a route can't clap in time, so it is answered right as one command (the host decides)
      const opened = await who.p.waitForFunction(() => !!window.__engine.getRhythmSetup(), null, { timeout: step.within ?? 5000, polling: 100 })
        .then(() => true, () => false);
      if (!opened) err = 'no rhythm widget opened';
      else await who.p.evaluate(() => window.__coop.rhythm(true));
    } else if (step.do === 'closewidget') {
      const opened = await who.p.waitForFunction(() => !!window.__engine.getActiveWidget(), null, { timeout: step.within ?? 5000, polling: 100 })
        .then(() => true, () => false);
      if (opened) {
        const btn = who.p.locator('[data-keypad-close]').first();
        if (await btn.count()) await btn.click(); else await who.p.keyboard.press('Escape');
      }
    }
    if (!err && step.do !== 'keypad' && step.do !== 'closewidget') {
      // the command must come back numbered (a refused request never does)
      const ok = await who.p.waitForFunction((b) => window.__coop.state().seq > b, before, { timeout: 8000, polling: 50 })
        .then(() => true, () => false);
      if (!ok) err = 'the host never sent the command back (refused?)';
    }
    // the route's own pause after a step: game time the next step needs (a clock event, a walk to another room)
    if (!err && step.wait) await who.p.waitForTimeout(step.wait);
    let agreed = null;
    try { agreed = await agree(`step ${n}`, step.maxWait ?? AGREE_MS); } catch (e) { err = err || e.message; }
    if (agreed) { const v = await sameScreens(`step ${n}`); if (v) err = err || `the screens show different things: ${v}`; }
    { const hz = await newHeals(`step ${n}`); if (hz) err = err || `drift healed by a state: ${hz}`; }
    const what = step.do === 'interact' ? `${step.verb}${step.item ? ` ${step.item} on` : ''} ${step.obj}`
      : step.do === 'combine' ? `combine ${step.a} + ${step.b}` : step.do === 'examine' ? `look at ${step.item}`
      : step.do === 'choose' ? `choose "${step.label}"` : step.do === 'keypad' ? `keypad ${step.keys.join(' ')}` : step.do;
    console.log(`${String(n).padStart(3)}. ${who.name.padEnd(7)} ${what}${agreed ? `  (#${agreed.seq}, ${agreed.view})` : ''}${err ? `\n     ERROR: ${err}` : ''}`);
    if (err) { failures += 1; if (failures >= 3) break; }
  }
  // the end card: let its voiced parts play out, then every screen must have played the same clips, once each, in turn
  if ((await state(pages[0].p)).over) {
    await pages[0].p.waitForTimeout(45000);
    const played = await Promise.all(pages.map(({ p }) => p.evaluate(() => window.__voicesPlayed.filter((v) => v.over).map((v) => v.src))));
    console.log(`end card voices: ${pages.map((x, i) => `${x.name} [${played[i].join(', ')}]`).join('; ')}`);
    for (const [i, list] of played.entries()) {
      if (new Set(list).size !== list.length) mismatches.push(`end card: ${pages[i].name} played a clip twice: ${list.join(', ')}`);
      if (list.join('|') !== played[0].join('|')) mismatches.push(`end card: ${pages[i].name} played [${list.join(', ')}], the host [${played[0].join(', ')}]`);
    }
  }
  const end = await Promise.all(pages.map(({ p }) => state(p)));
  const won = end.every((s) => s.over && s.over.won === true);
  const same = end.every((s) => s.hash === end[0].hash);
  console.log(`\nend: ${end.map((s, i) => `${pages[i].name} ${s.over ? (s.over.won === false ? 'LOST' : 'won') : 'not over'} score ${s.score}`).join('; ')}; hashes ${same ? 'equal' : 'DIFFER'}`);
  if (errors.length) console.log(`page errors:\n  ${errors.join('\n  ')}`);
  console.log(`visual mismatches: ${mismatches.length}${mismatches.length ? `\n  ${mismatches.join('\n  ')}\n  (screenshots in ${outDir})` : ''}`);
  await browser.close();
  const bad = failures || !won || !same || errors.length || mismatches.length;
  console.log(bad ? 'FAILED' : 'all good');
  process.exit(bad ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
