#!/usr/bin/env node
// Co-op drift hunt: plays an adventure's route as a two-player game the way people do (the guest drives, the host
// watches), fast, and compares what each screen shows, not only the state fingerprint: the room, where the hero
// stands, what is visible, the lines on screen, a dialogue or close-up, the end, the clock. A difference that stays
// once both games are at rest on the same command is a drift; one that lasts longer than --grace seconds while the
// same command is shown is a lag. Exits 1 on any drift, any page error, or a route that doesn't end alike.
//
//   node tools/playthrough/coop-drift.cjs <adventure-id> [route.json] [--fast 1] [--patrols 1] [--skip N] [--from N]
//        [--steps N] [--lag ms] [--grace s] [--hostaway s] [--base http://localhost:5173]
//
// --fast 1: the next step goes as soon as the driver's own screen can take it (a choice once its dialogue shows,
// a click after a short human pause), never waiting for the other screen; between steps the driver clicks through
// lines now and then, as an impatient player does. --patrols 1: patrols run (the route may die to one; the test is
// that both screens agree). --skip N: start both games from setting.dev_skip N (?devSkip). --from N: the route's
// step to start from (with --skip). --steps N: stop after N steps. --hostaway s: the host opens its journal for s
// seconds after each step (its clock stops, as when a player looks away), to show the guest's clock running on.
const path = require('path');
const { chromium } = require('playwright');
const { parseArgs, adventureInfo, defaultFile, harnessTag } = require('./common.cjs');

const USAGE = 'usage: node tools/playthrough/coop-drift.cjs <adventure-id> [route.json] [--fast 1] [--patrols 1] [--skip N] [--from N] [--steps N] [--lag ms] [--grace s] [--hostaway s] [--base url]';
const { pos, opts, base } = parseArgs(process.argv.slice(2), USAGE, { fast: 0, patrols: 0, skip: -1, from: 0, steps: 100000, lag: 0, grace: 4, hostaway: 0, seed: 1, every: 10 });
const id = pos[0];
adventureInfo(id);
const routeFile = pos[1] || defaultFile(id, 'route.json');
const route = require(path.resolve(routeFile));
const ACTS = new Set(['interact', 'combine', 'examine', 'back', 'choose']);

let seed = opts.seed >>> 0 || 1;
const rand = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
function norm(t) { return String(t ?? '').toLowerCase().replace(/\s+/g, ' ').trim(); }
function pickChoice(labels, want) {
  const w = norm(want); const ls = labels.map(norm);
  let i = ls.indexOf(w);
  if (i < 0) i = ls.findIndex((l) => l.startsWith(w));
  if (i < 0) { const hits = ls.map((l, k) => (l.includes(w) ? k : -1)).filter((k) => k >= 0); if (hits.length === 1) i = hits[0]; }
  return i;
}

/** What one screen shows (and its game's state), read in the page. */
function probe() {
  const e = window.__engine, c = window.__coop?.state?.();
  if (!e || !c) return null;
  const p = e.getCharacterPlacement?.();
  return {
    seq: c.seq, hash: c.hash, atRest: c.atRest, view: e.currentViewId,
    pos: p ? `${Math.round(p.x)},${Math.round(p.y)},${p.facing ?? ''}` : '',
    hiding: e.isHiding(),
    objects: e.getVisibleObjects().map((o) => o.id).sort().join(' '),
    lines: e.getMessages().join(' / '),
    dialogue: e.getDialogue()?.choices.map((x) => x.label).join(' | ') ?? '',
    closeup: e.getCloseupImage() ?? '',
    over: e.getGameOverResult() ? `${e.getGameOverResult().won ? 'won' : 'lost'}: ${e.getGameOverResult().title ?? ''}` : '',
    clock: Math.round(e.getClock() * 10) / 10,
    flags: JSON.stringify(e.getFlags()),
    items: e.getInventoryIds().join(' '),
  };
}
const SHOWN = ['view', 'pos', 'hiding', 'objects', 'dialogue', 'closeup', 'over', 'items', 'flags'];

(async () => {
  const browser = harnessTag(await chromium.launch(), 'coop-drift');
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const room = `d${Date.now().toString(36)}`;
  const q = [`play=${encodeURIComponent(id)}`, opts.patrols ? '' : 'noPatrols', opts.skip >= 0 ? `devSkip=${opts.skip}` : '', `room=${room}`, opts.lag ? `lag=${opts.lag}` : ''].filter(Boolean).join('&');
  const errors = [];
  const open = async (role, name) => {
    const p = await ctx.newPage();
    p.on('pageerror', (e) => errors.push(`${name}: ${e.message}`));
    await p.goto(`${base}/?${q}&coop=${role}&name=${name}`);
    await p.waitForFunction(() => window.__engine && window.__coop, null, { timeout: 20000 });
    return p;
  };
  const host = await open('host', 'Host');
  const guest = await open('join', 'Wife');
  await guest.waitForFunction(() => window.__coop.state().joined, null, { timeout: 20000 });
  for (const p of [host, guest]) await p.waitForFunction(() => window.__coop.state().started && !window.__coop.state().opening, null, { timeout: 90000 });
  // the guest drives, the host watches (the owner's game)
  await host.evaluate(() => window.__coop.pass(1));
  await guest.waitForFunction(() => window.__coop.state().control?.driver === 1, null, { timeout: 5000 });
  console.log(`room ${room}: the guest drives${opts.fast ? ', fast' : ''}${opts.patrols ? ', patrols on' : ''}${opts.skip >= 0 ? `, from dev_skip ${opts.skip}` : ''}`);

  const both = () => Promise.all([host.evaluate(probe), guest.evaluate(probe)]);
  const drifts = [];
  const lags = [];
  // a sampler: every 250 ms, what differs between the screens on the same command, and for how long
  let since = null, sampling = true, lastDiff = '';
  const sampler = (async () => {
    while (sampling) {
      const [h, g] = await both().catch(() => [null, null]);
      if (h && g) {
        const diff = h.seq === g.seq ? SHOWN.filter((k) => h[k] !== g[k]) : [];
        if (diff.length) {
          const key = diff.join(',');
          if (!since || key !== lastDiff) { since = Date.now(); lastDiff = key; }
          else if (Date.now() - since > opts.grace * 1000) {
            lags.push({ seq: h.seq, at: new Date().toISOString().slice(11, 19), diff: Object.fromEntries(diff.map((k) => [k, { host: String(h[k]).slice(0, 160), guest: String(g[k]).slice(0, 160) }])) });
            since = Date.now() + 60000;   // once per stretch
          }
        } else { since = null; lastDiff = ''; }
      }
      await new Promise((r) => setTimeout(r, 250));
    }
  })();

  /** Both at rest on the same command: compare everything shown. */
  async function settle(label, maxMs = 45000) {
    const t0 = Date.now();
    let h, g, quiet = 0;
    while (Date.now() - t0 < maxMs) {
      [h, g] = await both();
      const rest = (x) => x.atRest || x.dialogue || x.over;
      if (rest(h) && rest(g) && h.seq === g.seq) { if (++quiet >= 4) break; } else quiet = 0;
      await host.waitForTimeout(250);
    }
    // give the hash check its few seconds to heal what it can
    await host.waitForTimeout(3500);
    [h, g] = await both();
    const diff = [...SHOWN, 'hash'].filter((k) => h[k] !== g[k]);
    if (diff.length) drifts.push({ label, seq: [h.seq, g.seq], diff: Object.fromEntries(diff.map((k) => [k, { host: String(h[k]).slice(0, 300), guest: String(g[k]).slice(0, 300) }])) });
    return { h, g, diff };
  }

  const steps = route.filter((s) => ACTS.has(s.do)).slice(opts.from, opts.from + opts.steps);
  let n = 0, refused = 0;
  for (const step of steps) {
    n += 1;
    const before = (await guest.evaluate(() => window.__coop.state().seq));
    if (opts.fast) {
      // a human pause, sometimes clicking through the line being said first
      await guest.waitForTimeout(150 + Math.floor(rand() * 600));
      if (rand() < 0.35) await guest.evaluate(() => window.__coop.skip());
    }
    // a person only uses what their own screen shows: the items in hand, the thing in the room
    const need = [step.item, step.a, step.b].filter(Boolean);
    if (step.do !== 'choose' && (need.length || step.obj)) {
      const ok = await guest.waitForFunction(({ need, obj }) => {
        const e = window.__engine;
        return need.every((i) => e.getInventoryIds().includes(i)) && (!obj || e.getVisibleObjects().some((o) => o.id === obj));
      }, { need, obj: step.obj }, { timeout: 120000, polling: 50 }).then(() => true, () => false);
      if (!ok) console.log(`${n}. the driver's screen never showed ${need.join(', ')} ${step.obj ?? ''}`);
    }
    if (step.do === 'choose') {
      const ok = await guest.waitForFunction(() => !!window.__coop.state().dialogue, null, { timeout: 40000, polling: 50 }).then(() => true, () => false);
      const labels = ok ? (await guest.evaluate(() => window.__coop.state().dialogue)) : null;
      const i = labels ? pickChoice(labels, step.label ?? step.id) : -1;
      if (i < 0) { console.log(`${n}. choose "${step.label}" not offered on the driver's screen (${JSON.stringify(labels)})`); refused++; if (refused > 3) break; continue; }
      await guest.evaluate((i) => window.__coop.choose(i), i);
    } else if (step.do === 'interact') {
      if (!opts.fast) await guest.waitForFunction(() => window.__coop.state().atRest, null, { timeout: 30000, polling: 100 }).catch(() => {});
      await guest.evaluate((s) => window.__coop.click(s.obj, s.item ? 'use_item' : s.verb, s.item), step);
    } else if (step.do === 'combine') await guest.evaluate((s) => window.__coop.combine(s.a, s.b), step);
    else if (step.do === 'examine') await guest.evaluate((s) => window.__coop.examine(s.item), step);
    else if (step.do === 'back') await guest.evaluate(() => window.__coop.back());
    const acked = await guest.waitForFunction((b) => window.__coop.state().seq > b, before, { timeout: 8000, polling: 40 }).then(() => true, () => false);
    const what = step.do === 'interact' ? `${step.verb}${step.item ? ` ${step.item} on` : ''} ${step.obj}` : step.do === 'choose' ? `choose "${step.label}"` : step.do === 'combine' ? `combine ${step.a}+${step.b}` : `${step.do} ${step.item ?? ''}`;
    if (!acked) { console.log(`${n}. ${what}: refused by the host`); refused++; if (refused > 3) break; }
    // the route's own pause after a step (game time the next step needs: a clock event, a voice): fast or not
    if (step.wait) await guest.waitForTimeout(step.wait);
    if (opts.hostaway) {
      await host.keyboard.press('j');
      await host.waitForTimeout(opts.hostaway * 1000);
      await host.keyboard.press('j');
    }
    if (!opts.fast || n % opts.every === 0) {
      const { h, g, diff } = await settle(`step ${n} (${what})`);
      if (diff.length) console.log(`${n}. ${what}: DRIFT ${diff.map((k) => k === 'items' || k === 'flags' ? `${k} host[${h[k]}] guest[${g[k]}]` : k).join(', ')}`);
      else console.log(`${n}. ${what}  (#${h.seq}, ${h.view})`);
      if (h.over || (await guest.evaluate(probe)).over) break;
    }
  }
  const { h, g } = await settle('end', 120000);
  sampling = false;
  await sampler;
  console.log(`\nend: host ${h.view} ${h.over || 'not over'} | guest ${g.view} ${g.over || 'not over'}`);
  console.log(`drifts (still different at rest): ${drifts.length}`);
  for (const d of drifts) console.log(`  ${d.label} seq ${d.seq.join('/')}: ${JSON.stringify(d.diff)}`);
  console.log(`lags (different for more than ${opts.grace} s on one command): ${lags.length}`);
  for (const l of lags.slice(0, 12)) console.log(`  #${l.seq} ${l.at}: ${JSON.stringify(l.diff)}`);
  if (errors.length) console.log(`page errors:\n  ${errors.join('\n  ')}`);
  await browser.close();
  const bad = drifts.length || errors.length || h.over !== g.over;
  console.log(bad ? 'FAILED' : 'all good');
  process.exit(bad ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
