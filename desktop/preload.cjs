/**
 * The game's Steam bridge: window.adventureSteam, the SteamBridge interface in client/src/coop/transport.ts.
 *
 * Runs sandboxed (it can require only 'electron'). It exposes a handful of functions, never ipcRenderer itself,
 * talks to the main process (steam.cjs) over named channels only, and checks every argument here and again there.
 */
const { contextBridge, ipcRenderer } = require('electron');

const STEAM_ID = /^\d{1,20}$/;
const SCENARIO_ID = /^[a-z0-9][a-z0-9_-]{0,63}$/i;
const HASH = /^[a-z0-9]{1,32}$/i;
const MAX_MESSAGE_BYTES = 900_000;
const encoder = new TextEncoder();

/**
 * { scenario, hash } with both or neither (neither: no adventure chosen yet), or null where `nullable`.
 * Answers { value } (a fresh object holding only those two keys, or null) or null when it's bad.
 */
function adventure(info, nullable) {
  if (info === null) return nullable ? { value: null } : null;
  if (!info || typeof info !== 'object' || Array.isArray(info)) return null;
  const { scenario, hash } = info;
  if (scenario === undefined && hash === undefined) return { value: nullable ? null : {} };
  if (typeof scenario !== 'string' || !SCENARIO_ID.test(scenario) || typeof hash !== 'string' || !HASH.test(hash)) return null;
  return { value: { scenario, hash } };
}

const isId = (v) => typeof v === 'string' && STEAM_ID.test(v);
const fits = (s) => typeof s === 'string' && s.length <= MAX_MESSAGE_BYTES && encoder.encode(s).length <= MAX_MESSAGE_BYTES;

/** Listeners for one event channel, behind a single ipcRenderer listener that checks what main sent. */
function channel(name, check) {
  const listeners = new Set();
  const dispatch = (...args) => {
    if (!check(...args)) return;
    for (const cb of [...listeners]) { try { cb(...args); } catch (e) { console.error(e); } }
  };
  ipcRenderer.on(name, (_event, ...args) => dispatch(...args));
  const subscribe = (cb) => {
    if (typeof cb !== 'function') throw new TypeError('a callback is needed');
    listeners.add(cb);
    return () => { listeners.delete(cb); };
  };
  subscribe.dispatch = dispatch;
  return subscribe;
}

const onMessage = channel('steam:message', (from, data) => isId(from) && fits(data));
const onMembers = channel('steam:members', (m) => Array.isArray(m) && m.length <= 8 && m.every(isId));
const subscribeJoin = channel('steam:join-request', (lobby) => isId(lobby));
let askedPending = false;

contextBridge.exposeInMainWorld('adventureSteam', {
  available: () => ipcRenderer.invoke('steam:available'),
  hostLobby: (info) => {
    const a = adventure(info === undefined ? {} : info, false);
    return a ? ipcRenderer.invoke('steam:host', a.value) : Promise.resolve({ ok: false, reason: 'bad request' });
  },
  setLobbyAdventure: (info) => {
    const a = adventure(info, true);
    return a ? ipcRenderer.invoke('steam:set-adventure', a.value) : Promise.resolve(false);
  },
  invite: () => ipcRenderer.invoke('steam:invite'),
  joinLobby: (lobby) => (isId(lobby) ? ipcRenderer.invoke('steam:join', lobby) : Promise.resolve({ ok: false, reason: 'bad lobby id' })),
  leaveLobby: () => ipcRenderer.invoke('steam:leave').then(() => undefined),
  send: (to, data, reliable) => {
    if (!isId(to) || typeof reliable !== 'boolean' || !fits(data)) throw new TypeError('bad message');
    ipcRenderer.send('steam:send', to, data, reliable);
  },
  onMessage: (cb) => onMessage(cb),
  onMembers: (cb) => onMembers(cb),
  onJoinRequest: (cb) => {
    const off = subscribeJoin(cb);
    // An invitation that launched the app (+connect_lobby) or came before the game was listening: hand it over once.
    if (!askedPending) {
      askedPending = true;
      // Given to whoever listens when it arrives (a callback that unsubscribed meanwhile doesn't get it).
      ipcRenderer.invoke('steam:pending-join').then((lobby) => subscribeJoin.dispatch(lobby), () => {});
    }
    return off;
  },
});
