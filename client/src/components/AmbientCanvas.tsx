import { useRef, useEffect, useMemo } from 'react';
import type { AmbientLighting } from '../engine/types';
import { lightCentre } from '../engine/lightCentre';
import { circleReachesBox, flickerAt, lightingForBox, type LightBox } from '../engine/foregroundLight';

interface AmbientCanvasProps {
  lighting?: AmbientLighting;
  width: number;
  height: number;
  /** The hero's feet on the canvas (px), read every frame: lights with `follow: "hero"` are drawn there. */
  heroRef?: { current: { x: number; y: number } | null };
  /** A copy of the room's light drawn over a view.foreground mask: the mask's box on the canvas (whole px of
   *  width × height; the canvas covers only it, `foregroundLight.maskBox`), its clip-path in percent of that box and
   *  its z-index, so the painting redrawn in front of the hero is lit as the painting under it is (a dusk room's
   *  foreground no longer shows as a box of daylight). Only the lights that can reach the box are drawn, and none
   *  at all (no canvas) when none can. Every canvas draws from the same clock, so they match frame for frame. */
  box?: LightBox;
  clipPath?: string;
  zIndex?: number;
}

export function AmbientCanvas({ lighting: roomLighting, width, height, heroRef, box, clipPath, zIndex = 1 }: AmbientCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const animRef = useRef<number>(0);
  const bx = box?.x ?? 0, by = box?.y ?? 0, bw = box?.w ?? width, bh = box?.h ?? height;
  const boxed = !!box;
  // over a mask: only the lights that can land on its box (kept by reference while the room's lighting is the same)
  const lighting = useMemo(() => (boxed ? lightingForBox(roomLighting, { x: bx, y: by, w: bw, h: bh }, width, height)
    ?? undefined : roomLighting), [roomLighting, boxed, bx, by, bw, bh, width, height]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !lighting) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const area: LightBox = { x: bx, y: by, w: bw, h: bh };
    // canvas px are the room canvas's px moved by the box's corner, so a gradient lands on the same pixels
    ctx.setTransform(1, 0, 0, 1, -bx, -by);

    const render = (time: number) => {
      const t = time / 1000;
      ctx.clearRect(bx, by, bw, bh);

      const flickerMul = lighting.flicker ? flickerAt(t) : 1;

      for (const light of lighting.lights) {
        const at = lightCentre(light, width, height, heroRef?.current ?? null);
        if (!at) continue;
        const [cx, cy] = at;

        const phase = light.phase ?? 0;
        const pulse1 = Math.sin(t * light.pulse_speed * Math.PI * 2 + phase);
        const pulse2 = Math.sin(t * light.pulse_speed * 1.7 * Math.PI * 2 + phase + 1.3) * 0.3;
        const pulse = (pulse1 + pulse2) / 1.3;

        const alpha = (light.alpha + light.alpha * light.pulse_amount * pulse) * flickerMul;
        const radius = light.radius * Math.max(width, height) * (1 + pulse * 0.08);
        if (!(radius > 0) || !circleReachesBox(cx, cy, radius, area)) continue;

        const gradient = ctx.createRadialGradient(cx, cy, 0, cx, cy, radius);
        const [r, g, b] = light.color;
        gradient.addColorStop(0, `rgba(${r},${g},${b},${alpha})`);
        gradient.addColorStop(0.4, `rgba(${r},${g},${b},${alpha * 0.5})`);
        gradient.addColorStop(1, `rgba(${r},${g},${b},0)`);

        ctx.fillStyle = gradient;
        // only the light's own square within the canvas: past its radius the gradient is transparent, so the
        // picture is the same as a fill of the whole canvas, for a fraction of the work
        const x0 = Math.max(bx, Math.floor(cx - radius)), y0 = Math.max(by, Math.floor(cy - radius));
        const x1 = Math.min(bx + bw, Math.ceil(cx + radius)), y1 = Math.min(by + bh, Math.ceil(cy + radius));
        if (x1 > x0 && y1 > y0) ctx.fillRect(x0, y0, x1 - x0, y1 - y0);
      }

      animRef.current = requestAnimationFrame(render);
    };

    // the first frame now, not on the next animation frame: a lighting change (a phase's lighting_variants) shows at
    // once, and a held clock (the tour's paused shots, a backgrounded tab) never leaves the last room's light up
    render(performance.now());

    return () => {
      cancelAnimationFrame(animRef.current);
    };
  }, [lighting, width, height, heroRef, bx, by, bw, bh]);

  if (!lighting) return null;

  return (
    <canvas
      ref={canvasRef}
      width={bw}
      height={bh}
      data-foreground-light={boxed ? '' : undefined}
      style={{
        position: 'absolute',
        top: boxed ? `${(by / height) * 100}%` : 0,
        left: boxed ? `${(bx / width) * 100}%` : 0,
        width: boxed ? `${(bw / width) * 100}%` : '100%',
        height: boxed ? `${(bh / height) * 100}%` : '100%',
        pointerEvents: 'none',
        zIndex,
        clipPath,
        mixBlendMode: lighting.blend === 'screen' ? 'screen' : undefined,
      }}
    />
  );
}
