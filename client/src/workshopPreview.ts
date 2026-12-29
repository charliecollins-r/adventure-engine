/**
 * The Workshop preview (owner, Dec 28 2026: "lets just place tinker in there as if it was coming from steam workshop
 * (i dont have the app ID to set this up for real yet) - mock data almost for it but use the real adventure"; then "I
 * want 10 (including tinker) beautiful options in workshop ... mark them with a banner saying coming soon"): a stand-in
 * Workshop in the same shape as the desktop app's Steam bridge (workshop.ts WorkshopBridge), so the browse panel, the
 * Play page's row and a lobby's Workshop pick all take their ordinary paths: the same card, the same Workshop badge,
 * Subscribe → Downloading n% → ▶ Play.
 *
 * Its catalog is our own small file, client/public/workshop-preview/catalog.json (PREVIEW_CATALOG_PATH): ten items in
 * one fixed order, The Tinker and the Stolen Tick first (status "available": played from its real folder), then nine
 * "coming_soon" items (a title, tagline and tags; no folder yet): the same card with a "Coming soon" ribbon and a button
 * that can't be pressed, on a plain backdrop in its own hue (AdventureCard's NoCover) until it has a picture. A
 * `thumbnail` under workshop-preview/thumbnails/ is still read: none today (owner, Dec 29 2026: the first pictures
 * "all look too AI"; each gets one from its own opening, as the Tinker's came from its). Releasing one = set its status to
 * "available" and give it a `folder` under /adventures/ (docs/STEAM.md → The Workshop preview).
 *
 * Only the Workshop's side is mock. An available item plays the real adventure: `ws-<item>` is served from its folder
 * (aliasAdventureFolder) and read the way a stranger's package is (adventureJson.ts: every string cleaned, its id
 * pinned, shipped-only fields dropped). The catalog is ours, but it is read the same careful way: every string cleaned,
 * ids, folders and thumbnail paths checked, pictures sniffed by their first bytes; words reach the page only as React
 * text. There are no numbers: no subscribers, ratings or dates (a preview, not social proof). Subscribing is kept per
 * item in localStorage and "downloads" for a moment; Unsubscribe forgets it; "Open in Steam" has nowhere to go yet.
 *
 * Where it shows: the dev server, the public site (GitHub Pages) and the desktop app while no real Steam Workshop
 * answers (useWorkshop: a real bridge that answers always wins). WORKSHOP_PREVIEW_ON is the one switch. It retires
 * once our App ID is live and the adventures are published for real.
 */
import { aliasAdventureFolder, resolveAsset } from './engine/assetResolver';
import type { Adventure } from './engine/types';
import { fetchAdventureJson } from './adventureJson';
import { publicUrl } from './publicUrl';
import { cleanPackageText } from './untrustedText';
import type { BrowseItem, BrowseQuery, BrowseResult, BrowseSort, WorkshopBrowser, WorkshopFetch, WorkshopItem, WorkshopList } from './workshop';

/** The one switch: false hides the preview everywhere. On everywhere, the public site included (owner, Dec 28 2026). */
export const WORKSHOP_PREVIEW_ON: boolean = true;

/** The Tinker's Workshop id (a fixed, made-up published file id; a real one comes when it is published). */
export const PREVIEW_ITEM = '9000000001';
export const PREVIEW_ID = `ws-${PREVIEW_ITEM}`;
/** The real adventure the Tinker plays, by its folder under /adventures/ (never on the Play page's manifest). */
export const PREVIEW_FOLDER = 'the-tinker-and-the-stolen-tick';
/** The catalog, under client/public (publicUrl). */
export const PREVIEW_CATALOG_PATH = '/workshop-preview/catalog.json';

/** One catalog entry as read and checked. An available item has a folder; a coming-soon one may have a thumbnail. */
export interface PreviewEntry {
  item: string;
  status: 'available' | 'coming_soon';
  folder?: string;
  title?: string;
  tagline?: string;
  tags?: string[];
  thumbnail?: string;
}
/** What the preview falls back to when the catalog can't be read: the Tinker alone. */
const TINKER: PreviewEntry = { item: PREVIEW_ITEM, status: 'available', folder: PREVIEW_FOLDER };
const ITEM_ID = /^\d{1,20}$/;
const FOLDER = /^[a-z0-9][a-z0-9_-]{0,63}$/;
const THUMB = /^thumbnails\/[a-z0-9][a-z0-9-]{0,80}\.(webp|png|jpe?g)$/;
const MAX_ITEMS = 50;
/** How long the stand-in "download" takes after Subscribe. */
export const PREVIEW_DOWNLOAD_MS = 2500;
const STORE_KEY = 'ae.workshopPreview';

/** The tags the browse panel filters by: desktop/workshop-browse.cjs BROWSE_TAGS, the same list. */
export const PREVIEW_TAG_LIST = [
  'Pixel art', 'Painterly', 'Cozy', 'Fairy tale', 'Mystery', 'Sci-fi horror', 'Survival', 'Prison break',
  'One-room escape', 'Fair deaths', 'No deaths', 'Fully voiced',
];
const SORTS: BrowseSort[] = ['popular', 'newest', 'trending', 'subscribed'];

/** A stranger's text as one line of plain words (the browser's copy of workshop-browse.cjs cleanText's shape). */
function plain(v: unknown, max: number): string {
  if (typeof v !== 'string') return '';
  return cleanPackageText(v.replace(/\s+/g, ' ').trim(), max).trim();
}

/** "theme: fairy tale" → "Fairy tale" (tools/publish-workshop.mjs workshopTags): at most 10, each at most 24 characters. */
export function previewTags(tags: unknown): string[] {
  const out: string[] = [];
  for (const t of Array.isArray(tags) ? tags.slice(0, 40) : []) {
    if (typeof t !== 'string') continue;
    const m = /^\s*[a-z]+\s*:\s*(.+?)\s*$/i.exec(t);
    const w = plain((m ? m[1] : t).replace(/,/g, ' '), 24);
    if (!w) continue;
    const c = w.charAt(0).toUpperCase() + w.slice(1);
    if (!out.some((x) => x.toLowerCase() === c.toLowerCase())) out.push(c);
    if (out.length >= 10) break;
  }
  return out;
}

/** The browse panel's item for the adventure as it was read (already cleaned): words only, no numbers. */
export function previewItem(s: Adventure, id: string = PREVIEW_ITEM): BrowseItem {
  const m = (s.metadata ?? {}) as unknown as Record<string, unknown>;
  const item: BrowseItem = { item: id, title: plain(m.title, 128) || `Workshop adventure ${id}`, tags: previewTags(m.tags), preview: typeof m.cover === 'string' };
  const d = plain(typeof m.tagline === 'string' ? m.tagline : m.description, 300);
  if (d) item.description = d;
  return item;
}

/**
 * The catalog file's entries, checked: ids are digits (each once), statuses known, folders plain names, thumbnails
 * plain paths under thumbnails/, words cleaned; anything else is dropped. The Tinker is always in it (first if missing).
 */
export function parseCatalog(data: unknown): PreviewEntry[] {
  const list = data && typeof data === 'object' && !Array.isArray(data) ? (data as { items?: unknown }).items : null;
  const out: PreviewEntry[] = [];
  for (const raw of Array.isArray(list) ? list.slice(0, MAX_ITEMS) : []) {
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) continue;
    const r = raw as Record<string, unknown>;
    if (typeof r.item !== 'string' || !ITEM_ID.test(r.item) || out.some((x) => x.item === r.item)) continue;
    if (r.status === 'available') {
      if (typeof r.folder !== 'string' || !FOLDER.test(r.folder)) continue;
      out.push({ item: r.item, status: 'available', folder: r.folder });
    } else if (r.status === 'coming_soon') {
      const title = plain(r.title, 128);
      if (!title) continue;
      const e: PreviewEntry = { item: r.item, status: 'coming_soon', title, tags: previewTags(r.tags) };
      const t = plain(r.tagline, 300);
      if (t) e.tagline = t;
      if (typeof r.thumbnail === 'string' && THUMB.test(r.thumbnail)) e.thumbnail = r.thumbnail;
      out.push(e);
    }
  }
  if (!out.some((x) => x.item === PREVIEW_ITEM)) out.unshift(TINKER);
  return out;
}

/** What a picture's first bytes say it is (never the server's word), or null: PNG, JPEG, GIF or WebP only. */
export function sniffImage(b: Uint8Array): 'png' | 'jpeg' | 'gif' | 'webp' | null {
  const at = (i: number, ...xs: number[]) => xs.every((x, k) => b[i + k] === x);
  if (at(0, 0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a)) return 'png';
  if (at(0, 0xff, 0xd8, 0xff)) return 'jpeg';
  if (at(0, 0x47, 0x49, 0x46, 0x38)) return 'gif';
  if (at(0, 0x52, 0x49, 0x46, 0x46) && at(8, 0x57, 0x45, 0x42, 0x50)) return 'webp';
  return null;
}

function base64(b: Uint8Array): string {
  let s = '';
  for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode(...b.subarray(i, i + 0x8000));
  return btoa(s);
}

interface Store { getItem(k: string): string | null; setItem(k: string, v: string): void }
export interface PreviewDeps { fetch?: typeof fetch; storage?: Store | null; now?: () => number }

/** The preview's bridge: the catalog's items, the WorkshopBridge shape (workshop.ts), plus `preview: true`. */
export type PreviewBridge = WorkshopBrowser & { preview: true };

export function createPreviewBridge(deps: PreviewDeps = {}): PreviewBridge {
  const doFetch = deps.fetch ?? ((u: RequestInfo | URL, i?: RequestInit) => fetch(u, i));
  const now = deps.now ?? Date.now;
  let memory: string | null = null;
  const store: Store = deps.storage ?? (() => {
    try { if (typeof localStorage !== 'undefined') return localStorage; } catch { /* blocked */ }
    return { getItem: () => memory, setItem: (_k: string, v: string) => { memory = v; } };
  })();
  // what is subscribed: { subscribed: { <item>: when } } (an older { subscribed: <when> } was the Tinker alone)
  const read = (): Record<string, number> => {
    try {
      const j = JSON.parse(store.getItem(STORE_KEY) ?? 'null') as { subscribed?: unknown } | null;
      const sub = j?.subscribed;
      if (typeof sub === 'number' && Number.isFinite(sub)) return { [PREVIEW_ITEM]: sub };
      const out: Record<string, number> = {};
      if (sub && typeof sub === 'object' && !Array.isArray(sub)) {
        for (const [k, at] of Object.entries(sub as Record<string, unknown>)) if (ITEM_ID.test(k) && typeof at === 'number' && Number.isFinite(at)) out[k] = at;
      }
      return out;
    } catch { return {}; }
  };
  const write = (sub: Record<string, number>) => { try { store.setItem(STORE_KEY, JSON.stringify({ subscribed: sub })); } catch { /* full or blocked */ } };

  // the catalog, read once (a failed read falls back to the Tinker alone and is tried again next time)
  let catalog: Promise<PreviewEntry[]> | null = null;
  const entries = (): Promise<PreviewEntry[]> => {
    catalog ??= (async () => {
      try {
        const r = await doFetch(publicUrl(PREVIEW_CATALOG_PATH));
        if (!r.ok) throw new Error(String(r.status));
        const list = parseCatalog(await r.json());
        for (const e of list) if (e.status === 'available' && e.folder) aliasAdventureFolder(`ws-${e.item}`, e.folder);
        return list;
      } catch { catalog = null; return [TINKER]; }
    })();
    return catalog;
  };
  const entry = async (item: unknown): Promise<PreviewEntry | null> => (typeof item === 'string' ? (await entries()).find((e) => e.item === item) ?? null : null);
  const playable = async (item: unknown) => { const e = await entry(item); return e && e.status === 'available' ? e : null; };

  // each available adventure, read once as a stranger's (a failed read is tried again next time)
  const adventures = new Map<string, Promise<Adventure | null>>();
  const load = (item: string): Promise<Adventure | null> => {
    let p = adventures.get(item);
    if (!p) {
      p = fetchAdventureJson(`ws-${item}`, doFetch as typeof fetch).catch(() => { adventures.delete(item); return null; });
      adventures.set(item, p);
    }
    return p;
  };

  const mineOne = async (item: string, at: number): Promise<WorkshopItem> => {
    const id = `ws-${item}`;
    const left = PREVIEW_DOWNLOAD_MS - (now() - at);
    if (left > 0) return { item, id, state: 'downloading', progress: Math.max(0, Math.min(0.99, 1 - left / PREVIEW_DOWNLOAD_MS)) };
    const s = await load(item);
    if (!s) return { item, id, state: 'invalid', reason: "its files aren't on this computer" };
    return { item, id, state: 'installed', title: previewItem(s, item).title };
  };
  const mine = async (): Promise<WorkshopItem[]> => {
    const sub = read();
    const list = (await entries()).filter((e) => e.status === 'available' && e.item in sub);
    return Promise.all(list.map((e) => mineOne(e.item, sub[e.item])));
  };
  const subscribe = (item: string) => { const sub = read(); if (!(item in sub)) { sub[item] = now(); write(sub); } };
  const browseItem = async (e: PreviewEntry): Promise<BrowseItem | null> => {
    if (e.status === 'coming_soon') {
      const it: BrowseItem = { item: e.item, title: e.title ?? `Workshop adventure ${e.item}`, tags: e.tags ?? [], preview: !!e.thumbnail, status: 'coming_soon' };
      if (e.tagline) it.description = e.tagline;
      return it;
    }
    const s = await load(e.item);
    return s ? previewItem(s, e.item) : null;
  };
  /** A picture under our own folders, sniffed, at most 1 MB (Steam's own limit for a preview), as a data: URL. */
  const picture = async (url: string): Promise<string | null> => {
    try {
      const r = await doFetch(url);
      if (!r.ok) return null;
      const b = new Uint8Array(await r.arrayBuffer());
      const kind = b.length <= 1024 * 1024 ? sniffImage(b) : null;
      return kind ? `data:image/${kind};base64,${base64(b)}` : null;
    } catch { return null; }
  };

  return {
    preview: true,
    async workshopList(): Promise<WorkshopList> {
      return { ok: true, items: await mine() };
    },
    async workshopUnsubscribe(item: string) {
      if (!(await playable(item))) return false;
      const sub = read();
      delete sub[item];
      write(sub);
      return true;
    },
    async workshopOpen() { return false; }, // no Steam page yet: the menu says so
    async workshopFetch(item: string): Promise<WorkshopFetch> {
      if (!(await playable(item))) return { ok: false, reason: 'bad-item' };
      subscribe(item);
      return { ok: true, item: await mineOne(item, read()[item] ?? now()) };
    },
    async workshopBrowse(q: BrowseQuery): Promise<BrowseResult> {
      if (!q || !SORTS.includes(q.sort)) return { ok: false, reason: 'bad-request' };
      const tags = Array.isArray(q.tags) ? q.tags.filter((t) => typeof t === 'string' && PREVIEW_TAG_LIST.includes(t)) : [];
      const page = typeof q.page === 'number' && q.page >= 1 ? Math.floor(q.page) : 1;
      const sub = read();
      // one fixed order on every tab: what can be played first, then what is coming soon, each in the catalog's order
      // (no made-up popularity, dates or trends)
      const list = await entries();
      const ordered = [...list.filter((e) => e.status === 'available'), ...list.filter((e) => e.status === 'coming_soon')];
      let items = (await Promise.all(ordered.map(browseItem))).filter((x): x is BrowseItem => !!x);
      if (q.sort === 'subscribed') items = items.filter((it) => it.status !== 'coming_soon' && it.item in sub);
      else items = items.filter((it) => tags.every((t) => it.tags.some((x) => x.toLowerCase() === t.toLowerCase())));
      if (page > 1) items = [];
      return { ok: true, sort: q.sort, tags: q.sort === 'subscribed' ? [] : [...tags].sort(), page, pages: 1, total: items.length, items, tagList: PREVIEW_TAG_LIST };
    },
    async workshopSubscribe(item: string) {
      if (!(await playable(item))) return { ok: false as const, reason: 'not-listed' as const }; // coming soon: nothing to subscribe to
      if (!(await load(item))) return { ok: false as const, reason: 'failed' as const };
      subscribe(item);
      return { ok: true as const };
    },
    async workshopPreview(item: string): Promise<string | null> {
      const e = await entry(item);
      if (!e) return null;
      if (e.status === 'coming_soon') return e.thumbnail ? picture(publicUrl(`/workshop-preview/${e.thumbnail}`)) : null;
      const s = await load(e.item);
      const cover = s?.metadata?.cover;
      return typeof cover === 'string' ? picture(resolveAsset(`ws-${e.item}`, cover)) : null;
    },
  };
}

if (WORKSHOP_PREVIEW_ON) aliasAdventureFolder(PREVIEW_ID, PREVIEW_FOLDER);

let shared: PreviewBridge | null = null;
/** The preview's bridge, or null when it is switched off (the public site). */
export function previewBridge(): PreviewBridge | null {
  if (!WORKSHOP_PREVIEW_ON) return null;
  shared ??= createPreviewBridge();
  return shared;
}
