import { describe, expect, it } from 'vitest';
import { RHYTHM_DEFAULT_LINES, rhythmLines, rhythmZoom } from './RhythmWidget';

describe('rhythm widget words', () => {
  it('uses neutral defaults when the config has no lines', () => {
    const l = rhythmLines({});
    expect(l).toEqual(RHYTHM_DEFAULT_LINES);
    // no story of its own: no "she", no guard, no brood
    expect(Object.values(l).join(' ')).not.toMatch(/\b(she|her|guard|brood)\b/i);
  });
  it("takes the adventure's lines over the defaults, one by one", () => {
    const l = rhythmLines({ lines: { solved: 'The Moon hums with you.', failed: 'She hiccups and loses the tune.', call: '' } });
    expect(l.solved).toBe('The Moon hums with you.');
    expect(l.failed).toBe('She hiccups and loses the tune.');
    expect(l.call).toBe(RHYTHM_DEFAULT_LINES.call);   // an empty line keeps the default
    expect(l.your_turn).toBe(RHYTHM_DEFAULT_LINES.your_turn);
  });
});

describe('rhythm widget size', () => {
  it('grows with the stage on a 1080p full screen', () => {
    expect(rhythmZoom(2, 560, 300, 1920, 1080)).toBe(2);
  });
  it('never draws smaller than its own size when it fits', () => {
    expect(rhythmZoom(1, 560, 300, 1280, 720)).toBe(1);
    expect(rhythmZoom(0.6, 560, 300, 1280, 720)).toBe(1);
  });
  it('shrinks to fit a small window', () => {
    expect(rhythmZoom(2, 560, 300, 400, 800)).toBeCloseTo((400 - 24) / 560);
    expect(rhythmZoom(3, 560, 300, 1920, 700)).toBeCloseTo((700 - 24) / 300);
  });
});
