#!/usr/bin/env node
/**
 * Stage the public web build for GitHub Pages (.github/workflows/pages.yml): the player, the menu, the guides and the
 * shipped adventures, nothing else.
 *
 * Usage (from the repository root, after `cd client && npm run build:pages`):
 *   node tools/stage-pages.mjs --out <dir> [--dist client/dist] [--only <id,id>] [--no-optimize] [--cname <host>]
 *
 * What goes in:
 *   - client/dist (the Pages build: `vite build --mode pages`, base /adventure-engine/, public/ not copied)
 *   - client/public minus its `adventures` symlink and the menu's source paintings (menu/source/), the guides'
 *     symlinks followed (guide/*.md, guide/images/)
 *   - for each id in adventures/manifest.json (The Harvest is off it, so it never ships): the adventure exactly as its
 *     package has it, made by tools/pack-adventure.mjs (validator-gated; adventure.json, every file it references, its
 *     credits and design notes; setting.dev_skip left out; PNGs shrunk and sounds compacted as its pack.json asks)
 *     and unzipped into adventures/<id>/, sounds compacted (--compact-audio) and design.md left out. Never source art,
 *     scripts, proof caches, test-starts.json or stand-ins.
 *   - claude.ai links in any staged text file (the owner's private pages) replaced with "a private page"
 *   - adventures/manifest.json (the ids staged), .nojekyll, and CNAME when --cname or PAGES_CNAME names a custom
 *     domain (a custom domain serves at its root: build the player with PAGES_BASE=/ for it)
 * The staged size is printed; over 900 MB (Pages allows 1 GB) it exits 1, as it does when an adventure won't pack.
 */
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync, readdirSync } from 'fs';
import { dirname, join, resolve, relative, sep } from 'path';
import { fileURLToPath } from 'url';
import { spawnSync } from 'child_process';
import { createRequire } from 'module';
import { tmpdir } from 'os';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const opt = (n) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : undefined; };
const outArg = opt('--out');
if (!outArg) { console.error('Usage: node tools/stage-pages.mjs --out <dir> [--dist client/dist] [--only <id,id>] [--no-optimize]'); process.exit(1); }
const OUT = resolve(outArg);
const DIST = resolve(opt('--dist') ?? join(ROOT, 'client/dist'));
const LIMIT_MB = 900;

if (!existsSync(join(DIST, 'index.html'))) { console.error(`No build in ${DIST}: run \`cd client && npm run build:pages\` first.`); process.exit(1); }
if (existsSync(join(DIST, 'adventures'))) { console.error(`${DIST} holds an adventures folder: build with --mode pages (public/ not copied).`); process.exit(1); }

rmSync(OUT, { recursive: true, force: true });
mkdirSync(OUT, { recursive: true });

// 1. the player
cpSync(DIST, OUT, { recursive: true });

// 2. client/public: the menu's paintings, clips, music and sounds, the guides, the editor; not the adventures symlink
const PUB = join(ROOT, 'client/public');
const skipPublic = (rel) => rel === 'adventures' || rel === 'menu/source' || rel.startsWith('menu/source/');
cpSync(PUB, OUT, {
  recursive: true,
  dereference: true,
  filter: (src) => { const rel = relative(PUB, src).split(sep).join('/'); return !rel || !skipPublic(rel); },
});

// 3. the shipped adventures, each as its package has it
const { unzipSync } = createRequire(join(ROOT, 'client/package.json'))('fflate');
const manifest = JSON.parse(readFileSync(join(ROOT, 'adventures/manifest.json'), 'utf8'));
const only = opt('--only')?.split(',');
// the Workshop preview's adventures (client/src/workshopPreview.ts): staged beside the shipped ones but never added to
// the menu's manifest, so they show only through the Workshop panel (owner, Dec 28 2026: the Tinker on the website)
// (the Tinker, and every "available" item in client/public/workshop-preview/catalog.json; its coming-soon items have
// no folder, only their thumbnails, which go out with client/public)
const PREVIEW_CATALOG = JSON.parse(readFileSync(join(ROOT, 'client/public/workshop-preview/catalog.json'), 'utf8'));
const PREVIEW_ADVENTURES = [...new Set(['the-tinker-and-the-stolen-tick',
  ...PREVIEW_CATALOG.items.filter((e) => e.status === 'available' && /^[a-z0-9][a-z0-9_-]{0,63}$/.test(e.folder ?? '')).map((e) => e.folder)])];
const ids = [...manifest, ...PREVIEW_ADVENTURES].filter((id) => !only || only.includes(id));
const tmp = join(tmpdir(), `stage-pages-${process.pid}`);
mkdirSync(tmp, { recursive: true });
const staged = [];
let failed = 0;
for (const id of ids) {
  const zip = join(tmp, `${id}.zip`);
  // --compact-audio for every adventure (voices mono 48 kbps, music 128 kbps): a tablet on Wi-Fi downloads less;
  // an adventure's pack.json adds its own options after these
  const packArgs = [join(ROOT, 'tools/pack-adventure.mjs'), join(ROOT, 'adventures', id), '--out', zip, '--compact-audio'];
  if (args.includes('--no-optimize')) packArgs.push('--no-optimize');
  console.log(`\n== ${id}`);
  const r = spawnSync(process.execPath, packArgs, { cwd: ROOT, stdio: 'inherit' });
  if (r.status !== 0 || !existsSync(zip)) { console.error(`${id}: pack-adventure failed`); failed++; continue; }
  const files = unzipSync(readFileSync(zip));
  const dest = join(OUT, 'adventures', id);
  for (const [name, data] of Object.entries(files)) {
    if (name.endsWith('/')) continue;
    const rel = name.startsWith(`${id}/`) ? name.slice(id.length + 1) : name;
    if (!rel || rel.split('/').includes('..') || rel === 'design.md') continue;   // the builder's notes stay in the repo
    const p = join(dest, rel);
    mkdirSync(dirname(p), { recursive: true });
    writeFileSync(p, data);
  }
  rmSync(zip, { force: true });
  staged.push(id);
}
rmSync(tmp, { recursive: true, force: true });
mkdirSync(join(OUT, 'adventures'), { recursive: true });
writeFileSync(join(OUT, 'adventures/manifest.json'), JSON.stringify(staged.filter((id) => manifest.includes(id)), null, 2) + '\n');

// 3b. the Build page's gallery shows a few item icons from adventures (menu/clips/index.json, root-relative paths):
//     any that a staged package doesn't carry (an adventure off the menu, such as The Harvest) are copied as they are
const clipIndex = join(OUT, 'menu/clips/index.json');
if (existsSync(clipIndex)) {
  const wanted = new Set(readFileSync(clipIndex, 'utf8').match(/"\/adventures\/[^"]+"/g)?.map((m) => m.slice(2, -1)) ?? []);
  for (const rel of wanted) {
    const src = join(ROOT, rel), dst = join(OUT, rel);
    if (rel.split('/').includes('..') || existsSync(dst) || !existsSync(src)) continue;
    mkdirSync(dirname(dst), { recursive: true });
    cpSync(src, dst);
    console.log(`gallery file: ${rel}`);
  }
}

// 4. no private links on the public site: the guides and credits are the repo's own words, but a claude.ai link in
//    them is the owner's private page (it opens for no one else); the text around it stays
const PRIVATE = /https:\/\/claude\.ai\/[^\s)>\]"']+/g;
const TEXT = /\.(md|txt|json|html|js|css)$/i;
const scrub = (d) => { for (const e of readdirSync(d, { withFileTypes: true })) {
  const p = join(d, e.name);
  if (e.isDirectory()) scrub(p);
  else if (TEXT.test(e.name)) { const t = readFileSync(p, 'utf8'); if (PRIVATE.test(t)) { writeFileSync(p, t.replace(PRIVATE, 'a private page')); console.log(`scrubbed private links: ${relative(OUT, p)}`); } PRIVATE.lastIndex = 0; }
} };
scrub(OUT);

// 5. GitHub Pages: serve files as they are (no Jekyll: it would drop folders starting with "_")
writeFileSync(join(OUT, '.nojekyll'), '');
// a custom domain (the workflow passes the repository variable PAGES_CNAME; build with PAGES_BASE=/ for it)
const cname = (opt('--cname') ?? process.env.PAGES_CNAME ?? '').trim();
if (cname) {
  if (!/^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$/i.test(cname)) { console.error(`PAGES_CNAME is not a host name: ${cname}`); process.exit(1); }
  writeFileSync(join(OUT, 'CNAME'), cname + '\n');
  console.log(`CNAME: ${cname}`);
}

// 6. the size
const sizeOf = (d) => readdirSync(d, { withFileTypes: true }).reduce((n, e) => n + (e.isDirectory() ? sizeOf(join(d, e.name)) : statSync(join(d, e.name)).size), 0);
const mb = (b) => (b / 1048576).toFixed(1);
console.log('\nStaged for GitHub Pages:');
for (const id of staged) console.log(`  adventures/${id}: ${mb(sizeOf(join(OUT, 'adventures', id)))} MB`);
for (const d of ['menu', 'guide', 'assets']) if (existsSync(join(OUT, d))) console.log(`  ${d}/: ${mb(sizeOf(join(OUT, d)))} MB`);
const total = sizeOf(OUT);
console.log(`  total: ${mb(total)} MB (${staged.length} adventure(s); GitHub Pages allows 1024 MB)`);
if (failed) { console.error(`${failed} adventure(s) failed to pack`); process.exit(1); }
if (total > LIMIT_MB * 1048576) { console.error(`over ${LIMIT_MB} MB`); process.exit(1); }
