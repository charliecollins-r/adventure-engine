/**
 * One clock for a floating figure's bob (`sprite set.bob`). The figure and its worn things bob by a CSS animation
 * (`kq-char-bob`); a tether's end bobs by an SVG `<animate>` on its path. Each would start its own timeline when it
 * was put on the page, so the line's end drifts off the figure by up to the bob's height. Both are pinned to the
 * document's clock instead: a bob of period P is at phase (now mod P) everywhere, so the line stays clipped on.
 */

/** Seconds on the document clock (the same one CSS animations run on). */
export function bobNow(): number {
  const t = typeof document !== 'undefined' ? document.timeline?.currentTime : null;
  return (typeof t === 'number' ? t : performance.now()) / 1000;
}

/** Pin every running `kq-char-bob` animation to the document clock's zero. */
export function lockCssBobs(): void {
  if (typeof document === 'undefined' || !document.getAnimations) return;
  for (const a of document.getAnimations()) {
    if ((a as CSSAnimation).animationName === 'kq-char-bob' && a.startTime !== 0) a.startTime = 0;
  }
}

/** Put an SVG's animation clock at the same phase as the CSS bobs of this period (resampling it now). */
export function lockSvgBob(svg: SVGSVGElement | null, period: number): void {
  if (!svg || !(period > 0) || typeof svg.setCurrentTime !== 'function') return;
  // set every render: it also makes the animation take the line's new end (`values`) on this frame, not the next
  svg.setCurrentTime(bobNow() % period);
}
