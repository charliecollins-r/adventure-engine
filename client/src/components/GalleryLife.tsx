import { useEffect, useRef } from 'react';

/**
 * The splash gallery's quiet life: small effects drawn over the paintings on the splash picture
 * (client/public/menu/splash.webp): the lighthouse's turning beam and a rare flicker of lightning in its storm, the
 * galaxy's twinkling stars and slowly turning glow, glints on the sea, bubbles and light rays underwater, fireflies in
 * the jungle, smoke from the factory's stacks, a cold sparkle on the ice, petals falling past the cherry-blossom temple,
 * the volcano's glow and rising embers, and the candles and lanterns flickering, with a few dust motes in their light.
 * Our own three games hang among them (the owner's repaint, Dec 10 2026): Tilly's attic lamp breathes, The Harvest's
 * satellite blinks its navigation light over Earth, and the bulb in the Blackmarsh cell stutters now and then.
 *
 * Everything is data (PAINTINGS, LIGHTS below), placed in the picture's own pixels (REF, the painting as authored) and
 * drawn through the same cover crop the picture gets (object-fit/background-size: cover at `position`), so each effect
 * stays on its painting at every window size, a phone's tall crop included. Effects inside a painting are clipped to
 * that painting's frame (a polygon traced from the picture). The canvas sits inside the splash art's element, so it
 * shares its breathing zoom and its brightness filter.
 *
 * Lantern Glass (Dec 22 2026): with `bloom`, each light also gets a wide breathing halo and warm motes rise through
 * the lower room; the canvas then sits on the splash's back parallax layer (the plate), whose pixels match the
 * painting's everywhere but the telescope and books, so every anchor here still holds.
 *
 * Cheap: one canvas, about 30 frames a second, a few dozen particles, the pixel ratio capped; paused while the tab is
 * hidden. prefers-reduced-motion: one still frame of the candle and lantern glow, nothing moves.
 * ?galleryDemo makes the lightning come every few seconds (for recording it).
 */

/** The picture as authored: every coordinate below is a pixel in it (a fraction of it, times this size). */
const REF = { w: 1376, h: 768 };

type Pt = [number, number];
type Box = [number, number, number, number]; // x0, y0, x1, y1

type Effect =
  | { kind: 'beam'; at: Pt; length: number; period: number }
  | { kind: 'lightning'; sky: Box; every: [number, number] }
  | { kind: 'twinkle'; area: Box; count: number; color?: string }
  | { kind: 'swirl'; at: Pt; radius: number }
  | { kind: 'glow'; at: Pt; radius: number; color: string; alpha: number; period: number; flicker?: boolean }   // flicker: a tired bulb, steady with a rare stutter
  | { kind: 'blink'; at: Pt; color: string; every: number }   // a navigation light: a short double blink every `every` seconds
  | { kind: 'glints'; area: Box; count: number }
  | { kind: 'bubbles'; area: Box; count: number }
  | { kind: 'rays'; from: Pt[]; to: number; width: number }
  | { kind: 'clouds'; puffs: [number, number, number][]; drift: number }
  | { kind: 'fireflies'; area: Box; count: number }
  | { kind: 'smoke'; from: Pt[]; drift: Pt }
  | { kind: 'sparkle'; area: Box; every: [number, number] }
  | { kind: 'motes'; area: Box; count: number; color: string; fall?: boolean; size?: number };   // fall: petals and leaves drift down (motes and embers rise)

interface Painting { name: string; frame: Pt[]; effects: Effect[] }

/** The paintings that move, each with its canvas outline (the frame's inside edge, in perspective) and its effects. */
export const PAINTINGS: Painting[] = [
  { name: 'lighthouse', frame: [[24, 290], [24, 60], [36, 30], [60, 12], [90, 6], [120, 14], [145, 35], [160, 70], [160, 300]], effects: [
    { kind: 'lightning', sky: [32, 14, 156, 120], every: [8, 15] },
    { kind: 'beam', at: [106, 76], length: 64, period: 9 },
    { kind: 'glints', area: [36, 205, 150, 285], count: 3 },
  ] },
  { name: 'Tilly\'s attic', frame: [[239, 95], [334, 147], [333, 323], [238, 304]], effects: [
    { kind: 'glow', at: [285, 160], radius: 8, color: '255,214,140', alpha: 0.24, period: 6 },
  ] },
  { name: 'cherry-blossom temple', frame: [[240, 403], [330, 405], [330, 570], [241, 562]], effects: [
    { kind: 'motes', area: [242, 440, 328, 566], count: 7, color: '255,196,222', fall: true, size: 1.6 },
  ] },
  { name: 'underwater', frame: [[38, 418], [152, 428], [152, 604], [40, 626]], effects: [
    { kind: 'rays', from: [[64, 420], [86, 420], [108, 422]], to: 560, width: 9 },
    { kind: 'bubbles', area: [52, 430, 145, 600], count: 9 },
  ] },
  { name: 'ice caves', frame: [[380, 332], [380, 225], [392, 207], [404, 203], [416, 210], [427, 230], [428, 352]], effects: [
    { kind: 'sparkle', area: [384, 222, 424, 330], every: [2.5, 5] },
  ] },
  { name: 'volcano', frame: [[382, 413], [430, 418], [430, 527], [382, 530]], effects: [
    { kind: 'glow', at: [404, 458], radius: 12, color: '255,120,40', alpha: 0.3, period: 3.5 },
    { kind: 'motes', area: [394, 418, 416, 458], count: 6, color: '255,150,60', size: 1.2 },
  ] },
  { name: 'moonlit castle', frame: [[460, 370], [460, 262], [464, 252], [470, 248], [476, 253], [480, 265], [480, 374]], effects: [
    { kind: 'glow', at: [470, 262], radius: 9, color: '220,235,255', alpha: 0.22, period: 7 },
  ] },
  { name: 'mountain', frame: [[531, 350], [531, 290], [540, 278], [554, 272], [567, 278], [575, 292], [575, 350]], effects: [
    { kind: 'twinkle', area: [536, 280, 572, 300], count: 3 },
  ] },
  { name: 'galaxy', frame: [[824, 345], [824, 215], [832, 195], [848, 180], [866, 173], [882, 171], [900, 173], [918, 181], [932, 195], [941, 215], [941, 345]], effects: [
    { kind: 'swirl', at: [891, 224], radius: 46 },
    { kind: 'twinkle', area: [828, 178, 938, 262], count: 10 },
  ] },
  { name: 'factory', frame: [[822, 412], [945, 412], [945, 525], [822, 525]], effects: [
    { kind: 'smoke', from: [[854, 424], [881, 420]], drift: [5, -3] },
  ] },
  { name: 'tall ship', frame: [[1000, 180], [1070, 150], [1072, 315], [1002, 332]], effects: [
    { kind: 'glints', area: [1006, 292, 1068, 324], count: 4 },
  ] },
  { name: 'The Harvest (orbit)', frame: [[1099, 311], [1099, 149], [1104, 120], [1111, 101], [1124, 86], [1136, 80], [1148, 79], [1162, 84], [1171, 98], [1175, 113], [1175, 294]], effects: [
    { kind: 'blink', at: [1135, 186], color: '255,96,80', every: 2.8 },
  ] },
  { name: 'jungle', frame: [[1238, 90], [1350, 55], [1352, 270], [1240, 300]], effects: [
    { kind: 'fireflies', area: [1248, 150, 1344, 285], count: 4 },
  ] },
  { name: 'Blackmarsh cell', frame: [[1077, 403], [1159, 393], [1159, 578], [1077, 557]], effects: [
    { kind: 'glow', at: [1120, 422], radius: 12, color: '226,255,170', alpha: 0.32, period: 9, flicker: true },
  ] },
  { name: 'tomb', frame: [[1245, 408], [1345, 400], [1345, 640], [1245, 612]], effects: [
    { kind: 'motes', area: [1255, 430, 1335, 600], count: 5, color: '255,226,150' },
  ] },
];

/** The room's lights: candle flames in the sconces and the lanterns on the floor (radius in picture pixels). */
export const LIGHTS: { at: Pt; radius: number; candle?: boolean }[] = [
  { at: [222, 299], radius: 24, candle: true }, { at: [371, 338], radius: 20, candle: true },
  { at: [1029, 344], radius: 20, candle: true }, { at: [1165, 306], radius: 24, candle: true },
  { at: [245, 645], radius: 40 }, { at: [387, 580], radius: 28 }, { at: [467, 544], radius: 22 }, { at: [581, 571], radius: 24 },
  { at: [795, 571], radius: 24 }, { at: [1020, 583], radius: 28 }, { at: [1154, 645], radius: 40 },
];
/** Dust drifting through the lantern light (only seen where a light is near). */
const DUST = { area: [180, 430, 1240, 720] as Box, count: 16 };

// ---------------------------------------------------------------------------------------------------------------

/** A small seeded random source, so the layout of stars and glints is the same every visit. */
function rng(seed: number) {
  let s = seed >>> 0;
  return () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
const inBox = (r: () => number, b: Box): Pt => [lerp(b[0], b[2], r()), lerp(b[1], b[3], r())];
/** Smooth wobble in [0, 1] from a few sines (candle flicker, cloud drift): no two lights move alike. */
const wobble = (t: number, k: number) => 0.5 + 0.22 * Math.sin(t * 7.3 + k) + 0.16 * Math.sin(t * 12.9 + k * 2.1) + 0.12 * Math.sin(t * 3.1 + k * 0.7);

/** Per-effect state: particles that need to remember where they are. */
interface Live { p: { x: number; y: number; a: number; b: number; born: number; life: number }[]; next: number; flash?: { at: number; x: number; y: number; bolt: Pt[] | null } }

function makeState(r: () => number, demo: boolean): Map<Effect, Live> {
  const m = new Map<Effect, Live>();
  for (const p of PAINTINGS) for (const e of p.effects) {
    const live: Live = { p: [], next: 0 };
    const n = 'count' in e ? e.count : 'from' in e && e.kind === 'smoke' ? e.from.length * 5 : 0;
    for (let i = 0; i < n; i++) {
      const [x, y] = 'area' in e ? inBox(r, e.area) : [0, 0];
      live.p.push({ x, y, a: r() * Math.PI * 2, b: r(), born: -r() * 6, life: 1 + r() });
    }
    if (e.kind === 'lightning') live.next = demo ? 1.2 : lerp(3, 7, r());
    if (e.kind === 'sparkle') live.next = lerp(0.5, e.every[1], r());
    m.set(e, live);
  }
  return m;
}

function clip(ctx: CanvasRenderingContext2D, poly: Pt[]) {
  ctx.beginPath();
  poly.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
  ctx.closePath();
  ctx.clip();
}

function softDot(ctx: CanvasRenderingContext2D, x: number, y: number, r: number, rgb: string, a: number) {
  if (a <= 0.003) return;
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, `rgba(${rgb},${a})`);
  g.addColorStop(1, `rgba(${rgb},0)`);
  ctx.fillStyle = g;
  ctx.fillRect(x - r, y - r, r * 2, r * 2);
}

function star(ctx: CanvasRenderingContext2D, x: number, y: number, s: number, rgb: string, a: number) {
  if (a <= 0.01) return;
  ctx.fillStyle = `rgba(${rgb},${a})`;
  ctx.fillRect(x - 0.5, y - 0.5, 1, 1);
  ctx.fillStyle = `rgba(${rgb},${a * 0.55})`;
  ctx.fillRect(x - s, y - 0.25, s * 2, 0.5);
  ctx.fillRect(x - 0.25, y - s, 0.5, s * 2);
}

/** One effect at time t (seconds), drawn in picture pixels inside its painting's clip. */
function drawEffect(ctx: CanvasRenderingContext2D, e: Effect, live: Live, t: number, dt: number, r: () => number, demo: boolean) {
  switch (e.kind) {
    case 'beam': {
      // a light turning on its tower, seen from the side: the beam swings out to one side, shortens as it turns
      // towards us (the lamp flares), swings out to the other side, and fades as it turns away
      const ang = (t / e.period) * Math.PI * 2;
      const side = Math.sin(ang), facing = Math.cos(ang);
      const [x, y] = e.at;
      const len = e.length * Math.abs(side);
      if (len > 2) {
        const ex = x + len * Math.sign(side), spread = 3 + len * 0.16;
        const g = ctx.createLinearGradient(x, y, ex, y);
        const a = 0.2 * (0.55 + 0.45 * Math.max(0, facing + 0.3));
        g.addColorStop(0, `rgba(255,244,205,${a})`);
        g.addColorStop(1, 'rgba(255,244,205,0)');
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.moveTo(x, y - 1.5); ctx.lineTo(ex, y + 1 - spread); ctx.lineTo(ex, y + 1 + spread); ctx.lineTo(x, y + 1.5);
        ctx.closePath();
        ctx.fill();
      }
      softDot(ctx, x, y, 9 + 5 * Math.max(0, facing), '255,240,190', 0.12 + 0.3 * Math.pow(Math.max(0, facing), 4));
      break;
    }
    case 'lightning': {
      if (t >= live.next && !live.flash) {
        const [x, y] = inBox(r, e.sky);
        let bolt: Pt[] | null = null;
        if (demo || r() < 0.55) {   // about half the flashes show a thin fork, the rest are sheet lightning in the cloud
          bolt = [[x, e.sky[1]]];
          let bx = x;
          for (let by = e.sky[1]; by < e.sky[3]; by += 6 + r() * 6) { bx += (r() - 0.5) * 9; bolt.push([bx, by]); }
        }
        live.flash = { at: t, x, y, bolt };
        live.next = t + (demo ? lerp(3, 4.5, r()) : lerp(e.every[0], e.every[1], r()));
      }
      const f = live.flash;
      if (!f) break;
      const k = t - f.at;
      // a soft double flicker, then a slow fade: never a strobe
      const env = k < 0.07 ? k / 0.07 : k < 0.13 ? lerp(1, 0.25, (k - 0.07) / 0.06) : k < 0.2 ? lerp(0.25, 0.75, (k - 0.13) / 0.07) : Math.max(0, 0.75 * (1 - (k - 0.2) / 0.6));
      if (k > 0.8) { live.flash = undefined; break; }
      const [x0, y0, x1, y1] = e.sky;
      ctx.fillStyle = `rgba(170,195,255,${0.07 * env})`;
      ctx.fillRect(x0 - 10, y0 - 10, x1 - x0 + 20, (y1 - y0) * 2.4);
      softDot(ctx, f.x, f.y, 70, '205,220,255', 0.3 * env);
      if (f.bolt) {
        ctx.strokeStyle = `rgba(235,242,255,${0.6 * env})`;
        ctx.lineWidth = 0.9;
        ctx.beginPath();
        f.bolt.forEach(([bx, by], i) => (i ? ctx.lineTo(bx, by) : ctx.moveTo(bx, by)));
        ctx.stroke();
      }
      break;
    }
    case 'twinkle': {
      const rgb = e.color ?? '235,240,255';
      for (const p of live.p) {
        const k = Math.pow(Math.max(0, Math.sin(t * (0.6 + p.b * 0.9) + p.a)), 6);
        star(ctx, p.x, p.y, 1 + 2.2 * k, rgb, 0.18 + 0.8 * k);
      }
      break;
    }
    case 'swirl': {
      // the galaxy's glow breathes, and a faint spiral of motes turns with it, very slowly
      const [cx, cy] = e.at;
      softDot(ctx, cx, cy, e.radius * 0.55, '225,205,255', 0.12 + 0.08 * Math.sin(t * 0.7));
      const rot = t * (Math.PI * 2 / 90);
      for (let arm = 0; arm < 2; arm++) {
        for (let i = 0; i < 16; i++) {
          const f = i / 16, rr = 5 + f * e.radius, th = rot + arm * Math.PI + f * 4.2;
          const a = 0.3 * (1 - f) * (0.6 + 0.4 * Math.sin(t * 1.3 + i));
          ctx.fillStyle = `rgba(235,220,255,${a})`;
          ctx.fillRect(cx + Math.cos(th) * rr - 0.7, cy + Math.sin(th) * rr * 0.62 - 0.7, 1.4, 1.4);
        }
      }
      break;
    }
    case 'glow': {
      let k = 0.75 + 0.25 * Math.sin(t * Math.PI * 2 / e.period);
      if (e.flicker) {
        // steady most of the time; once a period, a quick stutter of two or three dips (never a strobe)
        const ph = (t % e.period) / e.period;
        k = ph > 0.9 && ph < 0.96 ? 0.35 + 0.65 * Math.abs(Math.sin(ph * 160)) : 0.9 + 0.1 * Math.sin(t * 1.3);
      }
      softDot(ctx, e.at[0], e.at[1], e.radius, e.color, e.alpha * k);
      break;
    }
    case 'blink': {
      const ph = t % e.every;
      const k = ph < 0.12 ? Math.sin(ph / 0.12 * Math.PI) : ph > 0.32 && ph < 0.44 ? 0.7 * Math.sin((ph - 0.32) / 0.12 * Math.PI) : 0;
      if (k > 0) { softDot(ctx, e.at[0], e.at[1], 4, e.color, 0.55 * k); ctx.fillStyle = `rgba(255,220,210,${0.9 * k})`; ctx.fillRect(e.at[0] - 0.6, e.at[1] - 0.6, 1.2, 1.2); }
      break;
    }
    case 'glints': {
      for (const p of live.p) {
        let k = (t - p.born) / p.life;
        if (k >= 1) { [p.x, p.y] = inBox(r, e.area); p.born = t + r() * 1.5; p.life = 0.7 + r() * 0.9; k = -1; }
        if (k < 0) continue;
        const a = 0.8 * Math.sin(k * Math.PI);
        ctx.fillStyle = `rgba(255,252,235,${a})`;
        ctx.fillRect(p.x - 2, p.y, 4, 1);
        ctx.fillStyle = `rgba(255,252,235,${a * 0.45})`;
        ctx.fillRect(p.x - 4, p.y + 0.2, 8, 0.6);
      }
      break;
    }
    case 'bubbles': {
      for (const p of live.p) {
        if (p.y < e.area[1] || p.born < 0) { p.y = p.born < 0 ? lerp(e.area[1], e.area[3], r()) : e.area[3] - r() * 20; p.x = lerp(e.area[0], e.area[2], r()); p.born = t; p.b = r(); }
        p.y -= dt * (5 + p.b * 7);
        const x = p.x + Math.sin(t * 2 + p.a) * 1.2;
        const fade = Math.min(1, (p.y - e.area[1]) / 30, (e.area[3] - p.y) / 15 + 0.2);
        const s = 0.6 + p.b * 0.8;
        ctx.strokeStyle = `rgba(200,245,255,${0.6 * Math.max(0, fade)})`;
        ctx.lineWidth = 0.5;
        ctx.beginPath(); ctx.arc(x, p.y, s, 0, Math.PI * 2); ctx.stroke();
      }
      break;
    }
    case 'rays': {
      e.from.forEach(([x, y], i) => {
        const a = 0.06 + 0.05 * Math.sin(t * 0.5 + i * 2.1);
        const g = ctx.createLinearGradient(x, y, x + 14, e.to);
        g.addColorStop(0, `rgba(190,245,255,${a})`);
        g.addColorStop(1, 'rgba(190,245,255,0)');
        ctx.fillStyle = g;
        const w = e.width * (0.8 + 0.2 * Math.sin(t * 0.37 + i));
        ctx.beginPath();
        ctx.moveTo(x - w / 2, y); ctx.lineTo(x + w / 2, y); ctx.lineTo(x + 14 + w, e.to); ctx.lineTo(x + 14 - w, e.to);
        ctx.closePath(); ctx.fill();
      });
      break;
    }
    case 'clouds': {
      e.puffs.forEach(([x, y, rad], i) => {
        const dx = e.drift * Math.sin(t / (11 + i * 2) + i * 1.7);
        softDot(ctx, x + dx, y, rad, '255,236,244', 0.22);
        softDot(ctx, x + dx * 0.6 + rad * 0.5, y + 2, rad * 0.7, '255,226,238', 0.1);
      });
      break;
    }
    case 'fireflies': {
      for (const p of live.p) {
        const [x0, y0, x1, y1] = e.area;
        const cx = lerp(x0, x1, 0.5 + 0.42 * Math.sin(t * (0.11 + p.b * 0.07) + p.a));
        const cy = lerp(y0, y1, 0.5 + 0.42 * Math.sin(t * (0.08 + p.b * 0.05) + p.a * 1.9));
        const x = cx + 3 * Math.sin(t * 1.3 + p.a), y = cy + 2 * Math.sin(t * 1.7 + p.b * 5);
        const blink = Math.pow(Math.max(0, Math.sin(t * (0.9 + p.b * 0.6) + p.a * 3)), 3);
        softDot(ctx, x, y, 5, '215,255,130', 0.5 * blink);
        ctx.fillStyle = `rgba(245,255,190,${0.95 * blink})`;
        ctx.fillRect(x - 0.7, y - 0.7, 1.4, 1.4);
      }
      break;
    }
    case 'smoke': {
      const per = live.p.length / e.from.length;
      live.p.forEach((p, i) => {
        const src = e.from[Math.floor(i / per)];
        const life = 6;
        let k = (t - p.born) / life;
        if (k >= 1 || k < 0) { p.born = t - (k < 0 ? r() * life : 0); k = (t - p.born) / life; }
        const x = src[0] + e.drift[0] * k * life + Math.sin(k * 4 + p.a) * 1.5;
        const y = src[1] + e.drift[1] * k * life;
        softDot(ctx, x, y, 2 + k * 7, '205,190,178', 0.3 * Math.sin(Math.min(1, k * 1.4) * Math.PI) * (1 - k));
      });
      break;
    }
    case 'sparkle': {
      if (t >= live.next) {
        const [x, y] = inBox(r, e.area);
        live.p = [{ x, y, a: 0, b: 0, born: t, life: 0.9 }];
        live.next = t + lerp(e.every[0], e.every[1], r());
      }
      const p = live.p[0];
      if (!p) break;
      const k = (t - p.born) / p.life;
      if (k < 1) {
        const s = Math.sin(k * Math.PI);
        softDot(ctx, p.x, p.y, 6, '200,240,255', 0.35 * s);
        star(ctx, p.x, p.y, 1 + 4 * s, '235,250,255', s);
      }
      break;
    }
    case 'motes': {
      for (const p of live.p) {
        p.y += (e.fall ? 1 : -1) * dt * (1 + p.b * 1.5);
        p.x += Math.sin(t * 0.4 + p.a) * dt * (e.fall ? 3 : 1.5);
        if (!e.fall && p.y < e.area[1]) { p.y = e.area[3]; p.x = lerp(e.area[0], e.area[2], r()); }
        if (e.fall && p.y > e.area[3]) { p.y = e.area[1]; p.x = lerp(e.area[0], e.area[2], r()); }
        const a = (e.fall ? 0.75 : 0.5) * (0.5 + 0.5 * Math.sin(t * (0.7 + p.b) + p.a));
        const z = e.size ?? 1;
        ctx.fillStyle = `rgba(${e.color},${a})`;
        ctx.fillRect(p.x - z / 2, p.y - z / 2, z, z);
      }
      break;
    }
  }
}

function drawLights(ctx: CanvasRenderingContext2D, t: number, still: boolean) {
  LIGHTS.forEach((l, i) => {
    const w = still ? 0.6 : wobble(t * (l.candle ? 1.15 : 0.55), i * 1.9);
    const [x, y] = l.at;
    softDot(ctx, x, y, l.radius * (0.92 + 0.12 * w), '255,176,88', (l.candle ? 0.1 : 0.08) + 0.16 * w);
    softDot(ctx, x, y, l.candle ? 3.2 : 5, '255,226,160', 0.18 + 0.22 * w);
  });
}

/** Draws the dust near a lantern only: its brightness falls off with distance to the nearest light. */
function drawDust(ctx: CanvasRenderingContext2D, dust: Live, t: number, dt: number, r: () => number) {
  const [x0, y0, x1, y1] = DUST.area;
  for (const p of dust.p) {
    p.y -= dt * (0.8 + p.b * 1.6);
    p.x += Math.sin(t * 0.3 + p.a) * dt * 2.2;
    if (p.y < y0) { p.y = y1; p.x = lerp(x0, x1, r()); }
    let near = 0;
    for (const l of LIGHTS) {
      const d = Math.hypot(p.x - l.at[0], p.y - l.at[1]) / (l.radius * 2.4);
      if (d < 1) near = Math.max(near, 1 - d);
    }
    if (near <= 0) continue;
    ctx.fillStyle = `rgba(255,222,160,${0.75 * near * (0.6 + 0.4 * Math.sin(t * 1.7 + p.a))})`;
    ctx.fillRect(p.x - 0.5, p.y - 0.5, 1, 1);
  }
}

/** Lantern Glass's bloom: a wide warm halo round every light, breathing with its flame (static under reduced motion). */
function drawBloom(ctx: CanvasRenderingContext2D, t: number, still: boolean) {
  LIGHTS.forEach((l, i) => {
    const w = still ? 0.6 : wobble(t * (l.candle ? 0.9 : 0.42), i * 2.7 + 1);
    softDot(ctx, l.at[0], l.at[1], l.radius * (3 + 0.35 * w), '255,168,78', 0.05 + 0.06 * w);
  });
}

/** Lantern Glass's motes: warm dust rising through the whole lower room (the DUST above only shows near a light). */
const MOTES = { area: [120, 380, 1260, 768] as Box, count: 34, rise: 240 };
function drawMotes(ctx: CanvasRenderingContext2D, motes: Live, t: number, r: () => number) {
  const [x0, y0, x1, y1] = MOTES.area;
  for (const p of motes.p) {
    let k = (t - p.born) / p.life;
    if (k >= 1) { p.x = lerp(x0, x1, r()); p.y = lerp(y0 + (y1 - y0) * 0.35, y1, r()); p.born = t; p.life = 7 + r() * 6; k = 0; }
    if (k < 0) continue;
    const x = p.x + Math.sin(t * 0.5 + p.a) * 6 + (p.b - 0.5) * 50 * k, y = p.y - MOTES.rise * k;
    const a = Math.min(1, k / 0.15) * Math.min(1, (1 - k) / 0.3) * (0.55 + 0.45 * Math.sin(t * 1.9 + p.a));
    softDot(ctx, x, y, 3.2, '255,205,130', 0.35 * a);
    ctx.fillStyle = `rgba(255,236,190,${0.9 * a})`;
    ctx.fillRect(x - 0.6, y - 0.6, 1.2, 1.2);
  }
}

/** The life layer for the splash picture. Place it inside the element that shows the picture (it fills that box).
 *  `bloom` (the splash, Lantern Glass): wide halos on the lanterns and candles, and motes rising through the room. */
export function GalleryLife({ src, position = [0.5, 0.5], bloom = false }: { src: string; position?: [number, number]; bloom?: boolean }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current;
    const ctx = c?.getContext('2d');
    if (!c || !ctx) return;
    const reduced = !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    const demo = new URLSearchParams(window.location.search).has('galleryDemo');
    const r = rng(1376);
    const state = makeState(r, demo);
    const dust: Live = { p: Array.from({ length: DUST.count }, () => { const [x, y] = inBox(r, DUST.area); return { x, y, a: r() * 6.28, b: r(), born: 0, life: 1 }; }), next: 0 };
    const motes: Live = { p: Array.from({ length: bloom ? MOTES.count : 0 }, () => { const [x, y] = inBox(r, MOTES.area); return { x, y, a: r() * 6.28, b: r(), born: -r() * 12, life: 7 + r() * 6 }; }), next: 0 };
    let nat = { w: REF.w, h: REF.h };
    let cw = 0, ch = 0, dpr = 1;
    const size = () => {
      dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      cw = c.clientWidth; ch = c.clientHeight;
      c.width = Math.max(1, Math.round(cw * dpr)); c.height = Math.max(1, Math.round(ch * dpr));
    };
    // the cover crop: the picture scaled to cover the box, placed at `position`; then picture pixels (REF) → box pixels
    const cover = () => {
      const s = Math.max(cw / nat.w, ch / nat.h);
      const dw = nat.w * s, dh = nat.h * s;
      const k = dw / REF.w;
      ctx.setTransform(dpr * k, 0, 0, dpr * (dh / REF.h), dpr * (cw - dw) * position[0], dpr * (ch - dh) * position[1]);
    };
    let raf = 0, last = -1, t0 = performance.now(), paused = 0;
    const frame = (now: number, still = false) => {
      const t = still ? 0 : (now - t0) / 1000;
      const dt = last < 0 ? 0 : Math.min(0.1, t - last);
      last = t;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, c.width, c.height);
      cover();
      ctx.globalCompositeOperation = 'lighter';
      if (bloom) drawBloom(ctx, t, still);
      drawLights(ctx, t, still);
      if (still) return;
      drawDust(ctx, dust, t, dt, r);
      if (bloom) drawMotes(ctx, motes, t, r);
      for (const p of PAINTINGS) {
        ctx.save();
        clip(ctx, p.frame);
        for (const e of p.effects) drawEffect(ctx, e, state.get(e)!, t, dt, r, demo);
        ctx.restore();
      }
    };
    const FRAME_MS = 1000 / 30;
    let lastDraw = 0;
    const loop = () => {
      raf = requestAnimationFrame(loop);
      const now = performance.now();
      if (now - lastDraw < FRAME_MS - 2) return;
      lastDraw = now;
      frame(now);
    };
    const start = () => { if (!raf && !reduced && !document.hidden) { if (paused) { t0 += performance.now() - paused; paused = 0; } raf = requestAnimationFrame(loop); } };
    const stop = () => { if (raf) { cancelAnimationFrame(raf); raf = 0; paused = performance.now(); } };
    const onVis = () => (document.hidden ? stop() : start());
    const ro = new ResizeObserver(() => { size(); if (reduced) frame(0, true); });
    size();
    ro.observe(c);
    const img = new Image();
    img.onload = () => { if (img.naturalWidth && img.naturalHeight) nat = { w: img.naturalWidth, h: img.naturalHeight }; if (reduced) frame(0, true); };
    img.src = src;
    if (reduced) frame(0, true); else start();
    document.addEventListener('visibilitychange', onVis);
    // ?galleryDemo: a recorder can stop the clock and draw any moment (seconds since the start), frame by frame
    if (demo) (window as unknown as Record<string, unknown>).__galleryAt = (sec: number) => { stop(); paused = 0; frame(t0 + sec * 1000); };
    return () => { stop(); ro.disconnect(); document.removeEventListener('visibilitychange', onVis); img.onload = null; };
  }, [src, position[0], position[1], bloom]);
  return <canvas ref={ref} data-gallery-life aria-hidden="true" style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', pointerEvents: 'none' }} />;
}
