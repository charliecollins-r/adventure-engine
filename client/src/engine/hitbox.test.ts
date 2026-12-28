import { describe, it, expect } from 'vitest';
import { drawnRow, heroBodyBox, heroFigureBox, heroShadow, inBox, setHitbox } from './hitbox';
import type { CharacterConfig, CharacterPlacement } from './types';

// A diver: standing sets 58x95, a prone swim 162x98 drawn in the top half of its frame (the Marguerite's sheets).
const ch: CharacterConfig = {
  frame_width: 58, frame_height: 95, scale: 2,
  shadow: { width: 54, height: 9, offset_y: -2 },
  sprite_sets: {
    idle: { file: 'idle.png', columns: 2, rows: 3, directions: ['down', 'right', 'up'] },
    swim: {
      file: 'swim.png', columns: 6, rows: 1, frame_width: 162, frame_height: 98, directions: ['right'],
      hitbox: { x: 2, y: 3, width: 106, height: 49 },
      shadow: { width: 90, height: 8, offset_x: -26, offset_y: -40, opacity: 0.3 },
    },
    perdir: {
      file: 'p.png', columns: 1, rows: 2, frame_width: 100, frame_height: 50, directions: ['right', 'down'],
      hitbox: { right: { x: 10, y: 20, width: 40, height: 10 } },
    },
    open: { file: 'o.png', columns: 1, rows: 1, shadow: false },
  },
};
const at = (sprite_set: string, extra: Partial<CharacterPlacement> = {}): CharacterPlacement =>
  ({ x: 400, y: 600, sprite_set, facing: 'right', ...extra });

describe('hero click box per sprite set (hitbox)', () => {
  it('without a hitbox keeps the old figure: the middle 64% of the frame, feet (+4) to 95% of its height', () => {
    const b = heroBodyBox(ch, at('idle'))!;
    const w = 58 * 2, h = (95 * 2) / 0.75;
    expect(b.x).toBeCloseTo(400 - w * 0.32);
    expect(b.w).toBeCloseTo(w * 0.64);
    expect(b.y).toBeCloseTo(600 - h * 0.95);
    expect(b.y + b.h).toBeCloseTo(604);
    expect(heroFigureBox(ch, at('idle'))).toEqual({ x: 400 - w / 2, y: 600 - h, w, h });
  });

  it('a set with a hitbox puts the click box on the drawn body, not a body length below it', () => {
    const b = heroBodyBox(ch, at('swim'))!;
    // frame bottom-centre on the feet: frame x 2 → 400 + (2 - 81) * 2; frame y 3 → 600 - (98 - 3) * 2 / 0.75
    expect(b.x).toBeCloseTo(400 - 158);
    expect(b.w).toBeCloseTo(212);
    expect(b.y).toBeCloseTo(600 - (95 * 2) / 0.75);
    expect(b.y + b.h).toBeCloseTo(600 - (46 * 2) / 0.75);
    // a click just below the swimmer (where a standing figure's legs would be) is not on her
    expect(inBox(b, { x: 400, y: 560 })).toBe(false);
    expect(inBox(heroBodyBox(ch, at('idle')), { x: 400, y: 560 })).toBe(true);
    expect(inBox(b, { x: 330, y: 420 })).toBe(true);
  });

  it('mirrors the box with the frame (facing left drawn from the right row, or flip_h)', () => {
    expect(setHitbox(ch.sprite_sets.swim, 'left')).toEqual({ x: 162 - 2 - 106, y: 3, width: 106, height: 49 });
    expect(setHitbox(ch.sprite_sets.swim, 'right', true)).toEqual({ x: 54, y: 3, width: 106, height: 49 });
    expect(setHitbox(ch.sprite_sets.swim, 'left', false, undefined, false)).toEqual({ x: 2, y: 3, width: 106, height: 49 });
    const l = heroBodyBox(ch, at('swim', { facing: 'left' }))!;
    expect(l.x).toBeCloseTo(400 + (54 - 81) * 2);
  });

  it('a per-direction hitbox applies to its row only; other rows keep the default', () => {
    expect(setHitbox(ch.sprite_sets.perdir, 'right')).toEqual({ x: 10, y: 20, width: 40, height: 10 });
    expect(setHitbox(ch.sprite_sets.perdir, 'down')).toBeNull();
    // a facing the set doesn't draw shows its first row ('right'), so it takes that row's box
    expect(setHitbox(ch.sprite_sets.perdir, 'up')).toEqual({ x: 10, y: 20, width: 40, height: 10 });
  });

  it('switching set switches the box at once', () => {
    const p = at('idle');
    const before = heroBodyBox(ch, p)!;
    p.sprite_set = 'swim';
    const after = heroBodyBox(ch, p)!;
    expect(after.w).not.toBeCloseTo(before.w);
    expect(after.y + after.h).toBeLessThan(before.y + before.h - 100);
  });

  it('scales with depth and the placement scale', () => {
    const b = heroBodyBox(ch, at('swim', { scale: 0.5 }), 2)!;
    expect(b.w).toBeCloseTo(212);
  });
});

describe('hero shadow per sprite set', () => {
  it('keeps the character shadow for a set without one', () => {
    expect(heroShadow(ch, at('idle'), ch.sprite_sets.idle)).toBe(ch.shadow);
    expect(heroShadow(ch, at('idle', { shadow: { width: 10 } }), ch.sprite_sets.idle)).toEqual({ width: 10 });
  });
  it("a set's shadow wins and its offset_x mirrors with the frame; false draws none", () => {
    expect(heroShadow(ch, at('swim'), ch.sprite_sets.swim)?.offset_x).toBe(-26);
    expect(heroShadow(ch, at('swim', { facing: 'left' }), ch.sprite_sets.swim)?.offset_x).toBe(26);
    expect(heroShadow(ch, at('swim', { shadow: { width: 1 } }), ch.sprite_sets.swim)?.width).toBe(90);
    expect(heroShadow(ch, at('open'), ch.sprite_sets.open)).toBeUndefined();
  });
  it("a view's set_shadows wins over the set's own, by set name (false: none; a shape mirrors too)", () => {
    expect(heroShadow(ch, at('swim', { set_shadows: { swim: false } }), ch.sprite_sets.swim, 'swim')).toBeUndefined();
    const own = { width: 40, offset_x: -10 };
    expect(heroShadow(ch, at('swim', { set_shadows: { swim: own }, facing: 'left' }), ch.sprite_sets.swim, 'swim')?.offset_x).toBe(10);
    // another set's entry, or no name, leaves the set's own shadow
    expect(heroShadow(ch, at('swim', { set_shadows: { idle: false } }), ch.sprite_sets.swim, 'swim')?.width).toBe(90);
    expect(heroShadow(ch, at('swim', { set_shadows: { swim: false } }), ch.sprite_sets.swim)?.width).toBe(90);
    expect(heroShadow(ch, at('open', { set_shadows: { open: { width: 5 } } }), ch.sprite_sets.open, 'open')).toEqual({ width: 5 });
  });
});

describe('drawnRow', () => {
  it('draws left as the right row mirrored, wherever that row sits in the sheet', () => {
    // the Marguerite's idle set lists down first: "left" drew her front view mirrored (first-room panel round 5)
    expect(drawnRow({ file: 'i.png', columns: 2, rows: 3, directions: ['down', 'right', 'up'] }, 'left')).toEqual({ row: 1, dir: 'right', mirrored: true });
    expect(drawnRow({ file: 'w.png', columns: 6, rows: 3, directions: ['right', 'down', 'up'] }, 'left')).toEqual({ row: 0, dir: 'right', mirrored: true });
    expect(drawnRow({ file: 'r.png', columns: 1, rows: 1, directions: ['down'] }, 'left')).toEqual({ row: 0, dir: 'down', mirrored: true });
    expect(drawnRow({ file: 'a.png', columns: 1, rows: 4 }, 'left')).toEqual({ row: 1, dir: 'left', mirrored: false });
  });
});
