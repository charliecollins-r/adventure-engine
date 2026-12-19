/**
 * steam.cjs's life: starting with and without Steam, every IPC call answering safely whatever Steam does, the
 * sender check on every channel, invite(), and shutdown.
 * Run: node test/steam-lifecycle.cjs   (plain Node, no Electron or Steam; exit 1 on a failure)
 */
const h = require('./steam-harness.cjs');
const { ME, HOST, GUEST2 } = h;
const t = h.makeCheck('steam-lifecycle');
const { check } = t;

const CHANNELS = ['steam:available', 'steam:host', 'steam:set-adventure', 'steam:invite', 'steam:join', 'steam:leave', 'steam:pending-join'];
const LOBBY = h.lobbyBig(7).toString();
const ARGS = { 'steam:host': [{}], 'steam:set-adventure': [null], 'steam:join': [LOBBY] };

/** Every channel answers without rejecting; answers { channel: value }. */
async function callAll(w) {
  const out = {};
  for (const c of CHANNELS) {
    const r = await h.settle(w.call(c, ...(ARGS[c] || [])));
    out[c] = r.ok ? r.value : { rejected: r.error && r.error.message };
  }
  return out;
}

const softFail = (o) => o['steam:available'].ok === false && typeof o['steam:available'].reason === 'string'
  && o['steam:host'].ok === false && o['steam:set-adventure'] === false && o['steam:invite'] === false
  && o['steam:join'].ok === false && o['steam:leave'] === undefined && o['steam:pending-join'] === null;

(async () => {
  // ---- 1. Lifecycle: no Steam ----
  {
    const w = h.world({ env: '0' });
    check(w.up === false && w.steam.up === false, 'ADVENTURE_STEAM=0: init answers false');
    check(w.appId === undefined, 'ADVENTURE_STEAM=0: steamworks.js is never initialised');
    check(w.intervals.size === 0, 'ADVENTURE_STEAM=0: no packet pump is started');
    const o = await callAll(w);
    check(softFail(o), `ADVENTURE_STEAM=0: every IPC call answers softly (${JSON.stringify(o)})`);
    check(/turned off/.test(o['steam:available'].reason), 'ADVENTURE_STEAM=0: the reason says Steam is turned off');
    w.send(HOST.toString(), 'hi', true);
    check(w.sent.length === 0, 'ADVENTURE_STEAM=0: a send goes nowhere and does not throw');
    w.steam.pageReset();
    w.steam.offer(LOBBY);
    check(await w.call('steam:pending-join') === LOBBY, 'an offer is still held (main.cjs offers only with Steam up)');
    w.steam.shutdown(); w.steam.shutdown();
    check(true, 'ADVENTURE_STEAM=0: shutdown twice is harmless');
  }
  {
    const w = h.world({ initThrows: true });
    check(w.up === false, 'steamworks.init throws (Steam not running): init answers false');
    check(w.intervals.size === 0, 'Steam not running: no packet pump');
    check(w.logs.some((l) => /unavailable/.test(l)), 'Steam not running: logged');
    const o = await callAll(w);
    check(softFail(o) && /not running/.test(o['steam:available'].reason), `Steam not running: every IPC call answers softly (${o['steam:available'].reason})`);
  }
  {
    const w = h.world({ overlayThrows: true });
    check(w.up === false && w.intervals.size === 0, 'the overlay hook throws: Steam off, no pump left running');
    check(softFail(await callAll(w)), 'the overlay hook throws: every IPC call answers softly');
  }
  {
    const w = h.world({ nameThrows: true });
    check(w.up === false && w.intervals.size === 0, 'the player name throws during init: Steam off, no pump left running');
  }
  {
    const w = h.world();
    check(w.up === true && w.appId === 480, 'init with Steam: app 480 (Spacewar)');
    check(w.intervals.size === 1 && [...w.intervals.values()][0].ms === 16, 'init with Steam: one packet pump at 16 ms');
    check([5, 6, 8].every((c) => typeof w.callbacks[c] === 'function'), 'init with Steam: lobby, session and join callbacks registered');
    const a = await w.call('steam:available');
    check(a.ok === true && a.id === ME.toString() && a.name === 'Me', `available() names the player (${JSON.stringify(a)})`);
    w.name = 'x'.repeat(500);
    check((await w.call('steam:available')).name.length === 64, 'available() cuts a long name to 64 characters');
    w.nameThrows = true;
    const b = await w.call('steam:available');
    check(b.ok === false && /not responding/.test(b.reason), 'available() when Steam stops answering: { ok: false }');
    w.nameThrows = false;
    w.steam.listen();
    check(true, 'listen() twice does not register a second handler (Electron would throw)');
  }

  // ---- shutdown ----
  {
    const w = h.world();
    await w.call('steam:host', {});
    const l = w.lobbies[0];
    w.steam.shutdown();
    check(w.intervals.size === 0, 'shutdown clears the packet pump');
    check(l.left === 1, 'shutdown leaves the lobby');
    check(await w.call('steam:invite') === false, 'after shutdown there is no lobby to invite to');
    w.steam.shutdown();
    check(l.left === 1, 'shutdown twice leaves once');
  }
  {
    const w = h.world();
    w.createSpec = { members: [ME], owner: ME, data: {}, leaveThrows: true };
    await w.call('steam:host', {});
    let threw = false;
    try { w.steam.shutdown(); } catch { threw = true; }
    check(!threw && w.intervals.size === 0, 'shutdown when Steam throws on leave: no throw, pump cleared');
  }

  // ---- every handler answers, whatever Steam throws ----
  {
    const w = h.world({ create: () => { throw new Error('sync throw'); } });
    const r = await h.settle(w.call('steam:host', {}));
    check(r.ok && r.value.ok === false, `createLobby throwing synchronously: { ok: false } (${JSON.stringify(r.value)})`);
    w.selfThrows = true;
    const o = await callAll(w);
    check(Object.values(o).every((v) => !(v && v.rejected)), `with Steam's user calls throwing, no IPC call rejects (${JSON.stringify(o)})`);
    w.send(HOST.toString(), 'x', true);
    check(true, 'with Steam throwing, a send does not throw');
  }

  // ---- 7. IPC trust: every channel, every kind of stranger ----
  {
    const w = h.world();
    await w.call('steam:host', {});
    const other = { mainFrame: { url: 'app://game/index.html' }, isDestroyed: () => false };
    const sub = { url: 'app://game/index.html' }; // a subframe of the game (not its main frame)
    const cases = {
      'another webContents': { sender: other, senderFrame: other.mainFrame },
      'a subframe': { sender: w.webContents, senderFrame: sub },
      'a non-game URL': null, // set below: the main frame showing another URL
      'no sender frame (navigated away)': { sender: w.webContents, senderFrame: null },
      'no event at all': undefined,
      'an empty event': {},
    };
    for (const [name, event] of Object.entries(cases)) {
      if (name === 'a non-game URL') continue;
      for (const c of CHANNELS) {
        const r = await h.settle(w.callAs(event, c, ...(ARGS[c] || [])));
        check(!r.ok && r.error.message === 'refused', `${c} from ${name} is refused`);
      }
    }
    for (const url of ['https://evil.example/', 'app://gamex/index.html', 'app://game.evil/', 'file:///etc/passwd', 'app://Game/', '']) {
      w.mainFrame.url = url;
      let all = true;
      for (const c of CHANNELS) { const r = await h.settle(w.call(c, ...(ARGS[c] || []))); all = all && !r.ok; }
      check(all, `every channel refuses the main frame at ${JSON.stringify(url)}`);
    }
    w.mainFrame.url = 'app://game/index.html?play=tilly';
    check((await w.call('steam:available')).ok === true, 'the game with a query string is trusted');

    w.destroyed = true;
    let all = true;
    for (const c of CHANNELS) { const r = await h.settle(w.call(c, ...(ARGS[c] || []))); all = all && !r.ok; }
    check(all, 'every channel refuses calls once the window is destroyed');
    w.destroyed = false; w.wcDestroyed = true;
    all = true;
    for (const c of CHANNELS) { const r = await h.settle(w.call(c, ...(ARGS[c] || []))); all = all && !r.ok; }
    check(all, 'every channel refuses calls once the web contents is destroyed');
    w.wcDestroyed = false; w.windowGone = true;
    all = true;
    for (const c of CHANNELS) { const r = await h.settle(w.call(c, ...(ARGS[c] || []))); all = all && !r.ok; }
    check(all, 'every channel refuses calls with no main window');
    w.windowGone = false;

    // steam:send from strangers: dropped, never sent
    w.lobbies[0].spec.members = [ME, GUEST2];
    w.cb.chat({ lobby: w.lobbies[0].id });
    w.sent.length = 0;
    w.sendAs({ sender: other, senderFrame: other.mainFrame }, GUEST2.toString(), 'x', true);
    w.sendAs({ sender: w.webContents, senderFrame: sub }, GUEST2.toString(), 'x', true);
    w.sendAs({ sender: w.webContents, senderFrame: null }, GUEST2.toString(), 'x', true);
    w.sendAs(undefined, GUEST2.toString(), 'x', true);
    w.mainFrame.url = 'https://evil.example/'; w.send(GUEST2.toString(), 'x', true); w.mainFrame.url = 'app://game/index.html';
    w.destroyed = true; w.send(GUEST2.toString(), 'x', true); w.destroyed = false;
    check(w.sent.length === 0, 'steam:send from another webContents, a subframe, no frame, no event, another URL or a dead window is dropped');
    w.send(GUEST2.toString(), 'x', true);
    check(w.sent.length === 1, 'steam:send from the game reaches a member');
    // the refusal is decided before any argument is looked at: a refused join never reaches Steam
    w.steam.offer(LOBBY);
    const ev0 = w.events.length;
    await h.settle(w.callAs({ sender: other, senderFrame: other.mainFrame }, 'steam:join', LOBBY));
    check(w.events.length === ev0, 'a refused join never reaches Steam');
    // a refused pending-join doesn't consume the held offer
    w.steam.pageReset();
    w.steam.offer(LOBBY);
    await h.settle(w.callAs({ sender: other, senderFrame: other.mainFrame }, 'steam:pending-join'));
    check(await w.call('steam:pending-join') === LOBBY, "a refused pending-join doesn't take the held offer");
  }

  // ---- events to a window that is closing ----
  {
    const w = h.world();
    await w.call('steam:host', {});
    w.sendThrows = true;
    let threw = false;
    try { w.cb.chat({ lobby: w.lobbies[0].id }); } catch { threw = true; }
    check(!threw, 'a members event to a window that is going away does not throw');
    w.sendThrows = false; w.wcDestroyed = true;
    w.cb.chat({ lobby: w.lobbies[0].id });
    check(w.membersEvents().length === 1, 'no events are sent to destroyed web contents (only the one from hosting)');
  }

  // ---- 3. invite ----
  {
    const w = h.world();
    check(await w.call('steam:invite') === false, 'invite() with no lobby is false');
    await w.call('steam:host', {});
    check(await w.call('steam:invite') === true && w.lobbies[0].invited === 1, 'invite() as host opens the dialog');
    w.lobbies[0].spec.inviteThrows = true;
    const r = await h.settle(w.call('steam:invite'));
    check(r.ok && r.value === false, 'invite() when the overlay throws resolves false (never rejects)');
    await w.call('steam:leave');
    check(await w.call('steam:invite') === false, 'invite() after leaving is false');

    const g = h.world();
    const id = g.offerLobby(9);
    await g.call('steam:join', id);
    check(await g.call('steam:invite') === false && g.lobbies[0].invited === 0, 'invite() as a guest is false (only the host invites)');
    // Steam hands the lobby to us when the host leaves: still a guest, still no invite
    g.lobbies[0].spec.owner = ME; g.lobbies[0].spec.members = [ME];
    g.cb.chat({ lobby: g.lobbies[0].id });
    check(await g.call('steam:invite') === false, "invite() is false for a guest Steam made the lobby's owner");
  }

  // ---- set-adventure ----
  {
    const w = h.world();
    await w.call('steam:host', {});
    w.lobbies[0].spec.mergeFails = true;
    check(await w.call('steam:set-adventure', { adventure: 'blackmarsh', hash: 'abc' }) === false, 'setLobbyAdventure is false when Steam refuses the data');
    w.lobbies[0].spec.mergeFails = false; w.lobbies[0].spec.deleteThrows = true;
    check(await w.call('steam:set-adventure', null) === false, 'clearing the adventure is false when Steam throws');
    w.lobbies[0].spec.deleteThrows = false;
    w.lobbies[0].spec.mergeFails = true;
    const again = await w.call('steam:host', { adventure: 'blackmarsh', hash: 'abc' });
    check(again.ok === false, `hosting again while Steam refuses the lobby data is { ok: false } (${JSON.stringify(again)})`);
    for (const bad of [undefined, 5, 'x', [], { adventure: 'a', hash: 'b', more: 1 }, { adventure: 'a b', hash: 'c' }, { adventure: 'a', hash: 'c'.repeat(33) }, { adventure: 'a', hash: 'é' }, { adventure: '-a', hash: 'c' }]) {
      check(await w.call('steam:set-adventure', bad) === false, `setLobbyAdventure(${JSON.stringify(bad)}) is refused`);
    }
  }

  t.done();
})().catch((e) => { console.error(e); process.exit(1); });
