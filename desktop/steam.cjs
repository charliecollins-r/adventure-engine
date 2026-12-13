/**
 * Steam in the desktop app's main process (milestone 4 of docs/STEAM.md): lobbies and peer-to-peer messages for
 * co-op, behind a narrow IPC bridge (preload.cjs exposes it to the game as window.adventureSteam).
 *
 * Steam is optional. When steamworks.js can't load or init fails (Steam not running or not installed, Linux CI,
 * ADVENTURE_STEAM=0) the app runs as before and available() answers { ok: false }.
 *
 * Trust model:
 *  - The renderer is our own game, but it plays third-party adventures, so it is treated as untrusted input:
 *    every IPC call is checked for its sender (the main window's top frame on app://game/) and its arguments.
 *  - Peers are untrusted. A P2P session is accepted only from a member of the lobby we are in, and as a guest only
 *    from the lobby's owner (co-op is a star: guests talk to the host, never to each other). Packets from anyone
 *    else are read and dropped. Sends go only to the same people.
 *  - joinLobby only joins a lobby Steam itself offered (an invite accepted in Steam, or +connect_lobby on the
 *    command line), never an arbitrary id from the page.
 */
const { ipcMain } = require('electron');

const APP_ID = 480; // Spacewar, Valve's free test app, until the game has its own app id
const MAX_PLAYERS = 4;
const MAX_MESSAGE_BYTES = 900_000; // client/src/coop/protocol.ts MAX_MESSAGE_BYTES
const UNRELIABLE_MAX = 1200; // Steam: an unreliable packet can't be larger (steamworks.js networking.SendType)
const RELIABLE_MAX = 1024 * 1024; // Steam: a reliable packet can't be larger than 1 MB
const MAGIC = Buffer.from([0xae, 0x01]); // our packets start with this; anything else is dropped
const POLL_MS = 16;
const MAX_PACKETS_PER_TICK = 256;
const MAX_BYTES_PER_TICK = 8 * 1024 * 1024;

// steamworks.js 0.4.0 const enums (client.d.ts), as numbers: const enums don't exist at run time.
const LobbyType = { FriendsOnly: 1 };
const PROTOCOL = '2'; // lobby data version: '2' is the pre-game lobby (the adventure may be chosen later)
const SendType = { UnreliableNoDelay: 1, Reliable: 2 };

const STEAM_ID = /^\d{1,20}$/;
const SCENARIO_ID = /^[a-z0-9][a-z0-9_-]{0,63}$/i;
const HASH = /^[a-z0-9]{1,32}$/i; // client/src/coop/stateHash.ts scenarioHash: base 36
const MAX_U64 = (1n << 64n) - 1n;
const ORIGIN = 'app://game/';

/** A decimal Steam id string, or null. */
function steamId(v) {
  if (typeof v !== 'string' || !STEAM_ID.test(v)) return null;
  const n = BigInt(v);
  return n > 0n && n <= MAX_U64 ? n : null;
}

/** A lobby id: a Steam id whose account type (bits 52-55) is 8, a chat room. */
function lobbyId(v) {
  const n = steamId(v);
  return n !== null && ((n >> 52n) & 0xfn) === 8n ? n : null;
}

/**
 * An adventure argument: { scenario, hash } with both or neither (neither = none chosen yet), or, where `nullable`,
 * null. Answers { adventure } (null for none) or { bad: reason }.
 */
function adventureArg(info, nullable) {
  if (info === null && nullable) return { adventure: null };
  if (!info || typeof info !== 'object' || Array.isArray(info)) return { bad: 'bad request' };
  const keys = Object.keys(info);
  if (keys.some((k) => k !== 'scenario' && k !== 'hash')) return { bad: 'bad request' };
  const { scenario, hash } = info;
  if (scenario === undefined && hash === undefined) return { adventure: null };
  if (typeof scenario !== 'string' || !SCENARIO_ID.test(scenario)) return { bad: 'bad adventure id' };
  if (typeof hash !== 'string' || !HASH.test(hash)) return { bad: 'bad adventure version' };
  return { adventure: { scenario, hash } };
}

/** `+connect_lobby <id>` (or `+connect_lobby=<id>`) in a command line, as a checked lobby id string, or null. */
function connectLobbyArg(argv) {
  if (!Array.isArray(argv)) return null;
  for (let i = 0; i < argv.length; i++) {
    const a = String(argv[i]);
    let v = null;
    if (a === '+connect_lobby') v = argv[i + 1];
    else if (a.startsWith('+connect_lobby=')) v = a.slice('+connect_lobby='.length);
    if (v !== null && v !== undefined) {
      const n = lobbyId(String(v));
      if (n !== null) return n.toString();
    }
  }
  return null;
}

function createSteam({ getWindow, log = () => {} }) {
  let client = null;
  let reason = 'Steam is turned off (ADVENTURE_STEAM=0)';
  let poll = null;

  let lobby = null; // steamworks.js Lobby
  let isHost = false;
  let members = new Set(); // decimal strings, ourselves included
  let owner = null; // decimal string
  let lastRefresh = 0;
  const offered = new Set(); // lobby ids Steam offered us (invites, +connect_lobby)
  let pendingJoin = null; // an offered lobby not yet handed to the page
  let joinSubscribed = false; // the page has asked for pending joins since it loaded
  const decoder = new TextDecoder('utf-8', { fatal: true });
  // Lobby changes run one at a time, so a leave can't land in the middle of a create or join and be undone by it.
  let queue = Promise.resolve();
  const serial = (fn) => { const run = queue.then(fn, fn); queue = run.catch(() => {}); return run; };

  const selfId = () => (client ? client.localplayer.getSteamId().steamId64.toString() : null);

  function init() {
    if (process.env.ADVENTURE_STEAM === '0') return false;
    try {
      const steamworks = require('steamworks.js');
      client = steamworks.init(APP_ID); // also pumps Steam callbacks at 30 Hz on its own timer
      steamworks.electronEnableSteamOverlay(); // must run before app 'ready' (adds Chromium switches)
      register(steamworks.SteamCallback);
      poll = setInterval(pump, POLL_MS);
      log(`Steam: signed in as ${client.localplayer.getName()}`);
      return true;
    } catch (e) {
      client = null;
      reason = 'Steam is not running';
      log(`Steam: unavailable (${e && e.message ? e.message : e})`);
      return false;
    }
  }

  function send(channel, ...args) {
    const win = getWindow();
    if (win && !win.isDestroyed()) win.webContents.send(channel, ...args);
  }

  function refreshMembers(force) {
    if (!lobby) { members = new Set(); owner = null; return; }
    const now = Date.now();
    if (!force && now - lastRefresh < 250) return; // a flood of strangers' packets can't make us spin on this
    lastRefresh = now;
    try {
      members = new Set(lobby.getMembers().slice(0, MAX_PLAYERS * 2).map((m) => m.steamId64.toString()));
      owner = lobby.getOwner().steamId64.toString();
      isHost = owner === selfId();
    } catch (e) { log(`Steam: members unavailable (${e.message})`); }
  }

  function emitMembers() { send('steam:members', [...members]); }

  /** Whether `id` (decimal string) may talk to us and we to them: a lobby member, and the owner if we're a guest. */
  function allowed(id) {
    if (!lobby || id === selfId()) return false;
    if (!members.has(id)) refreshMembers(false);
    if (!members.has(id)) return false;
    return isHost || id === owner;
  }

  function offer(id) {
    offered.add(id);
    if (joinSubscribed) send('steam:join-request', id);
    else pendingJoin = id;
  }

  function register(SteamCallback) {
    const cb = client.callback;
    cb.register(SteamCallback.GameLobbyJoinRequested, (v) => {
      const id = lobbyId(String(v && v.lobby_steam_id));
      if (id !== null) offer(id.toString());
    });
    cb.register(SteamCallback.P2PSessionRequest, (v) => {
      const remote = v && typeof v.remote === 'bigint' ? v.remote : null;
      if (remote === null) return;
      refreshMembers(true);
      if (allowed(remote.toString())) client.networking.acceptP2PSession(remote);
      else log(`Steam: refused a P2P session from a non-member`);
    });
    cb.register(SteamCallback.LobbyChatUpdate, (v) => {
      if (!lobby || !v || v.lobby !== lobby.id) return;
      refreshMembers(true);
      emitMembers();
    });
  }

  /** Reads every waiting packet (bounded per tick); hands our members' messages to the page, drops the rest. */
  function pump() {
    if (!client) return;
    let bytes = 0;
    for (let i = 0; i < MAX_PACKETS_PER_TICK && bytes < MAX_BYTES_PER_TICK; i++) {
      let size = 0;
      try { size = client.networking.isP2PPacketAvailable(); } catch { return; }
      if (!size) return;
      let pkt;
      try { pkt = client.networking.readP2PPacket(size); } catch (e) { log(`Steam: read failed (${e.message})`); return; }
      bytes += size;
      const from = pkt && pkt.steamId ? pkt.steamId.steamId64.toString() : null;
      const data = pkt && Buffer.isBuffer(pkt.data) ? pkt.data : null;
      if (!from || !data || !allowed(from)) continue;
      if (data.length < MAGIC.length || data.length > MAGIC.length + MAX_MESSAGE_BYTES) continue;
      if (data[0] !== MAGIC[0] || data[1] !== MAGIC[1]) continue;
      let text;
      try { text = decoder.decode(data.subarray(MAGIC.length)); } catch { continue; } // not UTF-8: dropped
      send('steam:message', from, text);
    }
  }

  function leave() {
    if (lobby) { try { lobby.leave(); } catch { /* already gone */ } }
    lobby = null; isHost = false; owner = null; members = new Set();
  }

  // ---- the calls the page makes (each already checked by the IPC layer below) ----

  function available() {
    if (!client) return { ok: false, reason };
    try { return { ok: true, id: selfId(), name: String(client.localplayer.getName()).slice(0, 64) }; }
    catch (e) { return { ok: false, reason: 'Steam is not responding' }; }
  }

  /** Writes the lobby's adventure (or clears it: null). Only the owner can write lobby data. */
  function writeAdventure(l, adventure) {
    if (adventure) return l.mergeFullData({ scenario: adventure.scenario, hash: adventure.hash });
    l.deleteData('scenario');
    l.deleteData('hash');
    return true;
  }

  /**
   * A friends-only lobby for up to four, with or without an adventure chosen yet (a pre-game lobby). Hosting while
   * already hosting keeps that lobby (its adventure updated); hosting while a guest elsewhere makes the new lobby
   * first and only then leaves the old one.
   */
  async function hostLobby(adventure) {
    if (!client) return { ok: false, reason };
    if (lobby && isHost) {
      try { writeAdventure(lobby, adventure); return { ok: true, lobby: lobby.id.toString() }; }
      catch { return { ok: false, reason: "Couldn't update the Steam lobby" }; }
    }
    let l = null;
    try {
      l = await client.matchmaking.createLobby(LobbyType.FriendsOnly, MAX_PLAYERS);
      const data = { protocol: PROTOCOL, host: selfId() };
      if (adventure) Object.assign(data, adventure);
      if (!l.mergeFullData(data)) throw new Error('lobby data not set');
      l.setJoinable(true);
    } catch (e) {
      if (l) { try { l.leave(); } catch { /* gone */ } }
      return { ok: false, reason: "Couldn't make a Steam lobby" };
    }
    leave(); // the guest's old lobby, now that the new one stands
    lobby = l;
    refreshMembers(true);
    emitMembers();
    return { ok: true, lobby: l.id.toString() };
  }

  function setLobbyAdventure(adventure) {
    if (!client || !lobby || !isHost) return false;
    try { return writeAdventure(lobby, adventure) !== false; } catch { return false; }
  }

  function invite() {
    if (!client || !lobby || !isHost) return false;
    try { lobby.openInviteDialog(); return true; } catch { return false; }
  }

  /** The lobby's facts as joinLobby answers them, or a reason to refuse it. */
  function lobbyFacts(l, lobbyOwner) {
    if (l.getData('protocol') !== PROTOCOL) return { reason: 'your friend has a different version of the game' };
    if (!lobbyOwner || lobbyOwner === selfId()) return { reason: 'the lobby has no host' };
    if (l.getData('host') !== lobbyOwner) return { reason: "the lobby's host has left" };
    const scenario = l.getData('scenario');
    const hash = l.getData('hash');
    const r = { ok: true, host: lobbyOwner };
    if (scenario === null && hash === null) return r; // no adventure chosen yet
    if (typeof scenario !== 'string' || !SCENARIO_ID.test(scenario)) return { reason: 'the lobby names a bad adventure' };
    if (typeof hash !== 'string' || !HASH.test(hash)) return { reason: 'the lobby names a bad adventure version' };
    return { ...r, scenario, hash };
  }

  /**
   * Joins a lobby Steam offered. The lobby we're in (if any) is left only once the new one has been joined and
   * checked; a lobby that fails the checks is left again and the old one kept.
   */
  async function joinLobby(id) {
    if (!client) return { ok: false, reason };
    if (lobby && lobby.id.toString() === id) {
      refreshMembers(true);
      const f = lobbyFacts(lobby, owner);
      return f.ok ? f : { ok: false, reason: f.reason };
    }
    if (!offered.has(id)) return { ok: false, reason: 'That invitation is not from Steam' };
    let l = null;
    try {
      l = await client.matchmaking.joinLobby(BigInt(id));
      const lobbyOwner = l.getOwner().steamId64.toString();
      const count = l.getMembers().length;
      const f = lobbyFacts(l, lobbyOwner);
      if (!f.ok) { l.leave(); return { ok: false, reason: f.reason }; }
      if (count > MAX_PLAYERS) { l.leave(); return { ok: false, reason: 'the game is full' }; }
      offered.delete(id);
      leave(); // the old lobby, now that the new one checks out
      lobby = l;
      refreshMembers(true);
      emitMembers();
      return f;
    } catch (e) {
      if (l) { try { l.leave(); } catch { /* gone */ } }
      return { ok: false, reason: "the lobby couldn't be joined (it may have closed)" };
    }
  }

  function sendTo(to, text, reliable) {
    if (!client || !allowed(to)) return;
    const payload = Buffer.concat([MAGIC, Buffer.from(text, 'utf8')]);
    if (payload.length > RELIABLE_MAX) return;
    // A cursor that fits goes unreliable (never queued behind other messages); anything bigger goes reliably.
    const type = !reliable && payload.length <= UNRELIABLE_MAX ? SendType.UnreliableNoDelay : SendType.Reliable;
    try { client.networking.sendP2PPacket(BigInt(to), type, payload); } catch (e) { log(`Steam: send failed (${e.message})`); }
  }

  // ---- IPC: the only way in from the page ----

  /** The call comes from the main window's top frame, showing the game. */
  function trusted(event) {
    const win = getWindow();
    const frame = event.senderFrame;
    return !!(win && !win.isDestroyed() && event.sender === win.webContents && frame
      && frame === event.sender.mainFrame && typeof frame.url === 'string' && frame.url.startsWith(ORIGIN));
  }

  function handle(channel, fn) {
    ipcMain.handle(channel, (event, ...args) => {
      if (!trusted(event)) throw new Error('refused');
      return fn(...args);
    });
  }

  function listen() {
    handle('steam:available', () => available());
    handle('steam:host', (info) => {
      const a = adventureArg(info, false);
      return a.bad ? { ok: false, reason: a.bad } : serial(() => hostLobby(a.adventure));
    });
    handle('steam:set-adventure', (info) => {
      const a = adventureArg(info, true);
      return a.bad ? false : serial(() => setLobbyAdventure(a.adventure));
    });
    handle('steam:invite', () => invite());
    handle('steam:join', (id) => {
      const n = lobbyId(id);
      if (n === null) return { ok: false, reason: 'bad lobby id' };
      const lobbyStr = n.toString();
      return serial(() => joinLobby(lobbyStr));
    });
    handle('steam:leave', () => serial(() => { leave(); }));
    handle('steam:pending-join', () => {
      joinSubscribed = true;
      const id = pendingJoin;
      pendingJoin = null;
      return id;
    });
    ipcMain.on('steam:send', (event, to, text, reliable) => {
      if (!trusted(event)) return;
      if (steamId(to) === null || typeof text !== 'string' || typeof reliable !== 'boolean') return;
      if (text.length > MAX_MESSAGE_BYTES || Buffer.byteLength(text, 'utf8') > MAX_MESSAGE_BYTES) return;
      sendTo(to, text, reliable);
    });
  }

  /**
   * The page reloaded: it asks for pending joins again. The lobby is kept: only leaveLobby() (or quitting the app)
   * leaves it, since one lobby lasts across several games.
   */
  function pageReset() {
    joinSubscribed = false;
  }

  function shutdown() {
    leave();
    if (poll) clearInterval(poll);
    poll = null;
  }

  return { init, listen, offer, pageReset, shutdown, get up() { return !!client; } };
}

module.exports = { createSteam, connectLobbyArg, adventureArg, lobbyId, steamId };
