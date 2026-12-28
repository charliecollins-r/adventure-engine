/**
 * The Workshop preview (owner, Dec 28 2026: "lets just place tinker in there as if it was coming from steam workshop
 * (i dont have the app ID to set this up for real yet) - mock data almost for it but use the real adventure"): a
 * stand-in Workshop of one item, The Tinker and the Stolen Tick, our first community-grade Workshop adventure, in the
 * same shape as the desktop app's Steam bridge (workshop.ts WorkshopBridge), so the browse panel, the Play page's row
 * and a lobby's Workshop pick all take their ordinary paths: the same card, the same Workshop badge, Subscribe →
 * Downloading n% → ▶ Play.
 *
 * Only the Workshop's side is mock. The item plays the real adventure: `ws-<PREVIEW_ITEM>` is served from the real
 * folder (/adventures/the-tinker-and-the-stolen-tick/, aliasAdventureFolder) and read the way a stranger's package is
 * (adventureJson.ts: every string cleaned, its id pinned, shipped-only fields dropped), and its words reach the page
 * only as React text. There are no numbers: no subscribers, ratings or dates (a preview, not social proof). Subscribing
 * is kept in localStorage and "downloads" for a moment; Unsubscribe forgets it; "Open in Steam" has nowhere to go yet.
 *
 * Where it shows: the dev server, and the desktop app while no real Steam Workshop answers (no Steam, no App ID yet).
 * When the desktop app's bridge answers for real, the preview steps aside (useWorkshop). On the public site (the
 * GitHub Pages build) too since Dec 28 2026 (the owner: the Tinker on the website as fast as possible, shown as if it
 * came from the Workshop); tools/stage-pages.mjs stages its folder. WORKSHOP_PREVIEW_ON is the one switch (docs/STEAM.md
 * → The Workshop preview). It retires once our App ID is live and the Tinker is published for real.
 */
import { aliasAdventureFolder, resolveAsset } from './engine/assetResolver';
import type { Adventure } from './engine/types';
import { fetchAdventureJson } from './adventureJson';
import { cleanPackageText } from './untrustedText';
import type { BrowseItem, BrowseQuery, BrowseResult, BrowseSort, WorkshopBrowser, WorkshopFetch, WorkshopItem, WorkshopList } from './workshop';

/** The one switch: false hides the preview everywhere. On everywhere, the public site included (owner, Dec 28 2026). */
export const WORKSHOP_PREVIEW_ON: boolean = true;

/** The stand-in item's Workshop id (a fixed, made-up published file id; a real one comes when it is published). */
export const PREVIEW_ITEM = '9000000001';
export const PREVIEW_ID = `ws-${PREVIEW_ITEM}`;
/** The real adventure the item plays, by its folder under /adventures/ (never on the Play page's manifest). */
export const PREVIEW_FOLDER = 'the-tinker-and-the-stolen-tick';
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
export function previewItem(s: Adventure): BrowseItem {
  const m = (s.metadata ?? {}) as unknown as Record<string, unknown>;
  const item: BrowseItem = { item: PREVIEW_ITEM, title: plain(m.title, 128) || `Workshop adventure ${PREVIEW_ITEM}`, tags: previewTags(m.tags), preview: typeof m.cover === 'string' };
  const d = plain(typeof m.tagline === 'string' ? m.tagline : m.description, 300);
  if (d) item.description = d;
  return item;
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

/** The preview's bridge: one item, the WorkshopBridge shape (workshop.ts), plus `preview: true`. */
export type PreviewBridge = WorkshopBrowser & { preview: true };

export function createPreviewBridge(deps: PreviewDeps = {}): PreviewBridge {
  const doFetch = deps.fetch ?? ((u: RequestInfo | URL, i?: RequestInit) => fetch(u, i));
  const now = deps.now ?? Date.now;
  let memory: string | null = null;
  const store: Store = deps.storage ?? (() => {
    try { if (typeof localStorage !== 'undefined') return localStorage; } catch { /* blocked */ }
    return { getItem: () => memory, setItem: (_k: string, v: string) => { memory = v; } };
  })();
  const read = (): number | null => {
    try {
      const j = JSON.parse(store.getItem(STORE_KEY) ?? 'null') as { subscribed?: unknown } | null;
      return j && typeof j.subscribed === 'number' && Number.isFinite(j.subscribed) ? j.subscribed : null;
    } catch { return null; }
  };
  const write = (at: number | null) => { try { store.setItem(STORE_KEY, JSON.stringify(at === null ? {} : { subscribed: at })); } catch { /* full or blocked */ } };

  // the real adventure, read once as a stranger's (a failed read is tried again next time)
  let catalog: Promise<Adventure | null> | null = null;
  const load = () => {
    catalog ??= fetchAdventureJson(PREVIEW_ID, doFetch as typeof fetch).catch(() => { catalog = null; return null; });
    return catalog;
  };

  const mine = async (): Promise<WorkshopItem | null> => {
    const at = read();
    if (at === null) return null;
    const left = PREVIEW_DOWNLOAD_MS - (now() - at);
    if (left > 0) return { item: PREVIEW_ITEM, id: PREVIEW_ID, state: 'downloading', progress: Math.max(0, Math.min(0.99, 1 - left / PREVIEW_DOWNLOAD_MS)) };
    const s = await load();
    if (!s) return { item: PREVIEW_ITEM, id: PREVIEW_ID, state: 'invalid', reason: "its files aren't on this computer" };
    return { item: PREVIEW_ITEM, id: PREVIEW_ID, state: 'installed', title: previewItem(s).title };
  };
  const subscribe = () => { if (read() === null) write(now()); };

  return {
    preview: true,
    async workshopList(): Promise<WorkshopList> {
      const it = await mine();
      return { ok: true, items: it ? [it] : [] };
    },
    async workshopUnsubscribe(item: string) {
      if (item !== PREVIEW_ITEM) return false;
      write(null);
      return true;
    },
    async workshopOpen() { return false; }, // no Steam page yet: the menu says so
    async workshopFetch(item: string): Promise<WorkshopFetch> {
      if (item !== PREVIEW_ITEM) return { ok: false, reason: 'bad-item' };
      subscribe();
      const it = await mine();
      return it ? { ok: true, item: it } : { ok: false, reason: 'failed' };
    },
    async workshopBrowse(q: BrowseQuery): Promise<BrowseResult> {
      if (!q || !SORTS.includes(q.sort)) return { ok: false, reason: 'bad-request' };
      const tags = Array.isArray(q.tags) ? q.tags.filter((t) => typeof t === 'string' && PREVIEW_TAG_LIST.includes(t)) : [];
      const page = typeof q.page === 'number' && q.page >= 1 ? Math.floor(q.page) : 1;
      const s = await load();
      let items = s ? [previewItem(s)] : [];
      if (q.sort === 'subscribed') items = read() === null ? [] : items;
      else items = items.filter((it) => tags.every((t) => it.tags.some((x) => x.toLowerCase() === t.toLowerCase())));
      if (page > 1) items = [];
      return { ok: true, sort: q.sort, tags: q.sort === 'subscribed' ? [] : [...tags].sort(), page, pages: 1, total: items.length, items, tagList: PREVIEW_TAG_LIST };
    },
    async workshopSubscribe(item: string) {
      if (item !== PREVIEW_ITEM) return { ok: false as const, reason: 'not-listed' as const };
      if (!(await load())) return { ok: false as const, reason: 'failed' as const };
      subscribe();
      return { ok: true as const };
    },
    async workshopPreview(item: string): Promise<string | null> {
      if (item !== PREVIEW_ITEM) return null;
      const s = await load();
      const cover = s?.metadata?.cover;
      if (typeof cover !== 'string') return null;
      try {
        const r = await doFetch(resolveAsset(PREVIEW_ID, cover));
        if (!r.ok) return null;
        const b = new Uint8Array(await r.arrayBuffer());
        const kind = b.length <= 1024 * 1024 ? sniffImage(b) : null; // Steam's own limit for a preview
        return kind ? `data:image/${kind};base64,${base64(b)}` : null;
      } catch { return null; }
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
