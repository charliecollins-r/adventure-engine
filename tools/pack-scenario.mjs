#!/usr/bin/env node
/**
 * Pack a scenario folder into an adventure package: one .zip the player opens with "Load an adventure file" on the
 * Community page (or drops onto it). The format Steam Workshop items will use.
 *
 * Usage:
 *   node tools/pack-scenario.mjs scenarios/<id> [--out file.zip] [--with-sources] [--views <prefix>] [--list] [--report]
 *
 * What goes in (inside one top folder named after the scenario id):
 *   - scenario.json
 *   - every file scenario.json references (any string naming an existing image, sound, video or font in the folder)
 *   - design.md, README*, LICENSE*, and every CREDITS* file (they carry the attributions the licences ask for)
 * With --with-sources, the whole folder instead (scripts, raw/ and source/ art, design notes), minus caches.
 *
 * The validator (tools/validate-scenario.mjs, passed --views if given) runs first; if it finds errors, nothing is
 * written. --list prints every packed file. --report lists the asset files in the folder that scenario.json
 * references and those it doesn't (left out of the package unless --with-sources), grouped by folder, with the
 * raw/ and source/ folders counted apart as source art. A scenario that still has setting.dev_skip gets a warning.
 * Default output: packages/<id>.zip at the repository root.
 */
import { readFileSync, writeFileSync, existsSync, statSync, readdirSync, mkdirSync } from 'fs';
import { join, dirname, relative, resolve, basename, sep } from 'path';
import { spawnSync } from 'child_process';
import { deflateRawSync } from 'zlib';
import * as zlib from 'zlib';
import { fileURLToPath } from 'url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const opt = (name) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : undefined; };
const flag = (name) => args.includes(name);
const target = args.find((a, i) => !a.startsWith('--') && !['--out', '--views'].includes(args[i - 1]));
if (!target) {
  console.log('Usage: node tools/pack-scenario.mjs scenarios/<id> [--out file.zip] [--with-sources] [--views <prefix>] [--list] [--report]');
  process.exit(1);
}
const dir = resolve(target.endsWith('.json') ? dirname(target) : target);
const jsonPath = join(dir, 'scenario.json');
if (!existsSync(jsonPath)) { console.error(`No scenario.json in ${dir}`); process.exit(1); }

// ---- 1. the validator is the gate ---------------------------------------------------------------------------
const vArgs = [join(ROOT, 'tools/validate-scenario.mjs'), jsonPath];
if (opt('--views')) vArgs.push('--views', opt('--views'));
const v = spawnSync(process.execPath, vArgs, { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
const summary = (v.stdout || '').trim().split('\n').pop();
if (v.status !== 0) {
  process.stdout.write((v.stdout || '') + (v.stderr || ''));
  console.error(`\nNot packed: the validator found errors in ${relative(process.cwd(), jsonPath)}. Fix them and pack again.`);
  process.exit(1);
}
console.log(`validator: ${summary}`);

// ---- 2. which files ----------------------------------------------------------------------------------------
const scenario = JSON.parse(readFileSync(jsonPath, 'utf8'));
const id = scenario.metadata?.id || basename(dir);
const ASSET = /\.(png|webp|jpe?g|gif|svg|avif|mp3|wav|ogg|m4a|aac|flac|mp4|webm|woff2?|ttf|otf)$/i;
const DOCS = /^(design\.md|readme(\.\w+)?|license(\.\w+)?|credits(\.\w+)?)$/i;
const SKIP_DIRS = new Set(['node_modules', '.git', '__pycache__', '.vite', 'dist']);
const isFile = (p) => { try { return statSync(p).isFile(); } catch { return false; } };
const inside = (p) => { const r = relative(dir, p); return r && !r.startsWith('..') && !r.startsWith(sep); };

const files = new Set(['scenario.json']);
const walkAll = (d, cb) => {
  for (const e of readdirSync(d, { withFileTypes: true })) {
    if (e.isDirectory()) { if (!SKIP_DIRS.has(e.name)) walkAll(join(d, e.name), cb); }
    else if (e.isFile() && e.name !== '.DS_Store' && !/\.pyc$/.test(e.name)) cb(join(d, e.name), e.name);
  }
};
if (scenario.setting?.dev_skip) {
  console.log(`warning: setting.dev_skip is still in scenario.json (${[].concat(scenario.setting.dev_skip).length} testing shortcut(s)). ` +
    'Players never see the buttons (only ?dev shows them), but remove it before publishing.');
}
// every asset file scenario.json names (always worked out: --report needs it even with --with-sources)
const referenced = new Set(), missing = new Set();
const walkJson = (x) => {
  if (Array.isArray(x)) { x.forEach(walkJson); return; }
  if (x && typeof x === 'object') { Object.values(x).forEach(walkJson); return; }
  if (typeof x !== 'string' || !ASSET.test(x) || /^[a-z]+:/i.test(x)) return;
  const p = resolve(dir, x.replace(/^\.?\//, ''));
  if (!inside(p)) return;
  if (isFile(p)) referenced.add(relative(dir, p).split(sep).join('/')); else missing.add(x);
};
walkJson(scenario);
if (flag('--report')) {
  const all = [];
  walkAll(dir, (p, name) => { if (ASSET.test(name)) all.push(relative(dir, p).split(sep).join('/')); });
  const SRC = /(^|\/)(raw|source|sources|edit_raw|edit_masks)\//;
  const unref = all.filter((r) => !referenced.has(r));
  const size = (list) => list.reduce((n, r) => n + statSync(join(dir, r)).size, 0);
  const mbs = (n) => (n / 1048576).toFixed(1) + ' MB';
  const group = (list) => {
    const g = {};
    for (const r of list) { const k = r.includes('/') ? r.slice(0, r.lastIndexOf('/') + 1) : './'; (g[k] ||= []).push(r); }
    return Object.entries(g).sort((a, b) => a[0].localeCompare(b[0]));
  };
  const srcArt = unref.filter((r) => SRC.test(r)), other = unref.filter((r) => !SRC.test(r));
  console.log(`\nreport: ${all.length} asset files in the folder`);
  console.log(`  referenced by scenario.json: ${referenced.size} (${mbs(size([...referenced]))})`);
  for (const [k, l] of group([...referenced])) console.log(`    ${k.padEnd(40)} ${String(l.length).padStart(4)}  ${mbs(size(l))}`);
  console.log(`  unreferenced source art (raw/, source/, edit_raw/, edit_masks/): ${srcArt.length} (${mbs(size(srcArt))})`);
  for (const [k, l] of group(srcArt)) console.log(`    ${k.padEnd(40)} ${String(l.length).padStart(4)}  ${mbs(size(l))}`);
  console.log(`  unreferenced, not source art (unused, retired or design pictures): ${other.length} (${mbs(size(other))})`);
  for (const [k, l] of group(other)) {
    console.log(`    ${k} (${l.length}, ${mbs(size(l))})`);
    const show = flag('--list') ? l : l.slice(0, 30);   // --list prints every name
    for (const r of show) console.log(`      ${r.slice(k === './' ? 0 : k.length)}`);
    if (show.length < l.length) console.log(`      … ${l.length - show.length} more (--list shows all)`);
  }
  if (missing.size) console.log(`  referenced but not in the folder: ${[...missing].join(', ')}`);
  console.log('');
}
if (flag('--with-sources')) {
  walkAll(dir, (p) => files.add(relative(dir, p).split(sep).join('/')));
} else {
  for (const r of referenced) files.add(r);
  // docs and credits: design.md / README / LICENSE at the top, CREDITS anywhere outside raw and source folders
  walkAll(dir, (p, name) => {
    const rel = relative(dir, p).split(sep).join('/');
    const top = !rel.includes('/');
    if (/^credits(\.\w+)?$/i.test(name) && !/(^|\/)(raw|source|sources|scripts)\//.test(rel)) files.add(rel);
    else if (top && DOCS.test(name)) files.add(rel);
  });
  if (missing.size) console.log(`note: ${missing.size} referenced path(s) not in the folder (left out): ${[...missing].slice(0, 5).join(', ')}${missing.size > 5 ? ' …' : ''}`);
}

// ---- 3. write the zip (store media that doesn't shrink, deflate the rest) -----------------------------------
const crcTable = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
const crc32 = zlib.crc32 ?? ((buf) => { let c = 0xffffffff; for (const b of buf) c = crcTable[(c ^ b) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; });
// a fixed timestamp keeps packages reproducible: the same folder packs to the same bytes
const DOS_TIME = 0, DOS_DATE = ((2026 - 1980) << 9) | (1 << 5) | 1;

const sorted = [...files].sort((a, b) => (a === 'scenario.json' ? -1 : b === 'scenario.json' ? 1 : a.localeCompare(b)));
const locals = [], centrals = [];
let offset = 0, rawTotal = 0;
for (const rel of sorted) {
  const data = readFileSync(join(dir, rel));
  rawTotal += data.length;
  const deflated = deflateRawSync(data, { level: 9 });
  const store = deflated.length >= data.length;
  const body = store ? data : deflated;
  const name = Buffer.from(`${id}/${rel}`, 'utf8');
  const crc = crc32(data) >>> 0;
  if (body.length >= 0xffffffff || offset >= 0xffffffff) { console.error('Package too large for a plain zip (over 4 GB).'); process.exit(1); }
  const head = Buffer.alloc(30);
  head.writeUInt32LE(0x04034b50, 0); head.writeUInt16LE(20, 4); head.writeUInt16LE(0x0800, 6); head.writeUInt16LE(store ? 0 : 8, 8);
  head.writeUInt16LE(DOS_TIME, 10); head.writeUInt16LE(DOS_DATE, 12); head.writeUInt32LE(crc, 14);
  head.writeUInt32LE(body.length, 18); head.writeUInt32LE(data.length, 22); head.writeUInt16LE(name.length, 26); head.writeUInt16LE(0, 28);
  const cen = Buffer.alloc(46);
  cen.writeUInt32LE(0x02014b50, 0); cen.writeUInt16LE(20, 4); cen.writeUInt16LE(20, 6); cen.writeUInt16LE(0x0800, 8); cen.writeUInt16LE(store ? 0 : 8, 10);
  cen.writeUInt16LE(DOS_TIME, 12); cen.writeUInt16LE(DOS_DATE, 14); cen.writeUInt32LE(crc, 16); cen.writeUInt32LE(body.length, 20);
  cen.writeUInt32LE(data.length, 24); cen.writeUInt16LE(name.length, 28); cen.writeUInt32LE(offset, 42);
  locals.push(head, name, body);
  centrals.push(cen, name);
  offset += head.length + name.length + body.length;
}
const cdSize = centrals.reduce((n, b) => n + b.length, 0);
const end = Buffer.alloc(22);
end.writeUInt32LE(0x06054b50, 0); end.writeUInt16LE(sorted.length, 8); end.writeUInt16LE(sorted.length, 10);
end.writeUInt32LE(cdSize, 12); end.writeUInt32LE(offset, 16);
const zip = Buffer.concat([...locals, ...centrals, end]);

const out = resolve(opt('--out') || join(ROOT, 'packages', `${id}.zip`));
mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, zip);

const mb = (n) => (n / 1048576).toFixed(n < 10485760 ? 2 : 1) + ' MB';
const byTop = {};
for (const rel of sorted) { const k = rel.includes('/') ? rel.split('/')[0] + '/' : rel; byTop[k] = (byTop[k] || 0) + statSync(join(dir, rel)).size; }
if (flag('--list')) for (const rel of sorted) console.log(`  ${rel}`);
console.log(`packed ${sorted.length} files (${mb(rawTotal)} unpacked${flag('--with-sources') ? ', with sources' : ''}): ` +
  Object.entries(byTop).sort((a, b) => b[1] - a[1]).map(([k, n]) => `${k} ${mb(n)}`).join(', '));
console.log(`${relative(process.cwd(), out) || out}: ${mb(zip.length)}`);
