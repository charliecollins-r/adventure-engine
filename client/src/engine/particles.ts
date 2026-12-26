import type { ParticleEmitter, RegionBox } from './types';

/**
 * view.particles: the simulation behind ambient particles (shooting stars, twinkling stars, drifting motes, sparks).
 * Pure and seeded: the same emitters, seed and steps give the same particles, so it can be tested without a browser.
 * The renderer (components/ParticleCanvas.tsx) steps it once a frame and draws what particles() returns.
 * Every position is in 960x720 authoring space.
 */

export type ParticleKind = ParticleEmitter['kind'];
type Pt = [number, number];

export interface ResolvedEmitter {
  kind: ParticleKind;
  /** The region as a polygon (a box becomes its four corners). */
  poly: Pt[];
  bbox: RegionBox;
  count: number;
  every: [number, number];
  first: number | null;
  angle: number;
  spread: number;
  speed: number;
  length: number;
  size: [number, number];
  color: [number, number, number];
  opacity: number;
  period: [number, number];
  sway: number;
  gravity: number;
  layer: 'back' | 'front';
  /** drift: 'puff' draws each particle as a round puff (smoke, steam), not a dot. */
  shape: 'dot' | 'puff' | 'fill';
  /** drift: the size multiple a particle reaches at the end of its life (1 = no growth). */
  grow: number;
  /** drift: full opacity for its whole life and to its rim, no fades (flames). */
  solid: boolean;
  seed: number;
  anchor: 'bright' | null;
  threshold: number;
}

/** What each kind does when a field is left out. */
export const PARTICLE_DEFAULTS: Record<ParticleKind, Omit<ResolvedEmitter, 'kind' | 'poly' | 'bbox' | 'first' | 'layer' | 'shape' | 'grow' | 'solid' | 'seed' | 'anchor' | 'threshold'>> = {
  shooting_star: { count: 1, every: [6, 12], angle: 155, spread: 12, speed: 620, length: 110, size: [2, 2], color: [255, 250, 235], opacity: 0.9, period: [0, 0], sway: 0, gravity: 0 },
  twinkle: { count: 12, every: [0, 0], angle: 0, spread: 0, speed: 0, length: 0, size: [1.2, 2.4], color: [235, 240, 255], opacity: 0.85, period: [2.5, 6], sway: 0, gravity: 0 },
  drift: { count: 20, every: [0, 0], angle: 90, spread: 25, speed: 14, length: 0, size: [1, 2.5], color: [235, 235, 230], opacity: 0.35, period: [7, 13], sway: 5, gravity: 0 },
  flash: { count: 1, every: [8, 16], angle: 0, spread: 0, speed: 0, length: 0, size: [18, 34], color: [215, 228, 255], opacity: 0.22, period: [0.3, 0.6], sway: 0, gravity: 0 },
  sparks: { count: 8, every: [1.5, 4], angle: -90, spread: 45, speed: 150, length: 0, size: [1.2, 2], color: [255, 190, 90], opacity: 0.95, period: [0.5, 1.1], sway: 0, gravity: 320 },
};

const KINDS = Object.keys(PARTICLE_DEFAULTS) as ParticleKind[];
const MAX_COUNT = 200;

const num = (v: unknown, d: number): number => (typeof v === 'number' && Number.isFinite(v) ? v : d);
const pair = (v: unknown, d: [number, number]): [number, number] => {
  if (typeof v === 'number' && Number.isFinite(v)) return [v, v];
  if (Array.isArray(v) && v.length === 2 && v.every((n) => typeof n === 'number' && Number.isFinite(n))) {
    const [a, b] = v as [number, number];
    return a <= b ? [a, b] : [b, a];
  }
  return d;
};
const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));

/** A seed from a string (the view id): FNV-1a. */
export function hashSeed(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return h >>> 0;
}

/** mulberry32: a small, fast seeded random in [0, 1). */
export function seededRandom(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** The region as a polygon, clamped to the picture; the whole picture when it is missing or malformed. */
export function regionPolygon(region: ParticleEmitter['region']): Pt[] {
  const whole: Pt[] = [[0, 0], [960, 0], [960, 720], [0, 720]];
  if (Array.isArray(region)) {
    const pts = region.filter((p) => Array.isArray(p) && p.length === 2 && p.every((n) => typeof n === 'number' && Number.isFinite(n)))
      .map(([x, y]) => [clamp(x, 0, 960), clamp(y, 0, 720)] as Pt);
    return pts.length >= 3 ? pts : whole;
  }
  if (region && typeof region === 'object') {
    const rx = num(region.x, 0), ry = num(region.y, 0);
    const x = clamp(rx, 0, 960), y = clamp(ry, 0, 720);
    const x2 = clamp(rx + Math.max(0, num(region.width, 960)), 0, 960), y2 = clamp(ry + Math.max(0, num(region.height, 720)), 0, 720);
    if (x2 - x < 1 || y2 - y < 1) return whole;
    return [[x, y], [x2, y], [x2, y2], [x, y2]];
  }
  return whole;
}

function bboxOf(poly: Pt[]): RegionBox {
  const xs = poly.map((p) => p[0]), ys = poly.map((p) => p[1]);
  const x = Math.min(...xs), y = Math.min(...ys);
  return { x, y, width: Math.max(...xs) - x, height: Math.max(...ys) - y };
}

/** Point in polygon (even-odd). */
export function inPolygon(poly: Pt[], x: number, y: number): boolean {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

/** An emitter with every default filled in, or null for an unknown kind. */
export function resolveEmitter(e: ParticleEmitter, fallbackSeed: number): ResolvedEmitter | null {
  if (!e || !KINDS.includes(e.kind)) return null;
  const d = PARTICLE_DEFAULTS[e.kind];
  const poly = regionPolygon(e.region);
  const every = pair(e.every, d.every);
  const period = pair(e.period, d.period);
  const color = Array.isArray(e.color) && e.color.length === 3 && e.color.every((n) => typeof n === 'number')
    ? (e.color.map((n) => clamp(Math.round(n), 0, 255)) as [number, number, number]) : d.color;
  return {
    kind: e.kind,
    poly,
    bbox: bboxOf(poly),
    count: clamp(Math.round(num(e.count, d.count)), 0, MAX_COUNT),
    every: [Math.max(0.2, every[0]), Math.max(0.2, every[1])],
    first: typeof e.first === 'number' && Number.isFinite(e.first) ? Math.max(0, e.first) : null,
    angle: num(e.angle, d.angle),
    spread: Math.abs(num(e.spread, d.spread)),
    speed: Math.max(0, num(e.speed, d.speed)),
    length: Math.max(0, num(e.length, d.length)),
    size: pair(e.size, d.size).map((v) => Math.max(0.1, v)) as [number, number],
    color,
    opacity: clamp(num(e.opacity, d.opacity), 0, 1),
    period: [Math.max(0.1, period[0]), Math.max(0.1, period[1])],
    sway: Math.max(0, num(e.sway, d.sway)),
    gravity: num(e.gravity, d.gravity),
    layer: e.layer === 'front' ? 'front' : 'back',
    shape: e.shape === 'puff' && e.kind === 'drift' ? 'puff' : e.shape === 'fill' && e.kind === 'flash' ? 'fill' : 'dot',
    grow: clamp(num(e.grow, 1), 0.1, 10),
    solid: e.solid === true && e.kind === 'drift',
    seed: (typeof e.seed === 'number' && Number.isFinite(e.seed) ? e.seed : fallbackSeed) >>> 0,
    anchor: e.anchor === 'bright' && (e.kind === 'twinkle' || e.kind === 'flash') ? 'bright' : null,
    threshold: clamp(num(e.threshold, 150), 0, 255),
  };
}

/** A view's emitters resolved, each seeded from the view id and its place in the list (unless it has a seed). */
export function resolveEmitters(viewId: string, emitters: ParticleEmitter[] | undefined): (ResolvedEmitter | null)[] {
  const base = hashSeed(viewId);
  return (emitters ?? []).map((e, i) => resolveEmitter(e, (base + Math.imul(i + 1, 0x9e3779b1)) >>> 0));
}

/**
 * anchor "bright": the bright pixels of a painting as 960x720 points. `data` is RGBA, `w`x`h` the picture as drawn over
 * the full 960x720 frame (object-fit: cover is the caller's business). Only a pixel brighter than `threshold` (luminance
 * 0-255) and brighter than its four neighbours counts, so a painted star or city light gives one point, not a blob.
 * At most `max` points, spread evenly through the list.
 */
export function brightPoints(data: ArrayLike<number>, w: number, h: number, threshold: number, max = 600): Pt[] {
  const lum = (i: number) => 0.299 * data[i * 4] + 0.587 * data[i * 4 + 1] + 0.114 * data[i * 4 + 2];
  const pts: Pt[] = [];
  for (let y = 1; y < h - 1; y++) {
    for (let x = 1; x < w - 1; x++) {
      const i = y * w + x;
      const v = lum(i);
      if (v < threshold) continue;
      if (v < lum(i - 1) || v < lum(i + 1) || v < lum(i - w) || v < lum(i + w)) continue;
      if (v === lum(i - 1) || v === lum(i - w)) continue;   // a flat run counts once
      pts.push([((x + 0.5) * 960) / w, ((y + 0.5) * 720) / h]);
    }
  }
  if (pts.length <= max) return pts;
  const step = pts.length / max;
  return Array.from({ length: max }, (_, k) => pts[Math.floor(k * step)]);
}

/** One thing to draw: a dot at (x, y), or a streak from (tx, ty) to the head at (x, y). */
export interface DrawParticle {
  x: number;
  y: number;
  size: number;
  alpha: number;
  color: [number, number, number];
  tx?: number;
  ty?: number;
  kind: ParticleKind;
  /** A drift particle drawn as a round puff (emitter `shape: "puff"`). */
  puff?: boolean;
  /** A solid drift particle (emitter `solid`): drawn at its alpha out to its rim. */
  solid?: boolean;
  /** A flash with `shape: "fill"`: light this whole region (960x720 polygon), fading over `size` units at its edges
   *  inside the frame (an edge along the frame's border stays lit to the border). */
  fill?: Pt[];
}

interface Live {
  x: number; y: number; vx: number; vy: number;
  sx: number; sy: number;           // start point (shooting star) / sway phase and frequency (drift)
  age: number; life: number; size: number;
  dist: number;                     // shooting star: path length
  phase: number; cycle: number;     // twinkle
}

interface EmitterState {
  e: ResolvedEmitter;
  rand: () => number;
  live: Live[];
  next: number;            // seconds until the next shooting star, burst or flash
  wasActive: boolean;
  /** anchor "bright": the painting's bright pixels in the region (960x720); null until the renderer supplies them. */
  anchors: Pt[] | null;
}

const RAD = Math.PI / 180;

export interface ParticleOptions {
  /** prefers-reduced-motion: no shooting stars or sparks; fewer twinkles and motes, held still. */
  reducedMotion?: boolean;
}

export class ParticleSystem {
  readonly emitters: (ResolvedEmitter | null)[];
  private states: (EmitterState | null)[];
  private reduced: boolean;
  /** Seconds simulated so far. */
  time = 0;

  constructor(emitters: (ResolvedEmitter | null)[], opts: ParticleOptions = {}) {
    this.emitters = emitters;
    this.reduced = !!opts.reducedMotion;
    this.states = emitters.map((e) => (e ? { e, rand: seededRandom(e.seed), live: [], next: 0, wasActive: false, anchors: null } : null));
  }

  /** Whether anything here ever moves (false: one still frame is enough). */
  get animates(): boolean {
    return !this.reduced && this.emitters.some((e) => !!e && e.count > 0);
  }

  /** Whether emitter `i` waits for the painting's bright pixels (anchor "bright"). */
  needsAnchors(i: number): boolean { return !!this.states[i]?.e.anchor; }

  /** anchor "bright": the points (960x720) where emitter `i` may place its particles, read from the painting by the
   *  renderer (see brightPoints). Only those inside the region are kept. Its particles start afresh. */
  setAnchors(i: number, points: Pt[]) {
    const st = this.states[i];
    if (!st) return;
    const inside = points.filter(([x, y]) => inPolygon(st.e.poly, x, y));
    const step = Math.max(1, inside.length / 600);
    st.anchors = inside.length <= 600 ? inside : Array.from({ length: 600 }, (_, k) => inside[Math.floor(k * step)]);
    st.wasActive = false;
  }

  /** A random point inside the emitter's region (on one of its anchors when it has them). */
  private pointIn(st: EmitterState): Pt {
    if (st.anchors && st.anchors.length) return st.anchors[Math.floor(st.rand() * st.anchors.length)];
    const { bbox, poly } = st.e;
    for (let i = 0; i < 40; i++) {
      const x = bbox.x + st.rand() * bbox.width, y = bbox.y + st.rand() * bbox.height;
      if (inPolygon(poly, x, y)) return [x, y];
    }
    // a thin or odd polygon: its first corner's neighbourhood, nudged toward the centroid
    const cx = poly.reduce((s, p) => s + p[0], 0) / poly.length, cy = poly.reduce((s, p) => s + p[1], 0) / poly.length;
    return [cx, cy];
  }

  private between(st: EmitterState, [a, b]: [number, number]) { return a + st.rand() * (b - a); }

  private dir(st: EmitterState): Pt {
    const a = (st.e.angle + (st.rand() * 2 - 1) * st.e.spread) * RAD;
    return [Math.cos(a), Math.sin(a)];
  }

  private spawnStar(st: EmitterState): Live | null {
    const e = st.e;
    for (let attempt = 0; attempt < 30; attempt++) {
      const [x, y] = this.pointIn(st);
      const [dx, dy] = this.dir(st);
      // how far the streak can run before it leaves the region
      let room = 0;
      for (let s = 4; s < 1400; s += 4) {
        if (!inPolygon(e.poly, x + dx * s, y + dy * s)) break;
        room = s;
      }
      const want = e.length * this.between(st, [1.4, 2.6]);
      if (room < e.length * 1.2) continue;
      const dist = Math.min(room, want);
      return { x, y, sx: x, sy: y, vx: dx, vy: dy, age: 0, life: dist / Math.max(1, e.speed), dist,
        size: this.between(st, e.size), phase: 0, cycle: 0 };
    }
    return null;
  }

  private placeTwinkle(st: EmitterState, l: Live) {
    const [x, y] = this.pointIn(st);
    l.x = x; l.y = y; l.size = this.between(st, st.e.size);
  }

  private spawnTwinkle(st: EmitterState): Live {
    const l: Live = { x: 0, y: 0, vx: 0, vy: 0, sx: 0, sy: 0, age: 0, life: this.between(st, st.e.period), dist: 0,
      size: 1, phase: st.rand(), cycle: 0 };
    this.placeTwinkle(st, l);
    return l;
  }

  private spawnMote(st: EmitterState, initial: boolean): Live {
    const e = st.e;
    const [x, y] = this.pointIn(st);
    const [dx, dy] = this.dir(st);
    const sp = e.speed * this.between(st, [0.6, 1.2]);
    const life = this.between(st, e.period);
    // a first fill is spread through its lives, unless `first` is set: then it starts empty and the motes are born one
    // by one from `first` seconds on, over one lifetime (smoke building up after the fire catches)
    const building = initial && e.first != null && !this.reduced;
    const age = building ? -(e.first! + st.rand() * life) : initial ? st.rand() * life : 0;
    let px = x, py = y;
    if (e.grow !== 1) {
      // a growing drift (smoke) is born at its source: back up against its direction to the region's edge, then
      // (a first fill) on along its path by its age, so size follows distance travelled: small at the foot, big up top
      let n = 0;
      while (n++ < 400 && inPolygon(st.e.poly, px - dx * 4, py - dy * 4)) { px -= dx * 4; py -= dy * 4; }
      if (age > 0) { px += dx * sp * age; py += dy * sp * age; }
    }
    return { x: px, y: py, sx: st.rand() * Math.PI * 2, sy: 0.25 + st.rand() * 0.35, vx: dx * sp, vy: dy * sp,
      age, life, dist: 0, size: this.between(st, e.size), phase: 0, cycle: 0 };
  }

  private burst(st: EmitterState) {
    const e = st.e;
    const [x, y] = this.pointIn(st);
    for (let i = 0; i < e.count; i++) {
      const [dx, dy] = this.dir(st);
      const sp = e.speed * this.between(st, [0.45, 1]);
      st.live.push({ x, y, sx: x, sy: y, vx: dx * sp, vy: dy * sp, age: 0, life: this.between(st, e.period), dist: 0,
        size: this.between(st, e.size), phase: 0, cycle: 0 });
    }
  }

  private firstGap(st: EmitterState) {
    return st.e.first ?? this.between(st, st.e.every);
  }

  /** Advance `dt` seconds (clamped to 0.25, so a hidden tab coming back doesn't burst). `active[i]` false: that
   *  emitter's `when` doesn't hold; it shows nothing and starts afresh when it holds again. */
  step(dt: number, active?: boolean[]) {
    dt = clamp(Number.isFinite(dt) ? dt : 0, 0, 0.25);
    this.time += dt;
    this.states.forEach((st, i) => {
      if (!st) return;
      // anchor "bright" emitters wait until the painting has been read (none at all if it has no bright pixels)
      const on = (active ? active[i] !== false : true) && (!st.e.anchor || !!st.anchors?.length);
      if (!on) { st.live = []; st.wasActive = false; return; }
      const e = st.e;
      if (!st.wasActive) {
        st.wasActive = true;
        st.live = [];
        st.next = this.firstGap(st);
        if (e.kind === 'twinkle') {
          const n = this.reduced ? Math.ceil(e.count / 2) : e.count;
          for (let k = 0; k < n; k++) st.live.push(this.spawnTwinkle(st));
        } else if (e.kind === 'drift') {
          const n = this.reduced ? Math.ceil(e.count / 2) : e.count;
          for (let k = 0; k < n; k++) st.live.push(this.spawnMote(st, true));
        }
      }
      if (this.reduced) return;   // held still: no new arrivals, no motion
      switch (e.kind) {
        case 'shooting_star': {
          for (const l of st.live) { l.age += dt; }
          st.live = st.live.filter((l) => l.age < l.life);
          st.next -= dt;
          if (st.next <= 0) {
            const s = e.count > 0 ? this.spawnStar(st) : null;
            if (s) st.live.push(s);
            st.next = this.between(st, e.every);
          }
          break;
        }
        case 'twinkle': {
          for (const l of st.live) {
            l.age += dt;
            const c = Math.floor(l.age / l.life + l.phase);
            if (c !== l.cycle) { l.cycle = c; this.placeTwinkle(st, l); l.life = this.between(st, e.period); l.age = (c - l.phase) * l.life; }
          }
          break;
        }
        case 'drift': {
          st.live = st.live.map((l) => {
            const was = l.age;
            l.age += dt;
            if (l.age >= l.life) return this.spawnMote(st, false);
            if (l.age > 0) { const m = Math.min(dt, l.age - Math.min(0, was)); l.x += l.vx * m; l.y += l.vy * m; }
            return l;
          });
          break;
        }
        case 'flash': {
          for (const l of st.live) l.age += dt;
          st.live = st.live.filter((l) => l.age < l.life);
          st.next -= dt;
          if (st.next <= 0) {
            for (let k = 0; k < e.count; k++) {
              const [x, y] = this.pointIn(st);
              st.live.push({ x, y, sx: 0, sy: 0, vx: 0, vy: 0, age: 0, life: this.between(st, e.period), dist: 0,
                size: this.between(st, e.size), phase: st.rand(), cycle: 0 });
            }
            st.next = this.between(st, e.every);
          }
          break;
        }
        case 'sparks': {
          for (const l of st.live) { l.age += dt; l.vy += e.gravity * dt; l.x += l.vx * dt; l.y += l.vy * dt; }
          st.live = st.live.filter((l) => l.age < l.life);
          st.next -= dt;
          if (st.next <= 0) { if (e.count > 0) this.burst(st); st.next = this.between(st, e.every); }
          break;
        }
      }
    });
  }

  /** What to draw now on one layer, in 960x720 space. */
  particles(layer: 'back' | 'front' = 'back'): DrawParticle[] {
    const out: DrawParticle[] = [];
    for (const st of this.states) {
      if (!st || st.e.layer !== layer) continue;
      const e = st.e;
      for (const l of st.live) {
        if (e.kind === 'shooting_star') {
          const p = clamp(l.age / l.life, 0, 1);
          const head = l.dist * p;
          const tail = Math.max(0, head - e.length * Math.min(1, p * 2.2));
          const alpha = e.opacity * Math.pow(Math.sin(Math.PI * p), 0.7);
          out.push({ kind: e.kind, x: l.sx + l.vx * head, y: l.sy + l.vy * head, tx: l.sx + l.vx * tail, ty: l.sy + l.vy * tail,
            size: l.size, alpha, color: e.color });
        } else if (e.kind === 'twinkle') {
          let a: number;
          if (this.reduced) a = e.opacity * 0.5;
          else {
            const f = l.age / l.life + l.phase - l.cycle;   // 0..1 through this cycle
            a = e.opacity * Math.pow(0.5 - 0.5 * Math.cos(2 * Math.PI * f), 2);
          }
          out.push({ kind: e.kind, x: l.x, y: l.y, size: l.size, alpha: a, color: e.color });
        } else if (e.kind === 'drift') {
          if (l.age < 0) continue;   // not born yet (a drift with `first`)
          let a = e.opacity;
          let x = l.x;
          const size = this.reduced ? l.size : l.size * (1 + (e.grow - 1) * clamp(l.age / l.life, 0, 1));
          if (e.solid) {
            // there or not: shown through the middle of its life, never while half faded in, out or off the region
            const f = l.age / l.life;
            x += this.reduced ? 0 : Math.sin(l.sx + l.age * l.sy * 2 * Math.PI) * e.sway;
            const b = e.bbox;
            const inside = Math.min(x - b.x, b.x + b.width - x, l.y - b.y, b.y + b.height - l.y) >= 6;
            if (inside && (this.reduced || (f > 0.08 && f < 0.92))) {
              out.push({ kind: e.kind, x, y: l.y, size, alpha: e.opacity, color: e.color, solid: true, ...(e.shape === 'puff' ? { puff: true } : {}) });
            }
            continue;
          }
          if (!this.reduced) {
            const f = l.age / l.life;
            a *= Math.min(1, f / 0.25, (1 - f) / 0.25);
            x += Math.sin(l.sx + l.age * l.sy * 2 * Math.PI) * e.sway;
          } else a *= 0.6;
          // fade out at the region's edges rather than popping
          const b = e.bbox;
          const edge = Math.min(x - b.x, b.x + b.width - x, l.y - b.y, b.y + b.height - l.y);
          a *= clamp(edge / 20, 0, 1);
          if (a > 0.003) out.push({ kind: e.kind, x, y: l.y, size, alpha: a, color: e.color, ...(e.shape === 'puff' ? { puff: true } : {}) });
        } else if (e.kind === 'flash') {
          // a flicker: a quick first pulse, a dip, a softer second pulse, then gone
          const f = l.age / l.life;
          const pulse = (c: number, w: number) => Math.max(0, 1 - Math.abs(f - c) / w);
          const a = e.opacity * Math.max(pulse(0.18, 0.18), 0.6 * pulse(0.62, 0.3 + 0.1 * l.phase));
          if (a > 0.003) out.push({ kind: e.kind, x: l.x, y: l.y, size: l.size, alpha: a, color: e.color, ...(e.shape === 'fill' ? { fill: e.poly } : {}) });
        } else {
          const f = l.age / l.life;
          const sp = Math.hypot(l.vx, l.vy) || 1;
          const tl = Math.min(8, sp * 0.03);
          out.push({ kind: e.kind, x: l.x, y: l.y, tx: l.x - (l.vx / sp) * tl, ty: l.y - (l.vy / sp) * tl,
            size: l.size, alpha: e.opacity * (1 - f), color: e.color });
        }
      }
    }
    return out;
  }
}

/** A run of canvas cells `[x, y, width]` lit at `factor` of a fill flash's alpha. */
export interface FillRun { x: number; y: number; w: number; factor: number }

const fillCache = new WeakMap<Pt[], Map<string, FillRun[]>>();

/**
 * flash `shape: "fill"`: the cells of a canvas `unit` canvas pixels per 960 unit wide (rows at 0.75 of that, the 960x540
 * picture) that a region polygon covers, merged into runs along each row. A cell's factor is 1 deeper than `edge`
 * units from the polygon's edge, else stepped down in eighths towards it, so the light fades in whole cells, never an
 * anti-aliased rim. Edges lying on the frame's border (x 0 or 960, y 0 or 720) don't count: the light runs to the
 * frame. Cached per polygon (the emitter's own array) and grid.
 */
export function fillRuns(poly: Pt[], edge: number, unit: number): FillRun[] {
  const key = `${unit}:${edge}`;
  let byKey = fillCache.get(poly);
  const hit = byKey?.get(key);
  if (hit) return hit;
  const onBorder = (a: Pt, b: Pt) => (a[0] <= 0 && b[0] <= 0) || (a[0] >= 960 && b[0] >= 960) || (a[1] <= 0 && b[1] <= 0) || (a[1] >= 720 && b[1] >= 720);
  const segs: [Pt, Pt][] = [];
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) if (!onBorder(poly[j], poly[i])) segs.push([poly[j], poly[i]]);
  const segDist = (x: number, y: number, [a, b]: [Pt, Pt]) => {
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const t = clamp(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy || 1), 0, 1);
    return Math.hypot(x - (a[0] + t * dx), y - (a[1] + t * dy));
  };
  const b = bboxOf(poly);
  const uy = unit * 0.75;
  const runs: FillRun[] = [];
  const x0 = Math.floor(b.x * unit), x1 = Math.ceil((b.x + b.width) * unit);
  const y0 = Math.floor(b.y * uy), y1 = Math.ceil((b.y + b.height) * uy);
  for (let cy = y0; cy < y1; cy++) {
    let run: FillRun | null = null;
    for (let cx = x0; cx < x1; cx++) {
      const X = (cx + 0.5) / unit, Y = (cy + 0.5) / uy;
      let f = 0;
      if (inPolygon(poly, X, Y)) {
        let d = Infinity;
        for (const s of segs) d = Math.min(d, segDist(X, Y, s));
        f = edge > 0 && d < edge ? Math.ceil((d / edge) * 8) / 8 : 1;
      }
      if (run && run.factor === f && f > 0) { run.w++; continue; }
      if (run) runs.push(run);
      run = f > 0 ? { x: cx, y: cy, w: 1, factor: f } : null;
    }
    if (run) runs.push(run);
  }
  if (!byKey) { byKey = new Map(); fillCache.set(poly, byKey); }
  byKey.set(key, runs);
  return runs;
}
