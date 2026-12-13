#!/usr/bin/env node
// The co-op lobby in two browser tabs (?lobby=host|join&room=…, the loopback transport): the guest joins the host's
// lobby, suggests an adventure, the host chooses it and begins; both tabs open the same game with a co-op session;
// the host leaves the game and both are back in the lobby; the host begins again, the guest leaves the game and
// rejoins it; finally the guest leaves the lobby and the host sees the seat empty. Reads window.__lobby (tabs mode
// only) and window.__coop.
//
//   node tools/playthrough/lobby.cjs <scenario-id> [--base http://localhost:5173]
//
// Needs the dev server (cd client && npm run dev). Exits 1 on the first step that doesn't happen.
const { chromium } = require('playwright');
const { parseArgs } = require('./common.cjs');

const { pos, base } = parseArgs(process.argv.slice(2), 'usage: node tools/playthrough/lobby.cjs <scenario-id> [--base url]', {});
const id = pos[0];

async function until(what, fn, ms = 20000) {
  const end = Date.now() + ms;
  for (;;) {
    let v; try { v = await fn(); } catch { v = null; }
    if (v) return v;
    if (Date.now() > end) throw new Error(`timed out: ${what}`);
    await new Promise((r) => setTimeout(r, 200));
  }
}
const lob = (p) => p.evaluate(() => {
  const l = window.__lobby; if (!l) return null;
  return { role: l.view.role, seats: l.view.seats.map((s) => s.name), pick: l.view.pick, suggestions: l.view.suggestions,
    gameOn: l.view.gameOn, inGame: l.inGame, status: l.view.status, game: l.state && l.state.game };
});
const call = (p, fn, arg) => p.evaluate(([f, a]) => window.__lobby.view[f](a), [fn, arg]);
const coop = (p) => p.evaluate(() => (window.__coop ? window.__coop.state() : null));

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const room = `l${Date.now().toString(36)}`;
  const errors = [];
  const open = async (q) => {
    const p = await ctx.newPage();
    p.on('pageerror', (e) => errors.push(`${q}: ${e.message}`));
    await p.goto(`${base}/?noPatrols&framed&lobby=${q}&room=${room}`);
    return p;
  };
  let ok = true;
  const step = async (name, fn) => {
    try { await fn(); console.log(`  ok  ${name}`); } catch (e) { ok = false; console.log(`  FAIL ${name}: ${e.message}`); throw e; }
  };
  try {
    const host = await open('host&name=Ann');
    const guest = await open('join&name=Bo');
    await step('the guest takes a seat in the host lobby', () => until('two seats', async () => {
      const [h, g] = [await lob(host), await lob(guest)];
      return h && g && h.seats.length === 2 && g.seats.length === 2 && g.role === 'guest' && h.role === 'host';
    }));
    await step('the guest suggests an adventure and the host sees it', async () => {
      await call(guest, 'onSuggest', id);
      await until('suggestion', async () => (await lob(host)).suggestions.some((s) => s.scenario === id));
    });
    await step('the host chooses it and the guest sees the pick', async () => {
      await call(host, 'onChoose', id);
      await until('pick', async () => (await lob(guest)).pick === id);
    });
    await step('the seat bars show both players', async () => {
      for (const p of [host, guest]) await until('two seats drawn', () => p.evaluate(() => document.querySelectorAll('[data-lobby-seats] [data-seat]:not([data-seat-empty])').length === 2));
    });
    await step('Begin (the button) opens the game in both tabs, joined', async () => {
      await host.click('[data-lobby-begin]');
      await until('both in game', async () => {
        const [a, b] = [await coop(host), await coop(guest)];
        return a && b && a.joined && b.joined && a.players === 2 && b.players === 2;
      }, 30000);
    });
    await step('nothing was skipped: both started together and both play the whole opening', async () => {
      const [a, b] = [await coop(host), await coop(guest)];
      if (a.gate !== 'open' || b.gate !== 'open') throw new Error(`gates ${a.gate} / ${b.gate}: someone joined late or skipped the opening`);
      if (!a.started || !b.started) throw new Error('not started on both');
      // the wake-up's black hold shows on both screens, then the opening finishes on both
      await until('the opening on both', async () => (await coop(host)).opening || (await host.evaluate(() => window.__wakeBlack)), 5000).catch(() => {});
      await until('the opening ends on both', async () => !(await coop(host)).opening && !(await coop(guest)).opening, 60000);
    });
    await step('a friend who joins during the game is taken straight into it', async () => {
      const late = await open('join&name=Cy');
      await until('three in game', async () => {
        const [a, c] = [await coop(host), await coop(late)];
        return a && c && c.joined && a.players === 3 && c.players === 3 && a.hash === c.hash;
      }, 30000);
      if ((await coop(late)).gate !== 'late') throw new Error('the late friend should skip the opening');
      await late.close();
      await until('back to two', async () => (await coop(host))?.players === 2 && (await lob(host)).seats.length === 2, 30000);
    });
    await step('the host leaves the game: both back in the lobby', async () => {
      await host.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Back to the lobby')?.click());
      await until('both in lobby', async () => {
        const [h, g] = [await lob(host), await lob(guest)];
        return h && g && !h.inGame && !g.inGame && !h.game && !g.game && g.seats.length === 2;
      });
      // both on the lobby page (the cards and seats), not the main menu's doors
      for (const p of [host, guest]) await until('the lobby page', () => p.evaluate(() => !!document.querySelector('[data-menu-page="community"]')), 5000);
    });
    await step('begin again; the guest leaves the game and rejoins it', async () => {
      await guest.evaluate(() => { delete window.__coop; });
      await call(host, 'onBegin');
      await until('guest in game', async () => (await lob(guest))?.inGame && await coop(guest), 30000);
      await guest.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Back to the lobby')?.click());
      await until('guest offered rejoin', async () => { const g = await lob(guest); return g && !g.inGame && g.gameOn; });
      await guest.evaluate(() => { delete window.__coop; });
      await guest.click('[data-lobby-rejoin]');
      await until('guest back in game', async () => { const c = await coop(guest); return (await lob(guest))?.inGame && c && c.joined && c.players === 2; }, 30000);
    });
    await step('the guest leaves the lobby: the host sees one seat', async () => {
      await guest.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Back to the lobby')?.click());
      await until('guest in lobby', async () => !(await lob(guest)).inGame);
      await call(guest, 'onLeave');
      await until('one seat', async () => (await lob(host)).seats.length === 1);
    });
  } catch { /* reported */ }
  if (errors.length) { ok = false; console.log('page errors:\n  ' + errors.join('\n  ')); }
  await browser.close();
  console.log(ok ? 'lobby: all steps passed' : 'lobby: FAILED');
  process.exit(ok ? 0 : 1);
})();
