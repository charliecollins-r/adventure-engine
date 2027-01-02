#!/usr/bin/env node
// The co-op lobby in two browser tabs (?lobby=host|join&room=…, the loopback transport): the guest joins the host's
// lobby, suggests an adventure, the host chooses it and begins; both tabs open the same game with a co-op session;
// the host leaves the game and both are back in the lobby; the host begins again, the guest leaves the game and
// rejoins it; finally the guest leaves the lobby and the host sees the seat empty. On the way: the host's mode picker
// (the guest sees the choice, the started game gets it), the lobby chat both ways, and the in-game chat (T, type,
// Enter: the other tab sees it; no key typed into it reaches the game), and the guest's cursor set (the Supporter
// Pack's, ?cursorDemo=owned standing in for Steam) drawn on the host's screen while the host, who doesn't own it, wears
// the default. Reads window.__lobby (tabs mode only) and window.__coop. LOBBY_SHOTS=<dir> saves a screenshot of that.
//
//   node tools/playthrough/lobby.cjs <adventure-id> [--base http://localhost:5173]
//
// Needs the dev server (cd client && npm run dev). Exits 1 on the first step that doesn't happen.
const { chromium } = require('playwright');
const { parseArgs, harnessTag } = require('./common.cjs');

const { pos, base } = parseArgs(process.argv.slice(2), 'usage: node tools/playthrough/lobby.cjs <adventure-id> [--base url]', {});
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
    gameOn: l.view.gameOn, inGame: l.inGame, status: l.view.status, game: l.state && l.state.game,
    mode: l.view.mode, lastMode: l.lastMode, chat: l.chat };
});
const call = (p, fn, arg) => p.evaluate(([f, a]) => window.__lobby.view[f](a), [fn, arg]);
const coop = (p) => p.evaluate(() => (window.__coop ? window.__coop.state() : null));

(async () => {
  const browser = harnessTag(await chromium.launch(), 'lobby');
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const room = `l${Date.now().toString(36)}`;
  // the tabs share one localStorage: both have chosen Moonsilver, but only the guest's tab owns it (?cursorDemo=owned)
  await ctx.addInitScript(() => { try { localStorage.setItem('ae.cursorSet', 'moonsilver'); } catch { /* none */ } });
  const errors = [];
  const open = async (q, r = room) => {
    const p = await ctx.newPage();
    p.on('pageerror', (e) => errors.push(`${q}: ${e.message}`));
    await p.goto(`${base}/?noPatrols&framed&lobby=${q}&room=${r}`);
    return p;
  };
  let ok = true;
  const step = async (name, fn) => {
    try { await fn(); console.log(`  ok  ${name}`); } catch (e) { ok = false; console.log(`  FAIL ${name}: ${e.message}`); throw e; }
  };
  try {
    const host = await open('host&name=Ann');
    const guest = await open('join&name=Bo&cursorDemo=owned');
    await step('the guest takes a seat in the host lobby', () => until('two seats', async () => {
      const [h, g] = [await lob(host), await lob(guest)];
      return h && g && h.seats.length === 2 && g.seats.length === 2 && g.role === 'guest' && h.role === 'host';
    }));
    await step('the guest suggests an adventure and the host sees it', async () => {
      await call(guest, 'onSuggest', id);
      await until('suggestion', async () => (await lob(host)).suggestions.some((s) => s.adventure === id));
    });
    await step('the host chooses it and the guest sees the pick', async () => {
      await call(host, 'onChoose', id);
      await until('pick', async () => (await lob(guest)).pick === id);
    });
    await step('the seat bars show both players', async () => {
      for (const p of [host, guest]) await until('two seats drawn', () => p.evaluate(() => document.querySelectorAll('[data-lobby-seats] [data-seat]:not([data-seat-empty])').length === 2));
    });
    await step('the host picks "Everyone drives" and the guest sees it (read only)', async () => {
      if ((await lob(host)).mode !== 'driver' || (await lob(guest)).mode !== 'driver') throw new Error('the mode should start as one driver');
      if (await guest.$('[data-lobby-mode-option]')) throw new Error('a guest should not get the mode buttons');
      await host.click('[data-lobby-mode-option="free"]');
      await until('guest sees free', async () => (await lob(guest)).mode === 'free'
        && await guest.evaluate(() => document.querySelector('[data-lobby-mode]')?.getAttribute('data-lobby-mode') === 'free'));
    });
    const sayIn = async (p, text) => { await p.fill('[data-lobby-chat-input]', text); await p.press('[data-lobby-chat-input]', 'Enter'); };
    const chatShows = (p, sel, text) => p.evaluate(([s, t]) => [...document.querySelectorAll(s)].some((e) => e.textContent.includes(t)), [sel, text]);
    await step('lobby chat: host to guest and guest to host, on both screens', async () => {
      await sayIn(host, 'Hello from Ann');
      for (const p of [host, guest]) await until('host line', () => chatShows(p, '[data-lobby-chat-line="0"]', 'Hello from Ann'), 5000);
      await sayIn(guest, '<b>hi</b> from Bo');
      for (const p of [host, guest]) await until('guest line', () => chatShows(p, '[data-lobby-chat-line="1"]', '<b>hi</b> from Bo'), 5000);
      // plain text, never HTML
      if (await host.evaluate(() => !!document.querySelector('[data-lobby-chat] b b, [data-lobby-chat-line] span b'))) throw new Error('chat text was rendered as HTML');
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
    await step('the started game was given the lobby\'s mode', async () => {
      for (const p of [host, guest]) if ((await lob(p)).lastMode !== 'free') throw new Error(`lastMode ${(await lob(p)).lastMode}`);
    });
    await step('in-game chat: T opens it, typing never reaches the game, Enter sends and closes it; the other tab sees it fade in', async () => {
      // a later window listener counts any key that gets past the chat while it has the focus
      await guest.evaluate(() => { window.__keyLeak = 0; window.addEventListener('keydown', (e) => { if (document.activeElement?.matches?.('[data-chat-input]')) window.__keyLeak++; }, true); });
      const before = await coop(guest);
      await guest.mouse.move(5, 5);
      await guest.keyboard.press('t');
      await until('the chat input', () => guest.evaluate(() => document.activeElement?.matches?.('[data-chat-input]')), 3000);
      await guest.keyboard.type('jump in fast');   // J (journal), F (full screen) and Space (skip, reveal) among them
      await guest.keyboard.press('Space');
      const typed = await guest.evaluate(() => document.querySelector('[data-chat-input]').value);
      if (typed !== 'jump in fast ') throw new Error(`the input holds ${JSON.stringify(typed)}`);
      if (await guest.evaluate(() => window.__keyLeak)) throw new Error(`${await guest.evaluate(() => window.__keyLeak)} keys reached the game while typing`);
      const mid = await coop(guest);
      if (mid.seq !== before.seq || mid.hash !== before.hash) throw new Error('the game moved while typing');
      await guest.keyboard.press('Enter');
      await until('host sees the line', () => chatShows(host, '[data-chat-line="1"]', 'jump in fast'), 5000);
      // a fresh line on a closed chat fades: it never takes clicks
      if (!(await host.evaluate(() => { const l = document.querySelector('[data-chat-line="1"]'); return l && getComputedStyle(l.closest('[data-chat-overlay]')).pointerEvents === 'none'; }))) throw new Error('the fading line should not take clicks');
      // a sent line closes the chat (back to the game); reopened, an empty Enter closes it too
      await until('closed after sending', () => guest.evaluate(() => !document.querySelector('[data-chat-input]')), 3000);
      await guest.keyboard.press('t');
      await until('open again', () => guest.evaluate(() => !!document.querySelector('[data-chat-input]')), 3000);
      await guest.keyboard.press('Enter');
      await until('closed', () => guest.evaluate(() => !document.querySelector('[data-chat-input]')), 3000);
      await until('the line fades away on the host', () => host.evaluate(() => !document.querySelector('[data-chat-line]')), 10000);
    });
    await step('the guest\'s cursor set (Supporter Pack) shows on the host\'s screen; the host, not owning it, wears the default', async () => {
      const box = await guest.evaluate(() => { const r = document.querySelector('[data-game-view], [data-adventure-view]')?.getBoundingClientRect() || document.body.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; });
      for (let i = 0; i < 6; i++) { await guest.mouse.move(box.x + i * 7, box.y + i * 3); await guest.waitForTimeout(90); }
      await until('the host draws the guest in Moonsilver', () => host.evaluate(() => !!document.querySelector('[data-coop-cursor="1"][data-coop-cursor-set="moonsilver"]')), 8000);
      for (let i = 0; i < 4; i++) { await host.mouse.move(300 + i * 9, 300); await host.waitForTimeout(90); }
      await until('the guest draws the host in the default set', () => guest.evaluate(() => !!document.querySelector('[data-coop-cursor="0"][data-coop-cursor-set="classic"]')), 8000);
      const half = await host.evaluate(() => getComputedStyle(document.querySelector('[data-coop-cursor="1"]')).opacity);
      if (Number(half) !== 0.5) throw new Error(`the other player's cursor should be at half strength (${half})`);
      if (process.env.LOBBY_SHOTS) {
        require('fs').mkdirSync(process.env.LOBBY_SHOTS, { recursive: true });
        await host.screenshot({ path: require('path').join(process.env.LOBBY_SHOTS, 'host-sees-guest-cursor.png') });
        await guest.screenshot({ path: require('path').join(process.env.LOBBY_SHOTS, 'guest.png') });
      }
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
      await host.click('[data-lobby-mode-option="driver"]');
      await until('guest sees driver', async () => (await lob(guest)).mode === 'driver');
      await call(host, 'onBegin');
      await until('driver mode given', async () => (await lob(host)).lastMode === 'driver', 10000);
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

    // invitations (a friend's Steam invite, played here by __lobby.inviteTo): whatever the player is in, they leave it
    // cleanly and take a seat in the friend's lobby; a card asks first when something would be left behind
    const room2 = `${room}b`, room3 = `${room}c`, room4 = `${room}d`;
    const invite = (p, r, name) => p.evaluate(([r, n]) => window.__lobby.inviteTo(r, n), [r, name]);
    const card = (p) => p.evaluate(() => !!document.querySelector('[data-invite-card]'));
    const seatsIn = async (p, n) => { const l = await lob(p); return l && l.seats.length === n; };
    const dee = await open('host&name=Dee', room2);
    await until('Dee hosting', () => seatsIn(dee, 1));
    await step('invited while alone on the lobby page: straight in, no question', async () => {
      await invite(guest, room2, 'Bo');
      await until('Bo in Dee\'s lobby', async () => await seatsIn(dee, 2) && (await lob(guest)).role === 'guest');
      if (await card(guest)) throw new Error('a card asked when nothing was left behind');
    });
    await step('invited mid-game: a card asks; Stay keeps the game', async () => {
      if (!(await lob(host)).inGame) throw new Error('the host should still be in its game');
      await invite(host, room2, 'Ann');
      await until('the card', () => card(host), 5000);
      if ((await host.evaluate(() => window.__lobby.invite))?.leaving !== 'game') throw new Error('the card should say the game ends');
      await host.click('[data-invite-stay]');
      await until('card gone', async () => !(await card(host)), 5000);
      if (!(await lob(host)).inGame || !(await seatsIn(dee, 2))) throw new Error('Stay should leave everything as it was');
    });
    await step('invited mid-game: Join ends the game and seats them on the friend\'s lobby page', async () => {
      await invite(host, room2, 'Ann');
      await until('the card', () => card(host), 5000);
      await host.click('[data-invite-join]');
      await until('Ann in Dee\'s lobby', async () => await seatsIn(dee, 3) && (await lob(host)).role === 'guest' && !(await lob(host)).inGame, 15000);
      await until('on the lobby page', () => host.evaluate(() => !!document.querySelector('[data-menu-page="community"]') && !document.querySelector('[data-invite-card]')), 5000);
    });
    await step('invited while hosting friends: Join closes the lobby and the friend hears at once', async () => {
      const eve = await open('host&name=Eve', room3);
      const fay = await open('join&name=Fay', room3);
      await until('Fay with Eve', () => seatsIn(eve, 2));
      await invite(eve, room2, 'Eve');
      await until('the card', () => card(eve), 5000);
      if ((await eve.evaluate(() => window.__lobby.invite))?.leaving !== 'lobby') throw new Error('the card should say the lobby closes');
      const t0 = Date.now();
      await eve.click('[data-invite-join]');
      await until('Fay told', async () => /closed the lobby/.test((await lob(fay))?.status?.text ?? ''), 5000);
      if (Date.now() - t0 > 3000) throw new Error('Fay heard too late (the goodbye should be at once, not a 15 s timeout)');
      await until('Eve in Dee\'s lobby', async () => await seatsIn(dee, 4) && (await lob(eve)).role === 'guest', 15000);
      await fay.close();
      await eve.close();
      await until('Eve gone', () => seatsIn(dee, 3), 20000);
    });
    await step('invited while in another lobby: Join moves them, and the old host sees the seat free', async () => {
      const gil = await open('host&name=Gil', room4);
      await until('Gil hosting', () => seatsIn(gil, 1));
      await invite(guest, room4, 'Bo');
      await until('the card', () => card(guest), 5000);
      if ((await guest.evaluate(() => window.__lobby.invite))?.leaving !== 'their-lobby') throw new Error('the card should say they leave this lobby');
      await guest.click('[data-invite-join]');
      await until('Bo with Gil', async () => await seatsIn(gil, 2) && await seatsIn(dee, 2), 15000);
    });
  } catch { /* reported */ }
  if (errors.length) { ok = false; console.log('page errors:\n  ' + errors.join('\n  ')); }
  await browser.close();
  console.log(ok ? 'lobby: all steps passed' : 'lobby: FAILED');
  process.exit(ok ? 0 : 1);
})();
