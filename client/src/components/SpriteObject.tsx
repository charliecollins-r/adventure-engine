import { useState, useEffect, useRef, useContext, useId, type CSSProperties } from 'react';
import { useGridSnap, PixelGrid } from '../pixelArt';
import type { ObjectSprite, CharacterShadow, SpriteGlow } from '../engine/types';
import { Mouth, useSpriteMouth } from './Mouth';
import { TalkOverlayPatch, preloadOverlay } from './TalkOverlayPatch';
import { resolveAsset } from '../engine/assetResolver';
import { withGrain } from '../spriteGrain';
import { TetherLine } from './TetherLine';
import { objectBehind } from '../engine/tetherPath';

interface SpriteObjectProps {
  sprite: ObjectSprite;
  shadow?: CharacterShadow;
  adventureId: string;
  x: number;
  y: number;
  scaleX: number;
  scaleY: number;
  cursor: string;
  onClick: () => void;
  /** Draw the room's glimmer glint over the sprite (visual.animation "glimmer": a pickup worth noticing). */
  glint?: boolean;
  /** Object ID, exposed as data-object-id for automated playtests. */
  objectId?: string;
  /** Walking views: z-index in the shared depth layer (sorted by the sprite's base). */
  layerZ?: number;
  /** Not clickable: clicks go through to whatever is behind it (a patrol walking past). */
  passThrough?: boolean;
  /** 0..1, for fading in or out. Default 1. */
  opacity?: number;
  /** Exposed as data-patrol for automated playtests. */
  patrolId?: string;
  /** Show this frame instead of animating (sprite.frame_when / sync_cycle, worked out by the engine). */
  fixedFrame?: number;
  /** play_animation `frames`: played once at `fps` when this sprite mounts (each run remounts it), then its own loop. */
  once?: { frames: number[]; fps: number };
  /** The view's sprite_filter (lights the sprite like the room); the sprite's own `filter` wins, "none" opts out. */
  roomFilter?: string;
  /** setting/view sprite_grain in force: paper grain on this sprite (unless its `grain: false` or `filter: "none"`). */
  grain?: boolean;
  /** Seconds: the object was just hidden and this is its last look, fading out (sprite.fade_out). Takes no clicks. */
  fadingOut?: number;
  /** Seconds a fade_in waits (a pose figure after the one leaving has gone: poseFade.ts); read at mount. */
  fadeDelay?: number;
  /** sprite.glow, when its `when` holds (the engine decides): a halo and brightening that swell and fade. */
  glow?: SpriteGlow;
  /** sprite.frame_sounds: called with the sound (a setting.sounds key or a file) each time its frame shows. */
  onFrameSound?: (sound: string) => void;
}

/** A number from adventure JSON (a package may hold anything), or the default. */
const num = (v: unknown, fallback: number) => { const n = Number(v ?? fallback); return Number.isFinite(n) ? n : fallback; };
/** A colour channel from adventure JSON: a whole number 0-255. */
const channel = (v: unknown, fallback: number) => Math.max(0, Math.min(255, Math.round(num(v, fallback))));

/** sprite.glow as CSS: keyframes between the dim and the bright look, on top of the sprite's own filter. With `pixel`
 *  (setting.pixel_art) only the brightening is a filter: the halo is drawn by pixelGlowRings() on the game grid. */
export function glowCss(glow: SpriteGlow, baseFilter: string | undefined, scale: number, pixel = false): { name: string; css: string; period: number } {
  const [r, g, b] = [channel(glow.color?.[0], 255), channel(glow.color?.[1], 60), channel(glow.color?.[2], 40)];
  const radius = num(glow.radius, 12) * scale, bright = num(glow.brightness, 1.5), low = Math.max(0, Math.min(1, num(glow.low, 0.35)));
  const period = Math.max(0.05, num(glow.period, 1.2));
  // a bright rim and a soft halo: three stacked drop-shadows (each spreads the last), swelling with k
  const look = (k: number) => {
    const rad = radius * (0.4 + 0.6 * k), alpha = (0.4 + 0.6 * k).toFixed(2);
    const shadow = (f: number) => `drop-shadow(0 0 ${(rad * f).toFixed(1)}px rgba(${r},${g},${b},${alpha}))`;
    const brightness = `brightness(${(1 + (bright - 1) * k).toFixed(3)})`;
    return `${baseFilter ? baseFilter + ' ' : ''}${brightness}${pixel ? '' : ` ${shadow(0.2)} ${shadow(0.45)} ${shadow(1)}`}`;
  };
  const name = `ae-glow-${[pixel ? 'px' : 'soft', r, g, b, radius.toFixed(1), bright, low, baseFilter ?? ''].join('-').replace(/[^a-zA-Z0-9-]/g, '_')}`;
  return { name, period, css: `@keyframes ${name} { 0%, 100% { filter: ${look(low)}; } 50% { filter: ${look(1)}; } }` };
}

/** One ring of a pixel-grid glow: the sprite's outline grown by `reach` CSS px (a whole number of game pixels), its
 *  corners cut by one game pixel (`cut`), so the rings step outward like a lamp's light drawn by hand. */
export interface GlowRing { reach: number; cut: number; alpha: number }

/**
 * sprite.glow in a pixel-art game: up to three rings of falling strength round the sprite's own pixels, each a whole
 * number of game pixels thick (the radius shared out between them), on the game grid instead of a blur. `grid` is
 * one game pixel in CSS px at stage scale 1 (PixelGrid), `scale` the picture's scale (scaleX). Each ring's `alpha` is
 * what is drawn for that ring alone, so painted inner over outer the bands read about 0.55, 0.32 and 0.15.
 */
export function pixelGlowRings(glow: SpriteGlow, grid: number, scale: number): { rings: GlowRing[]; pad: number } {
  const radiusGame = Math.min(64, Math.max(1, (num(glow.radius, 12) * scale) / grid));  // the reach in game pixels
  const n = Math.min(3, Math.max(1, Math.round(radiusGame)));
  const thick = Math.max(1, Math.round(radiusGame / n));                 // game pixels per ring
  const shown = [[0.45], [0.5, 0.22], [0.55, 0.32, 0.15]][n - 1];        // each band as seen, inner to outer
  const rings: GlowRing[] = [];
  let under = 0;                                                         // what the outer rings already give
  for (let i = n - 1; i >= 0; i--) {
    const alpha = under >= 1 ? 0 : Math.max(0, 1 - (1 - shown[i]) / (1 - under));
    rings.unshift({ reach: (i + 1) * thick * grid, cut: i + 1 > 1 || thick > 1 ? grid : 0, alpha: +alpha.toFixed(3) });
    under = shown[i];
  }
  return { rings, pad: n * thick * grid + grid };
}

/** The SVG filter that draws pixelGlowRings(): each ring a dilation of the sprite's alpha, made hard-edged and set to
 *  its strength, merged outer first and filled with the glow's colour. The sprite itself is drawn over it. */
function PixelGlowFilter({ id, glow, rings }: { id: string; glow: SpriteGlow; rings: GlowRing[] }) {
  const [r, g, b] = [channel(glow.color?.[0], 255), channel(glow.color?.[1], 60), channel(glow.color?.[2], 40)];
  return (
    <svg width="0" height="0" aria-hidden style={{ position: 'absolute' }}>
      <filter id={id} x="0" y="0" width="100%" height="100%" colorInterpolationFilters="sRGB">
        {rings.map((ring, i) => {
          const a = ring.reach, c = Math.max(ring.cut ? a - ring.cut : a, 1);
          return [
            <feMorphology key={`w${i}`} in="SourceAlpha" operator="dilate" radius={`${a} ${c}`} result={`w${i}`} />,
            <feMorphology key={`h${i}`} in="SourceAlpha" operator="dilate" radius={`${c} ${a}`} result={`h${i}`} />,
            <feMerge key={`u${i}`} result={`u${i}`}><feMergeNode in={`w${i}`} /><feMergeNode in={`h${i}`} /></feMerge>,
            <feComponentTransfer key={`r${i}`} in={`u${i}`} result={`r${i}`}><feFuncA type="discrete" tableValues={`0 ${ring.alpha}`} /></feComponentTransfer>,
          ];
        })}
        <feMerge result="m">{rings.map((_, i) => <feMergeNode key={i} in={`r${i}`} />).reverse()}</feMerge>
        <feFlood floodColor={`rgb(${r},${g},${b})`} />
        <feComposite in2="m" operator="in" />
      </filter>
    </svg>
  );
}

// When the current room was entered. A sprite with fade_in fades only when it appears while the player is in the
// room (the chest lid lifting), not when the room is entered with it already showing (back from a close-up).
let viewEnteredAt = 0;
export function markViewEntered() { viewEnteredAt = performance.now(); }

export function SpriteObject({
  sprite,
  shadow,
  adventureId,
  x,
  y,
  scaleX,
  scaleY,
  cursor,
  onClick,
  glint,
  objectId,
  layerZ,
  passThrough,
  opacity,
  roomFilter,
  grain,
  patrolId,
  fixedFrame,
  once: onceProp,
  fadingOut,
  fadeDelay,
  glow,
  onFrameSound,
}: SpriteObjectProps) {
  const [currentFrame, setCurrentFrame] = useState(0);
  // play_animation `frames`: the one-shot reaction, kept from mount (the engine stops offering it once it has played)
  const [once] = useState(() => (onceProp && onceProp.frames.length ? onceProp : undefined));
  const [onceStep, setOnceStep] = useState(0);
  const inOnce = !!once && onceStep < once.frames.length;
  const [fadeIn] = useState(() => !!sprite.fade_in && performance.now() - viewEnteredAt > 300);
  // a pose figure waits for the one leaving to fade away first (poseFade.ts), kept from mount
  const [fadeWait] = useState(() => (fadeDelay && fadeDelay > 0 ? fadeDelay : 0));
  const fadeInAnim = `ae-sprite-in ${sprite.fade_in}s ease-out${fadeWait ? ` ${fadeWait.toFixed(3)}s` : ''} both`;
  const animRef = useRef<number>(0);
  const grid = useContext(PixelGrid);
  const glowId = `ae-pxglow-${useId().replace(/[^a-zA-Z0-9]/g, '')}`;

  const { frame_width: fw, frame_height: fh, columns, frame_rate, scale } = sprite;
  const steps = sprite.sequence?.length || columns;
  // sprite.talk: while a spoken line plays, the talking sheet's row follows how open the mouth is (the hero's lines,
  // or with sprite.speaker that person's)
  const mouthOpen = useSpriteMouth(sprite.speaker);
  // sprite.talk_overlay wins: the frame keeps animating and only the mouth patch changes (TalkOverlayPatch below)
  const talking = !!sprite.talk && !sprite.talk_overlay && mouthOpen !== null;
  const file = talking ? sprite.talk!.file : sprite.file;
  const rows = talking ? sprite.talk!.rows : sprite.rows;
  useEffect(() => { preloadOverlay(adventureId, sprite.talk_overlay); }, [adventureId, sprite.talk_overlay?.file]);
  useEffect(() => { if (sprite.talk) { const img = new Image(); img.src = resolveAsset(adventureId, sprite.talk.file); } }, [adventureId, sprite.talk?.file]);
  const talkRow = talking ? Math.round(Math.max(0, Math.min(1, mouthOpen ?? 0)) * (sprite.talk!.rows - 1)) : 0;

  useEffect(() => {
    if (!inOnce || fixedFrame !== undefined) return;
    const t = window.setTimeout(() => setOnceStep((n) => n + 1), 1000 / once!.fps);
    return () => window.clearTimeout(t);
  }, [inOnce, onceStep, fixedFrame !== undefined]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (frame_rate <= 0 || fixedFrame !== undefined || inOnce) return;
    let last = -1;
    const interval = 1000 / frame_rate;
    const tick = (time: number) => {
      if (last < 0) last = time;              // the first frame is shown for a whole interval, not skipped
      else if (time - last >= interval) {
        last = time;
        // sprite.sequence: step through its frames (currentFrame is then the step), else through every column
        setCurrentFrame((f) => (sprite.loop === false ? Math.min(f + 1, steps - 1) : (f + 1) % steps));
      }
      animRef.current = requestAnimationFrame(tick);
    };
    animRef.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(animRef.current);
  }, [frame_rate, steps, fixedFrame !== undefined, inOnce]);

  const renderW = fw * scale;
  const renderH = fh * scale;
  const snap = useGridSnap();
  const screenX = snap(x * scaleX);
  const screenY = snap(y * scaleY);
  const shownFrame = fixedFrame ?? (inOnce ? Math.min(once!.frames[onceStep], columns - 1)
    : sprite.sequence?.length ? sprite.sequence[currentFrame % sprite.sequence.length] : currentFrame);
  // sprite.frame_sounds: a sound each time its frame shows (once per showing: a repeat render, or React's dev
  // double effect, is not a new frame)
  const soundedFrame = useRef(-1);
  useEffect(() => {
    if (soundedFrame.current === shownFrame) return;
    soundedFrame.current = shownFrame;
    const s = sprite.frame_sounds?.[String(shownFrame)];
    if (s && onFrameSound) onFrameSound(s);
  }, [shownFrame]); // eslint-disable-line react-hooks/exhaustive-deps
  const bgX = -(shownFrame * fw);
  const sheetW = columns * fw * scale;
  const sheetH = rows * fh * scale;

  const ownFilter = sprite.filter ?? roomFilter;
  const baseFilter = sprite.filter === 'none' ? undefined
    : withGrain(ownFilter === 'none' ? undefined : ownFilter, !!grain && sprite.grain !== false);
  const glowLook = glow ? glowCss(glow, baseFilter, scaleX, !!grid) : null;
  // a pixel-art game's glow: the halo as rings on the game grid (pixelGlowRings), a layer under the sprite
  const pxGlow = glow && grid ? pixelGlowRings(glow, grid, scaleX) : null;
  const style: CSSProperties = {
    position: 'absolute',
    left: `${snap(screenX - (renderW / 2))}px`,
    top: `${screenY - renderH}px`,
    width: `${renderW}px`,
    height: `${renderH}px`,
    backgroundImage: `url(${resolveAsset(adventureId, file)})`,
    backgroundPosition: `${bgX * scale}px ${-talkRow * fh * scale}px`,
    backgroundSize: `${sheetW}px ${sheetH}px`,
    backgroundRepeat: 'no-repeat',
    transform: sprite.flip ? 'scaleX(-1)' : undefined,
    imageRendering: 'auto',
    pointerEvents: passThrough || fadingOut ? 'none' : 'auto',
    opacity: opacity ?? 1,
    filter: baseFilter,
    animation: [
      fadingOut ? `ae-sprite-out ${fadingOut}s ease-in both` : fadeIn ? fadeInAnim : '',
      glowLook ? `${glowLook.name} ${glowLook.period}s ease-in-out infinite` : '',
    ].filter(Boolean).join(', ') || undefined,
    zIndex: layerZ ?? 4,
    cursor,
    outline: 'none',
  };

  const shColor = shadow?.color ?? 'rgba(0,0,0,0.5)';
  const shadowStyle: CSSProperties | null = shadow ? {
    position: 'absolute',
    left: `${screenX + (shadow.offset_x ?? 0) - ((shadow.width ?? renderW * 0.6) / 2)}px`,
    top: `${screenY + (shadow.offset_y ?? 0) - ((shadow.height ?? 6) / 2)}px`,
    width: `${shadow.width ?? renderW * 0.6}px`,
    height: `${shadow.height ?? 6}px`,
    borderRadius: '50%',
    background: `radial-gradient(ellipse, ${shColor} 0%, ${shColor} 40%, transparent 100%)`,
    opacity: (shadow.opacity ?? 0.6) * (opacity ?? 1),
    transform: shadow.skew_x ? `skewX(${shadow.skew_x}deg)` : undefined,
    animation: fadingOut ? `ae-sprite-out ${fadingOut}s ease-in both` : undefined,
    pointerEvents: 'none',
    zIndex: layerZ !== undefined ? 1 : 4,
  } : null;

  const mouthLayer = sprite.talk_overlay
    ? <TalkOverlayPatch overlay={sprite.talk_overlay} adventureId={adventureId} baseColumns={columns} baseRows={1}
        column={shownFrame} row={0} openness={mouthOpen} scale={scale} />
    : sprite.mouth && <Mouth spec={sprite.mouth} column={shownFrame} scale={scale} speaker={sprite.speaker} />;

  const handleClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    onClick();
  };

  return (
    <>
      {sprite.fade_in ? <style>{'@keyframes ae-sprite-in { from { opacity: 0; } to { opacity: 1; } }'}</style> : null}
      {fadingOut ? <style>{'@keyframes ae-sprite-out { to { opacity: 0; } }'}</style> : null}
      {glowLook ? <style>{glowLook.css}</style> : null}
      {shadowStyle && <div style={shadowStyle} />}
      {pxGlow && glow && (() => {
        // the rings fade between `low` and full with the sprite's own pulse, in steps (a lamp's light drawn by hand)
        const low = Math.max(0, Math.min(1, glow.low ?? 0.35)), dim = (0.4 + 0.6 * low).toFixed(3);
        const name = `ae-pxglow-pulse-${dim.replace('.', '_')}`;
        const pad = pxGlow.pad;
        return (
          <div aria-hidden data-glow-rings={objectId} style={{ position: 'absolute', left: style.left, top: style.top, width: 0, height: 0,
            pointerEvents: 'none', zIndex: layerZ ?? 4, opacity: opacity ?? 1, transform: sprite.flip ? 'scaleX(-1)' : undefined,
            transformOrigin: `${renderW / 2}px 0`,
            animation: fadingOut ? `ae-sprite-out ${fadingOut}s ease-in both` : fadeIn ? fadeInAnim : undefined }}>
            <style>{`@keyframes ${name} { 0%, 100% { opacity: ${dim}; } 50% { opacity: 1; } }`}</style>
            <PixelGlowFilter id={glowId} glow={glow} rings={pxGlow.rings} />
            <div style={{ position: 'absolute', left: -pad, top: -pad, width: renderW + 2 * pad, height: renderH + 2 * pad,
              filter: `url(#${glowId})`, animation: `${name} ${glowLook!.period}s steps(4, jump-none) infinite` }}>
              <div style={{ position: 'absolute', left: pad, top: pad, width: renderW, height: renderH,
                backgroundImage: style.backgroundImage, backgroundPosition: style.backgroundPosition,
                backgroundSize: style.backgroundSize, backgroundRepeat: 'no-repeat' }} />
            </div>
          </div>
        );
      })()}
      {sprite.tether && (
        <TetherLine tether={sprite.tether} scaleX={scaleX} scaleY={scaleY} frameLeft={screenX - renderW / 2} frameTop={screenY - renderH}
          frameW={renderW} frameH={renderH} mirrored={sprite.flip} zIndex={Math.max(0, (layerZ ?? 4) - 1)} opacity={opacity ?? 1}
          behind={objectBehind(sprite)} />
      )}
      {passThrough
        ? <div data-patrol={patrolId} data-sprite-object={objectId} data-frame={shownFrame} data-glowing={glow ? 'true' : undefined} style={style}>{mouthLayer}</div>
        : <div data-object-hotspot data-object-id={objectId} data-frame={shownFrame} data-glowing={glow ? 'true' : undefined} style={style} onClick={handleClick}>{mouthLayer}</div>}
      {/* sprite.hit_min: a small pickup gets an invisible click pad at least this big (960x720 units), centred on it */}
      {!passThrough && sprite.hit_min && (() => {
        const w = Math.max(renderW, sprite.hit_min * scaleX), h = Math.max(renderH, sprite.hit_min * scaleY);
        return <div data-object-hit-pad={objectId} onClick={handleClick} style={{ position: 'absolute', left: `${screenX - w / 2}px`,
          top: `${screenY - renderH / 2 - h / 2}px`, width: `${w}px`, height: `${h}px`, zIndex: (layerZ ?? 4), cursor, background: 'transparent' }} />;
      })()}
      {glint && !passThrough && (
        <div aria-hidden style={{ position: 'absolute', left: `${screenX}px`, top: `${screenY - renderH * 0.6}px`, width: 0, height: 0,
          pointerEvents: 'none', zIndex: (layerZ ?? 4) + 1, animation: 'glint-flash 8s ease-in-out infinite' }}>
          <div style={{ position: 'absolute', top: '-6px', left: '-1px', width: '2px', height: '12px', background: 'linear-gradient(180deg, transparent, rgba(255,255,255,0.95), transparent)' }} />
          <div style={{ position: 'absolute', top: '-1px', left: '-6px', width: '12px', height: '2px', background: 'linear-gradient(90deg, transparent, rgba(255,255,255,0.95), transparent)' }} />
          <div style={{ position: 'absolute', top: '-8px', left: '-8px', width: '16px', height: '16px', borderRadius: '50%', background: 'radial-gradient(circle, rgba(200,220,255,0.35) 0%, transparent 70%)' }} />
        </div>
      )}
    </>
  );
}
