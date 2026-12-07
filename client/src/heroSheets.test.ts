import { describe, it, expect } from 'vitest';
import { keptSheets } from './heroSheets';
import type { CharacterConfig } from './engine/types';

const config = {
  frame_width: 100, frame_height: 200, scale: 0.5,
  sprite_sets: {
    idle: { file: 'idle.png', columns: 4, rows: 4 },
    talk: { file: 'talk.png', columns: 3, rows: 1, frame_width: 80, frame_height: 120, scale: 2 },
  },
} as unknown as CharacterConfig;

describe('kept hero sheets', () => {
  it('keeps every sheet of his, at the size he is drawn', () => {
    const k = keptSheets(config, 1);
    expect(k.map((s) => s.name)).toEqual(['idle', 'talk']);
    expect(k[0]).toEqual({ name: 'idle', file: 'idle.png', size: '200px 400px', pos: '-25px -50px', pixelated: false });
    expect(k[1]).toEqual({ name: 'talk', file: 'talk.png', size: '480px 240px', pos: '-80px -120px', pixelated: true });
  });

  it('follows the placement and depth scale', () => {
    expect(keptSheets(config, 2)[0].size).toBe('400px 800px');
  });
});
