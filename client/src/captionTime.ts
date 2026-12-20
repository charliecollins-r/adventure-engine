/**
 * How long a caption stays on screen (full-screen play, where lines are subtitles that leave on their own).
 *
 * A voiced line lives as long as its voice: it stays while the clip sounds and leaves a short beat after it ends
 * (a grunt doesn't hold its box for seconds, a slow read never loses its words). An unvoiced line, or one whose
 * clip never sounds (muted, blocked, still loading), stays for its reading time. Pure, so it can be tested: the
 * player polls `captionDue` with whether the line's own clip is sounding now.
 */

/** An unvoiced caption: 70 ms a character, at least 4.5 s. */
export function captionReadingMs(chars: number): number {
  return Math.max(4500, chars * 70);
}

/** A voiced caption leaves this long after its clip ends… */
export const VOICE_TAIL_MS = 500;
/** …but is never on screen for less than this, or than 30 ms a character (nobody reads a clip faster than that:
 *  a clip cut off at once, or one that failed as it began, still leaves time to see the words), up to the line's
 *  reading time. */
export const VOICED_MIN_MS = 1800;
export function voicedFloorMs(chars: number): number {
  return Math.min(captionReadingMs(chars), Math.max(VOICED_MIN_MS, chars * 30));
}
/** A clip that never reports its end holds a caption no longer than this (the engine's own limit for a voice). */
export const CAPTION_MAX_MS = 60000;

export interface CaptionWatch {
  /** When the lines came on screen (ms, any monotonic clock) and how many characters they are. */
  shownAt: number;
  chars: number;
  /** When the line's clip was first heard sounding, and when it was first found silent again. */
  heardAt: number | null;
  endedAt: number | null;
}

export function watchCaption(now: number, chars: number): CaptionWatch {
  return { shownAt: now, chars, heardAt: null, endedAt: null };
}

/**
 * Is it time for the caption to leave? `sounding`: the line's own voice clip is playing right now. Call it every
 * 100 ms or so; it notes on the watch when the clip was first heard and when it stopped.
 */
export function captionDue(w: CaptionWatch, now: number, sounding: boolean): boolean {
  if (sounding) {
    if (w.heardAt === null) w.heardAt = now;
    w.endedAt = null;
    return now - w.shownAt >= CAPTION_MAX_MS;
  }
  if (w.heardAt !== null) {
    if (w.endedAt === null) w.endedAt = now;
    return now >= Math.max(w.shownAt + voicedFloorMs(w.chars), w.endedAt + VOICE_TAIL_MS);
  }
  return now - w.shownAt >= captionReadingMs(w.chars);
}
