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
