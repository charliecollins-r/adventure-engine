#!/usr/bin/env node
/**
 * Publish an adventure to the Steam Workshop (docs/STEAM.md → The publish gate, Testing the Workshop).
 *
 *   node tools/publish-workshop.mjs adventures/<id> [--dry-run] [--item <id>] [--visibility private|unlisted|friends|public]
 *        [--change-note "..."] [--app-id 480] [--max-states N] [--proof-args '<JSON array>'] [--keep]
 *
 * It refuses to upload unless every gate passes, in this order:
 *   1. tools/validate-adventure.mjs --strict passes.
 *   2. tools/softlock-search.mjs proves it can be won with no soft-lock: `--goal win` for a game without
 *      setting.dev_skip, else `--milestones` with the adventure's scripts/proof_cache.json (segments already proven are
 *      read from it; a stale one is searched). A capped search, one out of time, or any soft-lock blocks the upload.
 *      The summary goes into the package as proof.json (states, exhaustive, the date, the engine version it needs).
 *   3. tools/pack-adventure.mjs packs it (its pack.json options), and the package is unzipped into a fresh staging
 *      folder: only the packed files and proof.json, nothing else from your disk.
 *   4. The staging folder passes the very check the desktop app runs on every subscribed item (desktop/workshop.cjs
 *      checkFolder: no links, no scripts or pages, bounded sizes, an adventure.json that is an adventure).
 * Then it uploads through steamworks.js (desktop/node_modules; Steam must be running and signed in): a new item the
 * first time (its id is kept in <adventure>/workshop.json so later runs update the same item), private unless
 * --visibility says otherwise (an update keeps the visibility unless --visibility is given), with:
 *   title: metadata.title; description: metadata.description, tagline, made_note, credits and an engine line;
 *   preview: metadata.cover (a PNG/JPEG/GIF under 1 MB as it is, else re-encoded to a JPEG by Python's Pillow);
 *   tags: metadata.tags without their family prefix ("theme: prison break" → "Prison break"), at most 10;
 *   content: the staging folder; change note: metadata.version and --change-note.
 * --dry-run runs every gate and prints all it would send, without Steam. --keep keeps the staging folder.
 * On a builder's first upload Steam answers needsToAcceptAgreement: the item stays hidden until the Workshop legal
 * agreement is accepted (the link is printed).
 */
import { readFileSync, writeFileSync, existsSync, mkdirSync, mkdtempSync, rmSync, statSync, copyFileSync } from 'node:fs';
import { join, dirname, resolve, basename, extname, sep } from 'node:path';
import { tmpdir } from 'node:os';
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const require = createRequire(import.meta.url);

export const ENGINE_VERSION = '0.1';
export const AGREEMENT_URL = 'https://steamcommunity.com/sharedfiles/workshoplegalagreement';
export const LIMITS = { title: 128, description: 8000, changeNote: 8000, tags: 10, tagChars: 24, previewBytes: 1024 * 1024 };
const VISIBILITY = { public: 0, friends: 1, private: 2, unlisted: 3 }; // steamworks.js workshop.UgcItemVisibility
const STATUS = ['', 'preparing config', 'preparing content', 'uploading content', 'uploading preview', 'committing changes']; // UpdateStatus

/** The command line, parsed. */
export function parseArgs(argv) {
  const opts = { dryRun: false, keep: false, appId: 480, visibility: null, item: null, changeNote: '', maxStates: 4000000, proofArgs: [], dir: null };
  const takes = new Set(['--item', '--visibility', '--change-note', '--app-id', '--max-states', '--proof-args']);
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--dry-run') opts.dryRun = true;
    else if (a === '--keep') opts.keep = true;
    else if (takes.has(a)) {
      const v = argv[++i];
      if (v === undefined) throw new Error(`${a} needs a value`);
      if (a === '--item') { if (!/^\d{1,20}$/.test(v) || BigInt(v) === 0n) throw new Error('--item takes a Workshop item id (digits)'); opts.item = v; }
      else if (a === '--visibility') { if (!(v in VISIBILITY)) throw new Error(`--visibility is one of ${Object.keys(VISIBILITY).join(', ')}`); opts.visibility = v; }
      else if (a === '--change-note') opts.changeNote = v;
      else if (a === '--app-id') { if (!/^\d{1,10}$/.test(v)) throw new Error('--app-id takes a number'); opts.appId = Number(v); }
      else if (a === '--max-states') { if (!/^\d+$/.test(v)) throw new Error('--max-states takes a number'); opts.maxStates = Number(v); }
      else if (a === '--proof-args') {
        let p; try { p = JSON.parse(v); } catch { throw new Error('--proof-args takes a JSON array of strings'); }
        if (!Array.isArray(p) || !p.every((x) => typeof x === 'string')) throw new Error('--proof-args takes a JSON array of strings');
        opts.proofArgs = p;
      }
    } else if (a.startsWith('--')) throw new Error(`unknown option ${a}`);
    else if (opts.dir) throw new Error('one adventure folder at a time');
    else opts.dir = a;
  }
  if (!opts.dir) throw new Error('Usage: node tools/publish-workshop.mjs adventures/<id> [--dry-run] [--item <id>] [--visibility private|unlisted|friends|public] [--change-note "..."]');
  return opts;
}

/** "theme: prison break" → "Prison break"; commas (Steam's separator) dropped; at most 10, each at most 24 characters. */
export function workshopTags(tags) {
  const out = [];
  for (const t of Array.isArray(tags) ? tags : []) {
    if (typeof t !== 'string') continue;
    const m = /^\s*[a-z]+\s*:\s*(.+?)\s*$/i.exec(t);
    let text = (m ? m[1] : t).replace(/[,\u0000-\u001f]/g, ' ').replace(/\s+/g, ' ').trim();
    if (!text || text.length > LIMITS.tagChars) continue;
    text = text.charAt(0).toUpperCase() + text.slice(1);
    if (!out.some((x) => x.toLowerCase() === text.toLowerCase())) out.push(text);
    if (out.length >= LIMITS.tags) break;
  }
  return out;
}

const clip = (s, n) => (s.length > n ? s.slice(0, n - 1) + '…' : s);
const str = (v) => (typeof v === 'string' ? v.trim() : '');

/** The item's title, description and change note from adventure.json's metadata. */
export function itemText(adventure, changeNote = '') {
  const md = adventure && typeof adventure.metadata === 'object' && adventure.metadata ? adventure.metadata : {};
  const title = clip(str(md.title), LIMITS.title);
  const parts = [str(md.description), str(md.tagline), str(md.made_note), str(md.credits)].filter(Boolean);
  const seen = new Set();
  const desc = parts.filter((p) => (seen.has(p) ? false : (seen.add(p), true)));
  desc.push(`An adventure for Adventure Engine (engine ${ENGINE_VERSION} or newer). Subscribe, then open Adventure Engine: it appears on the Play page.`);
  const note = [md.version !== undefined ? `Version ${String(md.version)}` : '', str(changeNote)].filter(Boolean).join(': ');
  return { title, description: clip(desc.join('\n\n'), LIMITS.description), changeNote: clip(note || 'Published with tools/publish-workshop.mjs', LIMITS.changeNote) };
}

/** Runs a command, answers { status, out }. */
function defaultRun(cmd, args, opts = {}) {
  const r = spawnSync(cmd, args, { cwd: ROOT, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024, ...opts });
  return { status: r.error ? -1 : r.status, out: `${r.stdout || ''}${r.stderr || ''}${r.error ? r.error.message : ''}` };
}

/** Gate 2: the proof. Answers { ok, proof } or { ok: false, why }. */
export function prove(adventurePath, adventure, opts, run, work) {
  const sum = join(work, 'proof-summary.json');
  const skips = Array.isArray(adventure?.setting?.dev_skip) ? adventure.setting.dev_skip.length : 0;
  const heap = ['--max-old-space-size=6000'];
  const tool = join(ROOT, 'tools', 'softlock-search.mjs');
  let args;
  if (skips) {
    const cache = join(dirname(adventurePath), 'scripts', 'proof_cache.json');
    args = [...heap, tool, adventurePath, '--milestones', '--goal', 'win', '--cache', cache, '--max', String(opts.maxStates), '--summary-json', sum, ...opts.proofArgs];
  } else {
    args = [...heap, tool, adventurePath, '--goal', 'win', '--max', String(opts.maxStates), '--summary-json', sum, ...opts.proofArgs];
  }
  const r = run(process.execPath, args);
  if (!existsSync(sum)) return { ok: false, why: `the soft-lock search wrote no summary (exit ${r.status})\n${r.out.slice(-1500)}` };
  let s;
  try { s = JSON.parse(readFileSync(sum, 'utf8')); } catch { return { ok: false, why: 'the soft-lock search summary is not JSON' }; }
  const segs = Array.isArray(s.segments) ? s.segments.map((x) => ({ label: x.label, ...(x.result || {}) })) : [{ label: 'start → win', ...s }];
  const bad = segs.filter((x) => !(x.exhaustive === true && x.locked === 0 && x.canWin === true && !x.timedOut));
  if (r.status !== 0 || bad.length) {
    const why = bad.map((x) => `${x.label}: ${x.locked ? `${x.locked} soft-locked states` : x.canWin === false ? "can't reach its goal" : x.timedOut ? 'out of time' : x.exhaustive === false ? 'capped (not exhaustive)' : 'not proven'}`).join('; ');
    return { ok: false, why: `not proven: ${why || `the search exited ${r.status}`}` };
  }
  const proof = {
    proved: new Date().toISOString(), engine: ENGINE_VERSION, tool: 'tools/softlock-search.mjs',
    exhaustive: true, softlocked: 0, segments: segs.map((x) => ({ label: x.label, states: x.states ?? null, cached: !!x.cached })),
    states: segs.reduce((n, x) => n + (Number(x.states) || 0), 0),
  };
  return { ok: true, proof };
}

/** Unzips a package (one top folder) into `dest`, refusing any entry that would land outside it. */
export function unzipPackage(zipFile, dest) {
  const { unzipSync } = require(join(ROOT, 'client', 'node_modules', 'fflate'));
  const files = unzipSync(readFileSync(zipFile));
  const names = Object.keys(files).filter((n) => !n.endsWith('/'));
  const tops = new Set(names.map((n) => n.split('/')[0]));
  const strip = tops.size === 1 && !names.includes('adventure.json') ? `${[...tops][0]}/` : '';
  const root = resolve(dest);
  for (const n of names) {
    const rel = n.startsWith(strip) ? n.slice(strip.length) : n;
    if (!rel || rel.split(/[\\/]/).some((p) => p === '..' || p === '') || /^[a-z]:/i.test(rel) || rel.startsWith('/')) throw new Error(`the package holds a bad path (${n})`);
    const out = resolve(root, rel);
    if (!out.startsWith(root + sep)) throw new Error(`the package holds a path outside it (${n})`);
    mkdirSync(dirname(out), { recursive: true });
    writeFileSync(out, files[n]);
  }
  return names.length;
}

/** The preview: the cover as it is when Steam takes it, else a JPEG under 1 MB made with Pillow. Answers a path or null. */
export function preview(content, adventure, work, run) {
  const cover = str(adventure?.metadata?.cover) || str(adventure?.views?.[0]?.background_file);
  if (!cover) return { path: null, note: 'no metadata.cover: the item has no preview picture' };
  const src = resolve(content, cover);
  if (!src.startsWith(resolve(content) + sep) || !existsSync(src)) return { path: null, note: `the cover ${cover} is not in the package` };
  const ext = extname(src).toLowerCase();
  if (['.png', '.jpg', '.jpeg', '.gif'].includes(ext) && statSync(src).size < LIMITS.previewBytes) {
    const out = join(work, `preview${ext}`);
    copyFileSync(src, out);
    return { path: out, note: `the cover as it is (${cover})` };
  }
  const out = join(work, 'preview.jpg');
  const py = [
    'import sys', 'from PIL import Image',
    'im = Image.open(sys.argv[1]).convert("RGB")',
    'im.thumbnail((1920, 1080))',
    'q = 90',
    'while True:',
    '    im.save(sys.argv[2], "JPEG", quality=q)',
    '    import os',
    '    if os.path.getsize(sys.argv[2]) < 1000000 or q <= 40: break',
    '    q -= 10',
  ].join('\n');
  for (const exe of process.platform === 'win32' ? ['python', 'py'] : ['python3', 'python']) {
    const r = run(exe, ['-I', '-c', py, src, out]);
    if (r.status === 0 && existsSync(out) && statSync(out).size < LIMITS.previewBytes) return { path: out, note: `the cover re-encoded to a JPEG (${cover})` };
  }
  return { path: null, note: `the cover ${cover} needs re-encoding to a JPEG under 1 MB and Python with Pillow isn't available: the item has no preview` };
}

function loadSteamworks() {
  const desktop = createRequire(join(ROOT, 'desktop', 'package.json'));
  return desktop('steamworks.js');
}

/** Uploads; answers { item, agreement }. */
async function upload(steamworks, opts, details, record, log) {
  const client = steamworks.init(opts.appId);
  const ws = client.workshop;
  let item = opts.item || record.item_id || null;
  let agreement = false;
  if (!item) {
    const r = await ws.createItem(opts.appId);
    item = r.itemId.toString();
    agreement = !!r.needsToAcceptAgreement;
    log(`created Workshop item ${item}`);
  }
  const update = { ...details, ...(opts.visibility || !record.item_id && !opts.item ? { visibility: VISIBILITY[opts.visibility || 'private'] } : {}) };
  const r = await new Promise((res, rej) => {
    let last = '';
    ws.updateItemWithCallback(BigInt(item), update, opts.appId, res, rej, (p) => {
      const line = `${STATUS[p.status] || 'working'}${p.total > 0n ? ` ${Number((p.progress * 100n) / p.total)}%` : ''}`;
      if (line !== last) { last = line; log(`  ${line}`); }
    }, 500);
  });
  return { item: (r && r.itemId !== undefined ? r.itemId.toString() : item), agreement: agreement || !!(r && r.needsToAcceptAgreement), created: !opts.item && !record.item_id };
}

/**
 * The whole publish. `deps` (for the tests): run(cmd, args) → { status, out }, steamworks (the module), log.
 * Answers an exit code: 0 published (or a clean dry run), 1 a gate refused, 2 a usage error, 3 Steam failed.
 */
export async function publish(argv, deps = {}) {
  const log = deps.log || ((m) => console.log(m));
  const run = deps.run || defaultRun;
  let opts;
  try { opts = parseArgs(argv); } catch (e) { log(e.message); return 2; }
  const dir = resolve(opts.dir.endsWith('.json') ? dirname(opts.dir) : opts.dir);
  const adventurePath = join(dir, 'adventure.json');
  if (!existsSync(adventurePath)) { log(`No adventure.json in ${dir}`); return 2; }
  let adventure;
  try { adventure = JSON.parse(readFileSync(adventurePath, 'utf8')); } catch (e) { log(`adventure.json is not JSON: ${e.message}`); return 1; }
  const id = str(adventure?.metadata?.id) || basename(dir);
  const work = mkdtempSync(join(deps.tmp || tmpdir(), 'publish-workshop-'));
  const content = join(work, 'content');
  const done = (code) => { if (!opts.keep) rmSync(work, { recursive: true, force: true }); else log(`staging kept: ${work}`); return code; };

  log(`== Publishing ${id} to the Steam Workshop${opts.dryRun ? ' (dry run)' : ''}`);
  log('\n== 1. validator (--strict)');
  const v = run(process.execPath, [join(ROOT, 'tools', 'validate-adventure.mjs'), adventurePath, '--strict']);
  if (v.status !== 0) { log(v.out.slice(-3000)); log('REFUSED: the validator found errors or unaccepted warnings. Fix them, then publish again.'); return done(1); }
  log('ok: the validator passes --strict');

  log('\n== 2. soft-lock proof');
  const p = prove(adventurePath, adventure, opts, run, work);
  if (!p.ok) { log(`REFUSED: ${p.why}`); return done(1); }
  log(`ok: proven, ${p.proof.states.toLocaleString()} states, no soft-lock (${p.proof.segments.length} segment${p.proof.segments.length > 1 ? 's' : ''})`);

  log('\n== 3. pack');
  const zip = join(work, `${id}.zip`);
  const pk = run(process.execPath, [join(ROOT, 'tools', 'pack-adventure.mjs'), dir, '--out', zip, '--budget', '100000']);
  if (pk.status !== 0 || !existsSync(zip)) { log(pk.out.slice(-3000)); log('REFUSED: packing failed.'); return done(1); }
  mkdirSync(content);
  let count;
  try { count = unzipPackage(zip, content); } catch (e) { log(`REFUSED: ${e.message}`); return done(1); }
  writeFileSync(join(content, 'proof.json'), JSON.stringify(p.proof, null, 2) + '\n');
  log(`ok: ${count} files packed (${(statSync(zip).size / 1048576).toFixed(1)} MB zipped), plus proof.json`);

  log('\n== 4. the check every player\'s app runs');
  const { checkFolder } = require(join(ROOT, 'desktop', 'workshop.cjs'));
  const c = checkFolder(content, 'ws-1');
  if (!c.ok) { log(`REFUSED: the app would refuse this package: ${c.reason}`); return done(1); }
  log(`ok: ${c.files} files, ${(c.bytes / 1048576).toFixed(1)} MB, nothing a player's app would refuse`);

  const text = itemText(adventure, opts.changeNote);
  const tags = workshopTags(adventure?.metadata?.tags);
  const pv = preview(content, adventure, work, run);
  const recordFile = join(dir, 'workshop.json');
  let record = {};
  try { record = existsSync(recordFile) ? JSON.parse(readFileSync(recordFile, 'utf8')) : {}; } catch { record = {}; }
  if (record.app_id !== undefined && record.app_id !== opts.appId) record = {}; // an item of another app is not ours to update
  const target = opts.item || record.item_id || null;
  const details = { title: text.title, description: text.description, changeNote: text.changeNote, contentPath: content, tags, ...(pv.path ? { previewPath: pv.path } : {}) };

  log('\n== What goes up');
  log(`  app:         ${opts.appId}${opts.appId === 480 ? " (Spacewar, Valve's test app)" : ''}`);
  log(`  item:        ${target ? `update ${target}` : 'a new item'}`);
  log(`  visibility:  ${opts.visibility || (target ? 'unchanged' : 'private')}`);
  log(`  title:       ${text.title}`);
  log(`  tags:        ${tags.join(', ') || '(none)'}`);
  log(`  preview:     ${pv.note}`);
  log(`  content:     ${content} (${c.files} files)`);
  log(`  change note: ${text.changeNote}`);
  log(`  description:\n${text.description.split('\n').map((l) => `    ${l}`).join('\n')}`);
  if (opts.dryRun) { log('\nDry run: nothing was sent to Steam.'); return done(0); }

  log('\n== 5. upload (Steam must be running and signed in)');
  let steamworks;
  try { steamworks = deps.steamworks || loadSteamworks(); } catch (e) { log(`Steam: steamworks.js didn't load (${e.message}). Run \`cd desktop && npm install\` first.`); return done(3); }
  let r;
  try { r = await upload(steamworks, { ...opts, item: target }, details, record, log); } catch (e) {
    log(`Steam: the upload failed (${e && e.message ? e.message : e}). Is Steam running and signed in, with the app (${opts.appId}) in your library?`);
    return done(3);
  }
  if (r.created || record.item_id !== r.item) {
    writeFileSync(recordFile, JSON.stringify({ app_id: opts.appId, item_id: r.item, about: 'The Steam Workshop item tools/publish-workshop.mjs publishes this adventure to (updates go to it).' }, null, 2) + '\n');
    log(`recorded the item in ${recordFile}`);
  }
  log(`\nPublished: https://steamcommunity.com/sharedfiles/filedetails/?id=${r.item}`);
  if (r.agreement) log(`\nSteam says you haven't accepted the Workshop legal agreement yet: the item stays hidden until you do.\nAccept it here (signed in as the uploader): ${AGREEMENT_URL}`);
  return done(0);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  publish(process.argv.slice(2)).then((code) => { process.exitCode = code; process.exit(code); }, (e) => { console.error(e); process.exit(3); });
}
