/**
 * Asset resolver: the one place that turns an adventure-relative path ("backgrounds/attic.webp") into a URL.
 *
 * Three sources, checked in this order:
 *  1. a loaded package (registerPackage): every file of an adventure .zip, unzipped in the browser into blob: URLs.
 *     A path the package doesn't contain resolves to /__package-missing/<path> (and is warned about once in the console),
 *     so a missing file shows up as a failed load instead of silently loading a same-named file from the server.
 *  2. setAssetBase(url): every adventure's files from another origin (a CDN, a Workshop mirror).
 *  3. the default: /adventures/<id>/<path>, the dev server's adventures folder (under the build's base path, publicUrl).
 *     An id may be served from another folder's name (aliasAdventureFolder): the Workshop preview's stand-in item
 *     (client/src/workshopPreview.ts) plays as `ws-<item>` from the real adventure's folder.
 */
import { publicUrl } from '../publicUrl';

let baseUrl = '';
const folderAlias = new Map<string, string>();

/** Serve adventure `id`'s files from the folder `/adventures/<folder>/` (the Workshop preview: workshopPreview.ts). */
export function aliasAdventureFolder(id: string, folder: string) {
  folderAlias.set(id, folder);
}

/** The folder under /adventures/ an adventure id is served from: its own id unless aliased. */
export function adventureFolder(id: string): string {
  return folderAlias.get(id) ?? id;
}

interface LoadedPackage { adventureId: string; files: Map<string, string> }
let pkg: LoadedPackage | null = null;
const warnedMissing = new Set<string>();

export function setAssetBase(url: string) {
  baseUrl = url.replace(/\/$/, '');
}

/** "./sprites//a.png", "/sprites/a.png" → "sprites/a.png" (the key a package's files are stored under). */
export function normalizeAssetPath(p: string): string {
  return p.replace(/\\/g, '/').replace(/^(\.\/|\/)+/, '').replace(/\/{2,}/g, '/').replace(/(^|\/)\.\//g, '$1');
}

/** Serve `adventureId`'s assets from these files (path → URL, usually blob: URLs). Replaces any earlier package. */
export function registerPackage(adventureId: string, files: Map<string, string>) {
  unloadPackage();
  const norm = new Map<string, string>();
  for (const [p, url] of files) norm.set(normalizeAssetPath(p), url);
  pkg = { adventureId, files: norm };
}

/** Forget the loaded package and revoke its blob: URLs (call when leaving the game). */
export function unloadPackage() {
  if (!pkg) return;
  for (const url of pkg.files.values()) if (url.startsWith('blob:')) URL.revokeObjectURL(url);
  pkg = null;
}

export function hasPackage(adventureId?: string): boolean {
  return !!pkg && (adventureId === undefined || pkg.adventureId === adventureId);
}

/**
 * A builder's path, made safe to drop into a CSS url(…) or a src: quotes, parentheses, backslashes, whitespace and
 * control characters are percent-encoded (a server decodes them back to the same file), so a hostile path such as
 * `x"), url(https://elsewhere/t.png` can't close the url() and load something else (docs/STEAM.md → Untrusted
 * builders). The id and path stay below /adventures/<id>/ either way, so no scheme (javascript:, data:) can lead.
 */
const CSS_UNSAFE = /["'()\\\s\u0000-\u001f\u007f]/g;
const PCT: Record<string, string> = { "'": '%27', '(': '%28', ')': '%29' };
export const cssSafePath = (p: string): string => String(p).replace(CSS_UNSAFE, (c) => PCT[c] ?? encodeURIComponent(c));

export function resolveAsset(adventureId: string, relativePath: string): string {
  if (pkg && pkg.adventureId === adventureId) {
    const key = normalizeAssetPath(relativePath);
    const url = pkg.files.get(key);
    if (url) return url; // a blob: URL the browser made: no builder text in it
    if (!warnedMissing.has(key)) { warnedMissing.add(key); console.warn(`[package] ${key} is not in the adventure package`); }
    return publicUrl(`/__package-missing/${cssSafePath(key)}`);
  }
  if (baseUrl) {
    return `${baseUrl}/${cssSafePath(relativePath)}`;
  }
  return publicUrl(`/adventures/${cssSafePath(adventureFolder(adventureId))}/${cssSafePath(relativePath)}`);
}
