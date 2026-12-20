import { describe, expect, it } from 'vitest';
import { captionDue, captionReadingMs, voicedFloorMs, watchCaption, VOICE_TAIL_MS, VOICED_MIN_MS, CAPTION_MAX_MS } from './captionTime';

/** Poll every 100 ms from 0; the clip sounds from `from` to `to` (ms). Returns when the caption left. */
function leavesAt(chars: number, from?: number, to?: number): number {
  const w = watchCaption(0, chars);
  for (let t = 0; t <= 120000; t += 100) {
    const sounding = from !== undefined && to !== undefined && t >= from && t < to;
    if (captionDue(w, t, sounding)) return t;
  }
  return Infinity;
}

describe('captionTime', () => {
  it('an unvoiced line stays for its reading time: 70 ms a character, at least 4.5 s', () => {
    expect(captionReadingMs(3)).toBe(4500);
    expect(captionReadingMs(100)).toBe(7000);
    expect(leavesAt(3)).toBe(4500);
    expect(leavesAt(100)).toBe(7000);
  });

  it('a short voiced line ("Mm.", a 0.6 s clip) leaves at the floor, not after 4.5 s', () => {
    expect(leavesAt(3, 0, 600)).toBe(VOICED_MIN_MS);
  });

  it('a voiced line stays until its voice ends, then a short tail', () => {
    // 80 characters read slowly: the old timer (5.6 s) dropped the words 3 s before the voice ended
    expect(leavesAt(80, 100, 8600)).toBe(8600 + VOICE_TAIL_MS);
    // a quick read of a long line: gone a beat after the voice, well before its 14 s reading time
    expect(leavesAt(200, 0, 9000)).toBe(9000 + VOICE_TAIL_MS);
  });

  it('a clip that starts late (still loading) is waited for once it sounds', () => {
    expect(leavesAt(60, 2000, 7000)).toBe(7000 + VOICE_TAIL_MS);
  });

  it('a clip that never sounds (muted, blocked) falls back to the reading time', () => {
    expect(leavesAt(120)).toBe(captionReadingMs(120));
  });

  it('a clip cut off as it began still leaves time to see the words', () => {
    expect(voicedFloorMs(3)).toBe(VOICED_MIN_MS);
    expect(voicedFloorMs(150)).toBe(4500);
    expect(voicedFloorMs(400)).toBe(12000);
    expect(leavesAt(150, 0, 200)).toBe(4500);
  });

  it('a clip that never reports its end lets go after a minute', () => {
    expect(leavesAt(40, 0, 10 * 60000)).toBe(CAPTION_MAX_MS);
  });

  it('a voice that pauses and comes back keeps the caption', () => {
    const w = watchCaption(0, 40);
    expect(captionDue(w, 100, true)).toBe(false);
    expect(captionDue(w, 3000, false)).toBe(false);   // within the tail
    expect(captionDue(w, 3200, true)).toBe(false);    // sounding again
    expect(captionDue(w, 6000, false)).toBe(false);
    expect(captionDue(w, 6000 + VOICE_TAIL_MS, false)).toBe(true);
  });
});
