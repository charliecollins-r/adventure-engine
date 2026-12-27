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
/** …but is never on screen for less than this, or than its words take to read (the engine's lineFloorSeconds: about
 *  2.8 words a second plus a beat; a playtester, Dec 27 2026, found quick replies gone before they could be read, and
 *  30 ms a character, the old floor, was a fast reader's pace), up to the line's unvoiced reading time. A clip cut
 *  off at once, or one that failed as it began, still leaves time to see the words. */
export const VOICED_MIN_MS = 1800;
export function voicedFloorMs(chars: number, words = Math.round(chars / 6)): number {
  return Math.min(captionReadingMs(chars), Math.max(VOICED_MIN_MS, chars * 30, (words / 2.8 + 0.6) * 1000));
}
/** A clip that never reports its end holds a caption no longer than this (the engine's own limit for a voice). */
export const CAPTION_MAX_MS = 60000;

export interface CaptionWatch {
  /** When the lines came on screen (ms, any monotonic clock) and how many characters they are. */
  shownAt: number;
  chars: number;
  /** How many words (the reading floor); unset: reckoned from the characters. */
  words?: number;
  /** When the line's clip was first heard sounding, and when it was first found silent again. */
  heardAt: number | null;
  endedAt: number | null;
}

export function watchCaption(now: number, chars: number, words?: number): CaptionWatch {
  return { shownAt: now, chars, ...(words !== undefined ? { words } : {}), heardAt: null, endedAt: null };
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
    return now >= Math.max(w.shownAt + voicedFloorMs(w.chars, w.words), w.endedAt + VOICE_TAIL_MS);
  }
  return now - w.shownAt >= captionReadingMs(w.chars);
}

/**
 * When the end card follows the game's last line (full-screen play). The card never dims the last words: an unvoiced
 * line keeps its reading time (`endReadingMs`); a voiced one, heard to its end or still sounding when the game ends,
 * gets a beat after its voice (`END_AFTER_VOICE_MS`), not its reading time on top: a death that carries the hero out
 * of the frame on her last words (over the falls, under the river) used to leave the empty room on screen for 4 s
 * (Follow the Water, polish round 6). 25 s at most, whatever the clip does.
 */
export const END_AFTER_VOICE_MS = 700;
export const END_MAX_MS = 25000;
export function endReadingMs(chars: number): number {
  return Math.min(9000, Math.max(2200, chars * 55));
}

export interface EndCardWatch {
  startedAt: number;
  chars: number;
  /** The line on screen is voiced: its clip was heard to its end already, or is the one sounding now. */
  voiced: boolean;
  endedAt: number | null;
}

export function watchEndCard(now: number, chars: number, voiced: boolean, heardAlready: boolean): EndCardWatch {
  return { startedAt: now, chars, voiced: voiced || heardAlready, endedAt: heardAlready ? now : null };
}

/** Is it time for the end card? `sounding`: the voice is playing now. Poll it every 200 ms or so. */
export function endCardDue(w: EndCardWatch, now: number, sounding: boolean): boolean {
  if (now - w.startedAt > END_MAX_MS) return true;
  if (sounding) { w.endedAt = null; return false; }
  if (w.voiced) {
    if (w.endedAt === null) w.endedAt = now;
    return now - w.endedAt >= END_AFTER_VOICE_MS;
  }
  return now - w.startedAt >= endReadingMs(w.chars);
}
