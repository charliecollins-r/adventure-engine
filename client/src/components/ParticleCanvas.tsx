import { useEffect, useMemo, useRef } from 'react';
import type { ParticleEmitter } from '../engine/types';
import { ParticleSystem, brightPoints, fillRuns, resolveEmitters, type DrawParticle } from '../engine/particles';

/**
 * view.particles, drawn: one canvas per layer that has emitters ("back" over the painting and behind sprites, "front"
 * over everything), stepped once a frame by requestAnimationFrame and stopped while the tab is hidden. It lives inside
 * GameView, so the camera moves (enter_camera, camera_drift, camera_zoom) carry it with the painting.
 * Pixel-art games (`pixelWidth`) draw on a canvas one game pixel per canvas pixel, in hard cells, scaled up pixelated.
 */
interface Props {
  viewId: string;
  emitters: ParticleEmitter[] | undefined;
  /** Which emitters show now (their `when` holds), one per emitter. */
  active: boolean[];
  /** setting.pixel_art width (game pixels across), or null for a painted game. */
  pixelWidth: number | null;
  /** The view's painting, for anchor "bright" emitters. */
  backgroundUrl: string | null;
  backgroundFit?: 'cover' | 'contain';
  zBack: number;
  zFront: number;
}

const reducedMotion = () => {
  try { return !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches; } catch { return false; }
};

/** Painted games draw at twice the 960x540 picture, so full screen at 1920x1080 stays sharp. */
const PAINT_SCALE = 2;

export function ParticleCanvas({ viewId, emitters, active, pixelWidth, backgroundUrl, backgroundFit, zBack, zFront }: Props) {
  const backRef = useRef<HTMLCanvasElement>(null);
  const frontRef = useRef<HTMLCanvasElement>(null);
  const activeRef = useRef(active);
  activeRef.current = active;

  const resolved = useMemo(() => resolveEmitters(viewId, emitters), [viewId, emitters]);
  const hasBack = resolved.some((e) => e && e.layer === 'back');
  const hasFront = resolved.some((e) => e && e.layer === 'front');
  const W = pixelWidth ? Math.round(pixelWidth) : 960 * PAINT_SCALE;
  const H = pixelWidth ? Math.round((pixelWidth * 540) / 960) : 540 * PAINT_SCALE;

  useEffect(() => {
    if (!resolved.some(Boolean)) return;
    const system = new ParticleSystem(resolved, { reducedMotion: reducedMotion() });
    const layers: { ctx: CanvasRenderingContext2D; layer: 'back' | 'front' }[] = [];
    for (const [ref, layer] of [[backRef, 'back'], [frontRef, 'front']] as const) {
      const ctx = ref.current?.getContext('2d');
      if (ctx) layers.push({ ctx, layer });
    }
    if (!layers.length) return;
    let raf = 0;
    let last = 0;
    let stopped = false;

    const draw = () => {
      for (const { ctx, layer } of layers) {
        ctx.clearRect(0, 0, W, H);
        const ps = system.particles(layer);
        if (pixelWidth) drawPixel(ctx, ps, W / 960); else drawPainted(ctx, ps);
      }
    };
    const frame = () => {
      if (stopped) return;
      const now = performance.now();
      const dt = last ? (now - last) / 1000 : 0;
      last = now;
      system.step(dt, activeRef.current);
      draw();
      raf = requestAnimationFrame(frame);
    };
    const start = () => {
      if (stopped) return;
      cancelAnimationFrame(raf);
      last = 0;
      if (system.animates) raf = requestAnimationFrame(frame);
      else { system.step(0, activeRef.current); draw(); }
    };
    const onVisibility = () => { if (document.hidden) cancelAnimationFrame(raf); else start(); };
    document.addEventListener('visibilitychange', onVisibility);

    // anchor "bright": read the painting once, then let those emitters start
    const needs = resolved.map((_, i) => system.needsAnchors(i));
    if (needs.some(Boolean) && backgroundUrl) {
      const img = new Image();
      img.crossOrigin = 'anonymous';
      img.onload = () => {
        if (stopped) return;
        try {
          const c = document.createElement('canvas');
          c.width = 960; c.height = 540;
          const g = c.getContext('2d', { willReadFrequently: true });
          if (!g) return;
          const s = backgroundFit === 'contain' ? Math.min(960 / img.width, 540 / img.height) : Math.max(960 / img.width, 540 / img.height);
          const w = img.width * s, h = img.height * s;
          g.drawImage(img, (960 - w) / 2, (540 - h) / 2, w, h);
          const data = g.getImageData(0, 0, 960, 540).data;
          resolved.forEach((e, i) => { if (e && needs[i]) system.setAnchors(i, brightPoints(data, 960, 540, e.threshold, 50000)); });
          if (!system.animates) start();
        } catch { /* a tainted canvas: those emitters stay off */ }
      };
      img.src = backgroundUrl;
    }
    start();
    return () => {
      stopped = true;
      cancelAnimationFrame(raf);
      document.removeEventListener('visibilitychange', onVisibility);
    };
  }, [resolved, pixelWidth, W, H, backgroundUrl, backgroundFit]);

  if (!hasBack && !hasFront) return null;
  const style = (z: number) => ({ position: 'absolute' as const, top: 0, left: 0, width: '100%', height: '100%', pointerEvents: 'none' as const, zIndex: z });
  return (
    <>
      {hasBack && <canvas ref={backRef} data-particles="back" width={W} height={H} style={style(zBack)} />}
      {hasFront && <canvas ref={frontRef} data-particles="front" width={W} height={H} style={style(zFront)} />}
    </>
  );
}

const rgba = ([r, g, b]: [number, number, number], a: number) => `rgba(${r},${g},${b},${Math.max(0, Math.min(1, a)).toFixed(3)})`;

/** Painted games: soft dots, glints and streaks on a 1920x1080 canvas (960x720 coordinates scaled). */
export function drawPainted(ctx: CanvasRenderingContext2D, ps: DrawParticle[]) {
  const k = PAINT_SCALE, ky = PAINT_SCALE * 0.75;
  for (const p of ps) {
    if (p.alpha <= 0.003) continue;
    const x = p.x * k, y = p.y * ky, r = (p.size * k) / 2;
    if (p.kind === 'flash' && p.fill) {
      // the whole region lit, its inner edges blurred over `size` (the frame's own edges pushed out past it)
      const out = (v: number, max: number) => (v <= 0 ? -p.size * 2 : v >= max ? max + p.size * 2 : v);
      ctx.save();
      ctx.filter = `blur(${((p.size * k) / 2).toFixed(1)}px)`;
      ctx.fillStyle = rgba(p.color, p.alpha);
      ctx.beginPath();
      p.fill.forEach(([fx, fy], i) => { const px = out(fx, 960) * k, py = out(fy, 720) * ky; if (i) ctx.lineTo(px, py); else ctx.moveTo(px, py); });
      ctx.closePath();
      ctx.fill();
      ctx.restore();
      continue;
    }
    if (p.kind === 'flash') {
      const R = p.size * k;
      const g = ctx.createRadialGradient(x, y, 0, x, y, R);
      g.addColorStop(0, rgba(p.color, p.alpha));
      g.addColorStop(0.45, rgba(p.color, p.alpha * 0.45));
      g.addColorStop(1, rgba(p.color, 0));
      ctx.fillStyle = g;
      ctx.fillRect(x - R, y - R, R * 2, R * 2);
      continue;
    }
    if (p.tx !== undefined && p.ty !== undefined) {
      const tx = p.tx * k, ty = p.ty * ky;
      const g = ctx.createLinearGradient(tx, ty, x, y);
      g.addColorStop(0, rgba(p.color, 0));
      g.addColorStop(0.6, rgba(p.color, p.alpha * 0.35));
      g.addColorStop(1, rgba(p.color, p.alpha));
      ctx.strokeStyle = g;
      ctx.lineCap = 'round';
      if (p.kind === 'shooting_star') {
        // a faint wide glow under the bright core, so the tail tapers from soft to sharp
        ctx.globalAlpha = 0.35;
        ctx.lineWidth = Math.max(2, r * 3);
        ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(x, y); ctx.stroke();
        ctx.globalAlpha = 1;
      }
      ctx.lineWidth = Math.max(1, r * 1.1);
      ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(x, y); ctx.stroke();
      if (p.kind === 'shooting_star') {
        // the head: a bright core in a small halo
        const h = ctx.createRadialGradient(x, y, 0, x, y, r * 4);
        h.addColorStop(0, rgba([255, 255, 255], p.alpha));
        h.addColorStop(0.25, rgba(p.color, p.alpha * 0.55));
        h.addColorStop(1, rgba(p.color, 0));
        ctx.fillStyle = h;
        ctx.fillRect(x - r * 4, y - r * 4, r * 8, r * 8);
      }
      continue;
    }
    if (p.puff && p.solid) {
      // a solid puff (a flame's cell): one hard disc
      ctx.fillStyle = rgba(p.color, p.alpha);
      ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
      continue;
    }
    if (p.puff) {
      // a soft round puff: solid in the middle, thinning to nothing at its edge
      const g = ctx.createRadialGradient(x, y, 0, x, y, r);
      g.addColorStop(0, rgba(p.color, p.alpha));
      g.addColorStop(0.6, rgba(p.color, p.alpha * 0.8));
      g.addColorStop(1, rgba(p.color, 0));
      ctx.fillStyle = g;
      ctx.fillRect(x - r, y - r, r * 2, r * 2);
      continue;
    }
    // a dot in a faint halo; a bright twinkle also throws a thin cross glint
    const halo = ctx.createRadialGradient(x, y, 0, x, y, r * 3);
    halo.addColorStop(0, rgba(p.color, p.alpha));
    halo.addColorStop(0.33, rgba(p.color, p.alpha * 0.5));
    halo.addColorStop(1, rgba(p.color, 0));
    ctx.fillStyle = halo;
    ctx.fillRect(x - r * 3, y - r * 3, r * 6, r * 6);
    if (p.kind === 'twinkle' && p.size >= 1.8 && p.alpha > 0.35) {
      const L = r * 5 * p.alpha;
      ctx.strokeStyle = rgba(p.color, p.alpha * 0.45);
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x - L, y); ctx.lineTo(x + L, y); ctx.moveTo(x, y - L); ctx.lineTo(x, y + L); ctx.stroke();
    }
  }
}

/** A drift puff in a pixel-art game: its centre and radius snapped to whole game pixels (so a growing puff steps up a
 *  pixel at a time instead of shimmering between half cells), solid inside 0.6 of its radius, a step thinner out to its
 *  ragged edge. Shared by view.particles and the intro's particles effects. */
export function drawPuffCells(ctx: CanvasRenderingContext2D, p: { x: number; y: number; size: number; color: [number, number, number]; solid?: boolean },
  unit: number, a: number, step: (a: number) => number) {
  const R = Math.max(1, Math.round((p.size * unit) / 2));
  const ox = Math.round(p.x * unit), oy = Math.round(p.y * 0.75 * unit);
  for (let dy = -R; dy < R; dy++) for (let dx = -R; dx < R; dx++) {
    const d = Math.hypot(dx + 0.5, dy + 0.5) / R;
    if (d > 1) continue;
    const ca = step(a * (d < 0.6 || p.solid ? 1 : 0.5));
    if (ca <= 0) continue;
    ctx.fillStyle = rgba(p.color, ca);
    ctx.fillRect(ox + dx, oy + dy, 1, 1);
  }
}

/** Pixel-art games: whole game pixels only (hard cells, alpha in four steps), no anti-aliased edges. */
export function drawPixel(ctx: CanvasRenderingContext2D, ps: DrawParticle[], unit: number) {
  const step = (a: number) => Math.round(Math.max(0, Math.min(1, a)) * 4) / 4;
  const cell = (x: number, y: number): [number, number] => [Math.floor(x * unit), Math.floor(y * 0.75 * unit)];
  for (const p of ps) {
    const a = step(p.alpha);
    if (a <= 0 && !p.fill) continue;
    const s = Math.max(1, Math.round(p.size * unit));
    const [cx, cy] = cell(p.x, p.y);
    if (p.kind === 'flash' && p.fill) {
      // the whole region lit in whole cells, stepped down in eighths over its inner edges, its alpha in 64ths (a faint
      // wash: coarser steps rounded the stepped edge to one hard step): lightning lighting a sky or a window's glass
      const fine = (v: number) => Math.round(Math.max(0, Math.min(1, v)) * 64) / 64;
      let last = -1;
      for (const r of fillRuns(p.fill, p.size, unit)) {
        const ca = fine(p.alpha * r.factor);
        if (ca <= 0) continue;
        if (ca !== last) { ctx.fillStyle = rgba(p.color, ca); last = ca; }
        ctx.fillRect(r.x, r.y, r.w, 1);
      }
      continue;
    }
    if (p.kind === 'flash') {
      const R = Math.max(1, Math.round(p.size * unit));
      for (let dy = -R; dy <= R; dy++) for (let dx = -R; dx <= R; dx++) {
        const d = Math.hypot(dx, dy) / R;
        if (d > 1) continue;
        const ca = step(a * (d < 0.4 ? 1 : d < 0.75 ? 0.5 : 0.25));
        if (ca <= 0) continue;
        ctx.fillStyle = rgba(p.color, ca);
        ctx.fillRect(cx + dx, cy + dy, 1, 1);
      }
      continue;
    }
    if (p.tx !== undefined && p.ty !== undefined) {
      const [tx, ty] = cell(p.tx, p.ty);
      const n = Math.max(Math.abs(cx - tx), Math.abs(cy - ty));
      for (let i = 0; i <= n; i++) {
        const f = n ? i / n : 1;
        const ca = step(a * f);
        if (ca <= 0) continue;
        ctx.fillStyle = rgba(p.color, ca);
        ctx.fillRect(Math.round(tx + (cx - tx) * f), Math.round(ty + (cy - ty) * f), s, s);
      }
      continue;
    }
    if (p.puff) {
      drawPuffCells(ctx, p, unit, a, step);
      continue;
    }
    ctx.fillStyle = rgba(p.color, a);
    ctx.fillRect(cx, cy, s, s);
    if (p.kind === 'twinkle' && a >= 0.75) {
      ctx.fillStyle = rgba(p.color, step(a * 0.5));
      ctx.fillRect(cx - s, cy, s, s); ctx.fillRect(cx + s, cy, s, s); ctx.fillRect(cx, cy - s, s, s); ctx.fillRect(cx, cy + s, s, s);
    }
  }
}
