import { describe, expect, it } from 'vitest';
import { brushCells, cellsPath, pixelTether, rimColor, samplePath } from './pixelTether';
import { tetherPath } from './tetherPath';

const cellsOf = (d: string, grid: number) => {
  // every square in a cellsPath string, back to cells
  const out = new Set<string>();
  for (const m of d.matchAll(/M(-?[\d.]+) (-?[\d.]+)h(-?[\d.]+)v/g)) {
    const x0 = Number(m[1]) / grid, y = Number(m[2]) / grid, w = Number(m[3]) / grid;
    for (let x = x0; x < x0 + w; x++) out.add(`${Math.round(x)},${Math.round(y)}`);
  }
  return out;
};

describe('samplePath (a tether path as points)', () => {
  it('follows M, L, Q and C to their ends, no gap wider than the step', () => {
    const d = 'M 0 0 L 10 0 Q 20 0 20 10 C 20 20 30 30 40 30';
    const pts = samplePath(d, 1);
    expect(pts[0]).toEqual([0, 0]);
    expect(pts[pts.length - 1]).toEqual([40, 30]);
    for (let i = 1; i < pts.length; i++) {
      expect(Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])).toBeLessThanOrEqual(1.01);
    }
  });
  it('reads tetherPath\'s own output', () => {
    const d = tetherPath([0, 0], 10, [[100, 50], [200, 60]], [300, 0]);
    const pts = samplePath(d, 2);
    expect(pts[pts.length - 1][0]).toBeCloseTo(300);
    expect(pts[pts.length - 1][1]).toBeCloseTo(0);
  });
});

describe('pixelTether (the Marguerite, polish round 11: the hose on the game grid)', () => {
  const grid = 2;
  it('lays every layer down in whole game pixels', () => {
    const d = tetherPath([10, 10], 6, [[150, 90]], [300, 40]);
    const l = pixelTether(d, grid, 3);
    for (const part of [l.outline, l.body, l.rim]) {
      for (const n of part.match(/-?[\d.]+/g) ?? []) expect(Math.abs(Number(n) % grid)).toBe(0);
    }
  });
  it('a level line: a lit top row, a body under it and a dark ring round both', () => {
    const l = pixelTether('M 0 20 L 40 20', grid, 3);
    const rim = cellsOf(l.rim, grid), body = cellsOf(l.body, grid), outline = cellsOf(l.outline, grid);
    expect(rim.size).toBeGreaterThan(0);
    expect(body.size).toBeGreaterThan(0);
    // in the middle of the run: rim above body, outline above and below the two
    expect(rim.has('10,9')).toBe(true);
    expect(body.has('10,10')).toBe(true);
    expect(outline.has('10,8')).toBe(true);
    expect(outline.has('10,11')).toBe(true);
    // the layers never overlap
    for (const c of rim) { expect(body.has(c)).toBe(false); expect(outline.has(c)).toBe(false); }
    for (const c of body) expect(outline.has(c)).toBe(false);
  });
  it('about as thick as the line it stands for, never thinner than a cell', () => {
    const cells = brushCells(samplePath('M 0 21 L 40 21', 0.5), grid, Math.max(0.75, 3 / grid / 2 + 0.25));
    const column = [...cells].filter((c) => c.startsWith('10,'));
    expect(column.length).toBeGreaterThanOrEqual(2);
    expect(column.length).toBeLessThanOrEqual(3);
    expect(brushCells([[5, 5]], grid, 0.75).size).toBeGreaterThanOrEqual(1);
  });
  it('merges a row\'s run into one square', () => {
    expect(cellsPath(new Set(['0,0', '1,0', '2,0', '5,0']), 2)).toBe('M0 0h6v2h-6zM10 0h2v2h-2z');
  });
  it('the lit edge is the hose\'s colour toward white', () => {
    expect(rimColor([90, 94, 97])).toEqual([148, 150, 152]);
    expect(rimColor([255, 255, 255])).toEqual([255, 255, 255]);
  });
});

describe('from_dark (polish round 12)', () => {
  it('draws the cells near the fixed end in their own layer, with no outline round them', async () => {
    const { pixelTether } = await import('./pixelTether');
    const plain = pixelTether('M 0 0 L 100 0', 4, 4);
    const dark = pixelTether('M 0 0 L 100 0', 4, 4, { at: [0, 0], r: 20 });
    expect(plain.dark).toBe('');
    expect(dark.dark).not.toBe('');
    expect(dark.outline.length).toBeLessThan(plain.outline.length);
    expect(dark.rim.length + dark.body.length).toBeLessThan(plain.rim.length + plain.body.length);
  });
});
