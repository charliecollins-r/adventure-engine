import { describe, expect, it } from 'vitest';
import { captionDue, captionReadingMs, voicedFloorMs, watchCaption, VOICE_TAIL_MS, VOICED_MIN_MS, CAPTION_MAX_MS, endCardDue, endReadingMs, watchEndCard, END_AFTER_VOICE_MS } from './captionTime';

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
    // a quick read of a long line: not gone a beat after the voice, but once its words could be read (about 33 words
    // at 2.8 a second plus a beat: 12.4 s), still before its 14 s unvoiced reading time
    expect(leavesAt(200, 0, 9000)).toBe(12400);
  });

  it('a quick voice never takes its words away before they can be read (a playtester, Dec 27 2026)', () => {
    // 20 words said in 4 s: the old floor (30 ms a character) let them go at 4.5 s; now 20 / 2.8 + 0.6 = 7.74 s
    const w = watchCaption(0, 150, 20);
    let at = 0;
    for (let t = 0; t <= 20000; t += 100) if (captionDue(w, t, t < 4000)) { at = t; break; }
    expect(at).toBe(7800);
    expect(voicedFloorMs(150, 20)).toBeCloseTo(7742.9, 0);
  });

  it('a clip that starts late (still loading) is waited for once it sounds', () => {
    expect(leavesAt(60, 2000, 7000)).toBe(7000 + VOICE_TAIL_MS);
  });

  it('a clip that never sounds (muted, blocked) falls back to the reading time', () => {
    expect(leavesAt(120)).toBe(captionReadingMs(120));
  });

  it('a clip cut off as it began still leaves time to see the words', () => {
    expect(voicedFloorMs(3)).toBe(VOICED_MIN_MS);
    expect(voicedFloorMs(150, 25)).toBeCloseTo(9528.6, 0);        // 25 words at 2.8 a second, plus a beat
    expect(voicedFloorMs(150, 10)).toBe(4500);                     // few long words: 30 ms a character
    expect(voicedFloorMs(30, 40)).toBe(captionReadingMs(30));      // never past the unvoiced reading time
    expect(leavesAt(150, 0, 200)).toBe(9600);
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

describe('end card timing', () => {
  /** Poll every 100 ms; the voice sounds until `to` (ms). Returns when the card comes. */
  const cardAt = (chars: number, voiced: boolean, heard: boolean, to = 0) => {
    const w = watchEndCard(0, chars, voiced, heard);
    for (let t = 0; t <= 60000; t += 100) if (endCardDue(w, t, t < to)) return t;
    return Infinity;
  };
  it('an unvoiced last line keeps its reading time', () => {
    expect(cardAt(10, false, false)).toBe(2200);
    expect(cardAt(100, false, false)).toBe(5500);
    expect(endReadingMs(1000)).toBe(9000);
  });
  it('a voiced line heard to its end: the card a beat later', () => {
    expect(cardAt(100, false, true)).toBe(END_AFTER_VOICE_MS);
  });
  it('a voiced line still sounding: a beat after its voice, not its reading time on top (falls, polish round 6)', () => {
    expect(cardAt(100, true, false, 600)).toBe(600 + END_AFTER_VOICE_MS);
    expect(cardAt(100, true, false, 8000)).toBe(8000 + END_AFTER_VOICE_MS);
  });
  it('never longer than 25 s', () => {
    expect(cardAt(100, true, false, 50000)).toBe(25100);
  });
});
