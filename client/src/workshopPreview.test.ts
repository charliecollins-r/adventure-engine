import { afterEach, describe, expect, it, vi } from 'vitest';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import {
  createPreviewBridge, parseCatalog, PREVIEW_DOWNLOAD_MS, PREVIEW_FOLDER, PREVIEW_ID, PREVIEW_ITEM, previewTags, sniffImage,
} from './workshopPreview';
import { readFileSync } from 'node:fs';
import { WorkshopCard, workshopThumbs } from './components/WorkshopCard';
import { adventureFolder, resolveAsset } from './engine/assetResolver';
import { browseButton, browseCardState, canBrowse, isWorkshopId, type WorkshopItem } from './workshop';
import { WorkshopBrowser } from './components/WorkshopBrowser';

const WEBP = new Uint8Array([0x52, 0x49, 0x46, 0x46, 4, 0, 0, 0, 0x57, 0x45, 0x42, 0x50, 1, 2, 3, 4]);
const hostile = '<img src=x onerror=alert(1)>\u202Egnp.exe\u200B';
const adventure = (meta: Record<string, unknown> = {}) => ({
  metadata: {
    id: PREVIEW_FOLDER, title: `The Tinker ${hostile}`, tagline: 'One tinker <script>alert(1)</script>', cover: 'covers/cover.webp',
    tags: ['theme: fairy tale', 'style: pixel art', 'feature: warned deaths', 'theme: a, b'], showcase: true, highlight: '★ x', menu_audio: 'a.mp3',
    ...meta,
  },
  setting: { dev_skip: [{ label: 'skip' }] },
  views: [{ id: 'cottage', name: `Cottage ${hostile}` }],
});

/** A stand-in fetch for the real folder: its adventure.json and its cover. */
function fakeServer(doc: unknown = adventure(), cover: Uint8Array = WEBP) {
  const asked: string[] = [];
  const f = (async (u: RequestInfo | URL) => {
    const url = String(u);
    asked.push(url);
    if (url.endsWith(`/adventures/${PREVIEW_FOLDER}/adventure.json`)) return new Response(JSON.stringify(doc), { status: 200 });
    if (url.endsWith(`/adventures/${PREVIEW_FOLDER}/covers/cover.webp`)) return new Response(cover, { status: 200 });
    return new Response('no', { status: 404 });
  }) as typeof fetch;
  return { f, asked };
}
const memStore = () => { const m = new Map<string, string>(); return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => { m.set(k, v); } }; };

describe('the Workshop preview with no catalog (the Tinker alone)', () => {
  it('is one ws- item played from the real folder', () => {
    expect(isWorkshopId(PREVIEW_ID)).toBe(true);
    expect(PREVIEW_ID).toBe(`ws-${PREVIEW_ITEM}`);
    expect(adventureFolder(PREVIEW_ID)).toBe(PREVIEW_FOLDER);
    expect(resolveAsset(PREVIEW_ID, 'backgrounds/a.webp')).toBe(`/adventures/${PREVIEW_FOLDER}/backgrounds/a.webp`);
    expect(canBrowse(createPreviewBridge({ storage: memStore() }))).toBe(true);
  });

  it('browses its one item from the adventure’s own words, cleaned, with no numbers', async () => {
    const { f } = fakeServer();
    const b = createPreviewBridge({ fetch: f, storage: memStore() });
    const r = await b.workshopBrowse({ sort: 'popular' });
    expect(r.ok).toBe(true);
    if (!r.ok) return;
    expect(r.items).toHaveLength(1);
    const it = r.items[0];
    expect(it.item).toBe(PREVIEW_ITEM);
    expect(it.title).toBe('The Tinker <img src=x onerror=alert(1)>gnp.exe'); // bidi and zero-width gone; the rest only ever text
    expect(it.description).toContain('One tinker');
    expect(it.tags).toEqual(['Fairy tale', 'Pixel art', 'Warned deaths', 'A b']);
    expect(it.preview).toBe(true);
    expect(it.subscribers).toBeUndefined();
    expect(it.upvotes).toBeUndefined();
    expect(it.downvotes).toBeUndefined();
    expect(it.updated).toBeUndefined();
    expect(r.tagList).toContain('Fairy tale');
    // tags narrow it; the Subscribed tab is empty until subscribed
    expect((await b.workshopBrowse({ sort: 'newest', tags: ['Fairy tale', 'Pixel art'] })).ok && (await b.workshopBrowse({ sort: 'newest', tags: ['Fairy tale'] }) as { items: unknown[] }).items).toHaveLength(1);
    expect((await b.workshopBrowse({ sort: 'trending', tags: ['Prison break'] }) as { items: unknown[] }).items).toHaveLength(0);
    expect((await b.workshopBrowse({ sort: 'subscribed' }) as { items: unknown[] }).items).toHaveLength(0);
    expect(await b.workshopBrowse({ sort: 'bogus' as 'popular' })).toEqual({ ok: false, reason: 'bad-request' });
  });

  it('subscribe → downloading → installed → ▶ Play, and Unsubscribe', async () => {
    let t = 1_000_000;
    const { f } = fakeServer();
    const b = createPreviewBridge({ fetch: f, storage: memStore(), now: () => t });
    const mine = async (): Promise<WorkshopItem[]> => { const l = await b.workshopList(); return l.ok ? l.items : []; };
    expect(await mine()).toEqual([]);
    expect(browseButton(browseCardState(PREVIEW_ITEM, await mine(), false)).label).toBe('Subscribe');
    expect(await b.workshopSubscribe('123')).toEqual({ ok: false, reason: 'not-listed' });
    expect(await b.workshopSubscribe(PREVIEW_ITEM)).toEqual({ ok: true });
    t += PREVIEW_DOWNLOAD_MS / 2;
    const half = await mine();
    expect(half[0].state).toBe('downloading');
    expect(browseButton(browseCardState(PREVIEW_ITEM, half, false)).label).toBe('Downloading 50%');
    t += PREVIEW_DOWNLOAD_MS;
    const done = await mine();
    expect(done[0]).toMatchObject({ id: PREVIEW_ID, state: 'installed' });
    expect(done[0].title).not.toContain('\u202E');
    const st = browseCardState(PREVIEW_ITEM, done, false);
    expect(st).toEqual({ kind: 'installed', id: PREVIEW_ID });
    expect(browseButton(st).label).toBe('▶ Play');
    expect(browseButton(st, true).label).toBe('Subscribed ✓');
    expect((await b.workshopBrowse({ sort: 'subscribed' }) as { items: unknown[] }).items).toHaveLength(1);
    expect(await b.workshopOpen(PREVIEW_ITEM, 'overlay')).toBe(false); // no Steam page yet
    expect(await b.workshopUnsubscribe(PREVIEW_ITEM)).toBe(true);
    expect(await mine()).toEqual([]);
  });

  it('remembers a subscription (localStorage-shaped storage), so another tab or a lobby guest sees it', async () => {
    const store = memStore();
    const { f } = fakeServer();
    await createPreviewBridge({ fetch: f, storage: store, now: () => 0 }).workshopSubscribe(PREVIEW_ITEM);
    const other = createPreviewBridge({ fetch: f, storage: store, now: () => PREVIEW_DOWNLOAD_MS * 2 });
    const l = await other.workshopList();
    expect(l.ok && l.items[0].state).toBe('installed');
  });

  it('a lobby guest fetches the host’s pick through it; other items are refused', async () => {
    const { f } = fakeServer();
    const b = createPreviewBridge({ fetch: f, storage: memStore(), now: () => 5 });
    expect(await b.workshopFetch!('77')).toEqual({ ok: false, reason: 'bad-item' });
    const r = await b.workshopFetch!(PREVIEW_ITEM);
    expect(r.ok && r.item.id).toBe(PREVIEW_ID);
  });

  it('says it can’t be played when the folder isn’t there, and browses nothing', async () => {
    const f = (async () => new Response('no', { status: 404 })) as unknown as typeof fetch;
    const b = createPreviewBridge({ fetch: f, storage: memStore(), now: () => 0 });
    expect((await b.workshopBrowse({ sort: 'popular' }) as { items: unknown[] }).items).toEqual([]);
    expect(await b.workshopSubscribe(PREVIEW_ITEM)).toEqual({ ok: false, reason: 'failed' });
  });

  it('hands over only a sniffed picture as a data: URL, at most 1 MB', async () => {
    const ok = createPreviewBridge({ fetch: fakeServer().f, storage: memStore() });
    expect(await ok.workshopPreview(PREVIEW_ITEM)).toMatch(/^data:image\/webp;base64,[A-Za-z0-9+/]+=*$/);
    expect(await ok.workshopPreview('5')).toBeNull();
    const svg = new TextEncoder().encode('<svg onload=alert(1)>');
    expect(await createPreviewBridge({ fetch: fakeServer(adventure(), svg).f, storage: memStore() }).workshopPreview(PREVIEW_ITEM)).toBeNull();
    const big = new Uint8Array(1024 * 1024 + 1); big.set(WEBP);
    expect(await createPreviewBridge({ fetch: fakeServer(adventure(), big).f, storage: memStore() }).workshopPreview(PREVIEW_ITEM)).toBeNull();
    expect(sniffImage(new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]))).toBe('png');
    expect(sniffImage(new Uint8Array([0xff, 0xd8, 0xff, 0]))).toBe('jpeg');
  });

  it('turns metadata tags into Workshop tags', () => {
    expect(previewTags(['theme: fairy tale', 'Cozy', 'cozy', 5, 'feature: ' + 'x'.repeat(40)])).toEqual(['Fairy tale', 'Cozy', `X${'x'.repeat(22)}…`]);
    expect(previewTags('nope')).toEqual([]);
  });

  it('the browse panel shows its hostile words only as text, and says it is a preview', async () => {
    const b = createPreviewBridge({ fetch: fakeServer().f, storage: memStore() });
    const result = await b.workshopBrowse({ sort: 'popular' });
    const html = renderToStaticMarkup(createElement(WorkshopBrowser, {
      bridge: b, mine: [], preview: true, onClose: () => {}, onPlay: () => {}, onSubscribed: () => {}, onOpenSteam: () => {}, onOpenItem: () => {},
      initial: { result },
    }));
    expect(html).toContain(`data-browse-item="${PREVIEW_ITEM}"`);
    expect(html).toContain('data-browse-preview');
    expect(html).not.toContain('data-browse-steam');
    expect(html).not.toContain('<img src=x');
    expect(html).not.toContain('<script>');
    expect(html).toContain('&lt;img src=x onerror=alert(1)&gt;');
    expect(html).not.toMatch(/subscriber|liked/);
  });
});

/** The repo's own catalog file (client/public/workshop-preview/catalog.json). */
const CATALOG = JSON.parse(readFileSync(new URL('../public/workshop-preview/catalog.json', import.meta.url), 'utf8'));
const SOON = ['9000000002', '9000000003', '9000000004', '9000000005', '9000000006', '9000000007', '9000000008', '9000000009', '9000000010'];
/** The fake server, with a catalog and its thumbnails too. */
function catalogServer(catalog: unknown = CATALOG, thumb: Uint8Array = WEBP) {
  const base = fakeServer();
  const asked: string[] = [];
  const f = (async (u: RequestInfo | URL) => {
    const url = String(u);
    asked.push(url);
    if (url.endsWith('/workshop-preview/catalog.json')) return new Response(JSON.stringify(catalog), { status: 200 });
    if (/\/workshop-preview\/thumbnails\/[a-z0-9-]+\.webp$/.test(url)) return new Response(thumb, { status: 200 });
    return base.f(u);
  }) as typeof fetch;
  return { f, asked };
}

describe('the Workshop preview’s catalog: the Tinker and nine coming soon (owner, Dec 28 2026)', () => {
  it('the file lists ten, the Tinker first and playable, nine coming soon with no picture yet (owner, Dec 29 2026), never the abandoned games', () => {
    const list = parseCatalog(CATALOG);
    expect(list.map((e) => e.item)).toEqual([PREVIEW_ITEM, ...SOON]);
    expect(list[0]).toEqual({ item: PREVIEW_ITEM, status: 'available', folder: PREVIEW_FOLDER });
    for (const e of list.slice(1)) {
      expect(e.status).toBe('coming_soon');
      expect(e.folder).toBeUndefined();
      expect(e.thumbnail).toBeUndefined();
      expect(e.title && e.tagline).toBeTruthy();
      expect(e.tags).toContain('Pixel art');
    }
    expect(list.map((e) => e.title ?? '')).toContain('The Weather Keeper of Skerra');
    expect(JSON.stringify(CATALOG)).not.toMatch(/as-big|millpond|wren|harvest/i);
  });

  it('reads the catalog carefully: bad ids, folders, statuses and thumbnail paths dropped, words cleaned, the Tinker kept', () => {
    const list = parseCatalog({ items: [
      { item: '../x', status: 'available', folder: 'a' },
      { item: '7', status: 'available', folder: '../../etc' },
      { item: '8', status: 'nope', title: 'x' },
      { item: '9', status: 'coming_soon', title: `Hi ${hostile}`, tagline: 'Tag\u0000line', tags: ['theme: x'], thumbnail: 'https://evil.example/a.webp' },
      { item: '9', status: 'coming_soon', title: 'Twice' },
      { item: '10', status: 'coming_soon', title: '' },
      { item: '11', status: 'coming_soon', title: 'Ok', thumbnail: 'thumbnails/../../a.webp' },
    ] });
    expect(list.map((e) => e.item)).toEqual([PREVIEW_ITEM, '9', '11']);
    expect(list[1].title).toBe('Hi <img src=x onerror=alert(1)>gnp.exe');
    expect(list[1].tagline).toBe('Tagline');
    expect(list[1].thumbnail).toBeUndefined();
    expect(list[2].thumbnail).toBeUndefined();
    expect(parseCatalog(null).map((e) => e.item)).toEqual([PREVIEW_ITEM]);
  });

  it('browses ten in one fixed order on every tab, no numbers; tags filter across all ten', async () => {
    const b = createPreviewBridge({ fetch: catalogServer().f, storage: memStore() });
    for (const sort of ['popular', 'newest', 'trending'] as const) {
      const r = await b.workshopBrowse({ sort });
      expect(r.ok && r.items.map((x) => x.item)).toEqual([PREVIEW_ITEM, ...SOON]);
    }
    const r = await b.workshopBrowse({ sort: 'popular' });
    if (!r.ok) throw new Error('browse');
    expect(r.items[0].status).toBeUndefined();
    for (const x of r.items.slice(1)) {
      expect(x.status).toBe('coming_soon');
      expect(x.preview).toBe(false);
      expect(x.description).toBeTruthy();
    }
    for (const x of r.items) for (const k of ['subscribers', 'upvotes', 'downvotes', 'updated'] as const) expect(x[k]).toBeUndefined();
    const ids = async (tags: string[]) => ((await b.workshopBrowse({ sort: 'newest', tags })) as { items: { item: string }[] }).items.map((x) => x.item);
    expect(await ids(['Pixel art'])).toHaveLength(10);
    const mystery = await ids(['Mystery']);
    expect(mystery.length).toBeGreaterThan(2);
    expect(mystery).not.toContain(PREVIEW_ITEM);
    expect(await ids(['Fairy tale'])).toEqual([PREVIEW_ITEM, '9000000006']);
    expect(await ids(['Prison break'])).toEqual([]);
  });

  it('a coming-soon item can’t be subscribed, fetched or played; the Subscribed tab never lists one', async () => {
    let t = 0;
    const b = createPreviewBridge({ fetch: catalogServer().f, storage: memStore(), now: () => t });
    expect(await b.workshopSubscribe('9000000002')).toEqual({ ok: false, reason: 'not-listed' });
    expect(await b.workshopFetch!('9000000002')).toEqual({ ok: false, reason: 'bad-item' });
    expect(await b.workshopUnsubscribe('9000000002')).toBe(false);
    expect(await b.workshopSubscribe(PREVIEW_ITEM)).toEqual({ ok: true });
    t += PREVIEW_DOWNLOAD_MS * 2;
    const l = await b.workshopList();
    expect(l.ok && l.items.map((x) => [x.id, x.state])).toEqual([[PREVIEW_ID, 'installed']]);
    expect(((await b.workshopBrowse({ sort: 'subscribed' })) as { items: { item: string }[] }).items.map((x) => x.item)).toEqual([PREVIEW_ITEM]);
    const st = browseCardState('9000000002', [], false, true);
    expect(st).toEqual({ kind: 'soon' });
    expect(browseButton(st)).toEqual({ label: 'Coming soon', kind: 'glass', disabled: true });
  });

  it('a coming-soon item has no picture today; one given a thumbnail later is handed over sniffed, as a data: URL', async () => {
    const b = createPreviewBridge({ fetch: catalogServer().f, storage: memStore() });
    expect(await b.workshopPreview('9000000005')).toBeNull();
    expect(await b.workshopPreview('123')).toBeNull();
    const withThumb = { items: CATALOG.items.map((e: { item: string }) => (e.item === '9000000005' ? { ...e, thumbnail: 'thumbnails/later.webp' } : e)) };
    const later = createPreviewBridge({ fetch: catalogServer(withThumb).f, storage: memStore() });
    expect(await later.workshopPreview('9000000005')).toMatch(/^data:image\/webp;base64,/);
    const svg = createPreviewBridge({ fetch: catalogServer(withThumb, new TextEncoder().encode('<svg onload=alert(1)>')).f, storage: memStore() });
    expect(await svg.workshopPreview('9000000005')).toBeNull();
  });

  it('the panel shows the "Coming soon" ribbon and a button that can’t be pressed on the nine, never on the Tinker', async () => {
    const b = createPreviewBridge({ fetch: catalogServer().f, storage: memStore() });
    const result = await b.workshopBrowse({ sort: 'popular' });
    const html = renderToStaticMarkup(createElement(WorkshopBrowser, {
      bridge: b, mine: [], preview: true, onClose: () => {}, onPlay: () => {}, onSubscribed: () => {}, onOpenSteam: () => {}, onOpenItem: () => {},
      initial: { result },
    }));
    const cells = Object.fromEntries(html.split('data-browse-item="').slice(1).map((c) => [c.slice(0, 10), c]));
    expect(Object.keys(cells)).toEqual([PREVIEW_ITEM, ...SOON]);
    expect(cells[PREVIEW_ITEM]).not.toContain('data-card-construction');
    expect(cells[PREVIEW_ITEM]).toContain('>Subscribe<');
    for (const id of SOON) {
      expect(cells[id]).toContain('data-card-construction');
      expect(cells[id]).toContain('aria-label="Coming soon"');
      expect(cells[id]).toMatch(/<button[^>]*disabled=""[^>]*>Coming soon<\/button>/);
      expect(cells[id]).toContain('isn&#x27;t out yet');
      expect(cells[id]).not.toContain('Still being built');
    }
  });

  it('gives the Workshop tile covers through the same checked path: only items with a picture (today the Tinker alone)', async () => {
    const real = await workshopThumbs(createPreviewBridge({ fetch: catalogServer().f, storage: memStore() }));
    expect(real).toHaveLength(1);
    expect(real[0].soon).toBeFalsy();
    expect(real[0].src).toMatch(/^data:image\/webp;base64,/);
    // once the coming-soon items have pictures of their own, the tile takes up to nine, those marked coming soon
    const pictured = { items: CATALOG.items.map((e: { item: string; status: string }) => (e.status === 'coming_soon' ? { ...e, thumbnail: `thumbnails/${e.item}.webp` } : e)) };
    const b = createPreviewBridge({ fetch: catalogServer(pictured).f, storage: memStore() });
    const thumbs = await workshopThumbs(b);
    expect(thumbs).toHaveLength(9);
    expect(thumbs.map((t) => !!t.soon)).toEqual([false, true, true, true, true, true, true, true, true]);
    for (const t of thumbs) expect(t.src).toMatch(/^data:image\/webp;base64,/);
    const html = renderToStaticMarkup(createElement(WorkshopCard, { onBrowse: () => {}, mode: 'preview', thumbs }));
    expect(html).toContain('data-workshop-thumbs="9"');
    expect(html).toContain('ae-ws-wall');
    expect((html.match(/data-workshop-thumb="soon"/g) ?? [])).toHaveLength(8);
    expect(html).toContain('Steam Workshop');
    expect(html).toContain('Browse the Workshop');
    // three or fewer: one row of tall frames
    const few = renderToStaticMarkup(createElement(WorkshopCard, { onBrowse: () => {}, mode: 'preview', thumbs: thumbs.slice(0, 2) }));
    expect(few).toContain('data-workshop-thumbs="2"');
    expect(few).not.toContain('ae-ws-wall');
    // nothing but checked data: URLs reaches the tile; none at all keeps the grid of empty frames
    const bad = renderToStaticMarkup(createElement(WorkshopCard, { onBrowse: () => {}, mode: 'preview',
      thumbs: ['https://evil.example/x.png', 'javascript:alert(1)', 'data:image/svg+xml;base64,PHN2Zz4='].map((src) => ({ src })) }));
    expect(bad).not.toContain('data-workshop-thumb');
    expect(bad).not.toContain('evil.example');
    expect(bad).toContain('ae-ws-grid');
    expect(await workshopThumbs(null)).toEqual([]);
    expect(await workshopThumbs({ ...b, workshopBrowse: async () => ({ ok: false as const, reason: 'no-steam' as const }) })).toEqual([]);
  });
});

describe('the Workshop preview’s switch', () => {
  afterEach(() => { vi.unstubAllEnvs(); vi.resetModules(); });
  it('is on in the dev server, the desktop app and the public site (owner, Dec 28 2026)', async () => {
    vi.resetModules();
    expect((await import('./workshopPreview')).previewBridge()).not.toBeNull();
    vi.stubEnv('MODE', 'pages');
    vi.resetModules();
    const m = await import('./workshopPreview');
    expect(m.WORKSHOP_PREVIEW_ON).toBe(true);
    expect(m.previewBridge()).not.toBeNull();
  });
});
