import { describe, it, expect } from 'vitest';
import { chooseSound, shouldTick, uiSoundFile, HOVER_GAP_MS, fadeOut, FADE_MS } from './uiSound';

/** A fake control: matches a selector when any of its comma-separated parts names one of `attrs`. */
const control = (...attrs: string[]) => (sel: string) => sel.split(',').some((p) => attrs.some((a) => p.trim() === `[${a}]` || p.trim().startsWith(`[${a}=`)));

describe('menu UI sounds', () => {
  it('picks the sound from what was chosen', () => {
    expect(chooseSound(control('data-door'))).toBe('open');
    expect(chooseSound(control('data-carousel-next'))).toBe('hover');
    expect(chooseSound(control('data-carousel-prev'))).toBe('hover');
    expect(chooseSound(control('data-menu-back'))).toBe('back');
    expect(chooseSound(control('data-menu-exit'))).toBe('back');
    expect(chooseSound(control('data-construction-back'))).toBe('back');
    expect(chooseSound(control('data-prompt-close'))).toBe('back');
    expect(chooseSound(control('data-play-community'))).toBe('select');
    expect(chooseSound(control())).toBe('select');
  });

  it('stays quiet for disabled controls and the splash (which plays its own)', () => {
    expect(chooseSound(control('disabled'))).toBeNull();
    expect(chooseSound(control('aria-disabled'))).toBeNull();
    expect(chooseSound(control('data-splash'))).toBeNull();
  });

  it('plays the splash harp run for every choice, the tick for a hover (owner, Dec 10 2026)', () => {
    for (const n of ['select', 'open', 'back', 'begin'] as const) expect(uiSoundFile(n)).toBe('/menu/sfx/begin.mp3');
    expect(uiSoundFile('hover')).toBe('/menu/sfx/hover.mp3');
  });

  it('rate-limits hover ticks', () => {
    const t0 = 1_000_000;
    expect(shouldTick(t0)).toBe(true);
    expect(shouldTick(t0 + 10)).toBe(false);
    expect(shouldTick(t0 + HOVER_GAP_MS - 1)).toBe(false);
    expect(shouldTick(t0 + HOVER_GAP_MS)).toBe(true);
  });
  it('fades an earlier harp run out instead of stacking it', async () => {
    const a = { volume: 0.4, paused: false, pause() { this.paused = true; } } as unknown as HTMLAudioElement;
    fadeOut(a, 20);
    await new Promise((r) => setTimeout(r, FADE_MS + 60));
    expect(a.paused).toBe(true);
  });
});
