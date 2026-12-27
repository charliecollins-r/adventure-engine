/**
 * A tether drawn on the game's pixel grid (setting.pixel_art): the smooth path tetherPath() builds is sampled and laid
 * down as whole game pixels, a hose of `body` cells with a one-cell dark outline round it and a one-cell highlight on
 * its lit side (up and left), like a hose painted in the room. Pure: path strings in, path strings of grid squares out.
 */

export type Pt = [number, number];

const lerp = (a: Pt, b: Pt, t: number): Pt => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];

/** Points along an SVG path of absolute M, L, Q and C commands (tetherPath's output), at most `step` apart. */
export function samplePath(d: string, step: number): Pt[] {
  const tok = d.match(/[MLQC]|-?\d*\.?\d+(?:e-?\d+)?/gi) ?? [];
  const out: Pt[] = [];
  let i = 0, cur: Pt = [0, 0], cmd = '';
  const num = () => Number(tok[i++]);
  const pt = (): Pt => [num(), num()];
  const curve = (ctrl: Pt[], end: Pt) => {
    // a polyline through the control points bounds the curve's length: enough samples for `step`
    const all = [cur, ...ctrl, end];
    let len = 0;
    for (let k = 1; k < all.length; k++) len += Math.hypot(all[k][0] - all[k - 1][0], all[k][1] - all[k - 1][1]);
    const n = Math.max(1, Math.ceil(len / step));
    for (let s = 1; s <= n; s++) {
      let pts = all;
      const t = s / n;
      while (pts.length > 1) pts = pts.slice(1).map((p, k) => lerp(pts[k], p, t));   // de Casteljau
      out.push(pts[0]);
    }
    cur = end;
  };
  while (i < tok.length) {
    if (/[MLQC]/i.test(tok[i])) cmd = tok[i++].toUpperCase();
    if (cmd === 'M') { cur = pt(); out.push(cur); cmd = 'L'; }
    else if (cmd === 'L') curve([], pt());
    else if (cmd === 'Q') { const c = pt(); curve([c], pt()); }
    else if (cmd === 'C') { const c1 = pt(), c2 = pt(); curve([c1, c2], pt()); }
    else i++;
  }
  return out;
}

const key = (x: number, y: number) => `${x},${y}`;

/** The cells (grid units) a brush of `radius` cells covers along the points (screen px, `grid` px a cell). */
export function brushCells(points: Pt[], grid: number, radius: number): Set<string> {
  const cells = new Set<string>();
  const r = Math.ceil(radius);
  for (const [px, py] of points) {
    const gx = px / grid, gy = py / grid;
    for (let x = Math.floor(gx) - r; x <= Math.floor(gx) + r; x++) {
      for (let y = Math.floor(gy) - r; y <= Math.floor(gy) + r; y++) {
        if (Math.hypot(x + 0.5 - gx, y + 0.5 - gy) <= radius) cells.add(key(x, y));
      }
    }
  }
  return cells;
}

/** A path of grid squares for a set of cells: each row's runs merged into one rectangle. */
export function cellsPath(cells: Set<string>, grid: number): string {
  const rows = new Map<number, number[]>();
  for (const c of cells) {
    const [x, y] = c.split(',').map(Number);
    (rows.get(y) ?? rows.set(y, []).get(y)!).push(x);
  }
  let d = '';
  for (const [y, xs] of [...rows].sort((a, b) => a[0] - b[0])) {
    xs.sort((a, b) => a - b);
    for (let k = 0; k < xs.length;) {
      let e = k;
      while (e + 1 < xs.length && xs[e + 1] === xs[e] + 1) e++;
      const w = (xs[e] - xs[k] + 1) * grid;
      d += `M${xs[k] * grid} ${y * grid}h${w}v${grid}h${-w}z`;
      k = e + 1;
    }
  }
  return d;
}

/**
 * The three layers of a pixel-art tether along a smooth path `d` (screen px): `outline` (a one-cell ring round the
 * hose, 8-connected), `body` and `rim` (the body's cells with no body above them or to their left: the lit edge),
 * and `dark` (with `dark`: the cells within `dark.r` px of `dark.at`, no outline round them: tether.from_dark).
 * `width` is the line's width in screen px (without the outline): the body is about that wide, at least a cell.
 */
export function pixelTether(d: string, grid: number, width: number, dark?: { at: Pt; r: number }): { outline: string; body: string; rim: string; dark: string } {
  const radius = Math.max(0.75, width / grid / 2 + 0.25);
  const body = brushCells(samplePath(d, grid / 4), grid, radius);
  // `dark` (tether.from_dark): the cells within `r` px of its point are drawn in the outline colour alone
  const inDark = (x: number, y: number) => !!dark && Math.hypot((x + 0.5) * grid - dark.at[0], (y + 0.5) * grid - dark.at[1]) <= dark.r;
  const outline = new Set<string>(), rim = new Set<string>(), fill = new Set<string>(), shade = new Set<string>();
  for (const c of body) {
    const [x, y] = c.split(',').map(Number);
    for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) {
      const n = key(x + dx, y + dy);
      if (!body.has(n) && !inDark(x + dx, y + dy)) outline.add(n);
    }
    if (inDark(x, y)) { shade.add(c); continue; }
    (!body.has(key(x, y - 1)) || !body.has(key(x - 1, y)) ? rim : fill).add(c);
  }
  return { outline: cellsPath(outline, grid), body: cellsPath(fill, grid), rim: cellsPath(rim, grid), dark: cellsPath(shade, grid) };
}

/** The lit edge's colour: the hose's own, a third of the way to white. */
export function rimColor([r, g, b]: [number, number, number]): [number, number, number] {
  const up = (v: number) => Math.round(v + (255 - v) * 0.35);
  return [up(r), up(g), up(b)];
}
