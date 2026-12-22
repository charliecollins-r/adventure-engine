#!/usr/bin/env node
/**
 * Pack an adventure folder into an adventure package: one .zip the player opens with "Load an adventure file" on the
 * Community page (or drops onto it). The format Steam Workshop items will use.
 *
 * Usage:
 *   node tools/pack-adventure.mjs adventures/<id> [--out file.zip] [--with-sources] [--views <prefix>] [--list] [--report]
 *                                [--no-optimize] [--lossy] [--lossy-match <regex>] [--compact-audio] [--voice-kbps <N>]
 *                                [--budget <MB>] [--fail-over-budget]
 *
 * What goes in (inside one top folder named after the adventure id):
 *   - adventure.json
 *   - every file adventure.json references (any string naming an existing image, sound, video or font in the folder)
 *   - design.md, README*, LICENSE*, and every CREDITS* file (they carry the attributions the licences ask for)
 * With --with-sources, the whole folder instead (scripts, raw/ and source/ art, design notes), minus caches.
 *
 * The validator (tools/validate-adventure.mjs, passed --views if given) runs first; if it finds errors, nothing is
 * written. --list prints every packed file. --report lists the asset files in the folder that adventure.json
 * references and those it doesn't (left out of the package unless --with-sources), grouped by folder, with the
 * raw/ and source/ folders counted apart as source art. setting.dev_skip (testing shortcuts) is left out of the packed adventure.json;
 * setting.passwords ship, with any from_dev_skip copied into the password's effects.
 * Default output: packages/<id>.zip at the repository root.
 *
 * PNGs are shrunk in the PACKED COPIES only (the adventure's own files are never touched): tools/optimize-png.py
 * re-encodes each one losslessly (oxipng or optipng if installed, else Pillow at zlib level 9 in the smallest exact
 * pixel format) and keeps it only if it is smaller AND decodes to exactly the same pixels. Results are cached by
 * content in packages/.png-cache/, so packing again is quick. --lossy also quantizes to 256 colours (pngquant if
 * installed, else Pillow): much smaller, but check the sprites in the game. --lossy-match <regex> quantizes only the PNGs
 * whose path in the adventure matches (e.g. '^sprites/(tilly|biscuit)_': the character sheets, drawn small, while the
 * state sprites laid over the painting stay pixel-identical so no seam shows); the rest stay lossless. --no-optimize packs the files as they are.
 * --compact-audio re-encodes the packed copies of sounds (ffmpeg, cached the same way): spoken lines (any file under a
 * voice/ folder) to mono MP3 at 48 kbps (--voice-kbps <N> sets the rate; given alone it turns --compact-audio on),
 * which speech doesn't miss, and any other MP3 above 128 kbps (music) to 128 kbps with its channels kept; effects
 * under 128 kbps are left alone. A copy is kept only if it is smaller. Like --lossy, listen to it in the game.
 * The package size is checked against a budget (default 10 MB, --budget <MB>); over it you get a warning listing the
 * biggest files, and with --fail-over-budget the command exits 1 (a showcase's make.py check uses it as a gate).
 * An adventure can keep its options in <adventure>/pack.json ({"args": [...]}), added after the command line's (which win);
 * --no-pack-json ignores the file. pack.json itself is never packed.
 */
import { readFileSync, writeFileSync, existsSync, statSync, mkdirSync } from 'fs';
import { join, dirname, relative, resolve, basename, sep } from 'path';
import { spawnSync } from 'child_process';
import { deflateRawSync } from 'zlib';
import * as zlib from 'zlib';
import { fileURLToPath } from 'url';
import { createHash } from 'crypto';
import { ASSET, SOURCE_ART, walkFiles, referencedAssets } from './adventure-files.mjs';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const opt = (name) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : undefined; };
const flag = (name) => args.includes(name);
const target = args.find((a, i) => !a.startsWith('--') && !['--out', '--views', '--budget', '--lossy-match', '--voice-kbps'].includes(args[i - 1]));
if (!target) {
  console.log('Usage: node tools/pack-adventure.mjs adventures/<id> [--out file.zip] [--with-sources] [--views <prefix>] [--list] [--report] [--no-optimize] [--lossy] [--lossy-match <regex>] [--compact-audio] [--voice-kbps <N>] [--budget <MB>] [--fail-over-budget] [--no-pack-json]');
  process.exit(1);
}
const dir = resolve(target.endsWith('.json') ? dirname(target) : target);
const jsonPath = join(dir, 'adventure.json');
if (!existsSync(jsonPath)) { console.error(`No adventure.json in ${dir}`); process.exit(1); }
// An adventure's own packing options: <adventure>/pack.json {"args": ["--compact-audio", ...]} is added after the command
// line's (a flag given on the command line wins, since options are read from the first occurrence), so every route to
// a package (make.py pack, this tool by hand, a CI job) packs it the same way. --no-pack-json ignores it.
const packJson = join(dir, 'pack.json');
if (existsSync(packJson) && !flag('--no-pack-json')) {
  const extra = JSON.parse(readFileSync(packJson, 'utf8')).args || [];
  args.push(...extra);
  console.log(`pack.json: ${extra.join(' ')}`);
}

// ---- 1. the validator is the gate ---------------------------------------------------------------------------
const vArgs = [join(ROOT, 'tools/validate-adventure.mjs'), jsonPath];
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
const adventure = JSON.parse(readFileSync(jsonPath, 'utf8'));
const id = adventure.metadata?.id || basename(dir);
const DOCS = /^(design\.md|readme(\.\w+)?|license(\.\w+)?|credits(\.\w+)?)$/i;

const files = new Set(['adventure.json']);
const walkAll = (d, cb) => walkFiles(d, cb);
const devSkips = adventure.setting?.dev_skip ? [].concat(adventure.setting.dev_skip).length : 0;
if (devSkips) {
  console.log(`setting.dev_skip: ${devSkips} testing shortcut(s) left out of the packed adventure.json (the repo's copy keeps them for ?dev and softlock-search --from-dev-skip).`);
}
// every asset file adventure.json names (always worked out: --report needs it even with --with-sources)
const { referenced, missing } = referencedAssets(adventure, dir);
if (flag('--report')) {
  const all = [];
  walkAll(dir, (p, name) => { if (ASSET.test(name)) all.push(relative(dir, p).split(sep).join('/')); });
  const SRC = SOURCE_ART;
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
  console.log(`  referenced by adventure.json: ${referenced.size} (${mbs(size([...referenced]))})`);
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

// ---- 3a. shrink the packed copies of PNGs (lossless unless --lossy; cached by content) ----------------------
const sortedPre = [...files];
const packed = new Map();   // rel -> Buffer to pack instead of the file on disk
// the testing shortcuts (setting.dev_skip) stay in the repo but never ship: the packed adventure.json goes without them.
// It ships without indentation too (Dec 22 2026): the repo's copy stays readable, and a big adventure's package is
// about 17 KB smaller zipped (Follow the Water's 82 KB of JSON to 65 KB), the same data byte for byte once parsed
{
  const shipped = JSON.parse(readFileSync(jsonPath, 'utf8'));
  // passwords (setting.passwords) do ship: one built on a shortcut (from_dev_skip) gets the shortcut's effects copied in
  const setting = shipped.setting ?? {};
  const skips = [].concat(setting.dev_skip ?? []);
  if (Array.isArray(setting.passwords)) setting.passwords = setting.passwords.map(({ from_dev_skip, ...p }) =>
    (from_dev_skip == null ? p : { ...p, effects: [...(skips[from_dev_skip]?.effects ?? []), ...(p.effects ?? [])] }));
  delete setting.dev_skip;
  packed.set('adventure.json', Buffer.from(JSON.stringify(shipped) + '\n', 'utf8'));
}
if (!flag('--no-optimize')) {
  const lossyRe = opt('--lossy-match') ? new RegExp(opt('--lossy-match')) : null;
  const lossy = flag('--lossy') || !!lossyRe;
  const lossyFor = (rel) => flag('--lossy') || (lossyRe ? lossyRe.test(rel) : false);
  const cacheDir = join(ROOT, 'packages', '.png-cache');
  mkdirSync(cacheDir, { recursive: true });
  const todo = [], hits = [];
  for (const rel of sortedPre) {
    if (!/\.png$/i.test(rel)) continue;
    const data = readFileSync(join(dir, rel));
    const key = createHash('sha1').update(data).digest('hex') + (lossyFor(rel) ? '-lossy' : '');
    const c = join(cacheDir, key + '.png'), none = join(cacheDir, key + '.none');
    if (existsSync(c)) hits.push([rel, c]);
    else if (!existsSync(none)) todo.push({ in: join(dir, rel), out: c, rel, none, lossy: lossyFor(rel) });
  }
  if (todo.length) {
    process.stdout.write(`optimising ${todo.length} PNG(s)${lossy ? ' (lossy)' : ''}… `);
    const py = spawnSync('python3', [join(ROOT, 'tools/optimize-png.py')],
      { input: JSON.stringify(todo.map(({ in: i, out, lossy: l }) => ({ in: i, out, lossy: l }))), encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
    if (py.status !== 0) {
      console.log(`skipped: tools/optimize-png.py failed (needs python3 with Pillow and NumPy).\n${(py.stderr || '').trim().split('\n').pop()}`);
    } else {
      const done = new Map((py.stdout || '').trim().split('\n').filter(Boolean).map((l) => { const r = JSON.parse(l); return [r.out, r]; }));
      for (const t of todo) {
        const r = done.get(t.out);
        if (r && r.after < r.before && existsSync(t.out)) hits.push([t.rel, t.out]);
        else writeFileSync(t.none, '');   // remember "can't be shrunk"
      }
      console.log('done');
    }
  }
  for (const [rel, c] of hits) packed.set(rel, readFileSync(c));
  let before = 0, after = 0;
  for (const rel of sortedPre) if (/\.png$/i.test(rel)) { const b = statSync(join(dir, rel)).size; before += b; after += packed.get(rel)?.length ?? b; }
  if (before) console.log(`PNGs: ${(before / 1048576).toFixed(2)} MB → ${(after / 1048576).toFixed(2)} MB (${packed.size} re-encoded, ${lossy ? (lossyRe ? `lossy where the path matches ${lossyRe.source}, the rest pixel-identical: check them in the game` : 'lossy: check them in the game') : 'pixel-identical'})`);
}

// ---- 3b. --compact-audio: smaller packed copies of voices and music (ffmpeg; cached by content) -------------
const voiceKbps = Number(opt('--voice-kbps') ?? 48);
if (!(voiceKbps >= 8 && voiceKbps <= 320)) { console.error(`--voice-kbps: ${opt('--voice-kbps')} is not a bit rate from 8 to 320`); process.exit(1); }
if (flag('--compact-audio') || opt('--voice-kbps') !== undefined) {
  const cacheDir = join(ROOT, 'packages', '.audio-cache');
  mkdirSync(cacheDir, { recursive: true });
  const probe = (f) => {
    const r = spawnSync('ffprobe', ['-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=channels,bit_rate', '-of', 'csv=p=0', f], { encoding: 'utf8' });
    const [ch, br] = (r.stdout || '').trim().split(',').map(Number);
    return { ch: ch || 2, br: br || 0 };
  };
  let before = 0, after = 0, n = 0, failed = 0;
  for (const rel of sortedPre) {
    const voice = /(^|\/)voice\//.test(rel) && /\.(mp3|wav|ogg|m4a)$/i.test(rel);
    if (!voice && !/\.mp3$/i.test(rel)) continue;
    const src = join(dir, rel);
    const data = readFileSync(src);
    let args;
    if (voice) args = ['-ac', '1', '-b:a', `${voiceKbps}k`];
    else { const { ch, br } = probe(src); if (br <= 132000) continue; args = ['-ac', String(ch), '-b:a', '128k']; }
    // a voice clip keeps its path (adventure.json names it), so it stays an .mp3 only if it was one
    if (voice && !/\.mp3$/i.test(rel)) continue;
    const key = createHash('sha1').update(data).digest('hex') + '-' + args.join('');
    const c = join(cacheDir, key + '.mp3');
    if (!existsSync(c)) {
      const r = spawnSync('ffmpeg', ['-v', 'error', '-y', '-i', src, '-map_metadata', '-1', '-codec:a', 'libmp3lame', ...args, c]);
      if (r.status !== 0 || !existsSync(c)) { failed++; continue; }
    }
    const out = readFileSync(c);
    before += data.length;
    if (out.length < data.length) { packed.set(rel, out); after += out.length; n++; } else after += data.length;
  }
  if (failed) console.log(`--compact-audio: ${failed} sound(s) left as they are (ffmpeg failed or missing)`);
  if (before) console.log(`sounds: ${(before / 1048576).toFixed(2)} MB → ${(after / 1048576).toFixed(2)} MB (${n} re-encoded: voices mono ${voiceKbps} kbps, music 128 kbps; listen to them in the game)`);
}

const sorted = [...files].sort((a, b) => (a === 'adventure.json' ? -1 : b === 'adventure.json' ? 1 : a.localeCompare(b)));
const locals = [], centrals = [];
let offset = 0, rawTotal = 0;
for (const rel of sorted) {
  const data = packed.get(rel) ?? readFileSync(join(dir, rel));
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
for (const rel of sorted) { const k = rel.includes('/') ? rel.split('/')[0] + '/' : rel; byTop[k] = (byTop[k] || 0) + (packed.get(rel)?.length ?? statSync(join(dir, rel)).size); }
if (flag('--list')) for (const rel of sorted) console.log(`  ${rel}`);
console.log(`packed ${sorted.length} files (${mb(rawTotal)} unpacked${flag('--with-sources') ? ', with sources' : ''}): ` +
  Object.entries(byTop).sort((a, b) => b[1] - a[1]).map(([k, n]) => `${k} ${mb(n)}`).join(', '));
console.log(`${relative(process.cwd(), out) || out}: ${mb(zip.length)}`);

// ---- 4. size budget ------------------------------------------------------------------------------------------
const budget = Number(opt('--budget') ?? 10);
if (budget > 0 && zip.length > budget * 1048576) {
  const big = sorted.map((rel) => [rel, packed.get(rel)?.length ?? statSync(join(dir, rel)).size]).sort((a, b) => b[1] - a[1]).slice(0, 5);
  console.log(`warning: the package is ${mb(zip.length)}, over the ${budget} MB budget (--budget <MB> to change it). Biggest files: ` +
    big.map(([r, n]) => `${r} ${mb(n)}`).join(', ') +
    (flag('--lossy') ? '' : '. --lossy quantizes PNGs to 256 colours; long talk sheets shrink most if only the mouth is redrawn.') +
    (flag('--compact-audio') ? '' : ' --compact-audio re-encodes voices to mono 48 kbps (--voice-kbps) and music to 128 kbps.'));
  if (flag('--fail-over-budget')) { console.log('error: over budget (--fail-over-budget)'); process.exit(1); }
}
