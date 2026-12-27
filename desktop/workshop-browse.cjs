/**
 * Browsing the Steam Workshop from inside the app (docs/STEAM.md → "The browse panel"): the pure, tested pieces that
 * workshop.cjs uses for workshopBrowse / workshopSubscribe / workshopPreview.
 *
 * Everything an item says about itself (title, description, tags, preview picture) was written by a stranger:
 *  - Text is cleaned to plain words (cleanText): control, format and private-use characters stripped (no bidi
 *    overrides, no zero-width tricks), Steam's [b]BBCode[/b] and every link removed, runs of combining marks capped,
 *    lengths capped. The game shows it only as text (React escapes it); it is never HTML, markdown or a link.
 *  - Numbers are kept to whole numbers in range; an id is digits only.
 *  - An item from another app (its creator or consumer app isn't ours) or a banned one is dropped.
 *  - The preview picture is fetched here, in the main process, never by the page: only https on Steam's own exact
 *    image hosts (PREVIEW_HOSTS), redirects followed only to those hosts, at most PREVIEW_LIMITS.bytes, and only a
 *    PNG, JPEG, GIF or WebP by its first bytes (never by the server's word). It reaches the page as a data: URL, which
 *    the page's Content-Security-Policy already allows for pictures, so no remote origin is ever added to it. The
 *    page names only an item id it was shown; it can never make the app fetch a URL.
 */

/** The page's sort choices → steamworks.js 0.4.0 workshop.UGCQueryType (a const enum: numbers at run time). */
const SORTS = Object.freeze({
  popular: 12, // RankedByTotalUniqueSubscriptions
  newest: 1, // RankedByPublicationDate
  trending: 3, // RankedByTrend (rankedByTrendDays below)
  subscribed: null, // this player's subscriptions, through getSubscribedItems + getItems
});
const UGC_ITEMS = 0; // workshop.UGCType.Items
const TREND_DAYS = 7;
const PAGE_SIZE = 50; // Steam's page size for UGC queries (kNumUGCResultsPerPage)
const MAX_PAGE = 200;

/**
 * The tags the panel can filter by: the plain words publish-workshop.mjs sends ("theme: prison break" → "Prison
 * break"). Steam browses only tags the app declares in Steamworks, so this list and that one must be the same: the
 * owner declares these when our App ID comes (docs/STEAM.md → What needs the owner).
 */
const BROWSE_TAGS = Object.freeze([
  'Pixel art', 'Painterly', 'Cozy', 'Fairy tale', 'Mystery', 'Sci-fi horror', 'Survival', 'Prison break',
  'One-room escape', 'Fair deaths', 'No deaths', 'Fully voiced',
]);
const MAX_TAGS = 5;

const TEXT_LIMITS = Object.freeze({ title: 128, description: 300, tag: 24, tags: 10 });

/** Steam's own hosts for Workshop preview pictures (exact names; no wildcards). */
const PREVIEW_HOSTS = Object.freeze(['images.steamusercontent.com', 'steamuserimages-a.akamaihd.net']);
const PREVIEW_LIMITS = Object.freeze({
  bytes: 1024 * 1024, // Steam's own preview limit is 1 MB
  redirects: 2,
  timeoutMs: 15_000,
  cacheEntries: 150,
  cacheBytes: 48 * 1024 * 1024,
  parallel: 4,
});

/** Queries the page may make: one at a time, a short gap between them, at most `perMinute` a minute. */
const RATE = Object.freeze({ gapMs: 250, perMinute: 30, cacheMs: 30_000, subscribesPerMinute: 10 });

// ---------------------------------------------------------------- the page's arguments

/**
 * The page's browse request, checked: { sort, tags, page } with a known sort, tags from BROWSE_TAGS (at most
 * MAX_TAGS, no repeats) and a whole page number from 1 to MAX_PAGE; or null.
 */
function browseQuery(q, tagList = BROWSE_TAGS) {
  try {
    if (!q || typeof q !== 'object' || Array.isArray(q)) return null;
    const sort = q.sort;
    if (typeof sort !== 'string' || !Object.prototype.hasOwnProperty.call(SORTS, sort)) return null;
    let page = q.page === undefined ? 1 : q.page;
    if (!Number.isInteger(page) || page < 1 || page > MAX_PAGE) return null;
    const raw = q.tags === undefined ? [] : q.tags;
    if (!Array.isArray(raw) || raw.length > MAX_TAGS) return null;
    const tags = [];
    for (const t of raw) {
      if (typeof t !== 'string' || !tagList.includes(t) || tags.includes(t)) return null;
      tags.push(t);
    }
    tags.sort();
    return { sort, tags, page };
  } catch { return null; } // a getter that throws
}

// ---------------------------------------------------------------- a stranger's text and numbers

// control, format (bidi overrides, zero-width), private-use, unassigned and surrogate code points; line separators
const STRIP = /[\p{Cc}\p{Cf}\p{Co}\p{Cn}\p{Cs}\u2028\u2029]/gu;
const BBCODE = /\[\/?[a-z*][a-z0-9*]{0,15}(?:=[^\]\n]{0,200})?\]/gi;
const LINKS = /\b(?:[a-z][a-z0-9+.-]{1,15}:\/\/|www\.)\S*/gi;
const MARKS = /(\p{M}{2})\p{M}+/gu;

/** A stranger's text as plain words, at most `max` characters (code points), or '' when there is none. */
function cleanText(v, max) {
  if (typeof v !== 'string' || !v) return '';
  let s = v.length > max * 8 ? v.slice(0, max * 8) : v; // never chew through a megabyte of text
  try { s = s.normalize('NFC'); } catch { /* keep it as it is */ }
  s = s.replace(STRIP, ' ').replace(BBCODE, ' ').replace(LINKS, ' ').replace(MARKS, '$1').replace(/\s+/g, ' ').trim();
  const cps = Array.from(s);
  if (cps.length > max) s = cps.slice(0, max - 1).join('').trimEnd() + '…';
  return s;
}

/** A count from Steam (a number or a bigint) as a whole number from 0 to `max`, or undefined. */
function count(v, max = Number.MAX_SAFE_INTEGER) {
  let n;
  if (typeof v === 'bigint') n = v > BigInt(max) ? max : v < 0n ? -1 : Number(v);
  else if (typeof v === 'number' && Number.isFinite(v)) n = Math.floor(v);
  else return undefined;
  return n >= 0 ? Math.min(n, max) : undefined;
}

const MAX_U64 = (1n << 64n) - 1n;
/** A Workshop item id (a bigint or a decimal string) as a canonical decimal string, or null. */
function idOf(v) {
  let n;
  try {
    if (typeof v === 'bigint') n = v;
    else if (typeof v === 'string' && /^\d{1,20}$/.test(v)) n = BigInt(v);
    else return null;
  } catch { return null; }
  return n > 0n && n <= MAX_U64 ? n.toString() : null;
}

/** Steam's preview URL if it is https on one of PREVIEW_HOSTS (no credentials, no other port), else null. */
function previewUrl(v, hosts = PREVIEW_HOSTS) {
  if (typeof v !== 'string' || v.length > 2048) return null;
  let u;
  try { u = new URL(v); } catch { return null; }
  if (u.protocol !== 'https:' || u.username || u.password || u.port !== '' || !hosts.includes(u.hostname)) return null;
  return u.href;
}

/**
 * One item from Steam's answer, reduced to plain checked fields for the page, or null when it isn't one of ours.
 * `appId` is this app's: an item made for or by another app is never shown. The preview URL stays in the main
 * process (`previewUrl` in the answer is for workshop.cjs only; the page gets `preview: true`).
 */
function reduceItem(it, appId) {
  try {
    if (!it || typeof it !== 'object') return null;
    const item = idOf(it.publishedFileId);
    if (!item) return null;
    // creator and consumer app must be ours when Steam says (a query by app id already asks for that; this is the check)
    if (it.creatorAppId !== undefined && it.creatorAppId !== appId) return null;
    if (it.consumerAppId !== undefined && it.consumerAppId !== appId) return null;
    if (it.banned === true) return null;
    const out = { item, title: cleanText(it.title, TEXT_LIMITS.title) || `Workshop adventure ${item}` };
    const description = cleanText(it.description, TEXT_LIMITS.description);
    if (description) out.description = description;
    const tags = [];
    for (const t of Array.isArray(it.tags) ? it.tags.slice(0, 40) : []) {
      const c = cleanText(t, TEXT_LIMITS.tag);
      if (c && !tags.some((x) => x.toLowerCase() === c.toLowerCase())) tags.push(c);
      if (tags.length >= TEXT_LIMITS.tags) break;
    }
    out.tags = tags;
    const st = it.statistics && typeof it.statistics === 'object' ? it.statistics : {};
    const subs = count(st.numUniqueSubscriptions) ?? count(st.numSubscriptions);
    if (subs !== undefined) out.subscribers = subs;
    const up = count(it.numUpvotes, 1e9), down = count(it.numDownvotes, 1e9);
    if (up !== undefined) out.upvotes = up;
    if (down !== undefined) out.downvotes = down;
    // seconds since 1970, between 2003 (Steam) and about 2286
    const ts = count(it.timeUpdated, 9_999_999_999);
    if (ts !== undefined && ts > 1_000_000_000) out.updated = ts;
    const p = previewUrl(it.previewUrl);
    out.preview = !!p;
    if (p) out.previewUrl = p;
    return out;
  } catch { return null; }
}

// ---------------------------------------------------------------- preview pictures

/** The picture's type from its first bytes (never from a server's header), or null when it isn't one we show. */
function sniffImage(b) {
  if (!b || b.length < 12) return null;
  if (b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47 && b[4] === 0x0d && b[5] === 0x0a && b[6] === 0x1a && b[7] === 0x0a) return 'image/png';
  if (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return 'image/jpeg';
  if (b[0] === 0x47 && b[1] === 0x49 && b[2] === 0x46 && b[3] === 0x38 && (b[4] === 0x37 || b[4] === 0x39) && b[5] === 0x61) return 'image/gif';
  if (b[0] === 0x52 && b[1] === 0x49 && b[2] === 0x46 && b[3] === 0x46 && b[8] === 0x57 && b[9] === 0x45 && b[10] === 0x42 && b[11] === 0x50) return 'image/webp';
  return null;
}

/** A data: URL the page may show as a picture, and nothing else: one of our four types, plain base64. */
const DATA_URL = /^data:image\/(?:png|jpeg|gif|webp);base64,[A-Za-z0-9+/]+={0,2}$/;

/**
 * Fetches a preview picture as a data: URL, or answers null. `fetchImpl` is a WHATWG fetch (Node's in the main
 * process; a stand-in in tests). Only PREVIEW_HOSTS, every redirect checked again, no cookies or referrer sent, the
 * body read up to `limits.bytes` and then cut off, the type from its first bytes. Never rejects.
 */
async function fetchPreview(url, { fetchImpl, hosts = PREVIEW_HOSTS, limits = PREVIEW_LIMITS, log = () => {} } = {}) {
  let href = previewUrl(url, hosts);
  if (!href || typeof fetchImpl !== 'function') return null;
  const ctl = typeof AbortController === 'function' ? new AbortController() : null;
  const timer = setTimeout(() => { try { ctl && ctl.abort(); } catch { /* gone */ } }, limits.timeoutMs);
  try {
    for (let hop = 0; hop <= limits.redirects; hop++) {
      let hopTimer;
      const res = await Promise.race([
        fetchImpl(href, { method: 'GET', redirect: 'manual', credentials: 'omit', referrerPolicy: 'no-referrer', headers: { accept: 'image/png,image/jpeg,image/gif,image/webp' }, signal: ctl ? ctl.signal : undefined }),
        new Promise((_, reject) => { hopTimer = setTimeout(() => reject(new Error('timed out')), limits.timeoutMs); }),
      ]).finally(() => clearTimeout(hopTimer));
      if (!res || typeof res.status !== 'number') return null;
      if (res.status >= 300 && res.status < 400) {
        let next = null;
        try { const loc = res.headers && res.headers.get('location'); next = loc ? previewUrl(new URL(loc, href).href, hosts) : null; } catch { next = null; }
        try { res.body && res.body.cancel && res.body.cancel(); } catch { /* fine */ }
        if (!next) return null;
        href = next;
        continue;
      }
      // a fetch that followed a redirect by itself must still have ended on one of our hosts
      if (res.status !== 200 || (typeof res.url === 'string' && res.url && !previewUrl(res.url, hosts))) return null;
      const len = Number(res.headers && res.headers.get('content-length'));
      if (Number.isFinite(len) && len > limits.bytes) return null;
      const bytes = await readCapped(res, limits.bytes);
      if (!bytes) return null;
      const type = sniffImage(bytes);
      if (!type) return null;
      const out = `data:${type};base64,${Buffer.from(bytes.buffer, bytes.byteOffset, bytes.byteLength).toString('base64')}`;
      return DATA_URL.test(out) ? out : null;
    }
    return null; // too many redirects
  } catch (e) {
    log(`Workshop: a preview couldn't be fetched (${e && e.message ? e.message : e})`);
    return null;
  } finally {
    clearTimeout(timer);
    try { ctl && ctl.abort(); } catch { /* gone */ }
  }
}

/** The response body as bytes, or null when it is more than `max` bytes (stopped as soon as it is). */
async function readCapped(res, max) {
  if (res.body && typeof res.body.getReader === 'function') {
    const reader = res.body.getReader();
    const parts = [];
    let n = 0;
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      const chunk = value instanceof Uint8Array ? value : new Uint8Array(value);
      n += chunk.byteLength;
      if (n > max) { try { await reader.cancel(); } catch { /* fine */ } return null; }
      parts.push(chunk);
    }
    const out = new Uint8Array(n);
    let at = 0;
    for (const p of parts) { out.set(p, at); at += p.byteLength; }
    return out;
  }
  if (typeof res.arrayBuffer === 'function') {
    const buf = new Uint8Array(await res.arrayBuffer());
    return buf.byteLength > max ? null : buf;
  }
  return null;
}

// ---------------------------------------------------------------- pacing

/**
 * One query at a time, at least `gapMs` apart, at most `perMinute` a minute. `run(fn)` answers fn's promise, or
 * rejects with Error('busy') when the minute's allowance is spent. `now` is for tests.
 */
function pacer({ gapMs = RATE.gapMs, perMinute = RATE.perMinute, now = () => Date.now() } = {}) {
  let chain = Promise.resolve();
  let last = -Infinity;
  const stamps = [];
  const allowed = () => {
    const t = now();
    while (stamps.length && t - stamps[0] >= 60_000) stamps.shift();
    return stamps.length < perMinute;
  };
  function run(fn) {
    if (!allowed()) return Promise.reject(new Error('busy'));
    stamps.push(now());
    const p = chain.then(async () => {
      const wait = last + gapMs - now();
      if (wait > 0) await new Promise((r) => setTimeout(r, wait));
      last = now();
      return fn();
    });
    chain = p.then(() => {}, () => {});
    return p;
  }
  return { run, allowed };
}

/** A tiny least-recently-used cache of preview data: URLs, bounded by entries and by total characters. */
function previewCache(limits = PREVIEW_LIMITS) {
  const m = new Map();
  let size = 0;
  return {
    get(k) { if (!m.has(k)) return undefined; const v = m.get(k); m.delete(k); m.set(k, v); return v; },
    has(k) { return m.has(k); },
    set(k, v) {
      if (m.has(k)) { size -= (m.get(k) || '').length; m.delete(k); }
      m.set(k, v); size += (v || '').length;
      while (m.size > limits.cacheEntries || size > limits.cacheBytes) {
        const [first] = m.keys();
        size -= (m.get(first) || '').length; m.delete(first);
      }
    },
    get size() { return m.size; },
  };
}

module.exports = {
  SORTS, UGC_ITEMS, TREND_DAYS, PAGE_SIZE, MAX_PAGE, BROWSE_TAGS, MAX_TAGS, TEXT_LIMITS, PREVIEW_HOSTS, PREVIEW_LIMITS,
  RATE, DATA_URL, browseQuery, cleanText, count, idOf, previewUrl, reduceItem, sniffImage, fetchPreview, readCapped,
  pacer, previewCache,
};
