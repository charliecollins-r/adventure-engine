#!/usr/bin/env node
// A Workshop adventure in a co-op lobby (docs/STEAM.md milestone 8), in two browser tabs (?lobby=host|join&room=…).
// Each tab gets a stand-in for the desktop app's Workshop bridge (window.adventureSteam's workshop functions): the
// host has two items installed; the guest has neither. Item 4242 is a good adventure (a copy of <adventure-id> served
// as ws-4242, as the app serves a Workshop folder); item 5151's copy, on the guest's side, is refused by the app's
// folder check. The steps:
//   1. the guest takes a seat; the host's grid shows its Workshop adventures with friends in;
//   2. the host chooses ws-4242: the guest's app is asked for that item only, shows "getting it from the Workshop" with
//      its progress, the host's seat bar shows the guest getting it, and Begin waits;
//   3. once the guest has it at the host's version, the seat says Ready and Begin opens the game in both tabs;
//   4. back in the lobby, the host chooses ws-5151: the guest's copy can't be played, the guest's dock says why, the
//      host's seat and dock say the guest can't play it, and Begin stays off (an honest message, never a hang).
//   5. the Workshop preview (no bridge, the dev server): the host chooses the stand-in item (the Tinker from its real
//      folder), the guest's tab gets it through the same preview, and Begin opens it in both (--no-preview skips it).
// LOBBY_SHOTS=<dir> saves screenshots of each state.
//
//   node tools/playthrough/lobby-workshop.cjs [adventure-id] [--base http://localhost:5173]
//
// Needs the dev server (cd client && npm run dev). Exits 1 on the first step that doesn't happen.
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const { parseArgs, harnessTag } = require('./common.cjs');

const { pos, base } = parseArgs(process.argv.slice(2).filter((a) => a !== '--no-preview'), 'usage: node tools/playthrough/lobby-workshop.cjs [adventure-id] [--base url] [--no-preview]', {});
const source = pos[0] || 'halfmoon-ledge';
const shots = process.env.LOBBY_SHOTS || null;
if (shots) fs.mkdirSync(shots, { recursive: true });
const UPDATED = 1765000000;
// a builder's title is hostile (docs/STEAM.md → Untrusted builders): it must show as text in both tabs, never run
const BROKEN = 'A Broken Upload <img src=x onerror="window.__pwned=1;alert(1)">';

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
  return { role: l.view.role, seats: l.view.seats, pick: l.view.pick, pickReady: l.view.pickReady, myHave: l.view.myHave || null, inGame: l.inGame };
});
const call = (p, fn, arg) => p.evaluate(([f, a]) => window.__lobby.view[f](a), [fn, arg]);
const coop = (p) => p.evaluate(() => (window.__coop ? window.__coop.state() : null));
const shot = async (p, name) => { if (shots) await p.screenshot({ path: path.join(shots, name) }); };

/** The stand-in Workshop bridge, installed before the page loads. `items` is what this tab has at first. */
function fakeBridge({ installed, catalog }) {
  const asked = [];
  const have = new Map(installed.map((x) => [x.item, { ...x, state: 'installed' }]));
  window.__wsAsked = asked;
  window.adventureSteam = {
    available: async () => ({ ok: false, reason: 'a stand-in bridge (no Steam)' }),
    onJoinRequest: () => () => {}, onMessage: () => () => {}, onMembers: () => () => {},
    workshopList: async () => ({ ok: true, items: [...have.values()].map(({ item, state, title, progress, updated, reason }) => ({ item, id: `ws-${item}`, state, ...(title ? { title } : {}), ...(progress !== undefined ? { progress } : {}), ...(updated ? { updated } : {}), ...(reason ? { reason } : {}) })) }),
    workshopUnsubscribe: async () => false,
    workshopOpen: async () => false,
    workshopFetch: async (item) => {
      asked.push(item);
      const c = catalog[item];
      if (!c) return { ok: false, reason: 'not-named' };
      let it = have.get(item);
      if (!it) { it = { item, state: 'queued', started: Date.now(), title: c.title }; have.set(item, it); }
      if (c.refused) { it.state = 'invalid'; it.reason = c.refused; delete it.progress; }
      else if (it.state !== 'installed') {
        const p = (Date.now() - it.started) / c.ms;
        if (p >= 1) { it.state = 'installed'; it.updated = c.updated; delete it.progress; } else if (p > 0.15) { it.state = 'downloading'; it.progress = Math.round(p * 100) / 100; }
      }
      const { item: i, state, title, progress, updated, reason } = it;
      return { ok: true, item: { item: i, id: `ws-${i}`, state, ...(title ? { title } : {}), ...(progress !== undefined ? { progress } : {}), ...(updated ? { updated } : {}), ...(reason ? { reason } : {}) } };
    },
  };
}

(async () => {
  const browser = harnessTag(await chromium.launch(), 'lobby-workshop');
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const room = `w${Date.now().toString(36)}`;
  // the Workshop copies, served as the app serves a checked folder: metadata.id pinned to ws-<item>
  const original = await (await fetch(`${base}/adventures/${source}/adventure.json`)).json();
  const copy = (id, title) => JSON.stringify({ ...original, metadata: { ...original.metadata, id, title, showcase: undefined, highlight: undefined } });
  await ctx.route(/\/adventures\/ws-(4242|5151)\/(.*)$/, async (route) => {
    const m = /\/adventures\/ws-(4242|5151)\/([^?#]*)/.exec(route.request().url());
    if (m[2] === 'adventure.json') return route.fulfill({ contentType: 'application/json', body: copy(`ws-${m[1]}`, m[1] === '4242' ? 'The Workshop Lighthouse' : BROKEN) });
    return route.continue({ url: `${base}/adventures/${source}/${m[2]}` });
  });
  const errors = [];
  const open = async (q, bridge) => {
    const p = await ctx.newPage();
    await p.addInitScript(fakeBridge, bridge);
    p.on('pageerror', (e) => errors.push(`${q}: ${e.message}`));
    p.on('dialog', (d) => { errors.push(`${q}: a dialog opened (${d.message()})`); d.dismiss().catch(() => {}); });
    await p.goto(`${base}/?noPatrols&framed&lobby=${q}&room=${room}`);
    return p;
  };
  let ok = true;
  const step = async (name, fn) => {
    try { await fn(); console.log(`  ok  ${name}`); } catch (e) { ok = false; console.log(`  FAIL ${name}: ${e.message}`); throw e; }
  };
  try {
    const host = await open('host&name=Ann', { installed: [{ item: '4242', title: 'The Workshop Lighthouse', updated: UPDATED }, { item: '5151', title: BROKEN, updated: UPDATED }], catalog: {} });
    const guest = await open('join&name=Bo', { installed: [], catalog: { 4242: { title: 'The Workshop Lighthouse', ms: 4000, updated: UPDATED }, 5151: { title: BROKEN, refused: 'it holds a script or program (evil.js); an adventure is data only' } } });
    await step('the guest takes a seat in the host lobby', () => until('two seats', async () => {
      const [h, g] = [await lob(host), await lob(guest)];
      return h && g && h.seats.length === 2 && g.seats.length === 2 && g.role === 'guest';
    }));
    await step('with friends in, the host’s grid shows its Workshop adventures', () => until('the Workshop card', () => host.evaluate(() => !!document.querySelector('[data-adventure-card="ws-4242"]')), 15000));
    await step('the host chooses the Workshop adventure: the guest’s app is asked for it and shows its progress', async () => {
      await call(host, 'onChoose', 'ws-4242');
      await until('guest sees the pick', async () => (await lob(guest)).pick === 'ws-4242');
      await until('getting it, with a progress', async () => {
        const g = await lob(guest);
        return g.myHave && g.myHave.state === 'getting' && typeof g.myHave.progress === 'number'
          && await guest.evaluate(() => /getting it from the Workshop \(\d+%\)/.test(document.querySelector('[data-lobby-have="getting"]')?.textContent || ''));
      }, 10000);
      const asked = await guest.evaluate(() => [...new Set(window.__wsAsked)]);
      if (JSON.stringify(asked) !== '["4242"]') throw new Error(`the guest's app was asked for ${JSON.stringify(asked)}`);
    });
    await step('the host sees the guest getting it, and Begin waits', async () => {
      await until('the seat says Getting', () => host.evaluate(() => document.querySelector('[data-seat="1"]')?.getAttribute('data-seat-have') === 'getting'), 8000);
      await shot(host, 'workshop-host-waiting.png');
      await shot(guest, 'workshop-guest-getting.png');
      if (!(await host.evaluate(() => document.querySelector('[data-lobby-begin]')?.disabled))) throw new Error('Begin should wait for the guest');
      if ((await lob(host)).pickReady !== false) throw new Error('pickReady should be false');
    });
    await step('once the guest has it at the host’s version, the seat says Ready and Begin opens', async () => {
      await until('ready on the guest', async () => (await lob(guest)).myHave?.state === 'ready', 15000);
      await until('Ready on the host’s seat bar', () => host.evaluate(() => document.querySelector('[data-seat="1"]')?.getAttribute('data-seat-have') === 'ready' && !document.querySelector('[data-lobby-begin]')?.disabled), 8000);
      await shot(host, 'workshop-host-ready.png');
    });
    await step('Begin opens the Workshop adventure in both tabs, joined', async () => {
      await host.click('[data-lobby-begin]');
      await until('both in game', async () => {
        const [a, b] = [await coop(host), await coop(guest)];
        return a && b && a.joined && b.joined && a.players === 2 && b.players === 2;
      }, 30000);
      const ids = await Promise.all([host, guest].map((p) => p.evaluate(() => window.__lobby.state?.game?.adventure)));
      if (ids.some((x) => x !== 'ws-4242')) throw new Error(`games ${ids}`);
      await host.waitForTimeout(2500);
      await shot(guest, 'workshop-guest-in-game.png');
    });
    await step('the host leaves the game: both back in the lobby', async () => {
      await host.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Back to the lobby')?.click());
      await until('back in the lobby', async () => !(await lob(host)).inGame && !(await lob(guest)).inGame, 20000);
    });
    await step('a pick the guest can’t play: the guest says why, the host’s seat and dock say so, and Begin stays off', async () => {
      await call(host, 'onChoose', 'ws-5151');
      await until('failed on the guest', async () => (await lob(guest)).myHave?.state === 'failed', 10000);
      await until('the guest’s dock says why', () => guest.evaluate(() => /can’t play .*A Broken Upload.*can’t be played .*script/.test(document.querySelector('[data-lobby-have="failed"]')?.textContent || '')), 8000);
      await until('the host’s seat and dock', () => host.evaluate(() => document.querySelector('[data-seat="1"]')?.getAttribute('data-seat-have') === 'failed'
        && document.querySelector('[data-lobby-pick-wait="failed"]') && document.querySelector('[data-lobby-begin]')?.disabled), 8000);
      await shot(host, 'workshop-host-cant.png');
      await shot(guest, 'workshop-guest-cant.png');
      const asked = await guest.evaluate(() => [...new Set(window.__wsAsked)]);
      if (JSON.stringify(asked) !== '["4242","5151"]') throw new Error(`the guest's app was asked for ${JSON.stringify(asked)}`);
    });
    await step('the hostile title showed as text and ran nothing', async () => {
      for (const [p, who] of [[host, 'host'], [guest, 'guest']]) {
        const r = await p.evaluate(() => ({ pwned: !!window.__pwned, imgs: document.querySelectorAll('img[src="x"]').length, text: document.body.textContent.includes('<img src=x') }));
        if (r.pwned || r.imgs) throw new Error(`${who}: ${JSON.stringify(r)}`);
      }
      if (!(await guest.evaluate(() => document.body.textContent.includes('A Broken Upload <img src=x')))) throw new Error('the guest never showed the title as text');
    });
    if (!process.argv.includes('--no-preview')) {
      // the Workshop preview (client/src/workshopPreview.ts): two tabs with no bridge on the dev server; the host has
      // the stand-in item subscribed (the Tinker, played from its real folder) and chooses it; the guest's tab gets it
      // through the same preview and both play it as ws-9000000001
      const pctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
      const proom = `p${Date.now().toString(36)}`;
      const popen = async (q) => {
        const p = await pctx.newPage();
        await p.addInitScript(() => { try { localStorage.setItem('ae.workshopPreview', JSON.stringify({ subscribed: 1 })); } catch { /* none */ } });
        p.on('pageerror', (e) => errors.push(`preview ${q}: ${e.message}`));
        p.on('dialog', (d) => { errors.push(`preview ${q}: a dialog opened (${d.message()})`); d.dismiss().catch(() => {}); });
        await p.goto(`${base}/?noPatrols&framed&lobby=${q}&room=${proom}`);
        return p;
      };
      const ph = await popen('host&name=Ann');
      const pg = await popen('join&name=Bo');
      await step('preview: the guest takes a seat; the host’s row shows the Tinker as a Workshop card', async () => {
        await until('two seats', async () => { const [h, g] = [await lob(ph), await lob(pg)]; return h && g && h.seats.length === 2 && g.seats.length === 2; });
        await until('the Workshop card', () => ph.evaluate(() => !!document.querySelector('[data-adventure-card="ws-9000000001"] [data-card-workshop]')), 20000);
      });
      await step('preview: the host chooses it, the guest has it, Begin opens it in both tabs', async () => {
        await call(ph, 'onChoose', 'ws-9000000001');
        await until('ready on the guest', async () => (await lob(pg)).myHave?.state === 'ready', 30000);
        await until('Begin on', () => ph.evaluate(() => !document.querySelector('[data-lobby-begin]')?.disabled), 10000);
        await ph.click('[data-lobby-begin]');
        await until('both in game', async () => {
          const [a, b] = [await coop(ph), await coop(pg)];
          return a && b && a.joined && b.joined && a.players === 2 && b.players === 2;
        }, 40000);
        const ids = await Promise.all([ph, pg].map((p) => p.evaluate(() => window.__lobby.state?.game?.adventure)));
        if (ids.some((x) => x !== 'ws-9000000001')) throw new Error(`games ${ids}`);
        await ph.waitForTimeout(2500);
        await shot(pg, 'workshop-preview-guest-in-game.png');
      });
    }
    await step('no page errors', () => { if (errors.length) throw new Error(errors.join('; ')); });
  } catch { ok = false; }
  await browser.close();
  console.log(ok ? 'lobby-workshop: all good' : 'lobby-workshop: FAILED');
  process.exit(ok ? 0 : 1);
})();
