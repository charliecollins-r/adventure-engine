import { useState, useEffect, useRef, type CSSProperties } from 'react';
import { useGridSnap } from '../pixelArt';
import type { ObjectSprite, CharacterShadow, SpriteGlow } from '../engine/types';
import { Mouth, useSpriteMouth } from './Mouth';
import { TalkOverlayPatch, preloadOverlay } from './TalkOverlayPatch';
import { resolveAsset } from '../engine/assetResolver';
import { withGrain } from '../spriteGrain';
import { TetherLine } from './TetherLine';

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
  /** The view's sprite_filter (lights the sprite like the room); the sprite's own `filter` wins, "none" opts out. */
  roomFilter?: string;
  /** setting/view sprite_grain in force: paper grain on this sprite (unless its `grain: false` or `filter: "none"`). */
  grain?: boolean;
  /** Seconds: the object was just hidden and this is its last look, fading out (sprite.fade_out). Takes no clicks. */
  fadingOut?: number;
  /** sprite.glow, when its `when` holds (the engine decides): a halo and brightening that swell and fade. */
  glow?: SpriteGlow;
  /** sprite.frame_sounds: called with the sound (a setting.sounds key or a file) each time its frame shows. */
  onFrameSound?: (sound: string) => void;
}

/** sprite.glow as CSS: keyframes between the dim and the bright look, on top of the sprite's own filter. */
export function glowCss(glow: SpriteGlow, baseFilter: string | undefined, scale: number): { name: string; css: string; period: number } {
  const [r, g, b] = glow.color ?? [255, 60, 40];
  const radius = (glow.radius ?? 12) * scale, bright = glow.brightness ?? 1.5, low = Math.max(0, Math.min(1, glow.low ?? 0.35));
  const period = glow.period ?? 1.2;
  // a bright rim and a soft halo: three stacked drop-shadows (each spreads the last), swelling with k
  const look = (k: number) => {
    const rad = radius * (0.4 + 0.6 * k), alpha = (0.4 + 0.6 * k).toFixed(2);
    const shadow = (f: number) => `drop-shadow(0 0 ${(rad * f).toFixed(1)}px rgba(${r},${g},${b},${alpha}))`;
    return `${baseFilter ? baseFilter + ' ' : ''}brightness(${(1 + (bright - 1) * k).toFixed(3)}) ${shadow(0.2)} ${shadow(0.45)} ${shadow(1)}`;
  };
  const name = `ae-glow-${[r, g, b, radius.toFixed(1), bright, low, baseFilter ?? ''].join('-').replace(/[^a-zA-Z0-9-]/g, '_')}`;
  return { name, period, css: `@keyframes ${name} { 0%, 100% { filter: ${look(low)}; } 50% { filter: ${look(1)}; } }` };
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
  fadingOut,
  glow,
  onFrameSound,
}: SpriteObjectProps) {
  const [currentFrame, setCurrentFrame] = useState(0);
  const [fadeIn] = useState(() => !!sprite.fade_in && performance.now() - viewEnteredAt > 300);
  const animRef = useRef<number>(0);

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
    if (frame_rate <= 0 || fixedFrame !== undefined) return;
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
  }, [frame_rate, steps, fixedFrame !== undefined]);

  const renderW = fw * scale;
  const renderH = fh * scale;
  const snap = useGridSnap();
  const screenX = snap(x * scaleX);
  const screenY = snap(y * scaleY);
  const shownFrame = fixedFrame ?? (sprite.sequence?.length ? sprite.sequence[currentFrame % sprite.sequence.length] : currentFrame);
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
  const glowLook = glow ? glowCss(glow, baseFilter, scaleX) : null;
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
      fadingOut ? `ae-sprite-out ${fadingOut}s ease-in both` : fadeIn ? `ae-sprite-in ${sprite.fade_in}s ease-out both` : '',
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
      {sprite.tether && (
        <TetherLine tether={sprite.tether} scaleX={scaleX} scaleY={scaleY} frameLeft={screenX - renderW / 2} frameTop={screenY - renderH}
          frameW={renderW} frameH={renderH} mirrored={sprite.flip} zIndex={Math.max(0, (layerZ ?? 4) - 1)} opacity={opacity ?? 1} />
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
