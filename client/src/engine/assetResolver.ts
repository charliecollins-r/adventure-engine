/**
 * Asset resolver: the one place that turns a scenario-relative path ("backgrounds/attic.webp") into a URL.
 *
 * Three sources, checked in this order:
 *  1. a loaded package (registerPackage): every file of an adventure .zip, unzipped in the browser into blob: URLs.
 *     A path the package doesn't contain resolves to /__package-missing/<path> (and is warned about once in the console),
 *     so a missing file shows up as a failed load instead of silently loading a same-named file from the server.
 *  2. setAssetBase(url): every scenario's files from another origin (a CDN, a Workshop mirror).
 *  3. the default: /scenarios/<id>/<path>, the dev server's scenarios folder.
 */
let baseUrl = '';

interface LoadedPackage { scenarioId: string; files: Map<string, string> }
let pkg: LoadedPackage | null = null;
const warnedMissing = new Set<string>();

export function setAssetBase(url: string) {
  baseUrl = url.replace(/\/$/, '');
}

/** "./sprites//a.png", "/sprites/a.png" → "sprites/a.png" (the key a package's files are stored under). */
export function normalizeAssetPath(p: string): string {
  return p.replace(/\\/g, '/').replace(/^(\.\/|\/)+/, '').replace(/\/{2,}/g, '/').replace(/(^|\/)\.\//g, '$1');
}

/** Serve `scenarioId`'s assets from these files (path → URL, usually blob: URLs). Replaces any earlier package. */
export function registerPackage(scenarioId: string, files: Map<string, string>) {
  unloadPackage();
  const norm = new Map<string, string>();
  for (const [p, url] of files) norm.set(normalizeAssetPath(p), url);
  pkg = { scenarioId, files: norm };
}

/** Forget the loaded package and revoke its blob: URLs (call when leaving the game). */
export function unloadPackage() {
  if (!pkg) return;
  for (const url of pkg.files.values()) if (url.startsWith('blob:')) URL.revokeObjectURL(url);
  pkg = null;
}

export function hasPackage(scenarioId?: string): boolean {
  return !!pkg && (scenarioId === undefined || pkg.scenarioId === scenarioId);
}

export function resolveAsset(scenarioId: string, relativePath: string): string {
  if (pkg && pkg.scenarioId === scenarioId) {
    const key = normalizeAssetPath(relativePath);
    const url = pkg.files.get(key);
    if (url) return url;
    if (!warnedMissing.has(key)) { warnedMissing.add(key); console.warn(`[package] ${key} is not in the adventure package`); }
    return `/__package-missing/${key}`;
  }
  if (baseUrl) {
    return `${baseUrl}/${relativePath}`;
  }
  return `/scenarios/${scenarioId}/${relativePath}`;
}
