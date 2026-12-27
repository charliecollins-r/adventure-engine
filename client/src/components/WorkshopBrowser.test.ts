import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { WorkshopBrowser } from './WorkshopBrowser';
import { safeCoverSrc } from './AdventureCard';
import type { BrowseResult, WorkshopBrowser as Bridge, WorkshopItem } from '../workshop';

const bridge: Bridge = {
  workshopList: async () => ({ ok: true, items: [] }),
  workshopUnsubscribe: async () => false,
  workshopOpen: async () => false,
  workshopBrowse: async () => ({ ok: false, reason: 'failed' }),
  workshopSubscribe: async () => ({ ok: true }),
  workshopPreview: async () => null,
};
const noop = () => {};
const PNG = 'data:image/png;base64,iVBORw0KGgo=';
const page = (items: Extract<BrowseResult, { ok: true }>['items'], extra: Partial<Extract<BrowseResult, { ok: true }>> = {}): BrowseResult =>
  ({ ok: true, sort: 'popular', tags: [], page: 1, pages: 1, total: items.length, items, tagList: ['Cozy', 'Pixel art'], ...extra });
const render = (result: BrowseResult | undefined, mine: WorkshopItem[] = [], more: Record<string, unknown> = {}) => {
  const { initial, ...rest } = more;
  return renderToStaticMarkup(createElement(WorkshopBrowser, {
    bridge, mine, onClose: noop, onPlay: noop, onSubscribed: noop, onOpenSteam: noop, onOpenItem: noop,
    initial: result ? { result, ...(initial as object) } : undefined, ...rest,
  }));
};

describe('WorkshopBrowser', () => {
  it('asks Steam first', () => {
    const html = render(undefined);
    expect(html).toContain('data-browse-status="loading"');
    expect(html).toContain('role="dialog"');
    expect(html).toContain('aria-selected="true"');
    for (const s of ['popular', 'newest', 'trending', 'subscribed']) expect(html).toContain(`data-browse-sort="${s}"`);
  });

  it('says why when Steam did not answer, with Try again', () => {
    const html = render({ ok: false, reason: 'busy' });
    expect(html).toContain('data-browse-status="error"');
    expect(html).toContain('data-browse-retry');
    expect(html).toContain('a lot of asking');
  });

  it('says when nothing matches', () => {
    expect(render(page([]))).toContain('data-browse-status="empty"');
    expect(render(page([]), [], { initial: { sort: 'subscribed' } })).toContain("You haven&#x27;t subscribed");
    expect(render(page([]), [], { initial: { tags: ['Cozy'] } })).toContain('all of these tags');
  });

  it('shows each item as the same card, its button following what this machine has', () => {
    const items = [
      { item: '11', title: 'Free one', description: 'A short one', tags: ['Cozy'], preview: true, subscribers: 1200, upvotes: 9, downvotes: 1 },
      { item: '12', title: 'Coming down', tags: [], preview: false },
      { item: '13', title: 'Ready one', tags: [], preview: false },
      { item: '14', title: 'Broken one', tags: [], preview: false },
    ];
    const mine: WorkshopItem[] = [
      { item: '12', id: 'ws-12', state: 'downloading', progress: 0.42 },
      { item: '13', id: 'ws-13', state: 'installed', title: 'Ready one' },
      { item: '14', id: 'ws-14', state: 'invalid', reason: 'it holds a script' },
    ];
    const html = render(page(items, { pages: 3, page: 1 }), mine, { initial: { previews: { 11: PNG } } });
    expect(html.match(/data-adventure-card="ws-1\d"/g)?.length).toBe(4);
    expect(html.match(/data-card-workshop/g)?.length).toBe(4);
    expect(html).toContain('data-browse-state="available"');
    expect(html).toMatch(/data-browse-item="11"[\s\S]*?>Subscribe</);
    expect(html).toContain('Downloading 42%');
    expect(html).toMatch(/data-browse-item="13"[\s\S]*?▶ Play/);
    expect(html).toContain('Can&#x27;t be played');
    expect(html).toContain(PNG);
    expect(html).toContain('Page 1 of 3');
    expect(html).toContain('data-browse-tag="Cozy"');
    expect(html).toContain('A short one');
  });

  it('with friends in, an installed item is not played from the panel', () => {
    const html = render(page([{ item: '13', title: 'Ready one', tags: [], preview: false }]), [{ item: '13', id: 'ws-13', state: 'installed' }], { together: true });
    expect(html).not.toContain('▶ Play');
    expect(html).toContain('Subscribed ✓');
  });

  it('shows a stranger’s words only as text', () => {
    const html = render(page([{ item: '15', title: '<img src=x onerror=alert(1)>', description: '<script>alert(1)</script>', tags: ['<b>'], preview: false }]));
    expect(html).not.toContain('<img src=x');
    expect(html).not.toContain('<script>');
    expect(html).toContain('&lt;img src=x onerror=alert(1)&gt;');
  });

  it('puts only a picture data: URL in a cover', () => {
    expect(safeCoverSrc(PNG)).toBe(PNG);
    for (const bad of ['javascript:alert(1)', 'data:image/svg+xml;base64,PHN2Zz4=', 'data:text/html;base64,PGI+', `${PNG}") , url("https://evil.example/x`, 'https://evil.example/x.png', 5, null])
      expect(safeCoverSrc(bad)).toBeUndefined();
    const html = render(page([{ item: '16', title: 'Sly', tags: [], preview: true }]), [], { initial: { previews: { 16: 'data:image/svg+xml;base64,PHN2Zz4=' } } });
    expect(html).not.toContain('svg+xml');
  });
});
