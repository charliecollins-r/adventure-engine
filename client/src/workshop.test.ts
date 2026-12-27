import { afterEach, describe, expect, it } from 'vitest';
import { isWorkshopId, pollDelay, sameItems, workshopBridge, workshopStatus, workshopTitle, type WorkshopItem } from './workshop';

const g = globalThis as unknown as { adventureSteam?: unknown };
afterEach(() => { delete g.adventureSteam; });

describe('workshop', () => {
  it('finds the bridge only when all three functions are there', () => {
    expect(workshopBridge()).toBeNull();
    g.adventureSteam = { workshopList: () => 0, workshopUnsubscribe: () => 0 };
    expect(workshopBridge()).toBeNull();
    g.adventureSteam = { workshopList: () => 0, workshopUnsubscribe: () => 0, workshopOpen: 'x' };
    expect(workshopBridge()).toBeNull();
    g.adventureSteam = { workshopList: () => 0, workshopUnsubscribe: () => 0, workshopOpen: () => 0 };
    expect(workshopBridge()).not.toBeNull();
  });

  it('knows a Workshop adventure id', () => {
    expect(isWorkshopId('ws-123')).toBe(true);
    for (const id of ['ws-', 'ws-12a', 'tilly-and-the-attic-door', 'ws-1/../x', 'xws-1', `ws-${'1'.repeat(21)}`]) expect(isWorkshopId(id)).toBe(false);
  });

  it('says where an item is', () => {
    expect(workshopStatus({ state: 'downloading', progress: 0.456 })).toBe('Downloading 45%');
    expect(workshopStatus({ state: 'downloading' })).toBe('Downloading…');
    expect(workshopStatus({ state: 'queued' })).toMatch(/Waiting/);
    expect(workshopStatus({ state: 'invalid', reason: 'x' })).toMatch(/Can't/);
    expect(workshopTitle({ item: '42' })).toBe('Workshop adventure 42');
    expect(workshopTitle({ item: '42', title: '  The Lighthouse ' })).toBe('The Lighthouse');
  });

  it('polls quicker while something downloads, and spots an unchanged list', () => {
    const a: WorkshopItem[] = [{ item: '1', id: 'ws-1', state: 'installed', title: 'A' }];
    expect(pollDelay(a)).toBe(5000);
    expect(pollDelay([...a, { item: '2', id: 'ws-2', state: 'downloading', progress: 0.1 }])).toBe(1500);
    expect(sameItems(a, [{ ...a[0] }])).toBe(true);
    expect(sameItems(a, [{ ...a[0], title: 'B' }])).toBe(false);
    expect(sameItems(a, [])).toBe(false);
  });
});

describe('workshop browse helpers', () => {
  it('finds the browse panel only with all three functions', async () => {
    const { canBrowse } = await import('./workshop');
    const base = { workshopList: () => 0, workshopUnsubscribe: () => 0, workshopOpen: () => 0 } as never;
    expect(canBrowse(null)).toBe(false);
    expect(canBrowse(base)).toBe(false);
    expect(canBrowse({ ...(base as object), workshopBrowse: () => 0, workshopSubscribe: () => 0 } as never)).toBe(false);
    expect(canBrowse({ ...(base as object), workshopBrowse: () => 0, workshopSubscribe: () => 0, workshopPreview: () => 0 } as never)).toBe(true);
  });

  it('says what each card does', async () => {
    const { browseCardState, browseButton } = await import('./workshop');
    const mine: WorkshopItem[] = [
      { item: '1', id: 'ws-1', state: 'installed' },
      { item: '2', id: 'ws-2', state: 'downloading', progress: 0.5 },
      { item: '3', id: 'ws-3', state: 'queued' },
      { item: '4', id: 'ws-4', state: 'invalid', reason: 'x' },
    ];
    expect(browseCardState('1', mine, false)).toEqual({ kind: 'installed', id: 'ws-1' });
    expect(browseButton(browseCardState('1', mine, false)).label).toBe('▶ Play');
    expect(browseButton(browseCardState('1', mine, false), true).label).toBe('Subscribed ✓');
    expect(browseButton(browseCardState('2', mine, false)).label).toBe('Downloading 50%');
    expect(browseButton(browseCardState('3', mine, false))).toEqual({ label: 'Subscribed ✓', kind: 'glass', disabled: true });
    expect(browseButton(browseCardState('4', mine, false)).disabled).toBe(true);
    expect(browseButton(browseCardState('9', mine, false))).toEqual({ label: 'Subscribe', kind: 'gold', disabled: false });
    expect(browseButton(browseCardState('9', mine, true)).label).toBe('Subscribing…');
  });

  it('words the numbers and the problems', async () => {
    const { browseStats, browseProblem, subscribeProblem } = await import('./workshop');
    expect(browseStats({ subscribers: 1234, upvotes: 9, downvotes: 1, updated: 1766000000 }, 'en-GB')).toMatch(/^1,234 subscribers · 90% liked · updated \d+ \w+ 2025$/);
    expect(browseStats({ subscribers: 1 }, 'en-GB')).toBe('1 subscriber');
    expect(browseStats({})).toBe('');
    expect(browseProblem('no-steam')).toMatch(/Start Steam/);
    expect(browseProblem('weird')).toMatch(/didn't answer/);
    expect(subscribeProblem('busy')).toMatch(/Too many/);
  });
});
