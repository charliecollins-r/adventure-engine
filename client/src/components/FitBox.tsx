import { useLayoutEffect, useRef, useState, type ReactNode } from 'react';

/**
 * Fits its content into the space it is given, without scrolling: the content lays out at the box's width, and if it
 * is taller than the box it is scaled down (and laid out wider by the same factor, so it still fills the width).
 * Used by the menu pages, which never scroll: a standalone game shows one screen at a time.
 */
export function FitBox({ children, max = 1, min = 0.55 }: { children: ReactNode; max?: number; min?: number }) {
  const outer = useRef<HTMLDivElement>(null);
  const inner = useRef<HTMLDivElement>(null);
  const [fit, setFit] = useState({ s: 1, w: 0, scroll: false });

  useLayoutEffect(() => {
    const o = outer.current, i = inner.current;
    if (!o || !i) return;
    const measure = () => {
      const W = o.clientWidth, H = o.clientHeight;
      if (!W || !H) return;
      // lay out at a width, read the height, and narrow in on the scale that makes it fit (a few rounds converge)
      let s = max;
      for (let k = 0; k < 4; k++) {
        i.style.width = `${W / s}px`;
        const h = i.scrollHeight;
        const next = Math.max(min, Math.min(max, H / h));
        if (Math.abs(next - s) < 0.005) { s = next; break; }
        s = next;
      }
      i.style.width = `${W / s}px`;
      // still too tall at the smallest readable scale (a phone): let it scroll rather than cut it off
      const scroll = i.scrollHeight * s > H + 2;
      setFit((f) => (Math.abs(f.s - s) < 0.002 && f.w === W && f.scroll === scroll ? f : { s, w: W, scroll }));
    };
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(o); ro.observe(i);
    return () => ro.disconnect();
  }, [max, min]);

  return (
    <div ref={outer} data-fitbox data-fit-scale={fit.s.toFixed(2)} style={{ position: 'relative', flex: 1, minHeight: 0, minWidth: 0, overflowX: 'hidden', overflowY: fit.scroll ? 'auto' : 'hidden' }}>
      <div ref={inner} style={{ position: 'absolute', left: 0, top: 0, transform: `scale(${fit.s})`, transformOrigin: '0 0', width: fit.w ? fit.w / fit.s : '100%' }}>
        {children}
      </div>
    </div>
  );
}
