#!/usr/bin/env node
// Play together from a game played alone, in two browser tabs (the loopback lobby, ?lobby=host|join&room=…): the host
// tab plays a few steps alone (no co-op session yet), opens ☰ and presses Play together; the game turns into a lobby
// game it hosts, kept as it is (no restart, no opening). A second tab joins the lobby and is taken straight into the
// game: both screens must show the same room, hero spot, items, score and state fingerprint. Then a few steps are played
// together and compared again; finally the host's End co-op sends the friend back to the lobby while the host plays on
// alone; Play together again takes the friend back in, and the host's Back to the lobby leaves both in the lobby.
// Reads window.__engine, window.__coop and window.__lobby. MIDGAME_SHOTS=<dir> saves screenshots.
//
//   node tools/playthrough/midgame-join.cjs tilly-and-the-attic-door [--base http://localhost:5173]
//
// The steps are Tilly's (the one adventure it plays): the yo-yo and the magnet alone, then the magnet on its string and the
// key fished out of the crack together. Needs the dev server (cd client && npm run dev). Exits 1 on the first failure.
const { chromium } = require('playwright');
const path = require('path');
const { parseArgs, harnessTag } = require('./common.cjs');

const { pos, base } = parseArgs(process.argv.slice(2), 'usage: node tools/playthrough/midgame-join.cjs tilly-and-the-attic-door [--base url]', {});
const id = pos[0];
if (id !== 'tilly-and-the-attic-door') { console.error('midgame-join.cjs plays Tilly\'s steps; other adventures are not scripted yet'); process.exit(2); }
const SOLO = [['rocking_horse', 'hand'], ['toy_shelf', 'hand'], ['toy_shelf', 'hand']];   // the shelf: the chest pushed under it, then the reach
const TOGETHER = [['combine', 'magnet', 'yoyo'], ['floor_crack', 'use_item', 'magnet_on_string'], ['floor_crack', 'hand']];

async function until(what, fn, ms = 30000) {
  const end = Date.now() + ms;
  for (;;) {
    let v; try { v = await fn(); } catch { v = null; }
    if (v) return v;
    if (Date.now() > end) throw new Error(`timed out: ${what}`);
    await new Promise((r) => setTimeout(r, 200));
  }
}
/** What a screen shows: the room, where the hero stands, the items, the score and the state's fingerprint. */
const shown = (p) => p.evaluate(() => {
  const e = window.__engine; if (!e) return null;
  const at = e.getCharacterPosition() ?? e.getCharacterPlacement();
  const c = window.__coop ? window.__coop.state() : null;
  return { view: e.currentViewId, at: at ? `${Math.round(at.x)},${Math.round(at.y)}` : null, items: e.getInventoryIds().join(','), score: e.getScore(),
    hash: c ? c.hash : null, seq: c ? c.seq : null, atRest: e.isAtRest() && (!c || c.atRest), joined: c ? c.joined : false, players: c ? c.players : 0,
    gate: c ? c.gate : null, opening: c ? c.opening : null, heals: c ? c.heals.length : 0 };
});
const lob = (p) => p.evaluate(() => { const l = window.__lobby; return l ? { role: l.view.role, seats: l.view.seats.length, game: l.state && l.state.game, inGame: l.inGame } : null; });

(async () => {
  const browser = harnessTag(await chromium.launch(), 'midgame-join');
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const room = `m${Date.now().toString(36)}`;
  const errors = [];
  const shots = process.env.MIDGAME_SHOTS;
  const open = async (q) => {
    const p = await ctx.newPage();
    p.on('pageerror', (e) => errors.push(`${q}: ${e.message}`));
    await p.goto(`${base}/?noPatrols&lobby=${q}&room=${room}`);
    return p;
  };
  let ok = true;
  const step = async (name, fn) => {
    try { await fn(); console.log(`  ok  ${name}`); } catch (e) { ok = false; console.log(`  FAIL ${name}: ${e.message}`); throw e; }
  };
  const same = async (a, b, what) => {
    const [x, y] = await until(`${what}: both at rest`, async () => {
      const [s, t] = [await shown(a), await shown(b)];
      return s && t && s.atRest && t.atRest && s.seq === t.seq ? [s, t] : null;
    });
    for (const k of ['view', 'at', 'items', 'score', 'hash']) {
      if (x[k] !== y[k]) throw new Error(`${what}: ${k} differs (host ${JSON.stringify(x[k])}, guest ${JSON.stringify(y[k])})`);
    }
    return x;
  };
  try {
    await step('a browser with no co-op (no Steam, no tabs lobby) offers no Play together', async () => {
      const p = await ctx.newPage();
      await p.goto(`${base}/?noPatrols&play=${id}&skipIntro`);
      await until('the game at rest', () => p.evaluate(() => window.__engine && window.__engine.isAtRest()));
      await p.waitForTimeout(1500);   // the served-copy check has had its time
      await p.evaluate(() => document.querySelector('[data-hud-menu]')?.click());
      await until('the menu open', () => p.evaluate(() => !!document.querySelector('[data-hud-menu-panel]')), 5000);
      if (await p.evaluate(() => !!document.querySelector('[data-coop-start]'))) throw new Error('Play together shown with nothing to play it over');
      await p.close();
    });
    // the host tab: a lobby of one, then Tilly from her card's Play, alone (no co-op session)
    const host = await open('host&name=Ann');
    await host.goto(`${base}/?noPatrols&lobby=host&name=Ann&room=${room}&play=${id}&skipIntro`);
    await step('the host plays alone: a game with no co-op session', async () => {
      await until('the game at rest', async () => { const s = await shown(host); return s && s.atRest; });
      if (await host.evaluate(() => !!window.__coop)) throw new Error('a solo game should have no co-op session');
      const l = await lob(host);
      if (!l || l.role !== 'host' || l.game) throw new Error(`the tab's lobby should be the host's, with no game (${JSON.stringify(l)})`);
    });
    await step(`a few steps alone (${SOLO.map((s) => s.join(' ')).join(', ')})`, async () => {
      for (const [obj, verb] of SOLO) {
        await until(`${obj} clickable`, () => host.evaluate(([o, v]) => window.__playerClick(o, v), [obj, verb]));
        await host.waitForTimeout(300);
        // at rest as the engine counts it (isAtRest ignores a plain timer, the kettle due a minute in) and not walking
        await until(`${obj} ${verb} at rest`, async () => host.evaluate(() => window.__engine.isAtRest() && !(window.__uiBusy && window.__uiBusy())));
      }
      const s = await shown(host);
      if (!s.items.includes('yoyo') || !s.items.includes('magnet')) throw new Error(`expected the yo-yo and the magnet, have ${s.items}`);
    });
    await step('the solo game has no timed work left (Tilly\'s kettle is due a minute in)', () => until('no timed work',
      () => host.evaluate(() => !window.__engine.isBusy({ lines: false })), 90000));
    const before = await shown(host);
    await step('☰ offers Play together, and it opens the game to friends as it is', async () => {
      await host.evaluate(() => document.querySelector('[data-hud-menu]')?.click());
      await until('the Play together button', () => host.evaluate(() => !!document.querySelector('[data-coop-start]')), 5000);
      await host.evaluate(() => document.querySelector('[data-coop-start]').click());
      await until('the host hosting', async () => { const s = await shown(host); return s && s.joined && s.players === 1; });
      const after = await shown(host);
      for (const k of ['view', 'items', 'score']) if (after[k] !== before[k]) throw new Error(`the game changed on switching: ${k} ${before[k]} → ${after[k]}`);
      if (after.gate !== 'off') throw new Error(`the host's game should keep playing (gate ${after.gate})`);
      const l = await lob(host);
      if (!l.game || l.game.adventure !== id || !l.inGame) throw new Error(`the lobby should name the game on (${JSON.stringify(l)})`);
      if (await host.evaluate(() => !!document.querySelector('[data-coop-start]'))) throw new Error('Play together should be gone once hosting');
    });
    const guest = await open('join&name=Bo');
    await step('the friend joins the lobby and is taken straight into the game, late (no opening)', async () => {
      await until('the guest in the game', async () => { const s = await shown(guest); return s && s.joined && s.gate === 'late'; });
      await until('two players on each screen', async () => (await shown(host)).players === 2 && (await shown(guest)).players === 2);
    });
    await step('both screens match: room, hero spot, items, score, fingerprint', async () => {
      const s = await same(host, guest, 'on joining');
      if (!s.items.includes('magnet')) throw new Error('the friend should see the items played alone');
      if (shots) await Promise.all([host.screenshot({ path: path.join(shots, 'host-joined.png') }), guest.screenshot({ path: path.join(shots, 'guest-joined.png') })]);
    });
    await step(`a few steps together (${TOGETHER.map((s) => s.join(' ')).join(', ')})`, async () => {
      for (const [a, b, c] of TOGETHER) {
        const n = (await shown(host)).seq;
        if (a === 'combine') await host.evaluate(([x, y]) => window.__coop.combine(x, y), [b, c]);
        else await host.evaluate(([o, v, it]) => window.__coop.click(o, v, it), [a, b, c]);
        await until(`${a} ${b} played`, async () => (await shown(host)).seq > n);
        await same(host, guest, `after ${a} ${b}`);
      }
      const s = await shown(host);
      if (!s.items.includes('little_key')) throw new Error(`the key should be fished out together, have ${s.items}`);
    });
    await step('the guest never had to take the host\'s state', async () => {
      // the welcome is the one state it takes (joining); any other was a drift
      const heals = await guest.evaluate(() => window.__coop.state().heals.filter((h) => h.why).map((h) => `${h.why}: ${h.healed.join('; ')}`));
      if (heals.length) throw new Error(`the guest took the host's state ${heals.length} more time(s):\n      ${heals.join('\n      ')}`);
    });
    await step('End co-op: the friend is back in the lobby, the host plays on alone', async () => {
      await host.evaluate(() => document.querySelector('[data-coop-leave]').click());
      await until('the guest out of the game', async () => { const l = await lob(guest); return l && !l.inGame && !l.game; });
      await until('the host alone', async () => { const s = await shown(host); const l = await lob(host); return s && !s.joined && l && !l.game && !l.inGame; });
      const s = await shown(host);
      if (!s.items.includes('little_key')) throw new Error('the host\'s game should go on as it was');
      await host.evaluate(() => document.querySelector('[data-hud-menu]')?.click());
      await until('Play together offered again', () => host.evaluate(() => !!document.querySelector('[data-coop-start]')), 5000);
    });
    await step('Play together again: the friend in the lobby is taken into the game again, matching', async () => {
      await until('settled', () => host.evaluate(() => window.__engine.isAtRest() && !(window.__uiBusy && window.__uiBusy())));
      await host.evaluate(() => document.querySelector('[data-coop-start]').click());
      await until('both in the game', async () => { const [h, g] = [await shown(host), await shown(guest)]; return h && g && h.players === 2 && g.players === 2 && g.joined; });
      await same(host, guest, 'on joining again');
    });
    await step('the host leaves the game (Back to the lobby): both are back in the lobby, no game on', async () => {
      await host.evaluate(() => document.querySelector('[data-hud-menu]')?.click());
      await until('the exit button', () => host.evaluate(() => [...document.querySelectorAll('button')].some((b) => b.textContent.trim() === 'Back to the lobby')), 5000);
      await host.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Back to the lobby').click());
      await until('both in the lobby', async () => { const [h, g] = [await lob(host), await lob(guest)]; return h && g && !h.inGame && !g.inGame && !h.game && !g.game && h.seats === 2 && g.seats === 2; });
    });
    if (errors.length) { ok = false; console.log(`  FAIL page errors:\n    ${errors.join('\n    ')}`); }
  } catch { ok = false; } finally {
    await browser.close();
  }
  console.log(ok ? 'midgame-join: PASS' : 'midgame-join: FAIL');
  process.exit(ok ? 0 : 1);
})();
