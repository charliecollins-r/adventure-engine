import { describe, expect, it } from 'vitest';
import { AdventureEngine } from './AdventureEngine';
import { PARTICLE_DEFAULTS, ParticleSystem, brightPoints, fillRuns, inPolygon, regionPolygon, resolveEmitter, resolveEmitters } from './particles';
import type { ParticleEmitter, Adventure } from './types';

/** view.particles: emitter parsing and defaults, `when` gating, region bounds, determinism, reduced motion. */

const run = (sys: ParticleSystem, seconds: number, active?: boolean[], dt = 1 / 60) => {
  for (let t = 0; t < seconds; t += dt) sys.step(dt, active);
};

describe('resolveEmitter', () => {
  it('fills every default for a kind', () => {
    const e = resolveEmitter({ kind: 'shooting_star' }, 7)!;
    expect(e.every).toEqual(PARTICLE_DEFAULTS.shooting_star.every);
    expect(e.speed).toBe(PARTICLE_DEFAULTS.shooting_star.speed);
    expect(e.layer).toBe('back');
    expect(e.first).toBeNull();
    expect(e.seed).toBe(7);
    expect(e.bbox).toEqual({ x: 0, y: 0, width: 960, height: 720 });
  });
  it('rejects an unknown kind', () => {
    expect(resolveEmitter({ kind: 'confetti' } as unknown as ParticleEmitter, 1)).toBeNull();
  });
  it('reads a number size as [n, n], orders a reversed range and clamps opacity and count', () => {
    const e = resolveEmitter({ kind: 'drift', size: 3, period: [9, 4], opacity: 2, count: 9999, layer: 'front' }, 1)!;
    expect(e.size).toEqual([3, 3]);
    expect(e.period).toEqual([4, 9]);
    expect(e.opacity).toBe(1);
    expect(e.count).toBe(200);
    expect(e.layer).toBe('front');
  });
  it('anchor "bright" only for twinkle and flash', () => {
    expect(resolveEmitter({ kind: 'twinkle', anchor: 'bright' }, 1)!.anchor).toBe('bright');
    expect(resolveEmitter({ kind: 'drift', anchor: 'bright' }, 1)!.anchor).toBeNull();
  });
  it('clamps a region to the picture and falls back to the whole picture when malformed', () => {
    expect(regionPolygon({ x: 900, y: -20, width: 200, height: 100 })).toEqual([[900, 0], [960, 0], [960, 80], [900, 80]]);
    expect(regionPolygon([[0, 0], [10, 10]])).toHaveLength(4);
    expect(regionPolygon(undefined)).toEqual([[0, 0], [960, 0], [960, 720], [0, 720]]);
  });
  it('seeds each emitter of a view differently, and the same way every time', () => {
    const a = resolveEmitters('sky', [{ kind: 'twinkle' }, { kind: 'twinkle' }]);
    const b = resolveEmitters('sky', [{ kind: 'twinkle' }, { kind: 'twinkle' }]);
    expect(a[0]!.seed).not.toBe(a[1]!.seed);
    expect(a.map((e) => e!.seed)).toEqual(b.map((e) => e!.seed));
  });
});

describe('ParticleSystem', () => {
  const box = { x: 100, y: 50, width: 300, height: 150 };
  it('keeps twinkles and drift inside their region', () => {
    const sys = new ParticleSystem(resolveEmitters('v', [{ kind: 'twinkle', region: box, count: 30 }, { kind: 'drift', region: box, speed: 0 }]));
    run(sys, 20);
    const ps = sys.particles('back');
    expect(ps.length).toBeGreaterThan(20);
    for (const p of ps) {
      expect(p.x).toBeGreaterThanOrEqual(100 - 6); expect(p.x).toBeLessThanOrEqual(400 + 6);   // drift sways a little
      expect(p.y).toBeGreaterThanOrEqual(50); expect(p.y).toBeLessThanOrEqual(200);
    }
  });
  it('a drift emitter with shape "puff" marks its particles as puffs; the default is a dot', () => {
    const sys = new ParticleSystem(resolveEmitters('v', [{ kind: 'drift', region: box, shape: 'puff', count: 10 }, { kind: 'drift', region: box, count: 10, layer: 'front' }]));
    run(sys, 5);
    expect(sys.particles('back').length).toBeGreaterThan(0);
    expect(sys.particles('back').every((p) => p.puff)).toBe(true);
    expect(sys.particles('front').some((p) => p.puff)).toBe(false);
  });
  it('a solid drift is drawn at its full opacity or not at all, never half faded; only drift takes it', () => {
    const sys = new ParticleSystem(resolveEmitters('v', [{ kind: 'drift', region: box, shape: 'puff', solid: true, opacity: 1, count: 30, period: [0.5, 0.9] },
      { kind: 'drift', region: box, opacity: 1, count: 30, period: [0.5, 0.9], layer: 'front' }]));
    let solids = 0, faded = 0;
    for (let i = 0; i < 120; i++) {
      sys.step(1 / 60);
      for (const p of sys.particles('back')) { solids++; expect(p.alpha).toBe(1); expect(p.solid).toBe(true); }
      for (const p of sys.particles('front')) { if (p.alpha < 0.99) faded++; expect(p.solid).toBeUndefined(); }
    }
    expect(solids).toBeGreaterThan(100);
    expect(faded).toBeGreaterThan(0);
    expect(resolveEmitter({ kind: 'sparks', solid: true }, 1)!.solid).toBe(false);
  });
  it('a shooting star starts and ends inside a polygon region, head and tail', () => {
    const tri: [number, number][] = [[0, 0], [600, 0], [0, 400]];
    const sys = new ParticleSystem(resolveEmitters('v', [{ kind: 'shooting_star', region: tri, every: [0.5, 0.5], first: 0, length: 60 }]));
    let seen = 0;
    for (let i = 0; i < 600; i++) {
      sys.step(1 / 60);
      for (const p of sys.particles()) {
        seen++;
        expect(inPolygon(tri, p.x, p.y)).toBe(true);
        expect(inPolygon(tri, p.tx!, p.ty!) || (p.tx === p.x && p.ty === p.y)).toBe(true);
      }
    }
    expect(seen).toBeGreaterThan(50);
  });
  it('the first shooting star comes at `first`, then one every [min, max]', () => {
    const sys = new ParticleSystem(resolveEmitters('v', [{ kind: 'shooting_star', first: 3, every: [20, 30] }]));
    run(sys, 2.9);
    expect(sys.particles()).toHaveLength(0);
    run(sys, 0.3);
    expect(sys.particles()).toHaveLength(1);
    run(sys, 5);
    expect(sys.particles()).toHaveLength(0);
  });
  it('an emitter whose `when` fails shows nothing, and starts afresh (from `first`) once it holds', () => {
    const sys = new ParticleSystem(resolveEmitters('v', [{ kind: 'shooting_star', first: 1 }, { kind: 'twinkle', count: 5 }]));
    run(sys, 3, [false, false]);
    expect(sys.particles()).toHaveLength(0);
    run(sys, 0.5, [true, true]);
    expect(sys.particles().filter((p) => p.kind === 'twinkle')).toHaveLength(5);
    expect(sys.particles().filter((p) => p.kind === 'shooting_star')).toHaveLength(0);
    run(sys, 0.6, [true, true]);
    expect(sys.particles().filter((p) => p.kind === 'shooting_star')).toHaveLength(1);
  });
  it('splits particles by layer', () => {
    const sys = new ParticleSystem(resolveEmitters('v', [{ kind: 'twinkle', count: 3 }, { kind: 'twinkle', count: 4, layer: 'front' }]));
    sys.step(0.1);
    expect(sys.particles('back')).toHaveLength(3);
    expect(sys.particles('front')).toHaveLength(4);
  });
  it('is deterministic: the same emitters and steps give the same particles', () => {
    const mk = () => new ParticleSystem(resolveEmitters('space', [{ kind: 'drift', count: 6 }, { kind: 'shooting_star', first: 0.5 }, { kind: 'sparks', first: 0 }]));
    const a = mk(), b = mk();
    run(a, 4); run(b, 4);
    expect(a.particles()).toEqual(b.particles());
  });
  it('clamps a long frame (a hidden tab coming back)', () => {
    const sys = new ParticleSystem(resolveEmitters('v', [{ kind: 'twinkle' }]));
    sys.step(30);
    expect(sys.time).toBeCloseTo(0.25);
  });
  it('reduced motion: no shooting stars or sparks; half the twinkles and motes, held still', () => {
    const sys = new ParticleSystem(resolveEmitters('v', [{ kind: 'shooting_star', first: 0 }, { kind: 'sparks', first: 0 },
      { kind: 'twinkle', count: 10 }, { kind: 'drift', count: 8, speed: 50 }]), { reducedMotion: true });
    expect(sys.animates).toBe(false);
    sys.step(0.05);
    const before = sys.particles();
    run(sys, 3);
    const after = sys.particles();
    expect(after.filter((p) => p.kind === 'shooting_star' || p.kind === 'sparks')).toHaveLength(0);
    expect(after.filter((p) => p.kind === 'twinkle')).toHaveLength(5);
    expect(after).toEqual(before);
  });
  it('sparks fall under gravity and fade out', () => {
    const sys = new ParticleSystem(resolveEmitters('v', [{ kind: 'sparks', first: 0, every: [50, 50], count: 5, angle: 0, spread: 0, speed: 100, period: [1, 1] }]));
    sys.step(0.01);
    sys.step(0.01);
    const y0 = sys.particles()[0].y;
    run(sys, 0.5);
    const p = sys.particles()[0];
    expect(p.y).toBeGreaterThan(y0);
    expect(p.alpha).toBeLessThan(0.95 * 0.6);
    run(sys, 1);
    expect(sys.particles()).toHaveLength(0);
  });
  it('a flash flickers up and dies away', () => {
    const sys = new ParticleSystem(resolveEmitters('v', [{ kind: 'flash', first: 0, every: [60, 60], period: [1, 1] }]));
    const alphas: number[] = [];
    for (let i = 0; i < 70; i++) { sys.step(1 / 60); alphas.push(sys.particles()[0]?.alpha ?? 0); }
    expect(Math.max(...alphas)).toBeGreaterThan(0.15);
    run(sys, 1);
    expect(sys.particles()).toHaveLength(0);
  });
  it('flash shape "fill" lights its whole region (drift and others keep their shape)', () => {
    const region = { x: 100, y: 0, width: 200, height: 400 };
    expect(resolveEmitter({ kind: 'flash', shape: 'fill', region }, 1)!.shape).toBe('fill');
    expect(resolveEmitter({ kind: 'drift', shape: 'fill' }, 1)!.shape).toBe('dot');
    expect(resolveEmitter({ kind: 'flash', shape: 'puff' }, 1)!.shape).toBe('dot');
    const sys = new ParticleSystem(resolveEmitters('v', [{ kind: 'flash', shape: 'fill', region, size: 20, first: 0, every: [60, 60], period: [1, 1] }]));
    let seen: ReturnType<ParticleSystem['particles']>[number] | undefined;
    for (let i = 0; i < 30 && !seen; i++) { sys.step(1 / 60); seen = sys.particles()[0]; }
    expect(seen?.fill).toHaveLength(4);
    expect(new ParticleSystem(resolveEmitters('v', [{ kind: 'flash', first: 0, every: [60, 60], period: [1, 1] }])).particles()[0]?.fill).toBeUndefined();
  });
  it('fillRuns: whole cells inside the polygon, stepped down over the inner edges, lit to the frame border', () => {
    // a box from the frame's top (y 0) down to y 400, x 100-300; unit 0.5 (a 480x270 grid), edge 20 units
    const poly: [number, number][] = [[100, 0], [300, 0], [300, 400], [100, 400]];
    const runs = fillRuns(poly, 20, 0.5);
    expect(fillRuns(poly, 20, 0.5)).toBe(runs);                       // cached
    const at = (cx: number, cy: number) => runs.find((r) => r.y === cy && cx >= r.x && cx < r.x + r.w)?.factor ?? 0;
    expect(at(100, 0)).toBe(1);                                         // the top edge is the frame's: lit to it
    expect(at(100, 100)).toBe(1);                                       // deep inside
    expect(at(50, 100)).toBeLessThan(1);                                // by the left edge: stepped down
    expect(at(50, 100)).toBeGreaterThan(0);
    expect(at(49, 100)).toBe(0);                                        // outside
    expect(at(100, 149)).toBeLessThan(1);                               // by the bottom edge (y 400 → row 150)
    expect(at(100, 151)).toBe(0);
    for (const r of runs) expect(Number.isInteger(r.factor * 8) && r.factor > 0 && r.factor <= 1).toBe(true);   // eighths
  });
  it('anchor "bright": waits for the painting, then sits only on its bright points inside the region', () => {
    const sys = new ParticleSystem(resolveEmitters('v', [{ kind: 'twinkle', anchor: 'bright', count: 6, region: { x: 0, y: 0, width: 200, height: 200 } }]));
    run(sys, 1);
    expect(sys.particles()).toHaveLength(0);
    expect(sys.needsAnchors(0)).toBe(true);
    sys.setAnchors(0, [[50, 50], [120, 80], [500, 500]]);
    run(sys, 10);
    const ps = sys.particles();
    expect(ps).toHaveLength(6);
    for (const p of ps) expect([[50, 50], [120, 80]]).toContainEqual([p.x, p.y]);
  });
});

describe('brightPoints', () => {
  it('finds each local bright peak once, in 960x720 space', () => {
    const w = 8, h = 6;
    const data = new Uint8ClampedArray(w * h * 4);
    const set = (x: number, y: number, v: number) => { const i = (y * w + x) * 4; data[i] = data[i + 1] = data[i + 2] = v; data[i + 3] = 255; };
    set(2, 2, 250); set(3, 2, 200); set(5, 3, 180); set(6, 4, 90);
    const pts = brightPoints(data, w, h, 150);
    expect(pts).toEqual([[(2.5 * 960) / w, (2.5 * 720) / h], [(5.5 * 960) / w, (3.5 * 720) / h]]);
  });
});

describe('engine: view.particles', () => {
  const adventure = {
    schema_version: '1.0', metadata: { id: 'p', title: 'P' }, setting: { initial_view: 'sky' },
    flags: { storm: 'false' }, items: [], objects: [],
    views: [{ id: 'sky', background_key: 's', background_file: 's.png', objects: [],
      particles: [{ kind: 'twinkle' }, { kind: 'flash', when: [{ type: 'flag_is', flag: 'storm' }] }] }],
  } as unknown as Adventure;
  it('gates emitters by `when`', () => {
    const engine = new AdventureEngine(adventure);
    expect(engine.particlesActive()).toEqual([true, false]);
    expect(engine.getParticles().map((e) => e.kind)).toEqual(['twinkle']);
    engine.runEffects([{ type: 'set_flag', flag: 'storm', value: 'true' }]);
    expect(engine.getParticles().map((e) => e.kind)).toEqual(['twinkle', 'flash']);
  });
});

describe('drift grow', () => {
  it('a puff grows from its size to `grow` times it over its life', () => {
    const e = resolveEmitter({ kind: 'drift', count: 40, size: 10, grow: 2.6, period: [4, 4], speed: 0, sway: 0, opacity: 1,
      shape: 'puff', region: { x: 0, y: 0, width: 960, height: 720 } } as ParticleEmitter, 1)!;
    expect(e.grow).toBe(2.6);
    const sys = new ParticleSystem([e]);
    run(sys, 1);
    const sizes = sys.particles().map((p) => p.size);
    expect(sizes.length).toBeGreaterThan(10);
    for (const s of sizes) { expect(s).toBeGreaterThanOrEqual(10); expect(s).toBeLessThanOrEqual(26 + 1e-9); }
    expect(Math.max(...sizes) - Math.min(...sizes)).toBeGreaterThan(8);   // young puffs small, old ones big
  });
  it('a growing drift is born at its source, so the big puffs are the ones that have risen farthest', () => {
    const e = resolveEmitter({ kind: 'drift', count: 60, size: 10, grow: 2.6, period: [6, 6], angle: -90, spread: 0, speed: 40,
      sway: 0, opacity: 1, region: { x: 400, y: 100, width: 40, height: 500 } } as ParticleEmitter, 3)!;
    const sys = new ParticleSystem([e]);
    run(sys, 2);
    const ps = sys.particles();
    const mid = 350, avg = (xs: number[]) => xs.reduce((a, b) => a + b, 0) / xs.length;
    const high = avg(ps.filter((p) => p.y < mid).map((p) => p.size)), low = avg(ps.filter((p) => p.y >= mid).map((p) => p.size));
    expect(high).toBeGreaterThan(low + 5);                    // the top half's puffs are much bigger than the foot's
  });
  it('defaults to no growth', () => {
    expect(resolveEmitter({ kind: 'drift' }, 1)!.grow).toBe(1);
  });
});

describe('drift first', () => {
  const em = (first?: number) => resolveEmitter({ kind: 'drift', count: 30, period: [4, 4], ...(first != null ? { first } : {}) } as ParticleEmitter, 5)!;
  it('without first a drift is full at once; with it, empty at first and full after a lifetime', () => {
    const full = new ParticleSystem([em()]); run(full, 0.05);
    expect(full.particles().length).toBeGreaterThan(20);
    const build = new ParticleSystem([em(1)]); run(build, 0.5);
    expect(build.particles().length).toBe(0);
    run(build, 2);
    const mid = build.particles().length;
    expect(mid).toBeGreaterThan(0); expect(mid).toBeLessThan(30);
    run(build, 4);
    expect(build.particles().length).toBeGreaterThan(20);
  });
  it('reduced motion shows a still drift even with first', () => {
    const sys = new ParticleSystem([em(1)], { reducedMotion: true }); sys.step(0);
    expect(sys.particles().length).toBeGreaterThan(0);
  });
});
