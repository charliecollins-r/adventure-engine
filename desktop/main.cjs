/**
 * Adventure Engine as a desktop app (milestone 1 of docs/STEAM.md).
 *
 * The game is the same web build the browser plays (client/dist). Electron serves it from a privileged
 * app://game origin, so fetch(), audio and localStorage behave as on a web server, and the page needs
 * no change at all:
 *   app://game/<file>                   → client/dist/<file>
 *   app://game/adventures/manifest.json  → made here: the showcases' manifest plus every local adventure folder
 *   app://game/adventures/<id>/<path>    → the showcase folder <id>, else the local adventure folder <id>
 *
 * Local adventures are folders holding an adventure.json (the same layout as a package zip, unzipped):
 * ADVENTURE_DIR, else <userData>/adventures. Subscribed Steam Workshop items (workshop.cjs) join them as `ws-<item id>`,
 * once their folder passes the same checks as a package from a stranger. Files from either kind of folder are served
 * only with a picture, sound, video, font or text type, from inside the folder's real path, and under a sandboxing CSP.
 *
 * Steam (steam.cjs) is optional: lobbies and peer-to-peer messages for co-op, given to the game through preload.cjs
 * as window.adventureSteam. ADVENTURE_STEAM=0 leaves it off. The store (store.cjs) answers which DLC the player owns
 * (cursor sets, cosmetic only) and opens a DLC's store page; ADVENTURE_STEAM_FAKE_DLC stands in for Steam's answer.
 *
 * Security: context isolation and the renderer sandbox on, no Node in the page, a strict Content-Security-Policy on
 * every app://game response (no remote origins at all), every permission request denied, no <webview>, no navigation
 * away from app://game and no new windows (http(s) links open in the system browser).
 */
const { app, BrowserWindow, protocol, net, session, shell, ipcMain } = require('electron');
const path = require('node:path');
const fs = require('node:fs');
const { pathToFileURL } = require('node:url');
const { createSteam, connectLobbyArg, APP_ID } = require('./steam.cjs');
const { createWorkshop, fileType, realFileInside } = require('./workshop.cjs');
const { createStore } = require('./store.cjs');

const repo = path.resolve(__dirname, '..');
// A packaged app (scripts/package-win.cjs) ships the client build and the showcases as extra resources.
const RES = app.isPackaged ? process.resourcesPath : null;
const DIST = path.resolve(process.env.ADVENTURE_CLIENT_DIST || (RES ? path.join(RES, 'client') : path.join(repo, 'client', 'dist')));
const SHOWCASES = path.resolve(process.env.ADVENTURE_SHOWCASES || (RES ? path.join(RES, 'adventures') : path.join(repo, 'adventures')));

// ADVENTURE_USER_DATA: another profile folder (saves, codes, local adventures), e.g. one per test run.
if (process.env.ADVENTURE_USER_DATA) app.setPath('userData', path.resolve(process.env.ADVENTURE_USER_DATA));

protocol.registerSchemesAsPrivileged([
  { scheme: 'app', privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true, corsEnabled: true } },
]);

function adventureDir() {
  return path.resolve(process.env.ADVENTURE_DIR || path.join(app.getPath('userData'), 'adventures'));
}

/** `rel` inside `root`, or null when it would climb out of it. */
function inside(root, rel) {
  const p = path.resolve(root, '.' + path.sep + rel);
  return p === root || p.startsWith(root + path.sep) ? p : null;
}

const ID = /^[a-z0-9][a-z0-9_-]{0,63}$/i;
const WORKSHOP_ID = /^ws-\d+$/i; // a Workshop item's adventure id; a local folder can't take one
/** Folders beside the showcases served for the Workshop preview until the real Workshop has them: the Tinker, our first
 *  Workshop adventure, and any other "available" item in the preview's catalog (client/public/workshop-preview/
 *  catalog.json, read from the build; client/src/workshopPreview.ts). Absent from a build, nothing is served. */
const PREVIEW_FOLDERS = (() => {
  const out = ['the-tinker-and-the-stolen-tick'];
  try {
    const c = JSON.parse(fs.readFileSync(path.join(DIST, 'workshop-preview', 'catalog.json'), 'utf8'));
    for (const e of Array.isArray(c && c.items) ? c.items : []) {
      if (e && e.status === 'available' && typeof e.folder === 'string' && ID.test(e.folder) && !out.includes(e.folder)) out.push(e.folder);
    }
  } catch { /* no catalog: the Tinker alone */ }
  return out;
})();

function showcaseIds() {
  try {
    const ids = JSON.parse(fs.readFileSync(path.join(SHOWCASES, 'manifest.json'), 'utf8'));
    return Array.isArray(ids) ? ids.filter((id) => typeof id === 'string' && ID.test(id)) : [];
  } catch { return []; }
}

/** A local adventure folder holds adventure.json, or scenario.json if it was made before the rename (LEGACY_JSON). */
const LEGACY_JSON = 'scenario.json';
function hasAdventureJson(folder) {
  return fs.existsSync(path.join(folder, 'adventure.json')) || fs.existsSync(path.join(folder, LEGACY_JSON));
}

function localIds() {
  const dir = adventureDir();
  let names = [];
  try { names = fs.readdirSync(dir, { withFileTypes: true }); } catch { return []; }
  return names
    .filter((d) => d.isDirectory() && ID.test(d.name) && !WORKSHOP_ID.test(d.name) && hasAdventureJson(path.join(dir, d.name)))
    .map((d) => d.name)
    .sort();
}

/** The manifest the menu reads: showcases first, then local adventures (a local id a showcase uses is skipped), then
 *  the Workshop items that passed their check. */
function manifest() {
  const shown = showcaseIds();
  return [...shown, ...localIds().filter((id) => !shown.includes(id)), ...workshop.ids()];
}

/**
 * What /adventures/<id>/<rest> is: { file } for a showcase's file, { file, type, untrusted } for a local adventure's or a
 * Workshop item's (only the types fileType() names, only inside the folder's real path), { json, untrusted } for a
 * Workshop item's checked adventure.json, or null.
 */
function adventureFile(id, rest) {
  if (!ID.test(id)) return null;
  if (WORKSHOP_ID.test(id)) {
    const w = workshop.file(id, rest);
    return w ? { ...w, untrusted: true } : null;
  }
  if (showcaseIds().includes(id)) {
    const folder = inside(SHOWCASES, id);
    const file = folder && inside(folder, rest);
    return file && fs.existsSync(file) && fs.statSync(file).isFile() ? { file } : null;
  }
  const type = fileType(rest);
  // the Workshop preview's stand-in item (client/src/workshopPreview.ts) plays from this folder: served like a local
  // adventure (its types only, inside its real path, untrusted: the sandboxing CSP), never listed on the Play page
  const folder = PREVIEW_FOLDERS.includes(id) ? inside(SHOWCASES, id) : inside(adventureDir(), id);
  let file = type && folder && inside(folder, rest);
  if (!file) return null;
  // an older folder's scenario.json answers for its adventure.json (same checks below: inside the real folder, a file)
  if (rest === 'adventure.json' && !fs.existsSync(file)) file = inside(folder, LEGACY_JSON);
  if (!file) return null;
  let realFolder;
  try { realFolder = fs.realpathSync(folder); } catch { return null; }
  const real = realFileInside(realFolder, file);
  return real ? { file: real, type, untrusted: true } : null;
}

function resolve(urlPath) {
  let parts;
  try { parts = decodeURIComponent(urlPath).replace(/^\/+/, ''); } catch { return {}; } // a bad %-escape
  if (parts.includes('\0')) return {};
  if (parts === 'adventures/manifest.json') return { json: manifest() };
  const m = parts.match(/^adventures\/([^/]+)\/(.+)$/);
  if (m) return adventureFile(m[1], m[2]) || {};
  const file = inside(DIST, parts || 'index.html');
  return { file: file && fs.existsSync(file) && fs.statSync(file).isFile() ? file : null };
}

/**
 * The page may load only what app://game serves, plus blob: and data: URLs it makes itself (a dropped adventure
 * package's files are blob: URLs; fflate unzips in a blob: worker), and it may POST to PostHog's ingestion host, the
 * anonymous play telemetry (client/src/telemetry.ts, docs/STEAM.md → Telemetry). Inline <style> is allowed (React components
 * carry their keyframes); inline and remote scripts are not.
 */
const SELF = "'self' app://game";
const CSP = [
  "default-src 'none'",
  `script-src ${SELF}`,
  `style-src ${SELF} 'unsafe-inline'`,
  `img-src ${SELF} data: blob:`,
  `media-src ${SELF} data: blob:`,
  `font-src ${SELF} data: blob:`,
  // the anonymous play telemetry's one endpoint (client/src/telemetry.ts; off with the Privacy toggle)
  `connect-src ${SELF} data: blob: https://us.i.posthog.com`,
  `worker-src ${SELF} blob:`,
  `manifest-src ${SELF}`,
  "object-src 'none'",
  "frame-src 'none'",
  "child-src 'none'",
  "base-uri 'none'",
  "form-action 'none'",
  "frame-ancestors 'none'",
].join('; ');

/**
 * A local adventure's or Workshop item's file is never a page: if anything ever opened one as a document, it would
 * run nothing and reach nothing (a picture, sound or font is unaffected by a CSP).
 */
const FILE_CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; sandbox";

function secured(headers, csp = CSP) {
  const h = new Headers(headers);
  h.set('content-security-policy', csp);
  h.set('x-content-type-options', 'nosniff');
  h.set('cross-origin-opener-policy', 'same-origin');
  h.set('referrer-policy', 'no-referrer');
  return h;
}

function serve() {
  protocol.handle('app', async (request) => {
    const url = new URL(request.url);
    if (url.host !== 'game') return new Response('Not found', { status: 404, headers: secured() });
    const r = resolve(url.pathname);
    if (r.json !== undefined) {
      const body = typeof r.json === 'string' ? r.json : JSON.stringify(r.json);
      return new Response(body, { headers: secured({ 'content-type': 'application/json' }, r.untrusted ? FILE_CSP : CSP) });
    }
    if (!r.file) return new Response('Not found', { status: 404, headers: secured() });
    // net.fetch on file:// streams the file and answers Range requests (audio seeking).
    const res = await net.fetch(pathToFileURL(r.file).toString(), { headers: request.headers });
    const headers = secured(res.headers, r.untrusted ? FILE_CSP : CSP);
    if (r.type) headers.set('content-type', r.type); // never sniffed or guessed for a stranger's file
    return new Response(res.body, { status: res.status, statusText: res.statusText, headers });
  });
}

/** No camera, microphone, notifications, geolocation, MIDI, HID, serial, USB … for anyone. */
function lockDownSession() {
  const ses = session.defaultSession;
  ses.setPermissionRequestHandler((_wc, _permission, callback) => callback(false));
  ses.setPermissionCheckHandler(() => false);
  ses.setDevicePermissionHandler(() => false);
  if (ses.setDisplayMediaRequestHandler) ses.setDisplayMediaRequestHandler((_req, callback) => callback({}));
  ses.on('will-download', (e) => e.preventDefault());
}

let mainWindow = null;
const steam = createSteam({ getWindow: () => mainWindow, log: (m) => console.log(m) });
const workshop = createWorkshop({
  getClient: () => steam.client(),
  getWindow: () => mainWindow,
  // only steam:// links built by workshop.cjs reach here
  openExternal: (url) => { if (/^steam:\/\/openurl\/https:\/\/steamcommunity\.com\/[^\s]*$/.test(url)) shell.openExternal(url); else throw new Error('not a Workshop link'); },
  log: (m) => console.log(m),
  fakeDir: process.env.ADVENTURE_WORKSHOP_FAKE || null,
  // the Workshop browse panel asks only for this app's items
  appId: APP_ID,
  // preview pictures are fetched here (Node's fetch: no cookies, no page origin), only from Steam's image hosts, and
  // handed to the page as data: URLs (workshop-browse.cjs), so the page's CSP never names a remote origin
  fetchImpl: typeof fetch === 'function' ? (url, init) => fetch(url, init) : null,
  // a lobby's guest subscribes only to an item the lobby it joined names, in data its host wrote (milestone 8)
  lobbyNames: (id) => steam.lobbyNames(id),
});
// The store (store.cjs): which DLC this account owns (cursor sets: cosmetic only) and the way to buy one
const store = createStore({
  getClient: () => steam.client(),
  getWindow: () => mainWindow,
  // only steam://store/<app id> links built by store.cjs reach here
  openExternal: (url) => { if (/^steam:\/\/store\/\d{1,10}$/.test(url)) shell.openExternal(url); else throw new Error('not a store link'); },
  log: (m) => console.log(m),
  fakeDlc: process.env.ADVENTURE_STEAM_FAKE_DLC || null,
});

function createWindow() {
  const win = new BrowserWindow({
    width: 1280,
    height: 800,
    backgroundColor: '#000000',
    title: 'Adventure Engine',
    autoHideMenuBar: true,
    webPreferences: {
      contextIsolation: true,
      sandbox: true,
      nodeIntegration: false,
      nodeIntegrationInWorker: false,
      webviewTag: false,
      webSecurity: true,
      allowRunningInsecureContent: false,
      spellcheck: false,
      // a shared game's host keeps time for everyone (client/src/coop/session.ts): its clock, delays and voices must
      // run on while its window is minimised or behind another, or every other player's game would stand still
      backgroundThrottling: false,
      preload: path.join(__dirname, 'preload.cjs'),
    },
  });
  mainWindow = win;
  const wc = win.webContents;
  // Links out of the game (the guide's GitHub links) open in the system browser, never in the game window.
  wc.setWindowOpenHandler(({ url }) => {
    if (/^https:\/\/[^\s]+$/.test(url)) shell.openExternal(url);
    return { action: 'deny' };
  });
  wc.on('will-navigate', (e, url) => { if (!url.startsWith('app://game/')) e.preventDefault(); });
  wc.on('will-redirect', (e, url) => { if (!url.startsWith('app://game/')) e.preventDefault(); });
  wc.on('will-attach-webview', (e) => e.preventDefault());
  // A reload: the page asks again for an invite that launched the app. The Steam lobby is kept (only leaveLobby leaves).
  wc.on('did-navigate', () => steam.pageReset());
  win.on('closed', () => { if (mainWindow === win) mainWindow = null; steam.pageReset(); });
  const query = process.env.ADVENTURE_QUERY ? `?${process.env.ADVENTURE_QUERY.replace(/^\?/, '')}` : '';
  win.loadURL(`app://game/index.html${query}`);
  return win;
}

// No <webview> and no window-open escapes from any web contents, whichever made it.
app.on('web-contents-created', (_e, contents) => {
  contents.on('will-attach-webview', (e) => e.preventDefault());
  contents.setWindowOpenHandler(() => ({ action: 'deny' }));
});

// Steam starts before 'ready' (the overlay adds Chromium switches). With Steam up, one copy of the app runs: a second
// launch (an invite accepted from the friends list while it runs) hands its +connect_lobby to this one and quits.
const steamUp = steam.init();
if (steamUp && !app.requestSingleInstanceLock()) {
  app.quit();
} else {
  const launchLobby = connectLobbyArg(process.argv);
  if (launchLobby && steamUp) steam.offer(launchLobby);
  app.on('second-instance', (_e, argv) => {
    const lobby = connectLobbyArg(argv);
    if (lobby && steamUp) steam.offer(lobby);
    if (mainWindow) { if (mainWindow.isMinimized()) mainWindow.restore(); mainWindow.focus(); }
  });

  app.whenReady().then(() => {
    fs.mkdirSync(adventureDir(), { recursive: true });
    lockDownSession();
    steam.listen();
    workshop.listen(ipcMain);
    store.listen(ipcMain);
    serve();
    createWindow();
    app.on('activate', () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });
  });
}

app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });
app.on('before-quit', () => {
  steam.shutdown();
  // localStorage (saves, reached codes) is written lazily: put it on disk before the app goes.
  try { session.defaultSession.flushStorageData(); } catch { /* not ready yet */ }
});

