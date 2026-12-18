/**
 * A fake steamworks.js 0.4.0 and a fake Electron ipcMain for steam.cjs's unit tests (no Electron, no Steam, nothing
 * native is loaded: require('steamworks.js') and require('electron') are answered here).
 *
 *   const h = require('./steam-harness.cjs');
 *   const w = h.world({ ... knobs ... });   // a fresh steam.cjs instance with its own fake Steam, window and IPC
 *   await w.call('steam:host', {});          // an IPC call from the game's main frame
 *   w.send(to, text, reliable);              // ipcRenderer.send('steam:send', ...) from the game
 *   w.pump();                                // one tick of the packet pump
 *
 * Each world records what reached the page (w.page), what Steam was asked to do (w.accepted, w.sent, w.lobbies)
 * and what steam.cjs logged (w.logs). Lobbies are described by specs (members, owner, data, failure knobs).
 */
const Module = require('node:module');

const ME = 76561197960000001n;
const HOST = 76561197960000002n;
const GUEST2 = 76561197960000003n;
const GUEST3 = 76561197960000004n;
const GUEST4 = 76561197960000005n;
const STRANGER = 76561197960000099n;
const lobbyBig = (n) => (1n << 56n) | (8n << 52n) | (0x80000n << 32n) | BigInt(n);
const sid = (n) => ({ steamId64: n, steamId32: '', accountId: 0 });
const SteamCallback = { LobbyDataUpdate: 4, LobbyChatUpdate: 5, P2PSessionRequest: 6, P2PSessionConnectFail: 7, GameLobbyJoinRequested: 8 };

let current = null; // the world whose steam.cjs is being created or registering IPC handlers

const ipcMain = {
  handle: (c, f) => {
    if (current.handlers[c]) throw new Error(`Attempted to register a second handler for '${c}'`); // as Electron does
    current.handlers[c] = f;
  },
  on: (c, f) => { current.listeners[c] = f; },
};
const fakeSteamworks = {
  init: (appId) => current.steamInit(appId),
  electronEnableSteamOverlay: () => current.overlay(),
  SteamCallback,
};

const load = Module._load;
Module._load = function (req, ...rest) {
  if (req === 'electron') return { ipcMain };
  if (req === 'steamworks.js') return fakeSteamworks;
  return load.call(this, req, ...rest);
};

const realSetInterval = global.setInterval;
const realClearInterval = global.clearInterval;
let intervalSeq = 1000;
// steam.cjs's packet pump: recorded per world and run by hand (w.pump()), never on a real timer.
global.setInterval = (fn, ms) => {
  const id = intervalSeq++;
  if (current) current.intervals.set(id, { fn, ms });
  return id;
};
global.clearInterval = (id) => {
  if (current) current.intervals.delete(id);
  for (const w of worlds) w.intervals.delete(id);
  realClearInterval(id);
};
const worlds = [];

const steamCjs = require('../steam.cjs');

/**
 * A fake steamworks.js Lobby. `spec`: members (bigint[]), owner (bigint), data ({}), and knobs: mergeFails,
 * mergeThrows, joinableFalse, joinableThrows, membersThrow, ownerThrows, inviteThrows, getDataThrows, leaveThrows,
 * deleteThrows.
 */
function fakeLobby(w, id, spec) {
  const l = {
    id,
    spec,
    left: 0,
    invited: 0,
    leave() { this.left++; w.events.push(`leave ${id}`); if (spec.leaveThrows) throw new Error('leave failed'); },
    openInviteDialog() { if (spec.inviteThrows) throw new Error('overlay off'); this.invited++; },
    getMembers() { if (spec.membersThrow) throw new Error('members gone'); return spec.members.map(sid); },
    getOwner() { if (spec.ownerThrows) throw new Error('owner gone'); return sid(spec.owner); },
    setJoinable() { if (spec.joinableThrows) throw new Error('joinable failed'); return !spec.joinableFalse; },
    getData(k) { if (spec.getDataThrows) throw new Error('data gone'); return Object.prototype.hasOwnProperty.call(spec.data, k) ? spec.data[k] : null; },
    deleteData(k) { if (spec.deleteThrows) throw new Error('delete failed'); delete spec.data[k]; return true; },
    mergeFullData(d) {
      if (spec.mergeThrows) throw new Error('merge threw');
      if (spec.mergeFails) return false;
      Object.assign(spec.data, d);
      return true;
    },
  };
  w.lobbies.push(l);
  return l;
}

/** A deferred promise: { promise, resolve, reject }. */
function deferred() {
  let resolve, reject;
  const promise = new Promise((res, rej) => { resolve = res; reject = rej; });
  return { promise, resolve, reject };
}

/**
 * A fresh steam.cjs world. Options:
 *   initThrows, overlayThrows, nameThrows, env ('0' sets ADVENTURE_STEAM=0), timeoutMs,
 *   create: (w) => Promise<Lobby>    how createLobby answers (default: a lobby owned by ME with only ME in it)
 *   join: (w, idBig) => Promise<Lobby> how joinLobby answers (default: w.remote[id] spec, or rejects)
 *   listen: false                     skip steam.listen()
 */
function world(opts = {}) {
  const w = {
    handlers: {}, listeners: {}, intervals: new Map(), callbacks: {},
    page: [], accepted: [], sent: [], inbox: [], lobbies: [], logs: [], events: [],
    remote: {}, // lobby id string → spec, for joinLobby
    createSpec: null, // spec for the next createLobby (default: owner ME, members [ME])
    me: ME,
    destroyed: false, wcDestroyed: false,
  };
  worlds.push(w);
  const mainFrame = { url: 'app://game/index.html' };
  const webContents = {
    mainFrame,
    isDestroyed: () => w.wcDestroyed,
    send: (...a) => { if (w.sendThrows) throw new Error('render frame was disposed'); w.page.push(a); },
  };
  const win = { isDestroyed: () => w.destroyed, webContents };
  w.win = win; w.webContents = webContents; w.mainFrame = mainFrame;
  w.windowGone = false;
  w.goodEvent = { sender: webContents, senderFrame: mainFrame };

  const client = {
    localplayer: {
      getSteamId: () => { if (w.selfThrows) throw new Error('no user'); return sid(w.me); },
      getName: () => { if (opts.nameThrows || w.nameThrows) throw new Error('no name'); return w.name ?? 'Me'; },
    },
    callback: { register: (c, f) => { w.callbacks[c] = f; return { disconnect() {} }; } },
    matchmaking: {
      createLobby: (type, max) => {
        w.events.push(`create ${type} ${max}`);
        if (opts.create) return opts.create(w, type, max);
        const spec = w.createSpec || { members: [ME], owner: ME, data: {} };
        w.createSpec = null;
        return Promise.resolve(fakeLobby(w, lobbyBig(100 + w.lobbies.length), spec));
      },
      joinLobby: (idBig) => {
        w.events.push(`join ${idBig}`);
        if (opts.join) return opts.join(w, idBig);
        const spec = w.remote[idBig.toString()];
        return spec ? Promise.resolve(fakeLobby(w, idBig, spec)) : Promise.reject(new Error('no such lobby'));
      },
    },
    networking: {
      isP2PPacketAvailable: () => {
        if (w.availableThrows) throw new Error('networking gone');
        if (!w.inbox.length) return 0;
        const p = w.inbox[0];
        if (!p) return 1;
        return p.size !== undefined ? p.size : (p.data && p.data.length) || 1;
      },
      readP2PPacket: () => { if (w.readThrows) throw w.readThrows; w.reads = (w.reads || 0) + 1; return w.inbox.shift(); },
      acceptP2PSession: (id) => { if (w.acceptThrows) throw new Error('accept failed'); w.accepted.push(id); },
      sendP2PPacket: (id, type, buf) => {
        if (w.sendP2PThrows) throw new Error('send failed');
        w.sent.push({ id, type, buf });
        return w.sendP2PFalse ? false : true;
      },
    },
  };
  w.client = client;
  w.steamInit = (appId) => {
    w.appId = appId;
    if (opts.initThrows) throw new Error('Steam is not running (SteamAPI_Init failed)');
    return client;
  };
  w.overlay = () => { if (opts.overlayThrows) throw new Error('overlay failed'); };

  const prevEnv = process.env.ADVENTURE_STEAM;
  if (opts.env !== undefined) process.env.ADVENTURE_STEAM = opts.env; else delete process.env.ADVENTURE_STEAM;
  current = w;
  w.steam = steamCjs.createSteam({
    getWindow: () => (w.windowGone ? null : win),
    log: (m) => w.logs.push(m),
    ...(opts.timeoutMs !== undefined ? { timeoutMs: opts.timeoutMs } : {}),
  });
  w.up = w.steam.init();
  if (opts.listen !== false) w.steam.listen();
  current = null;
  if (prevEnv === undefined) delete process.env.ADVENTURE_STEAM; else process.env.ADVENTURE_STEAM = prevEnv;

  w.call = (c, ...a) => w.handlers[c](w.goodEvent, ...a);
  w.callAs = (event, c, ...a) => w.handlers[c](event, ...a);
  w.send = (...a) => w.listeners['steam:send'](w.goodEvent, ...a);
  w.sendAs = (event, ...a) => w.listeners['steam:send'](event, ...a);
  w.pump = () => { for (const { fn } of w.intervals.values()) fn(); };
  w.messages = () => w.page.filter((m) => m[0] === 'steam:message').map((m) => `${m[1]}:${m[2]}`);
  w.membersEvents = () => w.page.filter((m) => m[0] === 'steam:members').map((m) => m[1]);
  w.joinRequests = () => w.page.filter((m) => m[0] === 'steam:join-request').map((m) => m[1]);
  w.cb = {
    join: (v) => w.callbacks[SteamCallback.GameLobbyJoinRequested](v),
    session: (v) => w.callbacks[SteamCallback.P2PSessionRequest](v),
    chat: (v) => w.callbacks[SteamCallback.LobbyChatUpdate](v),
  };
  /** The lobby we're in right now, as the bridge sees it: probed by a send to `peer` (bigint). */
  w.canSendTo = (peer) => { const n = w.sent.length; w.send(peer.toString(), 'probe', true); const ok = w.sent.length > n; w.sent.length = n; return ok; };
  /** An offered lobby the fake Steam will let us join, owned by `owner` with `members`. Answers its id string. */
  w.offerLobby = (n, { owner = HOST, members = [owner, ME], data } = {}) => {
    const id = lobbyBig(n).toString();
    w.remote[id] = { members, owner, data: data || { protocol: '2', host: owner.toString() } };
    w.steam.offer(id);
    return id;
  };
  return w;
}

/** A packet as steamworks.js hands it over: from `from` (bigint), with our magic prefix unless `magic` is false. */
function pkt(from, text, magic = true) {
  const body = Buffer.isBuffer(text) ? text : Buffer.from(String(text), 'utf8');
  return { steamId: sid(from), data: Buffer.concat([magic ? Buffer.from([0xae, 0x01]) : Buffer.alloc(0), body]), size: undefined };
}

function makeCheck(name) {
  const t = { failed: 0, passed: 0 };
  t.check = (ok, what) => {
    console.log(`${ok ? 'ok  ' : 'FAIL'} ${what}`);
    if (ok) t.passed++; else t.failed++;
  };
  t.done = () => {
    console.log(t.failed ? `${name}: ${t.failed} failed, ${t.passed} passed` : `${name}: all ${t.passed} good`);
    process.exit(t.failed ? 1 : 0);
  };
  return t;
}

const tick = (ms = 0) => new Promise((r) => setTimeout(r, ms));

/** Whether a promise (or value) settles without rejecting; answers { ok, value, error }. */
async function settle(p) {
  try { return { ok: true, value: await p }; } catch (error) { return { ok: false, error }; }
}

/**
 * A fake steamworks.js `workshop` namespace (0.4.0's client.d.ts) for workshop.cjs. `items` maps an item id string to
 * { state (EItemState bits), folder, timestamp, sizeOnDisk, download: { current, total }, title }; knobs: listThrows,
 * stateThrows, installThrows, subscribeRejects, subscribeHangs, unsubscribeRejects, unsubscribeHangs, getItemsRejects. It records w.calls.
 */
function fakeWorkshop(items = {}, knobs = {}) {
  const f = { items, knobs, calls: [] };
  const get = (id) => items[id.toString()];
  f.workshop = {
    getSubscribedItems: () => { f.calls.push('list'); if (knobs.listThrows) throw new Error('UGC down'); return Object.keys(items).map((k) => BigInt(k)); },
    state: (id) => { if (knobs.stateThrows) throw new Error('state failed'); return get(id) ? get(id).state : 0; },
    installInfo: (id) => {
      if (knobs.installThrows) throw new Error('install info failed');
      const it = get(id);
      return it && it.folder ? { folder: it.folder, sizeOnDisk: BigInt(it.sizeOnDisk || 0), timestamp: it.timestamp || 1 } : null;
    },
    downloadInfo: (id) => { const it = get(id); return it && it.download ? { current: BigInt(it.download.current), total: BigInt(it.download.total) } : null; },
    download: (id, high) => { f.calls.push(`download ${id} ${high}`); return true; },
    subscribe: (id) => {
      f.calls.push(`subscribe ${id}`);
      if (knobs.subscribeHangs) return new Promise(() => {});
      if (knobs.subscribeRejects) return Promise.reject(new Error('subscribe failed'));
      if (!get(id)) items[id.toString()] = { state: 1 | 32 }; // Subscribed | DownloadPending
      return Promise.resolve();
    },
    unsubscribe: (id) => {
      f.calls.push(`unsubscribe ${id}`);
      if (knobs.unsubscribeHangs) return new Promise(() => {});
      if (knobs.unsubscribeRejects) return Promise.reject(new Error('unsubscribe failed'));
      return Promise.resolve();
    },
    getItems: (ids) => {
      f.calls.push(`getItems ${ids.join(',')}`);
      if (knobs.getItemsRejects) return Promise.reject(new Error('query failed'));
      return Promise.resolve({ items: ids.map((id) => (get(id) && get(id).title ? { publishedFileId: id, title: get(id).title } : null)), wasCached: false });
    },
  };
  f.overlay = { pages: [], activateToWebPage(url) { if (knobs.overlayThrows) throw new Error('overlay off'); f.overlay.pages.push(url); } };
  f.client = { workshop: f.workshop, overlay: f.overlay };
  return f;
}

module.exports = {
  fakeWorkshop,
  world, pkt, makeCheck, deferred, tick, settle, fakeLobby, lobbyBig, sid, steamCjs, SteamCallback,
  ME, HOST, GUEST2, GUEST3, GUEST4, STRANGER, realSetInterval,
};
