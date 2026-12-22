import { useEffect, useRef } from 'react';

/**
 * The dither wipe (Lantern Glass, borrowed from the Pixel Atelier pitch, Dec 22 2026): an ordered Bayer 8x8 dither on
 * a 480x270 grid (the house style's game grid), swept on a slight diagonal, used only as a game starts from the menu
 * and as it comes back to the menu. "cover" fills the screen with it (over the screen being left), "reveal" clears it
 * (off the screen arriving). App.tsx runs the two halves; prefers-reduced-motion makes it a cut (App never mounts it).
 *
 * Cosmetic only: it never holds anything back in co-op. A lobby game starts with no wipe at all (CoopWaiting's start
 * gate is the shared moment), and a co-op game leaving gets only the reveal over the lobby, after it has already left.
 */
export const WIPE_W = 480;
export const WIPE_H = 270;
/** Each half's length: the whole wipe is about 0.6 s. */
export const WIPE_HALF_MS = 300;
const INK = [11, 8, 6];

/** The Bayer 8x8 threshold matrix (0-63). */
export const BAYER8 = [
  0, 32, 8, 40, 2, 34, 10, 42, 48, 16, 56, 24, 50, 18, 58, 26, 12, 44, 4, 36, 14, 46, 6, 38, 60, 28, 52, 20, 62, 30, 54, 22,
  3, 35, 11, 43, 1, 33, 9, 41, 51, 19, 59, 27, 49, 17, 57, 25, 15, 47, 7, 39, 13, 45, 5, 37, 63, 31, 55, 23, 61, 29, 53, 21,
];

/** Whether the cell (x, y) of the 480x270 grid is covered at coverage p (0..1): the dither plus a diagonal sweep, so
 *  p = 0 is clear and p = 1 is fully covered. */
export function covered(x: number, y: number, p: number): boolean {
  if (p <= 0) return false;
  if (p >= 1) return true;
  const sweep = (x / WIPE_W) * 0.7 + (y / WIPE_H) * 0.3;
  const th = (BAYER8[(y & 7) * 8 + (x & 7)] + 0.5) / 64;
  return th < p * 1.7 - sweep * 0.7;
}

export function DitherWipe({ phase, onDone }: { phase: 'cover' | 'reveal'; onDone?: () => void }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const doneRef = useRef(onDone);
  doneRef.current = onDone;
  useEffect(() => {
    const c = ref.current;
    const ctx = c?.getContext('2d');
    if (!c || !ctx) return;
    c.width = WIPE_W; c.height = WIPE_H;
    const img = ctx.createImageData(WIPE_W, WIPE_H);
    const d = img.data;
    const draw = (p: number) => {
      for (let y = 0, i = 0; y < WIPE_H; y++) {
        for (let x = 0; x < WIPE_W; x++, i += 4) {
          d[i] = INK[0]; d[i + 1] = INK[1]; d[i + 2] = INK[2];
          d[i + 3] = covered(x, y, p) ? 255 : 0;
        }
      }
      ctx.putImageData(img, 0, 0);
    };
    const t0 = performance.now();
    let raf = 0, finished = false;
    const finish = () => { if (!finished) { finished = true; doneRef.current?.(); } };
    const tick = (now: number) => {
      const k = Math.min(1, (now - t0) / WIPE_HALF_MS);
      draw(phase === 'cover' ? k : 1 - k);
      if (k < 1) raf = requestAnimationFrame(tick);
      else finish();
    };
    draw(phase === 'cover' ? 0 : 1);
    raf = requestAnimationFrame(tick);
    // a hidden tab gets no frames: finish on a timer so a game never waits on the wipe
    const safety = window.setTimeout(() => { cancelAnimationFrame(raf); draw(phase === 'cover' ? 1 : 0); finish(); }, WIPE_HALF_MS + 400);
    return () => { cancelAnimationFrame(raf); clearTimeout(safety); };
  }, [phase]);
  // the cover half takes clicks (nothing lands on the screen being left); the reveal half lets them through
  return (
    <canvas ref={ref} data-dither-wipe={phase} aria-hidden="true"
      style={{ position: 'fixed', inset: 0, width: '100vw', height: '100vh', zIndex: 2147483000, imageRendering: 'pixelated', pointerEvents: phase === 'cover' ? 'auto' : 'none', objectFit: 'cover' }} />
  );
}
