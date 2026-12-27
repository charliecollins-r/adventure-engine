import { useState, useEffect, useLayoutEffect, useRef, useContext, useSyncExternalStore, type CSSProperties } from 'react';
import { useGridSnap, PixelGrid } from '../pixelArt';
import { pickSize, followSize, type SizeFollow } from '../engine/sizes';
import { sideBehind } from '../engine/tetherPath';
import { talkSignal } from '../talkSignal';
import { Mouth } from './Mouth';
import { TalkOverlayPatch, preloadOverlay } from './TalkOverlayPatch';
import { overlayFacesThisWay } from '../talkOverlay';
import type { CharacterConfig, CharacterPlacement, WearableOverlay } from '../engine/types';
import { TetherLine } from './TetherLine';
import { lockCssBobs } from '../bobClock';
import { resolveAsset } from '../engine/assetResolver';
import { carrySet, placeWearable, tetherAttach, tetherFacesSource, tetherShown } from '../engine/wearables';
import { setHitbox, heroShadow } from '../engine/hitbox';

interface EquippedOverlay {
  itemId: string;
  overlay: WearableOverlay;
}

interface CharacterSpriteProps {
  config: CharacterConfig;
  placement: CharacterPlacement;
  /** How many times faster his set plays (a pose seen before: engine.getPoseSpeed()). Default 1. */
  rate?: number;
  adventureId: string;
  scaleX: number;
  scaleY: number;
  cursor?: string;
  /** A click on him: his placement's object id, and the click (GameView sends it on to a thing behind him). */
  onObjectClick?: (objectId: string, e?: React.MouseEvent) => void;
  equippedOverlays?: EquippedOverlay[];
  /** Walking views: z-index in the shared depth layer (sprite objects and character sorted by feet). */
  layerZ?: number;
  /** Walking views: multiplier on the character's scale from walk_area.depth_scale. */
  depthScale?: number;
  /** z-index of his shadow in the depth layer (default 1: under every sprite). */
  shadowZ?: number;
  /** The view's sprite_filter: lights him like the room (moonlight, a dark tunnel). */
  roomFilter?: string;
  /** The room he is in: a new one snaps his size instead of easing it (`character.size_change`). */
  viewKey?: string;
  /** Debug mode: outline his click box (the set's `hitbox`, else nothing extra). */
  showBox?: boolean;
}

const reducedMotion = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

const preloaded = new Map<string, HTMLImageElement>();   // kept alive so the browser keeps them decoded
function preloadSheets(adventureId: string, config: CharacterConfig) {
  for (const set of Object.values(config.sprite_sets)) {
    const url = resolveAsset(adventureId, set.file);
    if (preloaded.has(url)) continue;
    const img = new Image();
    img.src = url;
    img.decode?.().catch(() => {});
    preloaded.set(url, img);
    preloadOverlay(adventureId, set.talk_overlay);
    for (const sz of set.sizes ?? []) {
      if (!sz.file) continue;
      const u = resolveAsset(adventureId, sz.file);
      if (preloaded.has(u)) continue;
      const im = new Image();
      im.src = u;
      im.decode?.().catch(() => {});
      preloaded.set(u, im);
    }
  }
}

export function CharacterSprite({
  config,
  placement,
  rate,
  adventureId,
  scaleX,
  scaleY,
  cursor,
  onObjectClick,
  equippedOverlays,
  layerZ,
  depthScale = 1,
  roomFilter,
  shadowZ,
  viewKey = '',
  showBox = false,
}: CharacterSpriteProps) {
  const [currentFrame, setCurrentFrame] = useState(0);
  const [frameOf, setFrameOf] = useState('');   // which set/timing currentFrame was counted for (see animKey)
  // Decode every sheet of this character up front, so switching sets (walk -> idle) never waits on a decode.
  useEffect(() => { preloadSheets(adventureId, config); }, [adventureId, config]);
  const animRef = useRef<number>(0);
  // While his voice plays, the current set's `talk` set takes over, its column following how open his mouth is.
  const mouth = useSyncExternalStore(talkSignal.subscribe, talkSignal.get);

  // wearable.sprite_sets: a worn thing that has her drawn from a carry set (engine/wearables.ts carrySet)
  const baseSetName = carrySet(placement.sprite_set, equippedOverlays?.map((e) => e.overlay), config.sprite_sets, placement.facing ?? 'down');
  const baseSet = config.sprite_sets[baseSetName];
  // Size and perspective: the sheet that draws him at this size (engine/sizes.ts). Mouths, talking frames and worn
  // things belong to the set's own sheet, so they show only while he is drawn at its own size.
  const pixelArt = useContext(PixelGrid) !== null;
  const askedMul = (placement.scale ?? 1) * depthScale;
  // character.size_change: a size that jumps in place is eased through the drawn sizes between (engine/sizes.ts)
  const sizeSeconds = config.size_change?.seconds ?? 0;
  const follow = useRef<SizeFollow | null>(null);
  const [, setSizeTick] = useState(0);
  const followed = followSize(follow.current, askedMul, placement.x, placement.y, viewKey, performance.now(),
    reducedMotion() ? 0 : sizeSeconds);
  follow.current = followed;
  const easing = followed.from !== null;
  useEffect(() => {
    if (!easing) return;
    const id = requestAnimationFrame(() => setSizeTick((n) => n + 1));
    return () => cancelAnimationFrame(id);
  });
  const sizeMul = followed.shown;
  const sized = baseSet ? pickSize({ file: baseSet.file, frame_width: baseSet.frame_width ?? config.frame_width,
    frame_height: baseSet.frame_height ?? config.frame_height, scale: baseSet.scale ?? config.scale ?? 1, sizes: baseSet.sizes },
  sizeMul, pixelArt) : null;
  const ownSize = !sized || sized.index === 0;
  // A set with a talk_overlay keeps animating and gets mouth patches drawn over it instead (see below).
  const overlay = ownSize && baseSet?.talk_overlay && overlayFacesThisWay(baseSet.talk_overlay, placement.facing) ? baseSet.talk_overlay : undefined;
  const talkName = ownSize && mouth !== null && placement.frame === undefined && !baseSet?.talk_overlay ? baseSet?.talk : undefined;
  // only when the talk set can draw this facing (no talking frames from behind: his back stays as it is)
  const talkFacing = placement.facing === 'left' ? 'right' : (placement.facing ?? 'down');
  const talkCandidate = talkName ? config.sprite_sets[talkName] : undefined;
  const talkSet = talkCandidate && (talkCandidate.directions ?? ['down', 'left', 'right', 'up']).includes(talkFacing) ? talkCandidate : undefined;
  const spriteSet = talkSet ?? baseSet;
  const snap = useGridSnap();
  // a floating set's bob (and its worn things' and tether's) on one clock: bobClock.ts
  const bobbing = !!spriteSet?.bob;
  useLayoutEffect(() => { if (bobbing) lockCssBobs(); });
  if (!spriteSet) return null;

  const fw = talkSet || !sized ? spriteSet.frame_width ?? config.frame_width : sized.frame_width;
  const fh = talkSet || !sized ? spriteSet.frame_height ?? config.frame_height : sized.frame_height;
  const sheetFile = talkSet || !sized ? spriteSet.file : sized.file;
  const scale = talkSet || !sized
    ? (spriteSet.scale ?? config.scale ?? 1) * (pixelArt ? 1 : sizeMul)
    : sized.scale;
  const frameRate = (spriteSet.frame_rate ?? 6) * (rate && rate > 1 ? rate : 1);
  const isStatic = placement.frame !== undefined || frameRate <= 0;

  const directions = spriteSet.directions ?? ['down', 'left', 'right', 'up'];
  const facing = placement.facing ?? 'down';
  // a set with no left row draws left as its right row mirrored (mirrorFacing below), wherever that row sits in the
  // sheet: indexOf('left') fell back to row 0, so an idle set listed down-first drew "left" as its front view
  // mirrored (the Marguerite's first-room panel round 5: Ida turned to Teo and stayed facing us)
  const row = Math.max(0, directions.indexOf(facing === 'left' && !directions.includes('left') ? 'right' : facing));
  const cols = spriteSet.columns;
  const shouldLoop = spriteSet.loop !== false;

  // The animation's frame belongs to the set it was counted for: when the set changes (walk -> idle), the new set
  // starts at its first frame in that same render. (It used to show the old count for one render, e.g. an idle
  // glance frame, then jump: a flicker every time he stopped walking.)
  const animKey = `${placement.sprite_set}|${isStatic}|${frameRate}|${cols}`;
  if (frameOf !== animKey) { setFrameOf(animKey); setCurrentFrame(0); }
  useEffect(() => {
    if (isStatic) return;
    let last = -1;
    const interval = 1000 / frameRate;
    const tick = (time: number) => {
      if (last < 0) last = time;                     // hold the first frame for a whole interval
      if (time - last >= interval) {
        last = time;
        setCurrentFrame((f) => {
          const next = f + 1;
          if (next >= cols) return shouldLoop ? 0 : cols - 1;
          return next;
        });
      }
      animRef.current = requestAnimationFrame(tick);
    };
    animRef.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(animRef.current);
  }, [isStatic, frameRate, cols, shouldLoop, placement.sprite_set]);

  const frame = talkSet ? Math.round(Math.max(0, Math.min(1, mouth ?? 0)) * (talkSet.columns - 1))
    : isStatic ? (placement.frame ?? 0) : frameOf === animKey ? Math.min(currentFrame, cols - 1) : 0;
  const bgX = -(frame * fw);
  const bgY = -(row * fh);

  // Pixel-exact scaling only pays off when the art is blown up. Shrunk (the usual case: big sheets drawn at a third of
  // their size), nearest-neighbour drops pixels unevenly, so edges go ragged and shimmer from frame to frame.
  const rendering: CSSProperties['imageRendering'] = scale < 1 ? 'auto' : 'pixelated';
  const renderW = fw * scale;
  const renderH = fh * scale;
  const screenX = snap(placement.x * scaleX);
  const screenY = snap(placement.y * scaleY);
  const sheetW = cols * fw * scale;
  const sheetH = spriteSet.rows * fh * scale;

  const hanging = spriteSet.anchor === 'top';
  const flipH = placement.flip_h ?? false;
  const mirrorFacing = facing === 'left' && !directions.includes('left');
  const interactive = !!placement.object_id && !!onObjectClick;
  // The movement mode's click box (sprite set `hitbox`, engine/hitbox.ts): drawn inside the frame, so the frame's own
  // mirroring and bob carry it; only the box takes clicks, and a click beside the body goes to what is behind him.
  const baseFw = baseSet?.frame_width ?? config.frame_width, baseFh = baseSet?.frame_height ?? config.frame_height;
  const hb = setHitbox(baseSet, placement.facing, flipH, baseFw, false);
  const kBox = sized ? (sized.scale * sized.frame_width) / (baseFw || 1) : scale;
  const hitbox = hb ? {
    left: renderW / 2 + (hb.x - baseFw / 2) * kBox,
    top: hanging ? hb.y * kBox : renderH - (baseFh - hb.y) * kBox,
    width: hb.width * kBox,
    height: hb.height * kBox,
  } : null;

  // a traverse's fade_out (the player sets it on his pose): his sheet, shadow and worn things fade together
  const fade = placement.opacity !== undefined && placement.opacity < 1 ? Math.max(0, placement.opacity) : undefined;
  const style: CSSProperties = {
    position: 'absolute',
    ...(fade !== undefined ? { opacity: fade } : {}),
    left: `${snap(screenX - (renderW / 2))}px`,
    top: `${hanging ? screenY : screenY - renderH}px`,
    width: `${renderW}px`,
    height: `${renderH}px`,
    backgroundImage: `url(${resolveAsset(adventureId, sheetFile)})`,
    backgroundPosition: `${bgX * scale}px ${bgY * scale}px`,
    backgroundSize: `${sheetW}px ${sheetH}px`,
    backgroundRepeat: 'no-repeat',
    imageRendering: rendering,
    pointerEvents: interactive && !hitbox ? 'auto' : 'none',
    zIndex: layerZ ?? 5,
    cursor: interactive && !hitbox ? cursor : undefined,
    transform: (flipH || mirrorFacing) ? 'scaleX(-1)' : undefined,
    filter: roomFilter && roomFilter !== 'none' ? roomFilter : undefined,
    ...(spriteSet.bob ? {
      ['--kq-bob' as string]: `${-spriteSet.bob.amount * scaleY}px`,
      animation: `kq-char-bob ${spriteSet.bob.period}s ease-in-out infinite`,
    } : {}),
  };

  const handleClick = interactive
    ? (e: React.MouseEvent) => { e.stopPropagation(); onObjectClick!(placement.object_id!, e); }
    : undefined;

  const shadow = hanging ? undefined : heroShadow(config, placement, baseSet, baseSetName);
  const shColor = shadow?.color ?? 'rgba(0,0,0,0.5)';
  const shW = (shadow?.width ?? renderW * 0.6 / depthScale) * depthScale;
  const shH = (shadow?.height ?? 6) * depthScale;
  const shadowStyle: CSSProperties | null = shadow ? {
    position: 'absolute',
    left: `${screenX + (shadow.offset_x ?? 0) * depthScale - shW / 2}px`,
    top: `${screenY + (shadow.offset_y ?? 0) * depthScale - shH / 2}px`,
    width: `${shW}px`,
    height: `${shH}px`,
    borderRadius: '50%',
    background: `radial-gradient(ellipse, ${shColor} 0%, ${shColor} 40%, transparent 100%)`,
    opacity: (shadow.opacity ?? 0.6) * (fade ?? 1),
    transform: shadow.skew_x ? `skewX(${shadow.skew_x}deg)` : undefined,
    pointerEvents: 'none',
    zIndex: layerZ !== undefined ? (shadowZ ?? 1) : 4,
  } : null;

  const frameLeft = screenX - renderW / 2, frameTop = hanging ? screenY : screenY - renderH;
  const mirrored = flipH || mirrorFacing;
  const overlayElements = (ownSize ? equippedOverlays ?? [] : []).map(({ itemId, overlay }) => {
    // wearable.anchor: drawn on this frame's named body point (engine/wearables.ts)
    // the picture for the row actually drawn (a facing the set doesn't draw shows its first row: idle facing left on a
    // down/right/up set is the front row mirrored, so the front picture mirrored, not the side one over her middle)
    // a set's `wear_facing` (a three-quarter pose in a side-on set) says which picture its rows take
    const drawn = spriteSet?.wear_facing ?? directions[row] ?? facing;
    const box = placeWearable(overlay, spriteSet, { row, column: frame, facing: drawn, mirrored, frameLeft, frameTop, frameWidth: fw, scale });
    if (!box) return null;
    const overlayStyle: CSSProperties = {
      position: 'absolute',
      left: `${box.left}px`,
      top: `${box.top}px`,
      width: `${box.width}px`,
      height: `${box.height}px`,
      backgroundImage: `url(${resolveAsset(adventureId, box.file)})`,
      backgroundSize: `${box.width}px ${box.height}px`,
      backgroundRepeat: 'no-repeat',
      imageRendering: rendering,
      pointerEvents: 'none',
      // a far-side picture (`behind`) goes under her, over her shadow: only what pokes out past the body shows
      zIndex: box.behind ? (layerZ !== undefined ? Math.max(0, layerZ - 1) : 4) : layerZ !== undefined ? layerZ + 1 : 6,
      ...(fade !== undefined ? { opacity: fade } : {}),
      transform: mirrored ? 'scaleX(-1)' : undefined,
      filter: roomFilter && roomFilter !== 'none' ? roomFilter : undefined,
      ...(spriteSet.bob ? {
        ['--kq-bob' as string]: `${-spriteSet.bob.amount * scaleY}px`,
        animation: `kq-char-bob ${spriteSet.bob.period}s ease-in-out infinite`,
      } : {}),
    };
    return <div key={itemId} data-wearable={itemId} data-wearable-behind={box.behind ? '' : undefined} style={overlayStyle} />;
  });
  const behindElements = overlayElements.filter((el) => el && el.props['data-wearable-behind'] !== undefined);
  const frontElements = overlayElements.filter((el) => el && el.props['data-wearable-behind'] === undefined);

  return (
    <>
      {shadowStyle && <div style={shadowStyle} />}
      {behindElements}
      {placement.tether && tetherShown(placement.tether, spriteSet, row, frame) && (
        <TetherLine tether={placement.tether} scaleX={scaleX}
          attach={tetherAttach(placement.tether, spriteSet, row, frame, spriteSet.frame_width ?? config.frame_width, spriteSet.frame_height ?? config.frame_height, !spriteSet.tether_front && !spriteSet.tether_trail && tetherFacesSource(placement.tether, placement.x, mirrored ? 'left' : (directions[row] ?? facing)))} scaleY={scaleY} frameLeft={screenX - renderW / 2} frameTop={hanging ? screenY : screenY - renderH}
          frameW={renderW} frameH={renderH} mirrored={flipH || mirrorFacing}
          bob={spriteSet.bob ? { amount: spriteSet.bob.amount * scaleY, period: spriteSet.bob.period } : undefined}
          zIndex={spriteSet.tether_front ? (layerZ ?? 5) + 1 : Math.max(0, (layerZ ?? 5) - 1)} depth={depthScale}
          behind={sideBehind(directions[row] ?? facing, flipH || mirrorFacing)} trail={spriteSet.tether_trail} />
      )}
      {spriteSet.bob && <style>{'@keyframes kq-char-bob { 0%, 100% { translate: 0 0; } 50% { translate: 0 var(--kq-bob); } }'}</style>}
      <div data-object-hotspot data-character data-feet={`${Math.round(placement.x)},${Math.round(placement.y)}`} style={style} onClick={hitbox ? undefined : handleClick}>
        {overlay
          ? <TalkOverlayPatch overlay={overlay} adventureId={adventureId} baseColumns={cols} baseRows={spriteSet.rows}
              column={frame} row={row} openness={mouth} scale={scale} />
          : ownSize && !talkSet && spriteSet.mouth && <Mouth spec={spriteSet.mouth} column={frame} scale={scale} />}
        {hitbox && (interactive || showBox) && (
          <div data-character-box data-object-hotspot={interactive ? '' : undefined} onClick={handleClick} style={{
            position: 'absolute', left: `${hitbox.left}px`, top: `${hitbox.top}px`,
            width: `${hitbox.width}px`, height: `${hitbox.height}px`, boxSizing: 'border-box',
            pointerEvents: interactive ? 'auto' : 'none', cursor: interactive ? cursor : undefined,
            outline: showBox ? '2px dashed rgba(80,220,120,0.9)' : undefined,
          }} />
        )}
      </div>
      {frontElements}
    </>
  );
}
