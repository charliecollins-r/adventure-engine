import type { CharacterConfig } from './engine/types';

/** One of the hero's sheets kept painted while a pose stands in for him: its file and the CSS background size and
 *  position that draw it at the size he is drawn (so the browser keeps the decode he will need). */
export interface KeptSheet { name: string; file: string; size: string; pos: string; pixelated: boolean }

/**
 * While a pose stands in for the hero (hiding, a bunk pose), GameView doesn't mount him, and a sheet the page hasn't
 * painted for a while can come back undecoded: the first frame after the pose then showed no one (Blackmarsh's opening,
 * Dec 7 2026). So every sheet of his is painted as one see-through pixel at his feet, at the size he is drawn:
 * `scale` is the placement's own scale times the room's depth scale where he stands.
 */
export function keptSheets(config: CharacterConfig, scale: number): KeptSheet[] {
  return Object.entries(config.sprite_sets).map(([name, set]) => {
    const sc = (set.scale ?? config.scale ?? 1) * scale;
    const fw = set.frame_width ?? config.frame_width, fh = set.frame_height ?? config.frame_height;
    return {
      name, file: set.file,
      size: `${set.columns * fw * sc}px ${set.rows * fh * sc}px`,
      pos: `${-fw * sc / 2}px ${-fh * sc / 2}px`,
      pixelated: sc >= 1,
    };
  });
}
