/** The full-screen status chip's type size (the day, the time and what's next: often the clearest foothold in the
 *  room): 13 px on a 960-wide stage, growing with the picture to about 15 at 1920x1080, never past 18 (first-impression
 *  panel, Dec 27 2026: a fixed 13 px read about 11 px tall at 1080p). Growing from the 960 stage on, 2 px a stage width,
 *  so a laptop's 1366x768 gets 14 (Blackmarsh's first-room panel: its day line read very small there at 13). */
export function statusPx(stageScale: number): number {
  const s = stageScale || 1;
  return Math.max(13, Math.min(18, Math.round(13 + 2 * (s - 1))));
}
