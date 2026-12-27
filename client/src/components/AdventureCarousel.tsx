import { Children, useCallback, useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react';

/**
 * The Play page's adventures in one row: three cards in full view and the next one faded at the right edge, turning
 * on their own every few seconds (owner, Dec 16 2026). It stops while the pointer or focus is on it, the page is
 * hidden or the player prefers reduced motion; the arrows, the dots, a click on the faded card and the arrow keys
 * turn it by hand. Every card is the same AdventureCard; only the three in view take clicks and focus.
 *
 * Three cards or fewer, and narrow screens (the page's own scroll-snap row), get the plain row: the children are
 * laid straight into the grid (display: contents).
 */
const VISIBLE = 3;
/** How much of the next card shows at the right edge, as a share of a card's width. */
const PEEK = 0.42;
const TURN_MS = 650;
const AUTO_MS = 6500;
/** A queued turn (clicked while one was sliding): quicker, so fast clicking keeps up. */
const FAST_MS = 240;
const NARROW = '(max-width: 760px), (max-height: 520px)';

const mod = (a: number, n: number) => ((a % n) + n) % n;

function useMedia(query: string): boolean {
  const [on, setOn] = useState(() => typeof window !== 'undefined' && !!window.matchMedia?.(query).matches);
  useEffect(() => {
    const m = window.matchMedia?.(query);
    if (!m) return;
    const change = () => setOn(m.matches);
    change();
    m.addEventListener('change', change);
    return () => m.removeEventListener('change', change);
  }, [query]);
  return on;
}

/** A card wrapping round the ring: off the left edge on its way out ('out'), or placed without a slide ('jump'). */
type Wrap = { i: number; stage: 'out' | 'jump'; at: number };

export function AdventureCarousel({ children, show }: {
  children: ReactNode;
  /** a card that must be in view (the lobby's pick): its index among the children */
  show?: number;
}) {
  const items = Children.toArray(children);
  const n = items.length;
  const narrow = useMedia(NARROW);
  const still = useMedia('(prefers-reduced-motion: reduce)');
  const [index, setIndex] = useState(0);
  const [wrap, setWrap] = useState<Wrap | null>(null);
  const [held, setHeld] = useState(false);
  const busy = useRef(false);
  const timers = useRef<number[]>([]);
  const later = (fn: () => void, ms: number) => { timers.current.push(window.setTimeout(fn, ms)); };
  useEffect(() => () => timers.current.forEach(clearTimeout), []);

  const turning = n > VISIBLE && !narrow;

  // A click while a turn is still sliding is never dropped (owner, Dec 19 2026: "cycle through those on click as fast
  // as I want"): it is queued, and queued turns run back to back at FAST_MS, so five quick clicks are five turns.
  const indexRef = useRef(0);
  indexRef.current = index;
  const pending = useRef(0);
  const [turnMs, setTurnMs] = useState(TURN_MS);
  const runRef = useRef<(dir: 1 | -1, ms: number) => void>(() => {});
  const done = () => {
    busy.current = false;
    const p = pending.current;
    if (p === 0) { setTurnMs(TURN_MS); return; }
    const d = p > 0 ? 1 : -1;
    pending.current = p - d;
    runRef.current(d, FAST_MS);
  };
  runRef.current = (dir, ms) => {
    busy.current = true;
    setTurnMs(ms);
    const at = indexRef.current;
    if (dir === 1) {
      // the first card leaves to the left, then comes back in faded at the right edge
      const leaving = mod(at, n);
      setWrap({ i: leaving, stage: 'out', at: 0 });
      indexRef.current = at + 1;
      setIndex(at + 1);
      later(() => {
        setWrap({ i: leaving, stage: 'jump', at: n - 1 });
        requestAnimationFrame(() => requestAnimationFrame(() => { setWrap(null); done(); }));
      }, ms);
    } else {
      // the card at the far right appears just off the left edge, then slides in first
      const coming = mod(at - 1, n);
      setWrap({ i: coming, stage: 'jump', at: -1 });
      requestAnimationFrame(() => requestAnimationFrame(() => {
        indexRef.current = at - 1;
        setIndex(at - 1);
        setWrap(null);
        later(done, ms);
      }));
    }
  };

  const step = useCallback((dir: 1 | -1) => {
    if (!turning) return;
    if (still) {
      // reduced motion: the cards change places at once, no slide
      setIndex((x) => x + dir);
      return;
    }
    if (busy.current) {
      // queue it; a change of direction cancels a queued turn the other way
      pending.current = Math.max(-n, Math.min(n, pending.current + dir));
      return;
    }
    runRef.current(dir, TURN_MS);
  }, [turning, still, n]);

  // turn on its own, unless held (pointer or focus on it), hidden or reduced motion
  useEffect(() => {
    if (!turning || still || held) return;
    // in a lobby it never turns the pick out of view on its own (only a hand on the arrows does)
    const keepsPick = show == null || show < 0 || mod(show - (index + 1), n) < VISIBLE;
    if (!keepsPick) return;
    const id = window.setInterval(() => { if (!document.hidden) step(1); }, AUTO_MS);
    return () => clearInterval(id);
  }, [turning, still, held, step, show, index, n]);

  // the lobby's pick comes into view when it changes (a guest sees the host's new pick). Only then: the row must still
  // turn past it by hand, or a host could never reach a card more than a page from the pick to choose it.
  const shown = useRef<number | undefined>(undefined);
  useEffect(() => {
    if (!turning || show == null || show < 0 || shown.current === show) return;
    shown.current = show;
    if (mod(show - index, n) >= VISIBLE) setIndex(show);
  }, [show, turning, index, n]);

  if (!turning) return <div data-adventure-carousel="row" style={{ display: 'contents' }}>{items}</div>;

  const first = mod(index, n);
  return (
    <div data-adventure-carousel className="ae-carousel" role="region" aria-roledescription="carousel" aria-label="Adventures"
      onPointerEnter={() => setHeld(true)} onPointerLeave={() => setHeld(false)}
      onFocus={() => setHeld(true)} onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node)) setHeld(false); }}
      onKeyDown={(e) => {
        if ((e.target as HTMLElement).closest('input, textarea')) return;
        if (e.key === 'ArrowRight') { e.preventDefault(); step(1); }
        if (e.key === 'ArrowLeft') { e.preventDefault(); step(-1); }
      }}
      style={{ ['--peek' as string]: PEEK, ['--turn' as string]: `${turnMs}ms` } as CSSProperties}>
      <div className="ae-carousel-view">
        {items.map((child, i) => {
          let slot = mod(i - index, n);
          let fade = slot >= VISIBLE;
          let animate = true;
          if (wrap?.i === i) {
            if (wrap.stage === 'out') { slot = -1; fade = true; }
            else { slot = wrap.at; fade = true; animate = false; }
          }
          const inView = slot >= 0 && slot < VISIBLE;
          const peek = slot === VISIBLE;
          return (
            <div key={(child as { key?: string }).key ?? i} data-carousel-slot={slot} className="ae-carousel-slot"
              inert={!inView} aria-hidden={!inView}
              onClick={peek ? () => step(1) : undefined}
              style={{
                ['--slot' as string]: slot,
                opacity: wrap?.i === i ? 0 : peek ? 0.5 : inView ? 1 : 0,
                transition: animate ? undefined : 'none',
                cursor: peek ? 'pointer' : undefined,
                pointerEvents: inView || peek ? undefined : 'none',
                zIndex: fade ? 0 : 1,
              } as CSSProperties}>
              {child}
            </div>
          );
        })}
      </div>
      {/* no ‹ on the first page (first-room panel, Dec 27 2026): the row starts there; › and the arrow keys still turn
          it, and ‹ comes back once it has turned. Both arrows hide while a card's About is open (the CSS's :has
          rule in AdventureLoader.tsx): at 1920 the ‹ sat over the open About's difficulty */}
      {first !== 0 && <button type="button" data-carousel-prev className="ae-carousel-arrow ae-carousel-prev" aria-label="Previous adventures" onClick={() => step(-1)}><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round"><path d="M14.5 5.5 8 12l6.5 6.5" /></svg></button>}
      <button type="button" data-carousel-next className="ae-carousel-arrow ae-carousel-next" aria-label="More adventures" onClick={() => step(1)}><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round"><path d="M9.5 5.5 16 12l-6.5 6.5" /></svg></button>
      <div className="ae-carousel-dots" aria-hidden="true">
        {items.map((_, i) => <i key={i} data-on={mod(i - first, n) < VISIBLE ? '' : undefined} />)}
      </div>
    </div>
  );
}
