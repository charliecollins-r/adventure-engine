/**
 * The site's base path. The dev server and the desktop app serve the build at the root ("/"); the GitHub Pages build
 * (`npm run build:pages`, `vite build --mode pages`) serves it under /adventure-engine/. Every URL the app builds for
 * a file under client/public (/adventures/…, /menu/…, /guide/…, /editor.html) goes through publicUrl(), so one build
 * works at either. A path that isn't root-relative (a blob:, a full URL, "sprites/a.png") is returned as is.
 */
export function basePath(base: string = import.meta.env.BASE_URL ?? '/'): string {
  return base.replace(/\/+$/, '');
}

export function publicUrl(path: string, base?: string): string {
  if (!path.startsWith('/') || path.startsWith('//')) return path;
  const b = basePath(base);
  return b && !path.startsWith(b + '/') ? b + path : path;
}

/** The public site (the GitHub Pages build): testing aids such as ☰ → Test: go to a room… are left out. */
export const PUBLIC_SITE: boolean = import.meta.env.MODE === 'pages';
