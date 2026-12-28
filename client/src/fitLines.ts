/**
 * Shrink a block of balanced text to its widest line. `text-wrap: balance` shortens the lines but leaves the block (and
 * a `width: fit-content` box round it) as wide as the space it was given, so a short tip balanced over two lines sat in
 * a half-empty box (Follow the Water's first-room panel round 3: "Tap an item…" at 844x390). This measures the laid-out
 * lines (a Range's client rects) and sets the block's width to the widest, so its box fits the words shown.
 */
export function fitToLines(el: HTMLElement | null): void {
  if (!el || typeof document === 'undefined' || typeof document.createRange !== 'function') return;
  el.style.width = '';
  const range = document.createRange();
  range.selectNodeContents(el);
  const rects = Array.from(range.getClientRects());
  if (!rects.length) return;
  // one rect per line box (a line can come as several rects: merge those sharing a top)
  const lines = new Map<number, { l: number; r: number }>();
  for (const r of rects) {
    if (!r.width) continue;
    const k = Math.round(r.top);
    const was = lines.get(k);
    lines.set(k, was ? { l: Math.min(was.l, r.left), r: Math.max(was.r, r.right) } : { l: r.left, r: r.right });
  }
  const widest = Math.max(0, ...Array.from(lines.values(), (v) => v.r - v.l));
  const zoom = el.getBoundingClientRect().width / (el.offsetWidth || 1) || 1;   // a CSS zoom or scale above
  if (widest > 0) el.style.width = `${Math.ceil(widest / zoom) + 1}px`;
}
