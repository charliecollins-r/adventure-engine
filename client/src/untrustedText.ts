/**
 * A stranger's words (owner, Dec 27 2026: "never trust text from developers. assume its malicious even in titles").
 * Everything a builder controls, in a Workshop item or a dropped package, is shown only as text: React text nodes,
 * never markup, a link, a style or a URL built from it (docs/STEAM.md → Untrusted builders). On top of that, each
 * string of a package loses what could disguise or garble it before the game sees it: control characters but newline
 * and tab, bidi overrides and isolates, zero-width and other format characters (the zero-width joiner stays: emoji need
 * it, and it reorders nothing), lone surrogates, line and paragraph separators, and combining marks past three on one
 * letter; and is cut to a length (a card's title and tagline shorter). The desktop app does the same to a Workshop
 * item's adventure.json before serving it (desktop/workshop.cjs cleanPackage); this is the browser's copy for a
 * dropped .zip. Deterministic, keys too, so ids that name each other still match.
 */
export const PACKAGE_TEXT = { any: 4000, title: 128, tagline: 300 } as const;
const HIDDEN_CHARS = /(?!\u200D)[\p{Cf}\p{Cs}\u2028\u2029]|(?![\n\t])\p{Cc}/gu;

export function cleanPackageText(str: string, max: number = PACKAGE_TEXT.any): string {
  let t = String(str);
  if (t.length > max * 4) t = t.slice(0, max * 4); // never normalise a megabyte
  try { t = t.normalize('NFC'); } catch { /* a lone surrogate: dropped below */ }
  t = t.replace(HIDDEN_CHARS, '').replace(/(\p{M}{3})\p{M}+/gu, '$1');
  const cps = Array.from(t);
  return cps.length > max ? `${cps.slice(0, max - 1).join('')}…` : t;
}

/** cleanPackageText on every string (and key) of a parsed adventure, in place; an explicit stack, so depth can't overflow it. */
export function cleanPackage<T>(root: T): T {
  const stack: unknown[] = [root];
  let seen = 0;
  while (stack.length) {
    const o = stack.pop() as Record<string, unknown> | unknown[];
    if (++seen > 2_000_000) throw new Error('too many values');
    if (Array.isArray(o)) {
      for (let i = 0; i < o.length; i++) {
        const v = o[i];
        if (typeof v === 'string') o[i] = cleanPackageText(v);
        else if (v && typeof v === 'object') stack.push(v);
      }
    } else {
      for (const k of Object.keys(o)) {
        const v = o[k];
        const ck = cleanPackageText(k, 200);
        if (ck !== k || ck === '__proto__') delete o[k];
        if (ck === '__proto__') continue; // never a key that could reach a prototype when copied
        if (typeof v === 'string') o[ck] = cleanPackageText(v);
        else { o[ck] = v; if (v && typeof v === 'object') stack.push(v); }
      }
    }
  }
  const meta = (root as { metadata?: Record<string, unknown> } | null)?.metadata;
  if (meta && typeof meta === 'object') {
    if (typeof meta.title === 'string') meta.title = cleanPackageText(meta.title.trim(), PACKAGE_TEXT.title);
    if (typeof meta.tagline === 'string') meta.tagline = cleanPackageText(meta.tagline, PACKAGE_TEXT.tagline);
  }
  return root;
}
