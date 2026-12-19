#!/usr/bin/env node
/**
 * A Windows 11 x64 build of the desktop app, made on any OS (no installer, no code signing):
 * dist-desktop/AdventureEngine-win32-x64.zip at the repository root. Unzip it and run AdventureEngine.exe.
 *
 *   node desktop/scripts/package-win.cjs [--build-client] [--reuse-packages] [--no-test-starts]
 *
 * Steps:
 *   1. client/dist: built first with --build-client (npm run build in client/), else it must exist already.
 *   2. A clean app folder: desktop/'s top-level modules (main.cjs, preload.cjs, steam.cjs, ...), package.json and the production node_modules
 *      (desktop/package.json's dependencies and theirs; steamworks.js keeps only its win64 binaries:
 *      the .node and steam_api64.dll). A missing dependency is a warning, not a failure: install it and run again.
 *   3. resources/client: client/dist without its adventures/ copy (the public/adventures symlink copies every source).
 *   4. resources/adventures: manifest.json and, for each id it lists, the adventure as a package ships it
 *      (tools/pack-adventure.mjs with the adventure's own pack.json: only the files adventure.json uses, dev_skip left
 *      out, PNGs shrunk, voices compacted; --compact-audio for one with no pack.json), unzipped. --reuse-packages takes packages/<id>.zip as it is; if a pack
 *      fails, the existing packages/<id>.zip is used with a warning. The adventure's test-starts.json (the ☰ menu's testing list) is
 *      copied beside it unless --no-test-starts.
 *   5. @electron/packager (pinned) for win32/x64 at the Electron version in desktop/package.json, asar on with
 *      native modules (.node, .dll) unpacked, the two resource folders as extra resources.
 *   6. steam_appid.txt (480, Valve's test app "Spacewar") next to the exe, then the zip.
 *
 * main.cjs must look in process.resourcesPath when app.isPackaged (resources/client, resources/adventures).
 */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const PACKAGER = '@electron/packager@18.3.6';
const APP_NAME = 'AdventureEngine';
const STEAM_APP_ID = '480';

const DESKTOP = path.resolve(__dirname, '..');
const ROOT = path.resolve(DESKTOP, '..');
const CLIENT = path.join(ROOT, 'client');
const DIST = path.join(CLIENT, 'dist');
const ADVENTURES = path.join(ROOT, 'adventures');
const OUT = path.join(ROOT, 'dist-desktop');
const STAGE = path.join(OUT, 'stage');
const APP = path.join(STAGE, 'app');
const RES = path.join(STAGE, 'resources');
const PACKS = path.join(STAGE, 'packs');
const BUILD = path.join(OUT, 'build');
const ZIP = path.join(OUT, `${APP_NAME}-win32-x64.zip`);

const args = process.argv.slice(2);
const flag = (n) => args.includes(n);
const warnings = [];
const warn = (m) => { warnings.push(m); console.warn(`WARNING: ${m}`); };
const step = (m) => console.log(`\n== ${m}`);
const mb = (n) => `${(n / 1048576).toFixed(1)} MB`;

function run(cmd, argv, opts = {}) {
  const r = spawnSync(cmd, argv, { stdio: 'inherit', ...opts });
  if (r.error) throw r.error;
  return r.status;
}
function must(cmd, argv, opts) {
  const s = run(cmd, argv, opts);
  if (s !== 0) { console.error(`\nFailed (exit ${s}): ${cmd} ${argv.join(' ')}`); process.exit(1); }
}
function dirSize(d) {
  let n = 0;
  for (const e of fs.readdirSync(d, { withFileTypes: true })) {
    const p = path.join(d, e.name);
    n += e.isDirectory() ? dirSize(p) : fs.statSync(p).size;
  }
  return n;
}

// ---- 1. the client build ------------------------------------------------------------------------------------
step('client build');
if (flag('--build-client')) must('npm', ['run', 'build'], { cwd: CLIENT });
if (!fs.existsSync(path.join(DIST, 'index.html'))) {
  console.error('client/dist/index.html is missing: run `cd client && npm run build`, or pass --build-client.');
  process.exit(1);
}
console.log(`client/dist found (built ${fs.statSync(path.join(DIST, 'index.html')).mtime.toISOString()})`);

fs.rmSync(STAGE, { recursive: true, force: true });
fs.rmSync(BUILD, { recursive: true, force: true });
fs.mkdirSync(APP, { recursive: true });
fs.mkdirSync(RES, { recursive: true });
fs.mkdirSync(PACKS, { recursive: true });

// ---- 2. the app folder --------------------------------------------------------------------------------------
step('app folder');
const pkg = JSON.parse(fs.readFileSync(path.join(DESKTOP, 'package.json'), 'utf8'));
// every module at desktop/'s top (main.cjs, preload.cjs, steam.cjs, ...) and package.json; scripts/ and test/ stay out
if (!fs.existsSync(path.join(DESKTOP, pkg.main || 'main.cjs'))) { console.error(`desktop/${pkg.main || 'main.cjs'} is missing`); process.exit(1); }
for (const f of fs.readdirSync(DESKTOP).filter((n) => /\.(c?js|mjs)$/.test(n) || n === 'package.json').sort()) {
  fs.copyFileSync(path.join(DESKTOP, f), path.join(APP, f));
  console.log(`  ${f}`);
}
// the electron devDependency never ships: the packager brings the Windows runtime itself
const electronVersion = String(pkg.devDependencies?.electron || pkg.dependencies?.electron || '').replace(/^[\^~=v]/, '');
if (!/^\d+\.\d+\.\d+$/.test(electronVersion)) { console.error('desktop/package.json needs an exact electron version'); process.exit(1); }

// production dependencies, resolved the way Node does from desktop/ (hoisted, then nested); @types/* is skipped
const copied = new Set();
function copyDep(name, fromDir) {
  if (name.startsWith('@types/') || copied.has(name)) return;
  let dir = fromDir, found = null;
  for (;;) {
    const cand = path.join(dir, 'node_modules', name);
    if (fs.existsSync(path.join(cand, 'package.json'))) { found = cand; break; }
    if (dir === DESKTOP || dir === path.dirname(dir)) break;
    dir = path.dirname(dir);
  }
  if (!found) { warn(`dependency ${name} is not installed (cd desktop && npm install), left out`); return; }
  copied.add(name);
  const rel = path.relative(DESKTOP, found);
  const dest = path.join(APP, rel);
  fs.cpSync(found, dest, { recursive: true, dereference: true, filter: (src) => !/[\\/]node_modules[\\/]\.bin([\\/]|$)/.test(src) });
  const dpkg = JSON.parse(fs.readFileSync(path.join(found, 'package.json'), 'utf8'));
  for (const d of Object.keys({ ...dpkg.dependencies, ...dpkg.optionalDependencies })) copyDep(d, found);
}
for (const d of Object.keys({ ...pkg.dependencies, ...pkg.optionalDependencies })) copyDep(d, DESKTOP);
console.log(`  node_modules: ${[...copied].join(', ') || '(none)'}`);

const steamDir = path.join(APP, 'node_modules', 'steamworks.js');
if (fs.existsSync(steamDir)) {
  // only the Windows binaries ship; steam_api64.lib is a link library, not needed at run time
  for (const d of ['linux64', 'osx']) fs.rmSync(path.join(steamDir, 'dist', d), { recursive: true, force: true });
  fs.rmSync(path.join(steamDir, 'dist', 'win64', 'steam_api64.lib'), { force: true });
  for (const f of ['steamworksjs.win32-x64-msvc.node', 'steam_api64.dll']) {
    if (!fs.existsSync(path.join(steamDir, 'dist', 'win64', f))) warn(`steamworks.js has no dist/win64/${f}: Steam will not load on Windows`);
  }
} else if (!warnings.some((w) => w.includes('steamworks.js'))) {
  warn('steamworks.js is not a dependency yet: the build has no Steam (add it, npm install, run again)');
}

// ---- 3. resources/client ------------------------------------------------------------------------------------
step('resources/client');
const clientOut = path.join(RES, 'client');
fs.cpSync(DIST, clientOut, {
  recursive: true,
  dereference: true,
  filter: (src) => { const rel = path.relative(DIST, src).split(path.sep); return rel[0] !== 'adventures'; },
});
console.log(`  ${mb(dirSize(clientOut))} (client/dist without its adventures/ copy)`);

// ---- 4. resources/adventures ---------------------------------------------------------------------------------
step('resources/adventures');
const scenOut = path.join(RES, 'adventures');
fs.mkdirSync(scenOut, { recursive: true });
const ids = JSON.parse(fs.readFileSync(path.join(ADVENTURES, 'manifest.json'), 'utf8'));
fs.copyFileSync(path.join(ADVENTURES, 'manifest.json'), path.join(scenOut, 'manifest.json'));
for (const id of ids) {
  const existing = path.join(ROOT, 'packages', `${id}.zip`);
  let zip = null;
  if (flag('--reuse-packages') && fs.existsSync(existing)) {
    zip = existing;
    console.log(`  ${id}: reusing packages/${id}.zip`);
  } else {
    console.log(`  ${id}: packing (tools/pack-adventure.mjs, its pack.json)`);
    const out = path.join(PACKS, `${id}.zip`);
    // a big --budget: the shipped build has no per-package budget (the adventure's make.py check keeps that gate).
    // An adventure without a pack.json (Blackmarsh keeps its options in make.py) gets --compact-audio, as every showcase packs.
    const extra = fs.existsSync(path.join(ADVENTURES, id, 'pack.json')) ? [] : ['--compact-audio'];
    const s = run(process.execPath, [path.join(ROOT, 'tools', 'pack-adventure.mjs'), path.join('adventures', id), '--out', out, '--budget', '100000', ...extra], { cwd: ROOT });
    if (s === 0 && fs.existsSync(out)) zip = out;
    else if (fs.existsSync(existing)) { warn(`packing ${id} failed; used the existing packages/${id}.zip (${fs.statSync(existing).mtime.toISOString()})`); zip = existing; }
    else { console.error(`packing ${id} failed and there is no packages/${id}.zip`); process.exit(1); }
  }
  must('unzip', ['-q', '-o', zip, '-d', scenOut]);
  if (!fs.existsSync(path.join(scenOut, id, 'adventure.json'))) { console.error(`${zip} has no ${id}/adventure.json at its top`); process.exit(1); }
  // the ☰ menu's testing list (tools/test-starts.mjs; a temporary testing aid, client/src/testStarts.ts): packages
  // leave it out, so the build copies it beside the unpacked showcase (--no-test-starts leaves it out too)
  const starts = path.join(ADVENTURES, id, 'test-starts.json');
  if (!flag('--no-test-starts') && fs.existsSync(starts)) fs.copyFileSync(starts, path.join(scenOut, id, 'test-starts.json'));
  console.log(`  ${id}: ${mb(dirSize(path.join(scenOut, id)))} unpacked`);
}

// ---- 5. @electron/packager ----------------------------------------------------------------------------------
step(`${PACKAGER} (win32 x64, Electron ${electronVersion})`);
must('npx', ['--yes', PACKAGER, APP, APP_NAME,
  '--platform=win32', '--arch=x64', `--electron-version=${electronVersion}`,
  // --asar.unpack alone turns asar on (a bare --asar beside it drops the unpack option)
  '--asar.unpack=*.{node,dll}',
  '--prune=false', '--overwrite', '--quiet',
  `--extra-resource=${clientOut}`, `--extra-resource=${scenOut}`,
  `--out=${BUILD}`,
], { cwd: STAGE });
const built = path.join(BUILD, `${APP_NAME}-win32-x64`);
if (!fs.existsSync(path.join(built, `${APP_NAME}.exe`))) { console.error(`no ${APP_NAME}.exe in ${built}`); process.exit(1); }

// ---- 6. steam_appid.txt and the zip -------------------------------------------------------------------------
step('steam_appid.txt and the zip');
fs.writeFileSync(path.join(built, 'steam_appid.txt'), STEAM_APP_ID);
fs.rmSync(ZIP, { force: true });
must('zip', ['-r', '-q', '-X', ZIP, path.basename(built)], { cwd: BUILD });
fs.rmSync(STAGE, { recursive: true, force: true });

console.log(`\n${path.relative(ROOT, ZIP)}: ${mb(fs.statSync(ZIP).size)} (unpacked ${mb(dirSize(built))} in ${path.relative(ROOT, built)})`);
if (warnings.length) console.log(`\n${warnings.length} warning(s):\n${warnings.map((w) => `  - ${w}`).join('\n')}`);
