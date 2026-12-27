/**
 * The game's Steam bridge: window.adventureSteam, the SteamBridge interface in client/src/coop/transport.ts.
 *
 * Runs sandboxed (it can require only 'electron'). It exposes a handful of functions, never ipcRenderer itself,
 * talks to the main process (steam.cjs, workshop.cjs) over named channels only, and checks every argument here and
 * again there.
 *
 * Every promise it hands the game resolves with the shape SteamBridge promises and never rejects: a call main
 * refused or that failed answers { ok: false, reason } or false (useLobby relies on invite() resolving false to clear
 * its "choosing" seat). Events from main are checked before any listener sees them; a listener that throws doesn't
 * stop the others.
 */
const { contextBridge, ipcRenderer } = require('electron');

const STEAM_ID = /^\d{1,20}$/;
const ADVENTURE_ID = /^[a-z0-9][a-z0-9_-]{0,63}$/i;
const HASH = /^[a-z0-9]{1,32}$/i;
const MAX_MESSAGE_BYTES = 900_000;
const encoder = new TextEncoder();

/**
 * { adventure, hash } with both or neither (neither: no adventure chosen yet), or null where `nullable`.
 * Answers { value } (a fresh object holding only those two keys, or null) or null when it's bad.
 */
function adventure(info, nullable) {
  try { return adventureOf(info, nullable); } catch { return null; } // a getter that throws: bad
}

function adventureOf(info, nullable) {
  if (info === null) return nullable ? { value: null } : null;
  if (!info || typeof info !== 'object' || Array.isArray(info)) return null;
  const { adventure, hash } = info;
  if (adventure === undefined && hash === undefined) return { value: nullable ? null : {} };
  if (typeof adventure !== 'string' || !ADVENTURE_ID.test(adventure) || typeof hash !== 'string' || !HASH.test(hash)) return null;
  return { value: { adventure, hash } };
}

const isId = (v) => typeof v === 'string' && STEAM_ID.test(v);
const fits = (s) => typeof s === 'string' && s.length <= MAX_MESSAGE_BYTES && encoder.encode(s).length <= MAX_MESSAGE_BYTES;
const text = (v, fallback) => (typeof v === 'string' && v ? v.slice(0, 200) : fallback);

/** main's answer to a lobby call (host or join), with only the fields SteamBridge names, or { ok: false, reason }. */
function lobbyAnswer(r, keys, fallback) {
  if (!r || typeof r !== 'object' || r.ok !== true) return { ok: false, reason: text(r && r.reason, fallback) };
  const out = { ok: true };
  for (const k of keys) if (typeof r[k] === 'string') out[k] = r[k];
  return out;
}

/** main's answer to available(): { ok: true, id, name } with a Steam id, else { ok: false, reason }. */
function availableAnswer(r) {
  if (r && typeof r === 'object' && r.ok === true && isId(r.id)) return { ok: true, id: r.id, name: text(r.name, 'Player').slice(0, 64) };
  return { ok: false, reason: text(r && r.reason, 'Steam is not available') };
}

/** ipcRenderer.invoke that never rejects: a refusal or failure answers `onError`. */
const ask = (channel, onError, ...args) => {
  try { return ipcRenderer.invoke(channel, ...args).catch(() => onError); } catch { return Promise.resolve(onError); }
};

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

const NO_STEAM = "Couldn't reach Steam";

// ---- the Workshop (workshop.cjs): the list main answers, kept to the shape the game reads ----
const ITEM_ID = /^\d{1,20}$/;
const WS_STATES = new Set(['installed', 'downloading', 'queued', 'invalid']);
const MAX_ITEMS = 500;

/** One item from main, as a fresh object with only the known fields, or null. */
function workshopItem(x) {
  if (!x || typeof x !== 'object' || !isItem(x.item) || x.id !== `ws-${x.item}` || !WS_STATES.has(x.state)) return null;
  const out = { item: x.item, id: x.id, state: x.state };
  if (typeof x.title === 'string' && x.title) out.title = x.title.slice(0, 128);
  if (typeof x.reason === 'string' && x.reason) out.reason = x.reason.slice(0, 200);
  if (typeof x.progress === 'number' && x.progress >= 0 && x.progress <= 1) out.progress = x.progress;
  if (x.needsUpdate === true) out.needsUpdate = true;
  if (x.state === 'installed' && Number.isSafeInteger(x.updated) && x.updated > 0) out.updated = x.updated;
  return out;
}

const FETCH_REASONS = new Set(['no-steam', 'bad-item', 'not-named', 'too-many', 'subscribe-failed', 'failed']);
/** main's answer to workshopFetch(): { ok: true, item } (checked like a listed item) or { ok: false, reason } (a code). */
function workshopFetch(r, want) {
  try {
    if (r && typeof r === 'object' && r.ok === true) {
      const it = workshopItem(r.item);
      return it && it.item === want ? { ok: true, item: it } : { ok: false, reason: 'failed' };
    }
    return { ok: false, reason: r && FETCH_REASONS.has(r.reason) ? r.reason : 'failed' };
  } catch { return { ok: false, reason: 'failed' }; }
}
const isItem = (v) => typeof v === 'string' && ITEM_ID.test(v);

function workshopList(r) {
  try {
    if (!r || typeof r !== 'object' || r.ok !== true || !Array.isArray(r.items)) return { ok: false, reason: text(r && r.reason, NO_STEAM) };
    return { ok: true, items: r.items.slice(0, MAX_ITEMS).map(workshopItem).filter(Boolean) };
  } catch { return { ok: false, reason: NO_STEAM }; }
}

// ---- browsing the Workshop (workshop.cjs browse/subscribe/preview): a stranger's words, checked again here ----
const SORTS = new Set(['popular', 'newest', 'trending', 'subscribed']);
const TAG = /^[^\u0000-\u001f\u007f]{1,24}$/;
const BROWSE_REASONS = new Set(['bad-request', 'no-steam', 'busy', 'failed']);
const SUBSCRIBE_REASONS = new Set(['bad-item', 'not-listed', 'no-steam', 'busy', 'failed']);
const DATA_URL = /^data:image\/(?:png|jpeg|gif|webp);base64,[A-Za-z0-9+/]+={0,2}$/;
const MAX_PREVIEW_CHARS = 1_500_000; // a 1 MB picture in base64, and a little
const words = (v, max) => (typeof v === 'string' && v && !/[\u0000-\u001f\u007f]/.test(v) ? Array.from(v).slice(0, max).join('') : '');
const whole = (v, max) => (Number.isSafeInteger(v) && v >= 0 && v <= max ? v : undefined);

/** The page's browse request, checked (main checks it again against its own tag list). */
function browseRequest(q) {
  try {
    if (!q || typeof q !== 'object' || Array.isArray(q) || !SORTS.has(q.sort)) return null;
    const page = q.page === undefined ? 1 : q.page;
    if (!Number.isInteger(page) || page < 1 || page > 200) return null;
    const tags = q.tags === undefined ? [] : q.tags;
    if (!Array.isArray(tags) || tags.length > 5 || !tags.every((t) => typeof t === 'string' && TAG.test(t))) return null;
    return { sort: q.sort, tags: tags.slice(), page };
  } catch { return null; }
}

/** One browsed item, as a fresh object with only the known fields, or null. */
function browseItem(x) {
  if (!x || typeof x !== 'object' || !isItem(x.item)) return null;
  const out = { item: x.item, title: words(x.title, 128) || `Workshop adventure ${x.item}`, tags: [], preview: x.preview === true };
  const d = words(x.description, 300);
  if (d) out.description = d;
  if (Array.isArray(x.tags)) for (const t of x.tags.slice(0, 10)) { const w = words(t, 24); if (w) out.tags.push(w); }
  for (const k of ['subscribers', 'upvotes', 'downvotes']) { const n = whole(x[k], Number.MAX_SAFE_INTEGER); if (n !== undefined) out[k] = n; }
  const u = whole(x.updated, 9_999_999_999);
  if (u !== undefined && u > 0) out.updated = u;
  return out;
}

function workshopBrowse(r) {
  try {
    if (!r || typeof r !== 'object' || r.ok !== true || !Array.isArray(r.items)) return { ok: false, reason: r && BROWSE_REASONS.has(r.reason) ? r.reason : 'failed' };
    const page = whole(r.page, 200) || 1, pages = Math.max(page, whole(r.pages, 200) || 1);
    return {
      ok: true, sort: SORTS.has(r.sort) ? r.sort : 'popular', page, pages, total: whole(r.total, 1_000_000) ?? 0,
      tags: Array.isArray(r.tags) ? r.tags.slice(0, 5).filter((t) => typeof t === 'string' && TAG.test(t)) : [],
      tagList: Array.isArray(r.tagList) ? r.tagList.slice(0, 40).filter((t) => typeof t === 'string' && TAG.test(t)) : [],
      items: r.items.slice(0, 50).map(browseItem).filter(Boolean),
    };
  } catch { return { ok: false, reason: 'failed' }; }
}

// ---- the store (store.cjs): which products (DLC: cursor sets, cosmetic only) this account owns ----
const PRODUCT_ID = /^[a-z0-9][a-z0-9-]{0,31}$/;
const isProduct = (v) => typeof v === 'string' && PRODUCT_ID.test(v);
const products = (v) => (Array.isArray(v) ? v.slice(0, 32).filter(isProduct) : []);

/** main's answer to storeOwned(): { ok: true, owned, forSale } with product ids only, else { ok: false, reason }. */
function storeOwned(r) {
  try {
    if (!r || typeof r !== 'object' || r.ok !== true) return { ok: false, reason: text(r && r.reason, NO_STEAM) };
    return { ok: true, owned: products(r.owned), forSale: products(r.forSale) };
  } catch { return { ok: false, reason: NO_STEAM }; }
}

contextBridge.exposeInMainWorld('adventureSteam', {
  available: () => ask('steam:available', null).then(availableAnswer),
  hostLobby: (info) => {
    const a = adventure(info === undefined ? {} : info, false);
    if (!a) return Promise.resolve({ ok: false, reason: 'bad request' });
    return ask('steam:host', null, a.value).then((r) => lobbyAnswer(r, ['lobby'], NO_STEAM));
  },
  setLobbyAdventure: (info) => {
    const a = adventure(info, true);
    return a ? ask('steam:set-adventure', false, a.value).then((r) => r === true) : Promise.resolve(false);
  },
  // the host's pick before Begin, in lobby data: a guest's app gets a Workshop pick only on its host's word
  setLobbyPick: (adventure) => {
    if (adventure !== null && (typeof adventure !== 'string' || !ADVENTURE_ID.test(adventure))) return Promise.resolve(false);
    return ask('steam:set-pick', false, adventure).then((r) => r === true);
  },
  invite: () => ask('steam:invite', false).then((r) => r === true),
  joinLobby: (lobby) => {
    if (!isId(lobby)) return Promise.resolve({ ok: false, reason: 'bad lobby id' });
    return ask('steam:join', null, lobby).then((r) => {
      const a = lobbyAnswer(r, ['host', 'adventure', 'hash'], NO_STEAM);
      return a.ok && !isId(a.host) ? { ok: false, reason: 'the lobby has no host' } : a;
    });
  },
  leaveLobby: () => ask('steam:leave', undefined).then(() => undefined),
  send: (to, data, reliable) => {
    if (!isId(to) || typeof reliable !== 'boolean' || !fits(data)) throw new TypeError('bad message');
    ipcRenderer.send('steam:send', to, data, reliable);
  },
  // the Workshop: the subscribed items (installed ones are adventures `ws-<item>` in the manifest), unsubscribe, and
  // the Workshop page (no item: the app's; an item: its own) in the Steam overlay ('overlay') or in Steam ('steam')
  workshopList: () => ask('workshop:list', null).then(workshopList),
  // a lobby guest gets the Workshop item its host picked (subscribe, download): only one the joined lobby names
  workshopFetch: (item) => (isItem(item) ? ask('workshop:fetch', null, item).then((r) => workshopFetch(r, item)) : Promise.resolve({ ok: false, reason: 'bad-item' })),
  workshopUnsubscribe: (item) => (isItem(item) ? ask('workshop:unsubscribe', false, item).then((r) => r === true) : Promise.resolve(false)),
  // the browse panel: a page of this app's Workshop items (sort, tags, page), subscribing to one it listed, and a
  // listed item's preview picture as a data: URL (fetched by main from Steam's image hosts; the page names the item)
  workshopBrowse: (q) => {
    const r = browseRequest(q);
    return r ? ask('workshop:browse', null, r).then(workshopBrowse) : Promise.resolve({ ok: false, reason: 'bad-request' });
  },
  workshopSubscribe: (item) => {
    if (!isItem(item)) return Promise.resolve({ ok: false, reason: 'bad-item' });
    return ask('workshop:subscribe', null, item).then((r) => {
      if (r && typeof r === 'object' && r.ok === true) return { ok: true };
      return { ok: false, reason: r && SUBSCRIBE_REASONS.has(r.reason) ? r.reason : 'failed' };
    });
  },
  workshopPreview: (item) => (isItem(item)
    ? ask('workshop:preview', null, item).then((r) => (typeof r === 'string' && r.length <= MAX_PREVIEW_CHARS && DATA_URL.test(r) ? r : null))
    : Promise.resolve(null)),
  workshopOpen: (item, how) => {
    if ((item !== null && !isItem(item)) || (how !== 'overlay' && how !== 'steam')) return Promise.resolve(false);
    return ask('workshop:open', false, item, how).then((r) => r === true);
  },
  // the store: what this account owns, and a product's store page in the Steam overlay ('overlay') or Steam ('steam')
  storeOwned: () => ask('store:owned', null).then(storeOwned),
  storeBuy: (product, how) => {
    if (!isProduct(product) || (how !== 'overlay' && how !== 'steam')) return Promise.resolve(false);
    return ask('store:buy', false, product, how).then((r) => r === true);
  },
  onMessage: (cb) => onMessage(cb),
  onMembers: (cb) => onMembers(cb),
  onJoinRequest: (cb) => {
    const off = subscribeJoin(cb);
    // An invitation that launched the app (+connect_lobby) or came before the game was listening: hand it over once.
    if (!askedPending) {
      askedPending = true;
      // Given to whoever listens when it arrives (a callback that unsubscribed meanwhile doesn't get it).
      ask('steam:pending-join', null).then((lobby) => subscribeJoin.dispatch(lobby));
    }
    return off;
  },
});
