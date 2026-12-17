import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { CURSOR_HOT, CURSOR_KINDS, CURSOR_SETS, DEFAULT_CURSOR_SET, PRODUCTS, canWear, cursorSetDef, isCursorSetId, setsOf, wornSet } from './cursorSets';
import { CURSOR_SVGS, USE_ITEM_CURSOR, VERB_CURSORS, cursorSet } from './cursors';
import { CURSOR_CHOICE_KEY, buyProduct, chooseCursorSet, getCursorChoice, refreshOwnership, resetCursorChoiceForTests } from './cursorChoice';

const none = new Set<string>();
const pack = new Set(['supporter-pack']);

describe('the cursor set catalog', () => {
  it('has the default first, free, and every set well formed', () => {
    expect(CURSOR_SETS[0].id).toBe(DEFAULT_CURSOR_SET);
    expect(CURSOR_SETS[0].product).toBeNull();
    const ids = new Set<string>();
    for (const s of CURSOR_SETS) {
      expect(s.id).toMatch(/^[a-z0-9][a-z0-9-]{0,31}$/);
      expect(ids.has(s.id)).toBe(false);
      ids.add(s.id);
      expect(s.name.trim()).not.toBe('');
      if (s.product !== null) expect(PRODUCTS[s.product]).toBeDefined();
      for (const k of CURSOR_KINDS) {
        const g = s.art.grids[k];
        expect(g).toHaveLength(16);
        for (const row of g) {
          expect(row).toHaveLength(16);
          for (const ch of row) expect(ch === '.' || ch in s.art.palette, `${s.id}/${k}: '${ch}'`).toBe(true);
        }
      }
    }
  });

  it('keeps every set on the default’s shapes and click points, so a verb always reads the same', () => {
    const base = cursorSetDef(DEFAULT_CURSOR_SET);
    for (const s of CURSOR_SETS) {
      for (const k of CURSOR_KINDS) {
        const [hx, hy] = CURSOR_HOT[k];
        // the click point is a painted pixel in every set (or its neighbour, for the eye's centre)
        const at = (g: readonly string[], x: number, y: number) => g[y]?.[x] ?? '.';
        expect(at(s.art.grids[k], hx, hy) !== '.' || at(base.art.grids[k], hx, hy) === '.', `${s.id}/${k} hot point`).toBe(true);
        // the silhouettes match: at least 90% of the default's painted pixels are painted in this set too
        let same = 0, total = 0;
        base.art.grids[k].forEach((row, y) => [...row].forEach((c, x) => { if (c !== '.') { total++; if (at(s.art.grids[k], x, y) !== '.') same++; } }));
        expect(same / total, `${s.id}/${k} silhouette`).toBeGreaterThan(0.9);
      }
    }
  });

  it('answers the default for anything not in the catalog', () => {
    expect(isCursorSetId('moonsilver')).toBe(true);
    for (const bad of ['', 'nope', '__proto__', 'constructor', 'toString', 5, null, undefined, {}, 'Moonsilver']) {
      expect(isCursorSetId(bad)).toBe(false);
      expect(cursorSetDef(bad).id).toBe(DEFAULT_CURSOR_SET);
    }
  });

  it('wears a paid set only while its product is owned', () => {
    expect(canWear('classic', none)).toBe(true);
    expect(canWear('moonsilver', none)).toBe(false);
    expect(canWear('moonsilver', pack)).toBe(true);
    expect(canWear('nope', pack)).toBe(false);
    expect(wornSet('moonsilver', none)).toBe(DEFAULT_CURSOR_SET); // refunded, or not answered yet
    expect(wornSet('moonsilver', pack)).toBe('moonsilver');
    expect(wornSet('nope', pack)).toBe(DEFAULT_CURSOR_SET);
    expect(setsOf('supporter-pack').map((s) => s.id)).toEqual(['moonsilver']);
  });
});

describe('cursors.ts', () => {
  it('draws the default exactly as before (same CSS values)', () => {
    expect(VERB_CURSORS.hand).toMatch(/^url\("data:image\/svg\+xml,[^"]+"\) 10 0, pointer$/);
    expect(VERB_CURSORS.look).toMatch(/ 16 14, help$/);
    expect(VERB_CURSORS.move).toMatch(/ 14 30, crosshair$/);
    expect(VERB_CURSORS.talk).toMatch(/ 10 28, text$/);
    expect(VERB_CURSORS.auto).toBe(VERB_CURSORS.hand);
    expect(USE_ITEM_CURSOR).toMatch(/ 16 14, crosshair$/);
    expect(CURSOR_SVGS.hand).toContain("fill='#e0b440'");
  });

  it('renders a set once, with its own colours and the same click points', () => {
    const m = cursorSet('moonsilver');
    expect(cursorSet('moonsilver')).toBe(m);
    expect(m.id).toBe('moonsilver');
    expect(m.svgs.look).toContain("fill='#5b95ff'");
    expect(m.svgs.look).not.toBe(CURSOR_SVGS.look);
    for (const v of ['look', 'move', 'hand', 'talk']) expect(m.verbs[v].split(') ')[1]).toBe(VERB_CURSORS[v].split(') ')[1]);
    expect(cursorSet('no-such-set').id).toBe(DEFAULT_CURSOR_SET);
  });
});

describe('cursorChoice.ts', () => {
  const g = globalThis as unknown as { adventureSteam?: unknown; localStorage?: unknown };
  let store: Record<string, string>;
  beforeEach(() => {
    store = {};
    g.localStorage = { getItem: (k: string) => store[k] ?? null, setItem: (k: string, v: string) => { store[k] = v; } };
    resetCursorChoiceForTests();
  });
  afterEach(() => { delete g.adventureSteam; delete g.localStorage; resetCursorChoiceForTests(); });

  it('in a browser nothing is owned, and a paid set can’t be chosen', async () => {
    const s = await refreshOwnership();
    expect(s.present).toBe(false);
    expect(s.ready).toBe(true);
    expect(chooseCursorSet('moonsilver')).toBe(false);
    expect(getCursorChoice().worn).toBe(DEFAULT_CURSOR_SET);
    expect(await buyProduct('supporter-pack')).toBe(false);
  });

  it('wears an owned set, remembers it, and drops it when Steam no longer says it is owned', async () => {
    let owned = ['supporter-pack'];
    g.adventureSteam = { storeOwned: async () => ({ ok: true, owned, forSale: ['supporter-pack'] }), storeBuy: async () => true };
    await refreshOwnership();
    expect(chooseCursorSet('moonsilver')).toBe(true);
    expect(store[CURSOR_CHOICE_KEY]).toBe('moonsilver');
    expect(getCursorChoice().worn).toBe('moonsilver');
    // the next launch: the choice is read back, worn only once Steam answers
    resetCursorChoiceForTests();
    expect(getCursorChoice().chosen).toBe('moonsilver');
    expect(getCursorChoice().worn).toBe(DEFAULT_CURSOR_SET);
    await refreshOwnership();
    expect(getCursorChoice().worn).toBe('moonsilver');
    // refunded
    owned = [];
    await refreshOwnership();
    expect(getCursorChoice().worn).toBe(DEFAULT_CURSOR_SET);
    expect(getCursorChoice().chosen).toBe('moonsilver');
  });

  it('keeps only known products from the bridge, and wears the default when Steam fails or throws', async () => {
    g.adventureSteam = { storeOwned: async () => ({ ok: true, owned: ['nope', 5, '__proto__'], forSale: ['x'] }), storeBuy: async () => true };
    let s = await refreshOwnership();
    expect([...s.owned]).toEqual([]);
    expect([...s.forSale]).toEqual([]);
    g.adventureSteam = { storeOwned: async () => ({ ok: false, reason: 'Steam is not running' }), storeBuy: async () => false };
    s = await refreshOwnership();
    expect(s.present).toBe(true);
    expect(s.reason).toBe('Steam is not running');
    g.adventureSteam = { storeOwned: () => { throw new Error('gone'); }, storeBuy: async () => false };
    s = await refreshOwnership();
    expect(s.worn).toBe(DEFAULT_CURSOR_SET);
  });

  it('reads a bad stored choice as the default', async () => {
    store[CURSOR_CHOICE_KEY] = 'x'.repeat(500);
    resetCursorChoiceForTests();
    expect(getCursorChoice().chosen).toBe(DEFAULT_CURSOR_SET);
    g.localStorage = { getItem: () => { throw new Error('blocked'); }, setItem: () => { throw new Error('blocked'); } };
    resetCursorChoiceForTests();
    expect(getCursorChoice().chosen).toBe(DEFAULT_CURSOR_SET);
    expect(chooseCursorSet('classic')).toBe(true); // storage that throws: the choice lasts this session
  });

  it('opens the store only for a known product', async () => {
    const asked: unknown[] = [];
    g.adventureSteam = { storeOwned: async () => ({ ok: true, owned: [], forSale: ['supporter-pack'] }), storeBuy: async (...a: unknown[]) => { asked.push(a); return true; } };
    expect(await buyProduct('nope')).toBe(false);
    expect(await buyProduct('supporter-pack', 'steam')).toBe(true);
    expect(asked).toEqual([['supporter-pack', 'steam']]);
  });
});
