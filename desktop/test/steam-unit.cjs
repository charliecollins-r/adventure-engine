/**
 * steam.cjs against a fake steamworks.js and a fake ipcMain (no Electron, no Steam): who may open a session, whose
 * packets reach the page, where sends may go, which lobbies may be joined, and the +connect_lobby hand-over.
 * Run: node test/steam-unit.cjs   (exit 1 on a failure)
 */
const Module = require('node:module');

let failed = 0;
const check = (ok, what) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${what}`); if (!ok) failed++; };

const lobbyBig = (n) => (1n << 56n) | (8n << 52n) | (0x80000n << 32n) | BigInt(n);
const ME = 76561197960000001n, HOST = 76561197960000002n, GUEST2 = 76561197960000003n, STRANGER = 76561197960000099n;
const sid = (n) => ({ steamId64: n, steamId32: '', accountId: 0 });

// ---- fakes ----
const handlers = {}; const listeners = {};
const ipcMain = { handle: (c, f) => { handlers[c] = f; }, on: (c, f) => { listeners[c] = f; } };
const sentToPage = [];
const mainFrame = { url: 'app://game/index.html' };
const webContents = { mainFrame, isDestroyed: () => false, send: (...a) => sentToPage.push(a) };
const win = { isDestroyed: () => false, webContents };
const goodEvent = { sender: webContents, senderFrame: mainFrame };

const callbacks = {}; const accepted = []; const sent = []; let inbox = [];
let lobbyMembers = [ME]; let lobbyOwner = ME; let lobbyData = {};
const makeLobby = (id) => ({
  id, leave() { this.left = true; }, openInviteDialog() { this.invited = true; },
  getMembers: () => lobbyMembers.map(sid), getOwner: () => sid(lobbyOwner),
  setJoinable: () => true, mergeFullData(d) { Object.assign(lobbyData, d); return true; }, deleteData: (k) => { delete lobbyData[k]; return true; }, getData: (k) => lobbyData[k] ?? null,
});
const fakeClient = {
  localplayer: { getSteamId: () => sid(ME), getName: () => 'Me' },
  callback: { register: (c, f) => { callbacks[c] = f; return { disconnect() {} }; } },
  matchmaking: { createLobby: async () => makeLobby(lobbyBig(1)), joinLobby: async (id) => makeLobby(id) },
  networking: {
    isP2PPacketAvailable: () => (inbox.length ? inbox[0].data.length : 0),
    readP2PPacket: () => inbox.shift(),
    acceptP2PSession: (id) => accepted.push(id),
    sendP2PPacket: (id, type, buf) => { sent.push({ id, type, buf }); return true; },
  },
};
const SteamCallback = { LobbyChatUpdate: 5, P2PSessionRequest: 6, GameLobbyJoinRequested: 8 };
const fakeSteamworks = { init: () => fakeClient, electronEnableSteamOverlay() {}, SteamCallback };

const load = Module._load;
Module._load = function (req, ...rest) {
  if (req === 'electron') return { ipcMain };
  if (req === 'steamworks.js') return fakeSteamworks;
  return load.call(this, req, ...rest);
};
const { createSteam } = require('../steam.cjs');
let pumpFn = null; global.setInterval = (fn) => { pumpFn = fn; return 0; }; // the packet pump, run by hand

const pkt = (from, text, magic = true) => ({ steamId: sid(from), data: Buffer.concat([magic ? Buffer.from([0xae, 0x01]) : Buffer.alloc(0), Buffer.from(text)]) });
const call = (c, ...a) => handlers[c](goodEvent, ...a);
const messages = () => sentToPage.filter((m) => m[0] === 'steam:message').map((m) => `${m[1]}:${m[2]}`);

(async () => {
  delete process.env.ADVENTURE_STEAM;
  const steam = createSteam({ getWindow: () => win });
  check(steam.init() === true, 'init with the fake Steam');
  steam.listen();

  // +connect_lobby before the page listens: held, then given once
  const L2 = lobbyBig(2).toString();
  steam.offer(L2);
  check(sentToPage.length === 0, 'an offer before the page listens is held');
  check(await call('steam:pending-join') === L2 && await call('steam:pending-join') === null, 'the held offer is handed over once');

  // the sender check
  let refused = false;
  try { await handlers['steam:available']({ sender: webContents, senderFrame: { url: 'https://evil.example/' } }); } catch { refused = true; }
  check(refused, 'a call from another frame or origin is refused');

  // joinLobby: only offered lobbies
  const notOffered = await call('steam:join', lobbyBig(3).toString());
  check(notOffered.ok === false, `a lobby Steam didn't offer is not joined (${notOffered.reason})`);
  lobbyMembers = [HOST, ME]; lobbyOwner = HOST; lobbyData = { protocol: '3', adventure: 'tilly-and-the-attic-door', hash: 'abc123', host: HOST.toString() };
  const joined = await call('steam:join', L2);
  check(joined.ok && joined.host === HOST.toString() && joined.adventure === 'tilly-and-the-attic-door' && joined.hash === 'abc123', `an offered lobby is joined (${JSON.stringify(joined)})`);

  // as a guest: sessions and packets only from the owner
  lobbyMembers = [HOST, ME, GUEST2];
  callbacks[6]({ remote: STRANGER }); callbacks[6]({ remote: GUEST2 }); callbacks[6]({ remote: HOST });
  check(accepted.length === 1 && accepted[0] === HOST, 'a guest accepts a session from the host only');
  inbox = [pkt(STRANGER, 'x'), pkt(GUEST2, 'y'), pkt(HOST, 'nomagic', false), pkt(HOST, 'hello')];
  inbox.push({ steamId: sid(HOST), data: Buffer.from([0xae, 0x01, 0xff, 0xfe]) }); // not UTF-8
  pumpFn();
  check(JSON.stringify(messages()) === JSON.stringify([`${HOST}:hello`]), `a guest hears only the host's well-formed packets (${messages().join(', ')})`);

  // as a guest, sends go to the host only, unreliable when small
  listeners['steam:send'](goodEvent, GUEST2.toString(), 'nope', true);
  listeners['steam:send'](goodEvent, HOST.toString(), 'cursor', false);
  listeners['steam:send'](goodEvent, HOST.toString(), 'x'.repeat(2000), false);
  listeners['steam:send']({ sender: {}, senderFrame: mainFrame }, HOST.toString(), 'forged', true);
  listeners['steam:send'](goodEvent, HOST.toString(), 'x'.repeat(900_001), true);
  check(sent.length === 2 && sent.every((s) => s.id === HOST), 'a guest sends only to the host; forged and oversized sends are dropped');
  check(sent[0].type === 1 && sent[1].type === 2, 'a small cursor goes unreliable, a big one reliably');
  check(sent[0].buf[0] === 0xae && sent[0].buf.subarray(2).toString() === 'cursor', 'packets carry the magic prefix');

  // leave, then host: sessions from members only, invite only as host
  await call('steam:leave');
  lobbyMembers = [ME]; lobbyOwner = ME; lobbyData = {};
  const hosted = await call('steam:host', { adventure: 'tilly-and-the-attic-door', hash: 'abc123' });
  check(hosted.ok && lobbyData.protocol === '3' && lobbyData.adventure === 'tilly-and-the-attic-door' && lobbyData.host === ME.toString(), 'hostLobby makes a lobby with its facts');
  check(await call('steam:invite') === true, 'the host can open the invite dialog');
  check((await call('steam:host', { adventure: '../x', hash: 'abc' })).ok === false, 'a bad adventure id is refused in main too');
  accepted.length = 0;
  lobbyMembers = [ME, GUEST2];
  callbacks[5]({ lobby: lobbyBig(1), user_changed: GUEST2, making_change: GUEST2, member_state_change: 0 });
  check(sentToPage.some((m) => m[0] === 'steam:members' && m[1].includes(GUEST2.toString())), 'a member joining reaches the page');
  callbacks[6]({ remote: STRANGER }); callbacks[6]({ remote: GUEST2 });
  check(accepted.length === 1 && accepted[0] === GUEST2, 'the host accepts sessions from lobby members only');

  // ---- the pre-game lobby: no adventure yet, chosen later ----
  steam.pageReset(); // a reload keeps the lobby
  check(await call('steam:invite') === true, 'a page reload does not leave the lobby');
  check(await call('steam:set-adventure', null) === true && lobbyData.adventure === undefined && lobbyData.hash === undefined, 'the host clears the adventure');
  check(await call('steam:set-adventure', { adventure: 'blackmarsh', hash: 'zz9' }) === true && lobbyData.adventure === 'blackmarsh' && lobbyData.hash === 'zz9', 'the host sets the adventure later');
  check(await call('steam:set-adventure', { adventure: 'blackmarsh' }) === false && await call('steam:set-adventure', { adventure: 'x', hash: 'y', extra: 1 }) === false
    && await call('steam:set-adventure', 'blackmarsh') === false, 'a half or odd adventure is refused');
  const again = await call('steam:host', {});
  check(again.ok && again.lobby === lobbyBig(1).toString() && lobbyData.adventure === undefined, 'hosting while hosting keeps the lobby (adventure cleared)');
  await call('steam:leave');
  check(await call('steam:set-adventure', null) === false, 'no lobby, no adventure to set');

  lobbyMembers = [ME]; lobbyOwner = ME; lobbyData = {};
  const bare = await call('steam:host', {});
  check(bare.ok && lobbyData.protocol === '3' && lobbyData.host === ME.toString() && !('adventure' in lobbyData) && !('hash' in lobbyData), `a lobby with no adventure (${JSON.stringify(lobbyData)})`);
  check((await call('steam:host', { adventure: 'tilly' })).ok === false && (await call('steam:host', { hash: 'abc' })).ok === false, 'one of adventure and hash without the other is refused');
  await call('steam:leave');

  // joining: no adventure is fine; a wrong protocol or a host that isn't the owner is not; a failed join keeps the old lobby
  const L4 = lobbyBig(4).toString(), L5 = lobbyBig(5).toString(), L6 = lobbyBig(6).toString();
  steam.offer(L4); steam.offer(L5); steam.offer(L6);
  lobbyMembers = [HOST, ME]; lobbyOwner = HOST; lobbyData = { protocol: '3', host: HOST.toString() };
  const pre = await call('steam:join', L4);
  check(pre.ok && pre.host === HOST.toString() && !('adventure' in pre) && !('hash' in pre), `a lobby with no adventure is joined (${JSON.stringify(pre)})`);
  check(JSON.stringify(await call('steam:join', L4)) === JSON.stringify(pre), 'joining the lobby we are in answers its facts');
  lobbyData = { protocol: '1', host: HOST.toString(), adventure: 'tilly', hash: 'abc' };
  check((await call('steam:join', L5)).ok === false, 'a protocol 1 lobby is refused');
  lobbyData = { protocol: '3', host: GUEST2.toString() };
  check((await call('steam:join', L6)).ok === false, "a lobby whose host data isn't its owner is refused");
  lobbyData = { protocol: '3', host: HOST.toString(), adventure: '../etc', hash: 'abc' };
  check((await call('steam:join', L5)).ok === false, 'a lobby naming a bad adventure is refused');
  lobbyData = { protocol: '3', host: HOST.toString() };
  sent.length = 0;
  listeners['steam:send'](goodEvent, HOST.toString(), 'still here', true);
  check(sent.length === 1, 'after failed joins the guest is still in the first lobby');

  console.log(failed ? `${failed} failed` : 'all good');
  process.exit(failed ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
