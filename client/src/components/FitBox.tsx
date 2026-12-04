import { useLayoutEffect, useRef, useState, type ReactNode } from 'react';

/**
 * Fits its content into the space it is given, without scrolling: the content lays out at the box's width, and if it
 * is taller than the box it is scaled down (and laid out wider by the same factor, so it still fills the width).
 * Used by the menu pages, which never scroll: a standalone game shows one screen at a time.
 */
export function FitBox({ children, max = 1, min = 0.55 }: { children: ReactNode; max?: number; min?: number }) {
  const outer = useRef<HTMLDivElement>(null);
  const inner = useRef<HTMLDivElement>(null);
  const [fit, setFit] = useState({ s: 1, w: 0, h: 0, scroll: false });

  useLayoutEffect(() => {
    const o = outer.current, i = inner.current;
    if (!o || !i) return;
    const measure = () => {
      const W = o.clientWidth, H = o.clientHeight;
      if (!W || !H) return;
      // the largest scale whose layout still fits the height: the content is laid out at width W/s, so its height
      // changes with s (narrower is taller); bisect, since a few fixed-point rounds can stop short and leave a gap
      // measure the content's own height, not the stretch below (put back after)
      const keep = i.style.minHeight;
      i.style.minHeight = '0px';
      const fits = (k: number) => { i.style.width = `${W / k}px`; return i.scrollHeight * k <= H; };
      let s = max;
      if (!fits(max)) {
        let lo = min, hi = max;
        for (let k = 0; k < 14; k++) { const mid = (lo + hi) / 2; if (fits(mid)) lo = mid; else hi = mid; }
        s = lo;
      }
      i.style.width = `${W / s}px`;
      // still too tall at the smallest readable scale (a phone): let it scroll rather than cut it off
      const scroll = i.scrollHeight * s > H + 2;
      i.style.minHeight = keep;
      setFit((f) => (Math.abs(f.s - s) < 0.002 && f.w === W && f.h === H && f.scroll === scroll ? f : { s, w: W, h: H, scroll }));
    };
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(o); ro.observe(i);
    return () => ro.disconnect();
  }, [max, min]);

  return (
    // when it fits, nothing is clipped: a hovered card's lift, ring and glow may reach past the edge (clipping them
    // cut the cards' top border off on hover); when it scrolls (a phone), the scroll box clips as it must
    <div ref={outer} data-fitbox data-fit-scale={fit.s.toFixed(2)} style={{ position: 'relative', flex: 1, minHeight: 0, minWidth: 0, ...(fit.scroll ? { overflowX: 'hidden', overflowY: 'auto' } : { overflow: 'visible' }) }}>
      <div ref={inner} style={{ position: 'absolute', left: 0, top: 0, transform: `scale(${fit.s})`, transformOrigin: '0 0', width: fit.w ? fit.w / fit.s : '100%',
        // whatever height the scale leaves over (text wraps in steps) goes to the content: a child with height 100% fills it
        minHeight: fit.h && !fit.scroll ? fit.h / fit.s : undefined, display: 'flex', flexDirection: 'column' }}>
        {children}
      </div>
    </div>
  );
}
