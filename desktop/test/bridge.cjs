/**
 * The Steam bridge and the window's lockdown, in the real Electron app with Steam off (ADVENTURE_STEAM=0):
 *  - window.adventureSteam is there, available() answers { ok: false }, the calls fail softly,
 *  - bad arguments are refused in the preload (and, sent straight over IPC, could not reach main anyway),
 *  - no Node or ipcRenderer in the page, a strict CSP on app://game, permissions denied, no remote loads.
 * Plus the command-line and id checks in steam.cjs, in plain Node.
 * Run: node test/bridge.cjs   (xvfb-run -a on a headless Linux box; exit 1 on a failure)
 */
const { _electron: electron } = require('playwright');
const path = require('node:path');
const fs = require('node:fs');
const os = require('node:os');
const userData = fs.mkdtempSync(path.join(os.tmpdir(), 'adventure-profile-'));
const { connectLobbyArg, lobbyId, steamId } = require('../steam.cjs');

let failed = 0;
const check = (ok, what) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${what}`); if (!ok) failed++; };

// A lobby id: universe 1, account type 8 (chat), instance flags 0x80000 (lobby), account 12345.
const LOBBY = ((1n << 56n) | (8n << 52n) | (0x80000n << 32n) | 12345n).toString();
const USER = '76561197960287930'; // an individual account (type 1): not a lobby

check(lobbyId(LOBBY) !== null, 'a lobby id is a lobby id');
check(lobbyId(USER) === null, "a person's Steam id is not a lobby id");
check(steamId(USER) !== null && steamId('0') === null && steamId('18446744073709551616') === null, 'Steam ids are 1 … 2^64-1');
check(steamId('12a') === null && steamId(' 1') === null && steamId(5) === null && steamId('1'.repeat(21)) === null, 'Steam ids are decimal strings of up to 20 digits');
check(connectLobbyArg(['electron', '.', '+connect_lobby', LOBBY]) === LOBBY, '+connect_lobby <id> is read');
check(connectLobbyArg(['x', `+connect_lobby=${LOBBY}`]) === LOBBY, '+connect_lobby=<id> is read');
check(connectLobbyArg(['x', '+connect_lobby', USER]) === null, '+connect_lobby with a non-lobby id is ignored');
check(connectLobbyArg(['x', '+connect_lobby', `${LOBBY};rm -rf /`]) === null, '+connect_lobby with junk is ignored');
check(connectLobbyArg(['x', '+connect_lobby']) === null && connectLobbyArg(null) === null, 'no +connect_lobby, no lobby');

(async () => {
  const app = await electron.launch({
    executablePath: require('electron'),
    args: [path.join(__dirname, '..'), '--no-sandbox', '+connect_lobby', LOBBY],
    env: { ...process.env, ADVENTURE_STEAM: '0', ADVENTURE_QUERY: '', ADVENTURE_USER_DATA: userData, ADVENTURE_WORKSHOP_FAKE: '', ADVENTURE_STEAM_FAKE_DLC: '' },
  });
  const page = await app.firstWindow();
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.waitForLoadState('load');

  check(await page.evaluate(() => typeof window.adventureSteam === 'object'), 'window.adventureSteam is exposed');
  const keys = await page.evaluate(() => Object.keys(window.adventureSteam).sort().join(','));
  check(keys === 'available,hostLobby,invite,joinLobby,leaveLobby,onJoinRequest,onMembers,onMessage,send,setLobbyAdventure,setLobbyPick,storeBuy,storeOwned,workshopBrowse,workshopFetch,workshopList,workshopOpen,workshopPreview,workshopSubscribe,workshopUnsubscribe', `only the SteamBridge, store and Workshop functions (${keys})`);
  check(await page.evaluate(() => typeof require === 'undefined' && typeof process === 'undefined' && typeof ipcRenderer === 'undefined'), 'no require, process or ipcRenderer in the page');

  const avail = await page.evaluate(() => window.adventureSteam.available());
  check(avail && avail.ok === false && typeof avail.reason === 'string', `available() is { ok: false } with Steam off (${JSON.stringify(avail)})`);
  const host = await page.evaluate(() => window.adventureSteam.hostLobby({ adventure: 'tilly-and-the-attic-door', hash: 'abc123' }));
  check(host.ok === false, `hostLobby fails softly with Steam off (${JSON.stringify(host)})`);
  check(await page.evaluate(() => window.adventureSteam.invite()) === false, 'invite() is false with no lobby');
  const pre = await page.evaluate(() => Promise.all([window.adventureSteam.hostLobby({}), window.adventureSteam.hostLobby()]));
  check(pre.every((r) => r.ok === false && /turned off/.test(r.reason)), `a lobby with no adventure reaches main (fails softly with Steam off)`);
  check(await page.evaluate(() => window.adventureSteam.setLobbyAdventure(null)) === false
    && await page.evaluate(() => window.adventureSteam.setLobbyAdventure({ adventure: 'tilly-and-the-attic-door', hash: 'abc123' })) === false, 'setLobbyAdventure is false with no lobby');
  const join = await page.evaluate((l) => window.adventureSteam.joinLobby(l), LOBBY);
  check(join.ok === false, `joinLobby fails softly with Steam off (${JSON.stringify(join)})`);
  check(await page.evaluate(() => window.adventureSteam.leaveLobby().then((v) => v === undefined)), 'leaveLobby() resolves');
  const wl = await page.evaluate(() => window.adventureSteam.workshopList());
  check(wl && wl.ok === false && typeof wl.reason === 'string', `workshopList() is { ok: false } with Steam off (${JSON.stringify(wl)})`);
  const wsCalls = await page.evaluate(() => Promise.all([window.adventureSteam.workshopUnsubscribe('123'), window.adventureSteam.workshopUnsubscribe('../x'),
    window.adventureSteam.workshopOpen(null, 'overlay'), window.adventureSteam.workshopOpen('123', 'steam'), window.adventureSteam.workshopOpen('javascript:alert(1)', 'steam')]));
  check(wsCalls.every((r) => r === false), `the Workshop calls answer false with Steam off or bad arguments (${wsCalls})`);
  const fetched = await page.evaluate(() => Promise.all([window.adventureSteam.workshopFetch('4242'), window.adventureSteam.workshopFetch('../x'), window.adventureSteam.setLobbyPick('ws-4242')]));
  check(fetched[0].ok === false && fetched[0].reason === 'no-steam' && fetched[1].reason === 'bad-item' && fetched[2] === false, `with no lobby, workshopFetch and setLobbyPick do nothing (${JSON.stringify(fetched)})`);
  const so = await page.evaluate(() => window.adventureSteam.storeOwned());
  check(so && so.ok === false && typeof so.reason === 'string', `storeOwned() is { ok: false } with Steam off (${JSON.stringify(so)})`);
  const buys = await page.evaluate(() => Promise.all([window.adventureSteam.storeBuy('supporter-pack', 'overlay'), window.adventureSteam.storeBuy('supporter-pack', 'steam'),
    window.adventureSteam.storeBuy('__proto__', 'overlay'), window.adventureSteam.storeBuy('480', 'steam'), window.adventureSteam.storeBuy(null, 'x')]));
  check(buys.every((r) => r === false), `storeBuy answers false with Steam off or bad arguments (${buys})`);

  // A +connect_lobby launch with Steam off is not offered to the game (it couldn't join).
  const offered = await page.evaluate(() => new Promise((res) => {
    const got = [];
    window.adventureSteam.onJoinRequest((l) => got.push(l));
    setTimeout(() => res(got), 500);
  }));
  check(offered.length === 0, 'no join request without Steam');

  // Bad arguments
  const bad = await page.evaluate(async () => {
    const s = window.adventureSteam;
    const throws = (f) => { try { f(); return false; } catch { return true; } };
    return {
      hostBadId: await s.hostLobby({ adventure: '../../etc', hash: 'abc' }),
      hostBadHash: await s.hostLobby({ adventure: 'tilly', hash: 'x'.repeat(100) }),
      hostNull: await s.hostLobby(null),
      hostHalf: await s.hostLobby({ adventure: 'tilly' }),
      setBad: await s.setLobbyAdventure({ hash: 'abc' }),
      setStr: await s.setLobbyAdventure('tilly'),
      joinBad: await s.joinLobby('12; DROP'),
      joinNum: await s.joinLobby(123),
      sendBadTo: throws(() => s.send('not-an-id', 'hi', true)),
      sendBadData: throws(() => s.send('76561197960287930', { x: 1 }, true)),
      sendBadReliable: throws(() => s.send('76561197960287930', 'hi', 'yes')),
      sendHuge: throws(() => s.send('76561197960287930', 'x'.repeat(900_001), true)),
      sendHugeUtf8: throws(() => s.send('76561197960287930', 'é'.repeat(450_001), true)),
      sendOk: throws(() => s.send('76561197960287930', 'hi', true)),
      onBad: throws(() => s.onMessage('nope')),
      off: typeof s.onMessage(() => {}),
    };
  });
  for (const k of ['hostBadId', 'hostBadHash', 'hostNull', 'hostHalf', 'joinBad', 'joinNum']) {
    const r = bad[k];
    check(r && r.ok === false, `${k} is refused (${JSON.stringify(r)})`);
  }
  check(bad.setBad === false && bad.setStr === false, 'setLobbyAdventure refuses half an adventure or a string');
  check(bad.sendBadTo && bad.sendBadData && bad.sendBadReliable, 'send() refuses a bad id, non-text data or a non-boolean reliable');
  check(bad.sendHuge && bad.sendHugeUtf8, 'send() refuses a message over 900,000 bytes (counted in UTF-8)');
  check(bad.sendOk === false, 'send() takes a good message (dropped quietly with no lobby)');
  check(bad.onBad, 'a listener must be a function');
  check(bad.off === 'function', 'onMessage returns an unsubscribe function');

  // The page's lockdown
  const csp = await page.evaluate(() => fetch('/index.html').then((r) => r.headers.get('content-security-policy')));
  check(!!csp && /script-src 'self' app:\/\/game(;|$)/.test(csp) && /default-src 'none'/.test(csp) && !/https?:/.test(csp), `a strict CSP on app://game (${csp})`);
  const remote = await page.evaluate(() => fetch('https://example.com/').then(() => 'loaded', (e) => 'blocked'));
  check(remote === 'blocked', 'a remote fetch is blocked');
  const inline = await page.evaluate(() => { window.__inline = false; const s = document.createElement('script'); s.textContent = 'window.__inline = true'; document.head.appendChild(s); return window.__inline; });
  check(inline === false, 'an inline script does not run');
  // (in a page task: code run through the debugger itself is exempt from the CSP)
  const evalBlocked = await page.evaluate(() => new Promise((res) => setTimeout(() => {
    try { res(eval('1') !== 1); } catch { res(true); }
  }, 0)));
  check(evalBlocked, 'eval is blocked');
  const blob = await page.evaluate(() => fetch(URL.createObjectURL(new Blob(['ok']))).then((r) => r.text(), () => 'blocked'));
  check(blob === 'ok', 'blob: URLs still load (dropped adventure packages)');
  const worker = await page.evaluate(() => new Promise((res) => {
    const w = new Worker(URL.createObjectURL(new Blob(['postMessage(7)'], { type: 'text/javascript' })));
    w.onmessage = (e) => res(e.data); w.onerror = () => res('blocked'); setTimeout(() => res('timeout'), 3000);
  }));
  check(worker === 7, 'a blob: worker runs (fflate unzips adventure packages in one)');
  const perm = await page.evaluate(() => navigator.permissions.query({ name: 'notifications' }).then((p) => p.state, () => 'error'));
  check(perm === 'denied', `permissions are denied (notifications: ${perm})`);
  const mic = await page.evaluate(() => navigator.mediaDevices.getUserMedia({ audio: true }).then(() => 'granted', (e) => 'denied'));
  check(mic === 'denied', 'the microphone is denied');
  const opened = await page.evaluate(() => window.open('app://game/index.html') === null);
  check(opened, 'window.open is denied');
  const before = page.url();
  await page.evaluate(() => { location.href = 'https://example.com/'; });
  await page.waitForTimeout(500);
  check(page.url() === before, 'navigation away from app://game is refused');

  check(errors.length === 0, `no page errors${errors.length ? ': ' + errors.join('; ') : ''}`);
  await app.close();

  // With ADVENTURE_STEAM unset the app tries Steam: here (no Steam client) it must still start, with Steam unavailable.
  {
    const env = { ...process.env, ADVENTURE_QUERY: '', ADVENTURE_USER_DATA: userData, ADVENTURE_STEAM_FAKE_DLC: '' };
    delete env.ADVENTURE_STEAM;
    const app2 = await electron.launch({ executablePath: require('electron'), args: [path.join(__dirname, '..'), '--no-sandbox'], env });
    const page2 = await app2.firstWindow();
    await page2.waitForLoadState('load');
    const a = await page2.evaluate(() => window.adventureSteam.available());
    check(a.ok === false ? /not running/.test(a.reason) : /^\d+$/.test(a.id), `the app starts with Steam tried (${JSON.stringify(a)})`);
    await app2.close();
  }

  fs.rmSync(userData, { recursive: true, force: true });
  console.log(failed ? `${failed} failed` : 'all good');
  process.exit(failed ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
