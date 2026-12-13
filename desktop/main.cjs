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
 */
const { app, BrowserWindow, protocol, net } = require('electron');
const path = require('node:path');
const fs = require('node:fs');
const { pathToFileURL } = require('node:url');

const repo = path.resolve(__dirname, '..');
const DIST = path.resolve(process.env.ADVENTURE_CLIENT_DIST || path.join(repo, 'client', 'dist'));
const SHOWCASES = path.resolve(process.env.ADVENTURE_SHOWCASES || path.join(repo, 'scenarios'));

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

function serve() {
  protocol.handle('app', (request) => {
    const url = new URL(request.url);
    if (url.host !== 'game') return new Response('Not found', { status: 404 });
    const r = resolve(url.pathname);
    if (r.json) return new Response(JSON.stringify(r.json), { headers: { 'content-type': 'application/json' } });
    if (!r.file) return new Response('Not found', { status: 404 });
    // net.fetch on file:// streams the file and answers Range requests (audio seeking).
    return net.fetch(pathToFileURL(r.file).toString(), { headers: request.headers });
  });
}

function createWindow() {
  const win = new BrowserWindow({
    width: 1280,
    height: 800,
    backgroundColor: '#000000',
    title: 'Adventure Engine',
    autoHideMenuBar: true,
    webPreferences: { contextIsolation: true, sandbox: true, nodeIntegration: false },
  });
  // Links out of the game (the guide's GitHub links) open in the system browser, never in the game window.
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https?:/.test(url)) require('electron').shell.openExternal(url);
    return { action: 'deny' };
  });
  win.webContents.on('will-navigate', (e, url) => { if (!url.startsWith('app://game/')) e.preventDefault(); });
  const query = process.env.ADVENTURE_QUERY ? `?${process.env.ADVENTURE_QUERY.replace(/^\?/, '')}` : '';
  win.loadURL(`app://game/index.html${query}`);
  return win;
}

app.whenReady().then(() => {
  fs.mkdirSync(adventureDir(), { recursive: true });
  serve();
  createWindow();
  app.on('activate', () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });
});

app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });

