/**
 * Steam Workshop in the desktop app's main process (milestone 6 of docs/STEAM.md): the adventures a player subscribes
 * to, checked and served like any other adventure folder, behind three IPC calls (preload.cjs exposes them to the
 * game as window.adventureSteam.workshopList / workshopUnsubscribe / workshopOpen).
 *
 * A Workshop item is a folder Steam downloads: an adventure package unzipped (adventure.json at its root, plus its
 * pictures, sounds and fonts). It is made by a stranger, so everything in it is untrusted data:
 *  - checkFolder() reads it before it is listed: no links (a symlink or junction anywhere refuses the item), no
 *    script, page or program files (.js, .html, .exe, ...: refused), bounded counts, sizes and depth, and a
 *    adventure.json that parses as an adventure (an object with metadata and views). The same check gates
 *    tools/publish-workshop.mjs, so a builder finds out before uploading.
 *  - The game sees an item as the adventure id `ws-<item id>`: its adventure.json is served from the checked copy, with
 *    metadata.id set to that id (it can't pose as a showcase or another item, and its saves are its own) and the
 *    fields only shipped adventures may use (showcase, highlight, menu_audio, dev_skip) removed.
 *  - Files are served only from inside the item's real folder (resolved again on every request), only with a picture,
 *    sound, video, font or text type (fileType()), and with a sandboxing Content-Security-Policy (main.cjs).
 *  - The page's arguments are checked here: an item id must be one Steam lists as subscribed right now.
 * Nothing Steam does may throw into the main process: every call is caught; the IPC handlers never reject.
 *
 * A co-op lobby (milestone 8): when the host picks a Workshop adventure, a guest's app gets that same item
 * (workshopFetch: subscribe, then download at high priority). Only an item the lobby this player joined names, in
 * lobby data its host wrote (steam.cjs lobbyNames: never the page's word alone), and at most LIMITS.lobbyFetches
 * new subscriptions a run. The item is then listed, checked and served like any other.
 *
 * ADVENTURE_WORKSHOP_FAKE=<folder> stands in for Steam's Workshop (each sub-folder named by digits is a subscribed,
 * installed item; each digit-named folder under <folder>/available is on the Workshop, not subscribed: subscribing
 * "downloads" it over about two seconds): the smoke test and play tests without a Steam account use it.
 */
const fs = require('node:fs');
const path = require('node:path');

const ITEM_ID = /^\d{1,20}$/;
const WS_ID = /^ws-(\d{1,20})$/;
const MAX_U64 = (1n << 64n) - 1n;

// steamworks.js 0.4.0 workshop.state() bits: ISteamUGC EItemState (Steamworks docs, client.d.ts's example: 9 = 1 + 8)
const ItemState = { Subscribed: 1, LegacyItem: 2, Installed: 4, NeedsUpdate: 8, Downloading: 16, DownloadPending: 32 };

const LIMITS = {
  items: 500, // subscribed items looked at
  files: 5000, // files in one adventure
  dirs: 1000,
  depth: 12, // folders deep
  fileBytes: 256 * 1024 * 1024, // one file (a long music track or a video)
  totalBytes: 1024 * 1024 * 1024, // the whole adventure
  adventureBytes: 32 * 1024 * 1024, // adventure.json (The Harvest's is about 2.5 MB)
  pathChars: 240, // one path inside the folder
  lobbyFetches: 20, // new subscriptions a lobby may make in one run (a host switching picks is fine; a flood is not)
};
const CALL_TIMEOUT_MS = 20_000;

/** What may be served from an adventure folder, by extension, with its Content-Type. Anything else is never served. */
/** The adventure file's name before Adventure Engine called its games adventures (Dec 2026): still read, never served raw. */
const LEGACY_JSON = 'scenario.json';

const SERVE_TYPES = {
  png: 'image/png', webp: 'image/webp', jpg: 'image/jpeg', jpeg: 'image/jpeg', gif: 'image/gif', avif: 'image/avif',
  svg: 'image/svg+xml',
  mp3: 'audio/mpeg', wav: 'audio/wav', ogg: 'audio/ogg', oga: 'audio/ogg', opus: 'audio/ogg', m4a: 'audio/mp4',
  aac: 'audio/aac', flac: 'audio/flac',
  mp4: 'video/mp4', webm: 'video/webm', m4v: 'video/mp4',
  woff: 'font/woff', woff2: 'font/woff2', ttf: 'font/ttf', otf: 'font/otf',
  json: 'application/json', md: 'text/plain; charset=utf-8', txt: 'text/plain; charset=utf-8',
};

/**
 * Files an adventure never needs and that could run as code somewhere (in the page, the shell or the OS): one of
 * these anywhere in a Workshop folder refuses the whole item.
 */
const REFUSED = new Set([
  'js', 'mjs', 'cjs', 'jsx', 'ts', 'tsx', 'wasm', 'html', 'htm', 'xhtml', 'shtml', 'xht', 'xml', 'xsl', 'xslt', 'hta',
  'php', 'asp', 'aspx', 'jsp', 'cgi', 'pl', 'py', 'pyc', 'pyw', 'rb', 'lua', 'sh', 'bash', 'zsh', 'command', 'bat',
  'cmd', 'ps1', 'psm1', 'vbs', 'vbe', 'wsf', 'wsh', 'jse', 'scr', 'exe', 'com', 'msi', 'msp', 'dll', 'sys', 'so',
  'dylib', 'node', 'jar', 'class', 'apk', 'app', 'lnk', 'url', 'desktop', 'reg', 'inf', 'cpl', 'scf', 'appref-ms',
  'swf', 'pdf', 'chm', 'hlp', 'docm', 'xlsm', 'pptm', 'iso', 'img', 'vhd', 'vhdx',
]);
/** Left alone (not served, not refused): what operating systems drop into folders. */
const IGNORED = /^(\.DS_Store|Thumbs\.db|desktop\.ini|\._.*)$/i;

const errText = (e) => (e && typeof e.message === 'string' ? e.message : String(e));
const ext = (name) => { const m = /\.([^./\\]+)$/.exec(name); return m ? m[1].toLowerCase() : ''; };

/** The Content-Type an adventure file is served with, or null when it is never served. */
function fileType(name) {
  return Object.prototype.hasOwnProperty.call(SERVE_TYPES, ext(name)) ? SERVE_TYPES[ext(name)] : null;
}

/** A Workshop item id (decimal string, 1 to 2^64-1) as a canonical string, or null. */
function itemId(v) {
  if (typeof v !== 'string' || !ITEM_ID.test(v)) return null;
  const n = BigInt(v);
  return n > 0n && n <= MAX_U64 ? n.toString() : null;
}

/** `rel` inside `root`, or null when it would climb out of it (or is absolute, or holds a NUL). */
function inside(root, rel) {
  if (typeof rel !== 'string' || rel.includes('\0') || path.isAbsolute(rel) || rel.split(/[\\/]/).includes('..')) return null;
  const p = path.resolve(root, '.' + path.sep + rel);
  return p === root || p.startsWith(root + path.sep) ? p : null;
}

/** The real path of `file` if it is a regular file whose real path is still inside the real folder `realRoot`. */
function realFileInside(realRoot, file) {
  try {
    const real = fs.realpathSync(file);
    if (!real.startsWith(realRoot + path.sep)) return null;
    return fs.statSync(real).isFile() ? real : null;
  } catch { return null; }
}

/** A path an adventure may name for a picture or video: relative, plain characters, never climbing out. */
const SAFE_REF = /^(?!.*\.\.)(?![\\/])[A-Za-z0-9_\-./ ]{1,200}$/;

/**
 * The adventure.json text of an adventure as the game is given it, or { reason }. Checks it is an adventure (an object
 * with a metadata object and at least one view) and sets metadata.id to `id`; `untrusted` (a Workshop item) also
 * removes what only a shipped adventure may use, and any cover path that isn't a plain relative path. `name` is the
 * file's name in the folder, for the reasons (an older package's scenario.json).
 */
function adventureFor(text, id, untrusted, name = 'adventure.json') {
  let s;
  try { s = JSON.parse(text.replace(/^\uFEFF/, '')); } catch (e) { return { reason: `${name} is not valid JSON (${errText(e).slice(0, 120)})` }; }
  if (!s || typeof s !== 'object' || Array.isArray(s)) return { reason: `${name} doesn't describe an adventure` };
  if (!s.metadata || typeof s.metadata !== 'object' || Array.isArray(s.metadata)) return { reason: `${name} has no metadata` };
  if (!Array.isArray(s.views) || s.views.length === 0) return { reason: `${name} has no views (rooms)` };
  const meta = s.metadata;
  if (typeof meta.title !== 'string' || !meta.title.trim()) return { reason: `${name} has no metadata.title` };
  meta.id = id;
  if (untrusted) {
    for (const k of ['showcase', 'highlight', 'menu_audio', 'menu_audio_volume']) delete meta[k];
    if (meta.cover !== undefined && !(typeof meta.cover === 'string' && SAFE_REF.test(meta.cover))) delete meta.cover;
    if (meta.cover_video !== undefined) {
      const list = (Array.isArray(meta.cover_video) ? meta.cover_video : [meta.cover_video]).filter((v) => typeof v === 'string' && SAFE_REF.test(v));
      if (list.length) meta.cover_video = list; else delete meta.cover_video;
    }
    if (s.setting && typeof s.setting === 'object' && !Array.isArray(s.setting)) delete s.setting.dev_skip;
  }
  try { return { json: JSON.stringify(s), title: meta.title.trim().slice(0, 128) }; } catch (e) { return { reason: `${name} can't be read (${errText(e).slice(0, 120)})` }; }
}

/**
 * Checks a folder as an adventure package from a stranger. Answers { ok: true, root (its real path), files, bytes,
 * adventure (the game's copy of adventure.json, as text), title } or { ok: false, reason }. `id` is the adventure id it
 * will be served as. Never follows a link, never reads more than LIMITS allow, never throws.
 */
function checkFolder(folder, id, limits = LIMITS) {
  try { return check(folder, id, limits); } catch (e) { return { ok: false, reason: `the folder can't be read (${errText(e).slice(0, 120)})` }; }
}

function check(folder, id, limits) {
  if (typeof folder !== 'string' || !folder || folder.includes('\0')) return { ok: false, reason: 'no folder' };
  let st;
  try { st = fs.lstatSync(folder); } catch { return { ok: false, reason: 'the folder is missing' }; }
  if (st.isSymbolicLink()) return { ok: false, reason: 'the folder is a link' };
  if (!st.isDirectory()) return { ok: false, reason: 'not a folder' };
  const root = fs.realpathSync(folder);
  let files = 0, dirs = 0, bytes = 0, adventureSize = -1, legacySize = -1;
  const stack = [{ dir: root, rel: '', depth: 0 }];
  while (stack.length) {
    const { dir, rel, depth } = stack.pop();
    if (depth > limits.depth) return { ok: false, reason: `folders nested more than ${limits.depth} deep` };
    if (++dirs > limits.dirs) return { ok: false, reason: `more than ${limits.dirs} folders` };
    const entries = fs.readdirSync(dir, { withFileTypes: true });
    for (const e of entries) {
      const name = e.name;
      const relPath = rel ? `${rel}/${name}` : name;
      if (relPath.length > limits.pathChars) return { ok: false, reason: `a path longer than ${limits.pathChars} characters` };
      if (/[\0<>:"|?*\\]/.test(name) || name === '.' || name === '..') return { ok: false, reason: `a file name the engine can't use (${relPath.slice(0, 80)})` };
      const full = path.join(dir, name);
      const l = fs.lstatSync(full); // never follows a link
      if (l.isSymbolicLink() || e.isSymbolicLink()) return { ok: false, reason: `it holds a link (${relPath.slice(0, 80)}), which could point outside it` };
      if (l.isDirectory()) { stack.push({ dir: full, rel: relPath, depth: depth + 1 }); continue; }
      if (!l.isFile()) return { ok: false, reason: `it holds something that isn't a file (${relPath.slice(0, 80)})` };
      if (REFUSED.has(ext(name))) return { ok: false, reason: `it holds a script or program (${relPath.slice(0, 80)}); an adventure is data only` };
      if (++files > limits.files) return { ok: false, reason: `more than ${limits.files} files` };
      if (l.size > limits.fileBytes) return { ok: false, reason: `a file over ${Math.round(limits.fileBytes / 1048576)} MB (${relPath.slice(0, 80)})` };
      bytes += l.size;
      if (bytes > limits.totalBytes) return { ok: false, reason: `over ${Math.round(limits.totalBytes / 1048576)} MB in all` };
      if (relPath === 'adventure.json') adventureSize = l.size;
      else if (relPath === LEGACY_JSON) legacySize = l.size;
    }
  }
  // adventure.json first; a package made before the rename has scenario.json instead (LEGACY_JSON)
  const main = adventureSize >= 0 ? 'adventure.json' : legacySize >= 0 ? LEGACY_JSON : null;
  const mainSize = adventureSize >= 0 ? adventureSize : legacySize;
  if (!main) return { ok: false, reason: 'no adventure.json at the top of the folder' };
  if (mainSize > limits.adventureBytes) return { ok: false, reason: `${main} is over ${Math.round(limits.adventureBytes / 1048576)} MB` };
  const text = fs.readFileSync(path.join(root, main), 'utf8');
  const s = adventureFor(text, id, true, main);
  if (s.reason) return { ok: false, reason: s.reason };
  return { ok: true, root, files, bytes, adventure: s.json, title: s.title };
}

/**
 * A stand-in for steamworks.js's workshop namespace, backed by a folder (ADVENTURE_WORKSHOP_FAKE): every sub-folder
 * named by digits is a subscribed, installed item; unsubscribe() hides it for this run.
 */
function folderWorkshop(dir, downloadMs = 2000) {
  const gone = new Set();
  const got = new Map(); // item → when it was subscribed (from <dir>/available)
  const digitDirs = (d) => {
    try { return fs.readdirSync(d, { withFileTypes: true }).filter((e) => e.isDirectory() && itemId(e.name)).map((e) => e.name); } catch { return []; }
  };
  const available = path.join(dir, 'available');
  const ids = () => [...new Set([...digitDirs(dir), ...got.keys()])].filter((x) => !gone.has(x)).map((x) => BigInt(x));
  const folderOf = (id) => (got.has(id) ? path.join(available, id) : path.join(dir, id));
  const done = (id) => !got.has(id) || Date.now() - got.get(id) >= downloadMs;
  return {
    getSubscribedItems: () => ids(),
    state: (big) => {
      const id = big.toString();
      if (!ids().some((x) => x === big)) return 0;
      return done(id) ? ItemState.Subscribed | ItemState.Installed : ItemState.Subscribed | ItemState.Downloading;
    },
    installInfo: (big) => {
      const id = big.toString();
      if (!done(id)) return null;
      const folder = folderOf(id);
      try { const st = fs.statSync(folder); return { folder, sizeOnDisk: 0n, timestamp: Math.floor(st.mtimeMs / 1000) }; } catch { return null; }
    },
    downloadInfo: (big) => {
      const id = big.toString();
      if (!got.has(id) || done(id)) return null;
      return { current: BigInt(Math.floor(((Date.now() - got.get(id)) / downloadMs) * 1000)), total: 1000n };
    },
    download: () => true,
    subscribe: async (big) => {
      const id = big.toString();
      gone.delete(id);
      if (digitDirs(dir).includes(id)) return;
      if (!digitDirs(available).includes(id)) throw new Error('no such item');
      if (!got.has(id)) got.set(id, Date.now());
    },
    unsubscribe: async (id) => { gone.add(id.toString()); },
    getItems: async () => ({ items: [], wasCached: true }),
  };
}

/** A promise that settles within `ms` or rejects. */
function bounded(p, ms) {
  return new Promise((resolve, reject) => {
    const t = setTimeout(() => reject(new Error('Steam did not answer')), ms);
    Promise.resolve(p).then((v) => { clearTimeout(t); resolve(v); }, (e) => { clearTimeout(t); reject(e); });
  });
}

/**
 * The Workshop side of the app. `getClient()` answers steamworks.js's client (or null when Steam is down);
 * `openExternal(url)` opens a steam:// link (Electron's shell); `fakeDir` is ADVENTURE_WORKSHOP_FAKE.
 */
function createWorkshop({ getClient, getWindow, openExternal = () => {}, log = () => {}, appId = 480, fakeDir = null, limits = LIMITS, timeoutMs = CALL_TIMEOUT_MS, lobbyNames = () => false }) {
  const fake = fakeDir ? folderWorkshop(path.resolve(fakeDir)) : null;
  const fetched = new Set(); // items a lobby had this app subscribe to, this run
  const urgent = new Map(); // item → the state we last asked Steam to download it at high priority in
  const checked = new Map(); // item → { key (folder|timestamp|size), result }
  const titles = new Map(); // item → title from Steam's query (items not downloaded yet)
  const asked = new Map(); // item → the state we last asked Steam to download it in
  const unsubscribed = new Set(); // items unsubscribed this run (Steam removes them when the app quits)
  let titleQuery = null;

  function ws() {
    if (fake) return fake;
    try { const c = getClient(); return c && c.workshop ? c.workshop : null; } catch { return null; }
  }

  /** The subscribed items Steam knows now, as canonical id strings (at most LIMITS.items). */
  function subscribed(w) {
    let list = [];
    try { list = w.getSubscribedItems(); } catch (e) { log(`Workshop: subscribed items unavailable (${errText(e)})`); return []; }
    if (!Array.isArray(list)) return [];
    const out = [];
    for (const v of list) {
      const id = typeof v === 'bigint' ? itemId(v.toString()) : null;
      if (id && !unsubscribed.has(id) && !out.includes(id)) out.push(id);
      if (out.length >= limits.items) break;
    }
    return out;
  }

  /** One item's state: installed (checked), downloading, queued, invalid, or not installed (asked for). */
  function describe(w, id) {
    const big = BigInt(id);
    let state = 0;
    try { state = Number(w.state(big)) || 0; } catch { state = 0; }
    const base = { item: id, id: `ws-${id}` };
    let progress = null;
    try {
      const d = w.downloadInfo(big);
      if (d && typeof d.total === 'bigint' && d.total > 0n && typeof d.current === 'bigint') {
        progress = Math.max(0, Math.min(1, Number((d.current * 1000n) / d.total) / 1000));
      }
    } catch { progress = null; }
    if (state & (ItemState.Downloading | ItemState.DownloadPending)) {
      return { ...base, state: state & ItemState.Downloading ? 'downloading' : 'queued', progress, title: titles.get(id) };
    }
    let info = null;
    try { info = state & ItemState.Installed ? w.installInfo(big) : null; } catch { info = null; }
    if (!info || typeof info.folder !== 'string' || !info.folder) {
      ask(w, id, state);
      return { ...base, state: 'queued', progress, title: titles.get(id) };
    }
    if (state & ItemState.NeedsUpdate) ask(w, id, state); // Steam usually updates by itself; this nudges it
    // Steam keeps an item in a folder named by its id (steamapps/workshop/content/<app>/<item>)
    if (path.basename(path.resolve(info.folder)) !== id) return { ...base, state: 'invalid', reason: "Steam's folder for it isn't the item's own", title: titles.get(id) };
    const key = `${info.folder}|${info.timestamp}|${info.sizeOnDisk}`;
    let c = checked.get(id);
    if (!c || c.key !== key) {
      c = { key, result: checkFolder(info.folder, base.id, limits) };
      checked.set(id, c);
      if (!c.result.ok) log(`Workshop: item ${id} refused (${c.result.reason})`);
    }
    if (!c.result.ok) return { ...base, state: 'invalid', reason: c.result.reason, title: titles.get(id) };
    // when Steam last updated the copy installed here: the same number on every machine with the same version
    const ts = Number(info.timestamp);
    const updated = Number.isSafeInteger(ts) && ts > 0 ? { updated: ts } : {};
    return { ...base, state: 'installed', title: c.result.title, needsUpdate: !!(state & ItemState.NeedsUpdate), ...updated };
  }

  function ask(w, id, state) {
    if (asked.get(id) === state) return;
    asked.set(id, state);
    try { w.download(BigInt(id), false); } catch (e) { log(`Workshop: couldn't ask for item ${id} (${errText(e)})`); }
  }

  /** Titles for items not downloaded yet (once each, in the background). */
  function fetchTitles(w, ids) {
    const want = ids.filter((id) => !titles.has(id));
    if (!want.length || titleQuery || typeof w.getItems !== 'function') return;
    titleQuery = bounded(w.getItems(want.slice(0, 50).map((id) => BigInt(id))), timeoutMs).then((r) => {
      for (const it of (r && Array.isArray(r.items) ? r.items : [])) {
        const id = it && typeof it.publishedFileId === 'bigint' ? itemId(it.publishedFileId.toString()) : null;
        if (id && typeof it.title === 'string') titles.set(id, it.title.slice(0, 128));
      }
      for (const id of want.slice(0, 50)) if (!titles.has(id)) titles.set(id, null);
    }, () => {}).finally(() => { titleQuery = null; });
  }

  /** Every subscribed item, described: { ok: true, items } or { ok: false, reason } when there is no Workshop. */
  function list() {
    const w = ws();
    if (!w) return { ok: false, reason: 'Steam is not running' };
    const ids = subscribed(w);
    const items = ids.map((id) => describe(w, id));
    fetchTitles(w, items.filter((x) => x.state !== 'installed').map((x) => x.item));
    for (const id of [...checked.keys()]) if (!ids.includes(id)) checked.delete(id);
    return { ok: true, items };
  }

  /** The adventure ids to put in the menu's manifest: every installed item that passed the check. */
  function ids() {
    const r = list();
    return r.ok ? r.items.filter((x) => x.state === 'installed').map((x) => x.id) : [];
  }

  /**
   * What /adventures/<id>/<rest> is for a Workshop adventure: { json } for its adventure.json (the checked copy),
   * { file, type } for a file it may serve, or null.
   */
  function file(id, rest) {
    const m = typeof id === 'string' ? WS_ID.exec(id) : null;
    const item = m ? itemId(m[1]) : null;
    if (!item || unsubscribed.has(item)) return null;
    const c = checked.get(item);
    if (!c || !c.result.ok) return null;
    if (rest === 'adventure.json') return { json: c.result.adventure };
    // the raw file under another spelling (Windows folders ignore case), or the older name, would skip the checked
    // copy: never served
    if (typeof rest !== 'string' || /(^|[\\/])(adventure|scenario)\.json$/i.test(rest.replace(/[\\/]+$/, ''))) return null;
    const type = fileType(rest);
    if (!type) return null;
    const p = inside(c.result.root, rest);
    const real = p && realFileInside(c.result.root, p);
    if (!real) return null;
    // a file that changed under us beyond the limits is refused too
    try { if (fs.statSync(real).size > limits.fileBytes) return null; } catch { return null; }
    return { file: real, type };
  }

  async function unsubscribe(id) {
    const w = ws();
    if (!w) return false;
    const item = itemId(id);
    if (!item || !subscribed(w).includes(item)) return false;
    try { await bounded(w.unsubscribe(BigInt(item)), timeoutMs); } catch (e) { log(`Workshop: unsubscribe failed (${errText(e)})`); return false; }
    unsubscribed.add(item);
    checked.delete(item);
    return true;
  }

  /**
   * A co-op lobby's guest gets the item its host picked: subscribed (if it isn't) and downloaded at high priority.
   * Only an item `lobbyNames('ws-<item>')` vouches for (the joined lobby's host named it in lobby data), and at most
   * limits.lobbyFetches new subscriptions a run. Answers { ok: true, item } (the item described as list() does, with
   * its state and progress) or { ok: false, reason } with a reason code: no-steam, bad-item, not-named, too-many,
   * subscribe-failed.
   */
  async function fetchItem(id) {
    const w = ws();
    if (!w) return { ok: false, reason: 'no-steam' };
    const item = itemId(id);
    if (!item) return { ok: false, reason: 'bad-item' };
    let named = false;
    try { named = lobbyNames(`ws-${item}`) === true; } catch { named = false; }
    if (!named) return { ok: false, reason: 'not-named' };
    if (!subscribed(w).includes(item) || unsubscribed.has(item)) {
      if (!fetched.has(item) && fetched.size >= limits.lobbyFetches) return { ok: false, reason: 'too-many' };
      if (typeof w.subscribe !== 'function') return { ok: false, reason: 'subscribe-failed' };
      fetched.add(item);
      try { await bounded(w.subscribe(BigInt(item)), timeoutMs); } catch (e) { log(`Workshop: couldn't subscribe to item ${item} (${errText(e)})`); return { ok: false, reason: 'subscribe-failed' }; }
      unsubscribed.delete(item);
      log(`Workshop: subscribed to item ${item} for the lobby`);
    }
    const d = describe(w, item);
    if (d.state !== 'installed' && d.state !== 'invalid') {
      let state = 0;
      try { state = Number(w.state(BigInt(item))) || 0; } catch { state = 0; }
      if (urgent.get(item) !== state) {
        urgent.set(item, state);
        try { w.download(BigInt(item), true); } catch (e) { log(`Workshop: couldn't ask for item ${item} (${errText(e)})`); }
      }
    }
    return { ok: true, item: d };
  }

  /** Opens the app's Workshop page (no item) or a subscribed item's page: in the Steam overlay, or in Steam itself. */
  function open(id, how) {
    let url = `https://steamcommunity.com/app/${appId}/workshop/`;
    if (id !== null && id !== undefined) {
      const item = itemId(id);
      const w = ws();
      if (!item || !w || !subscribed(w).includes(item)) return false;
      url = `https://steamcommunity.com/sharedfiles/filedetails/?id=${item}`;
    }
    if (how === 'overlay') {
      const c = fake ? null : getClient();
      if (!c || !c.overlay) return false;
      try { c.overlay.activateToWebPage(url); return true; } catch (e) { log(`Workshop: overlay failed (${errText(e)})`); return false; }
    }
    if (how === 'steam') {
      try { openExternal(`steam://openurl/${url}`); return true; } catch (e) { log(`Workshop: couldn't open Steam (${errText(e)})`); return false; }
    }
    return false;
  }

  // ---- IPC ----
  function trusted(event) {
    try {
      const win = getWindow();
      const frame = event && event.senderFrame;
      return !!(win && !win.isDestroyed() && event.sender === win.webContents && !event.sender.isDestroyed() && frame
        && frame === event.sender.mainFrame && typeof frame.url === 'string' && frame.url.startsWith('app://game/'));
    } catch { return false; }
  }

  let listening = false;
  function listen(ipcMain) {
    if (listening) return;
    listening = true;
    const handle = (channel, fallback, fn) => ipcMain.handle(channel, async (event, ...args) => {
      if (!trusted(event)) throw new Error('refused');
      try { return await fn(...args); } catch (e) { log(`Workshop: ${channel} failed (${errText(e)})`); return fallback; }
    });
    handle('workshop:list', { ok: false, reason: 'Steam is not responding' }, () => list());
    handle('workshop:unsubscribe', false, (id) => unsubscribe(id));
    handle('workshop:fetch', { ok: false, reason: 'failed' }, (id) => fetchItem(id));
    handle('workshop:open', false, (id, how) => {
      if (id !== null && typeof id !== 'string') return false;
      if (how !== 'overlay' && how !== 'steam') return false;
      return open(id, how);
    });
  }

  return { list, ids, file, unsubscribe, open, fetch: fetchItem, listen, get fake() { return !!fake; } };
}

module.exports = { createWorkshop, checkFolder, adventureFor, fileType, itemId, inside, realFileInside, folderWorkshop, ItemState, LIMITS, SERVE_TYPES, REFUSED };
