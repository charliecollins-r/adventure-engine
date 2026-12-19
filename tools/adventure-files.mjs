/**
 * Which files in an adventure folder the adventure uses. Shared by tools/pack-adventure.mjs (what goes into a package,
 * --report) and tools/validate-adventure.mjs (the "files nothing references" warning), so both agree.
 *
 *   referencedAssets(adventure, dir) → { referenced: Set<relpath>, missing: Set<string as written> }
 *   allAssets(dir)                  → [relpath]  every asset file in the folder (images, sound, video, fonts)
 *   isWorkingFile(relpath)          → true for files that are kept on purpose but never shipped: source and raw art,
 *                                     scripts, edit masks and edits, reference pictures, backups, walkthrough images
 * Paths are relative to the adventure folder with forward slashes.
 */
import { readdirSync, statSync } from 'fs';
import { join, relative, resolve, sep } from 'path';

export const ASSET = /\.(png|webp|jpe?g|gif|svg|avif|mp3|wav|ogg|m4a|aac|flac|mp4|webm|woff2?|ttf|otf)$/i;
export const SKIP_DIRS = new Set(['node_modules', '.git', '__pycache__', '.vite', 'dist']);
/** source art (pack --report counts these apart) */
export const SOURCE_ART = /(^|\/)(raw|source|sources|edit_raw|edit_masks|floor_masks)\//;
/** everything a builder keeps in the folder on purpose that the game never loads */
export const WORKING = /(^|\/)(raw|source|sources|scripts|art_refs|refs|reference|references|edit_raw|edit_masks|floor_masks|edits|design|docs|walkthrough|playthrough|[\w-]*backup[\w-]*)\//i;
export const isWorkingFile = (rel) => WORKING.test(rel);

const toRel = (dir, p) => relative(dir, p).split(sep).join('/');
const isFile = (p) => { try { return statSync(p).isFile(); } catch { return false; } };

export function walkFiles(dir, cb, d = dir) {
  for (const e of readdirSync(d, { withFileTypes: true })) {
    if (e.isDirectory()) { if (!SKIP_DIRS.has(e.name)) walkFiles(dir, cb, join(d, e.name)); }
    else if (e.isFile() && e.name !== '.DS_Store' && !/\.pyc$/.test(e.name)) cb(join(d, e.name), e.name);
  }
}

export function allAssets(dir) {
  const out = [];
  walkFiles(dir, (p, name) => { if (ASSET.test(name)) out.push(toRel(dir, p)); });
  return out.sort();
}

/** every asset file adventure.json names: any string that ends like an asset and resolves inside the folder */
export function referencedAssets(adventure, dir) {
  const referenced = new Set(), missing = new Set();
  const inside = (p) => { const r = relative(dir, p); return r && !r.startsWith('..') && !r.startsWith(sep); };
  const walk = (x) => {
    if (Array.isArray(x)) { x.forEach(walk); return; }
    if (x && typeof x === 'object') { Object.values(x).forEach(walk); return; }
    if (typeof x !== 'string' || !ASSET.test(x) || /^[a-z]+:/i.test(x)) return;
    const p = resolve(dir, x.replace(/^\.?\//, ''));
    if (!inside(p)) return;
    if (isFile(p)) referenced.add(toRel(dir, p)); else missing.add(x);
  };
  walk(adventure);
  return { referenced, missing };
}

/** asset files in the folder that nothing references, minus working files (see isWorkingFile) */
export function unusedAssets(adventure, dir) {
  const { referenced } = referencedAssets(adventure, dir);
  return allAssets(dir).filter((r) => !referenced.has(r) && !isWorkingFile(r));
}
