/**
 * Adventure Engine as a desktop app (milestone 1 of docs/STEAM.md).
 *
 * The game is the same web build the browser plays (client/dist). Electron serves it from a privileged
 * app://game origin, so fetch(), audio and localStorage behave as on a web server, and the page needs
 * no change at all:
 *   app://game/<file>                   → client/dist/<file>
 *   app://game/scenarios/manifest.json  → made here: the showcases' manifest plus every local adventure folder
 *   app://game/scenarios/<id>/<path>    → the showcase folder <id>, else the local adventure folder <id>
 *
 * Local adventures are folders holding a scenario.json (the same layout as a package zip, unzipped):
 * ADVENTURE_DIR, else <userData>/adventures. Milestone 4 adds the subscribed Workshop folders the same way.
 *
 * Steam (steam.cjs) is optional: lobbies and peer-to-peer messages for co-op, given to the game through preload.cjs
 * as window.adventureSteam. ADVENTURE_STEAM=0 leaves it off.
 *
 * Security: context isolation and the renderer sandbox on, no Node in the page, a strict Content-Security-Policy on
 * every app://game response (no remote origins at all), every permission request denied, no <webview>, no navigation
 * away from app://game and no new windows (http(s) links open in the system browser).
 */
const { app, BrowserWindow, protocol, net, session, shell } = require('electron');
const path = require('node:path');
const fs = require('node:fs');
const { pathToFileURL } = require('node:url');
const { createSteam, connectLobbyArg } = require('./steam.cjs');

const repo = path.resolve(__dirname, '..');
// A packaged app (scripts/package-win.cjs) ships the client build and the showcases as extra resources.
const RES = app.isPackaged ? process.resourcesPath : null;
const DIST = path.resolve(process.env.ADVENTURE_CLIENT_DIST || (RES ? path.join(RES, 'client') : path.join(repo, 'client', 'dist')));
const SHOWCASES = path.resolve(process.env.ADVENTURE_SHOWCASES || (RES ? path.join(RES, 'scenarios') : path.join(repo, 'scenarios')));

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

function showcaseIds() {
  try {
    const ids = JSON.parse(fs.readFileSync(path.join(SHOWCASES, 'manifest.json'), 'utf8'));
    return Array.isArray(ids) ? ids.filter((id) => typeof id === 'string' && ID.test(id)) : [];
  } catch { return []; }
}

function localIds() {
  const dir = adventureDir();
  let names = [];
  try { names = fs.readdirSync(dir, { withFileTypes: true }); } catch { return []; }
  return names
    .filter((d) => d.isDirectory() && ID.test(d.name) && fs.existsSync(path.join(dir, d.name, 'scenario.json')))
    .map((d) => d.name)
    .sort();
}

/** The manifest the menu reads: showcases first, then local adventures (a local id a showcase uses is skipped). */
function manifest() {
  const shown = showcaseIds();
  return [...shown, ...localIds().filter((id) => !shown.includes(id))];
}

/** Where /scenarios/<id>/<rest> lives on disk, or null. */
function scenarioFile(id, rest) {
  if (!ID.test(id)) return null;
  const roots = showcaseIds().includes(id) ? [SHOWCASES] : [adventureDir()];
  for (const root of roots) {
    const folder = inside(root, id);
    const file = folder && inside(folder, rest);
    if (file && fs.existsSync(file) && fs.statSync(file).isFile()) return file;
  }
  return null;
}

function resolve(urlPath) {
  const parts = decodeURIComponent(urlPath).replace(/^\/+/, '');
  if (parts === 'scenarios/manifest.json') return { json: manifest() };
  const m = parts.match(/^scenarios\/([^/]+)\/(.+)$/);
  if (m) return { file: scenarioFile(m[1], m[2]) };
  const file = inside(DIST, parts || 'index.html');
  return { file: file && fs.existsSync(file) && fs.statSync(file).isFile() ? file : null };
}

/**
 * The page may load only what app://game serves, plus blob: and data: URLs it makes itself (a dropped adventure
 * package's files are blob: URLs; fflate unzips in a blob: worker). Inline <style> is allowed (React components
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
  `connect-src ${SELF} data: blob:`,
  `worker-src ${SELF} blob:`,
  `manifest-src ${SELF}`,
  "object-src 'none'",
  "frame-src 'none'",
  "child-src 'none'",
  "base-uri 'none'",
  "form-action 'none'",
  "frame-ancestors 'none'",
].join('; ');

function secured(headers) {
  const h = new Headers(headers);
  h.set('content-security-policy', CSP);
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
    if (r.json) return new Response(JSON.stringify(r.json), { headers: secured({ 'content-type': 'application/json' }) });
    if (!r.file) return new Response('Not found', { status: 404, headers: secured() });
    // net.fetch on file:// streams the file and answers Range requests (audio seeking).
    const res = await net.fetch(pathToFileURL(r.file).toString(), { headers: request.headers });
    return new Response(res.body, { status: res.status, statusText: res.statusText, headers: secured(res.headers) });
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

