import { afterEach, describe, expect, it, vi } from 'vitest';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import {
  createPreviewBridge, PREVIEW_DOWNLOAD_MS, PREVIEW_FOLDER, PREVIEW_ID, PREVIEW_ITEM, previewTags, sniffImage,
} from './workshopPreview';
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

describe('the Workshop preview (the Tinker as a stand-in Workshop item)', () => {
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

describe('the Workshop preview’s switch', () => {
  afterEach(() => { vi.unstubAllEnvs(); vi.resetModules(); });
  it('is on in the dev server and the desktop app, off on the public site', async () => {
    vi.resetModules();
    expect((await import('./workshopPreview')).previewBridge()).not.toBeNull();
    vi.stubEnv('MODE', 'pages');
    vi.resetModules();
    const m = await import('./workshopPreview');
    expect(m.WORKSHOP_PREVIEW_ON).toBe(false);
    expect(m.previewBridge()).toBeNull();
    expect((await import('./workshop')).activeWorkshopBridge()).toBeNull();
  });
});
