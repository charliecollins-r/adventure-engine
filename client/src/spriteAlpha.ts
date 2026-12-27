/**
 * Sprite sheets read for their alpha, so a click can be tested against the pixels actually drawn (heroClick.ts
 * `heroPixelAt`). A sheet is read once, in the background, the first time it is asked for; until then (or where a
 * canvas can't read it: a test, a tainted image) `alphaAt` says null and the caller keeps its box.
 */
type Sheet = { w: number; h: number; a: Uint8Array } | 'loading' | 'failed';
const sheets = new Map<string, Sheet>();

export function preloadAlpha(url: string): void {
  if (sheets.has(url)) return;
  if (typeof Image === 'undefined' || typeof document === 'undefined') { sheets.set(url, 'failed'); return; }
  sheets.set(url, 'loading');
  const img = new Image();
  img.onload = () => {
    try {
      const c = document.createElement('canvas');
      c.width = img.naturalWidth; c.height = img.naturalHeight;
      const g = c.getContext('2d', { willReadFrequently: true });
      if (!g) { sheets.set(url, 'failed'); return; }
      g.drawImage(img, 0, 0);
      const d = g.getImageData(0, 0, c.width, c.height).data;
      const a = new Uint8Array(c.width * c.height);
      for (let i = 0; i < a.length; i++) a[i] = d[i * 4 + 3];
      sheets.set(url, { w: c.width, h: c.height, a });
    } catch { sheets.set(url, 'failed'); }
  };
  img.onerror = () => sheets.set(url, 'failed');
  img.src = url;
}

/** The sheet's alpha (0-255) at a pixel, 0 outside it, or null while it isn't read (starting the read). */
export function alphaAt(url: string, x: number, y: number): number | null {
  const s = sheets.get(url);
  if (s === undefined) { preloadAlpha(url); return null; }
  if (s === 'loading' || s === 'failed') return null;
  if (x < 0 || y < 0 || x >= s.w || y >= s.h) return 0;
  return s.a[Math.floor(y) * s.w + Math.floor(x)];
}
