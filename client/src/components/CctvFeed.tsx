import { useEffect, useRef, useState, type CSSProperties } from 'react';
import type { AdventureEngine } from '../engine/AdventureEngine';
import type { CctvFeed as CctvFeedDef, CutsceneFeed as CutsceneFeedDef, ScreenFeed as ScreenFeedDef } from '../engine/types';
import { depthScaleAt } from '../engine/walkable';
import { resolveAsset } from '../engine/assetResolver';
import { SpriteObject } from './SpriteObject';
import { powerOnLook } from '../screenPower';

/**
 * A security feed (view.cctv): another room, live, as its camera sees it. Draws that room's painting, its visible
 * sprite objects and any patrol walking through it right now, under a CCTV grade, with arrows to switch cameras.
 * It redraws itself every frame, so a patrol crosses the feed smoothly while the game clock runs.
 */
const SX = 960 / 960, SY = 540 / 720;
const depthZ = (y: number) => 10 + 2 * Math.round(Math.max(0, Math.min(720, y)) * (540 / 720));
const DEFAULT_FILTER = 'grayscale(1) sepia(1) hue-rotate(75deg) saturate(2.4) brightness(0.8) contrast(1.25)';

/** One room's live picture at 960x540: its painting, visible sprites and any patrol walking through it now. */
export function FeedPicture({ engine, viewId, filter, noSprites }: { engine: AdventureEngine; viewId: string; filter?: string; noSprites?: boolean }) {
  const adventureId = engine.getAdventure().metadata.id;
  const view = engine.getAdventure().views.find((v) => v.id === viewId);
  if (!view) return null;
  const area = engine.getWalkArea(viewId);
  const objects = noSprites ? [] : engine.getVisibleObjects(viewId).filter((o) => o.sprite);
  const patrols = noSprites ? [] : engine.getPatrolSightings(viewId).filter((p) => p.sprite);
  return (
    <div style={{ ...styles.picture, filter: filter ?? DEFAULT_FILTER }}>
      {view.background_file && <img src={resolveAsset(adventureId, view.background_file)} alt="" style={styles.bg} draggable={false} />}
      {objects.map((o) => (
        <SpriteObject key={o.id} sprite={o.sprite!} shadow={o.shadow} adventureId={adventureId} x={o.position.x} y={o.position.y}
          scaleX={SX} scaleY={SY} cursor="default" onClick={() => {}} passThrough fixedFrame={engine.getSpriteFrame(o)} roomFilter={engine.getSpriteFilter(view)}
          layerZ={area ? (o.layer === 'floor' ? 2 : depthZ(o.position.y)) : undefined} />
      ))}
      {patrols.map((p) => (
        <SpriteObject key={`patrol:${p.id}`} patrolId={p.id} passThrough opacity={p.opacity} adventureId={adventureId}
          sprite={{ ...p.sprite!, scale: p.sprite!.scale * (area ? depthScaleAt(area, p.y, p.x) : 1), flip: p.flip !== !!p.sprite!.flip }}
          shadow={p.shadow} x={p.x} y={p.y} scaleX={SX} scaleY={SY} cursor="default" onClick={() => {}} layerZ={area ? depthZ(p.y) : 5} roomFilter={engine.getSpriteFilter(view)} />
      ))}
    </div>
  );
}

/** Redraws its parent every `ms` (every frame by default): a patrol moves on the game clock. */
function useTicker(ms = 0) {
  const [, setTick] = useState(0);
  useEffect(() => {
    let raf = 0, last = 0;
    const loop = (t: number) => { if (t - last >= ms) { last = t; setTick((n) => (n + 1) % 1_000_000); } raf = requestAnimationFrame(loop); };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [ms]);
}

/**
 * object.screen_feed: a small live feed fitted into a painted monitor (the object's hotspot box). The room's
 * 16:9 picture covers the box, centred on `focus`, with soft scanlines and a glass sheen. Never takes clicks.
 * It shows while its `when` holds. With `power_on`, a screen that comes on while the room is on screen warms up (a
 * line, static, then the picture: screenPower.ts); one already on when the room is entered just shows.
 */
export function ScreenFeedEl({ engine, feed, box }: { engine: AdventureEngine; feed: ScreenFeedDef; box: { x: number; y: number; w: number; h: number } }) {
  const on = engine.conditionsHold(feed.when);
  useTicker(on ? 66 : 120);
  const wasOn = useRef(on);
  const poweredAt = useRef<number | null>(null);
  if (on && !wasOn.current && feed.power_on) poweredAt.current = performance.now();
  wasOn.current = on;
  if (!on) {
    poweredAt.current = null;
    return null;
  }
  const warm = poweredAt.current != null ? powerOnLook((performance.now() - poweredAt.current) / 1000, feed.power_on?.seconds) : null;
  if (!warm) poweredAt.current = null;
  const s = Math.max(box.w / 960, box.h / 540);
  const fx = feed.focus?.x ?? 0.5, fy = feed.focus?.y ?? 0.5;
  const left = Math.min(0, Math.max(box.w - 960 * s, box.w / 2 - fx * 960 * s));
  const top = Math.min(0, Math.max(box.h - 540 * s, box.h / 2 - fy * 540 * s));
  const snow = feed.power_on?.static;
  const cols = Math.max(1, snow?.columns ?? 1);
  const frame = Math.floor(performance.now() / 70) % cols;
  const band: CSSProperties | null = warm && warm.staticOpacity > 0 ? {
    position: 'absolute', left: `${50 - warm.bandX * 50}%`, top: `${50 - warm.bandY * 50}%`, width: `${warm.bandX * 100}%`, height: `${warm.bandY * 100}%`,
    opacity: warm.staticOpacity, boxShadow: '0 0 10px 3px rgba(200,255,230,0.6)',
    ...(warm.bandY < 0.2 ? { background: '#e8fff4' }   // the bright line before it opens
      : snow ? { backgroundImage: `url(${resolveAsset(engine.getAdventure().metadata.id, snow.file)})`, backgroundSize: `${cols * 100}% 100%`,
          backgroundPosition: `${(frame / Math.max(1, cols - 1)) * 100}% 0`, filter: feed.filter ?? DEFAULT_FILTER }
      : { background: 'repeating-linear-gradient(0deg, #9a9a9a 0px, #d8d8d8 1px, #6a6a6a 2px, #c0c0c0 3px)', filter: feed.filter ?? DEFAULT_FILTER }),
  } : null;
  return (
    <div data-screen-feed={feed.view} data-screen-warming={warm ? '1' : undefined} style={{ position: 'absolute', left: box.x, top: box.y, width: box.w, height: box.h, overflow: 'hidden',
      borderRadius: feed.radius ?? '14%', opacity: feed.opacity ?? 0.92, pointerEvents: 'none', zIndex: 1, background: warm ? 'transparent' : '#020806' }}>
      <div style={{ position: 'absolute', left, top, width: 960, height: 540, transform: `scale(${s})`, transformOrigin: '0 0', opacity: warm ? warm.picture : 1 }}>
        <FeedPicture engine={engine} viewId={feed.view} filter={feed.filter} />
      </div>
      {band && <div style={band} />}
      <div style={styles.miniGlass} />
    </div>
  );
}

/**
 * A cutscene scene's `feed` (IntroScene.feed): a room live through the CCTV look, filling the cinematic's stage under
 * its canvas (the scene's own sprites, fades and lines are drawn over it). Scaled from 960x540 to the stage's size.
 */
export function CutsceneFeedEl({ engine, feed }: { engine: AdventureEngine; feed: CutsceneFeedDef }) {
  useTicker(66);
  const [scale, setScale] = useState(1);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const fit = () => setScale(el.clientWidth / 960 || 1);
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return (
    <div ref={ref} data-cutscene-feed={feed.view} style={{ ...styles.root, zIndex: 0 }}>
      <div style={{ position: 'absolute', left: 0, top: 0, width: 960, height: 540, transform: `scale(${scale})`, transformOrigin: '0 0' }}>
        <FeedPicture engine={engine} viewId={feed.view} filter={feed.filter} noSprites={feed.sprites === false} />
      </div>
      <div style={styles.glass} />
      {feed.label && <div data-cutscene-feed-label style={styles.caption}>{feed.label}</div>}
    </div>
  );
}

export function CctvFeed({ engine, feed }: { engine: AdventureEngine; feed: CctvFeedDef }) {
  const [cam, setCam] = useState(() => {
    const want = feed.camera_flag ? engine.getFlags()[feed.camera_flag] : undefined;
    const i = feed.cameras.filter((c) => engine.getAdventure().views.some((v) => v.id === c.view)).findIndex((c) => c.view === want);
    return Math.max(0, i);
  });
  const [staticUntil, setStaticUntil] = useState(0);
  useTicker();
  // The screen the player clicked picks the camera (camera_flag): follow it on every visit, not just the first.
  const wantFlag = feed.camera_flag ? engine.getFlags()[feed.camera_flag] : undefined;
  useEffect(() => {
    if (!wantFlag) return;
    const i = feed.cameras.filter((c) => engine.getAdventure().views.some((v) => v.id === c.view)).findIndex((c) => c.view === wantFlag);
    if (i >= 0) setCam(i);
  }, [wantFlag, engine, feed.cameras]);
  const adventureId = engine.getAdventure().metadata.id;
  const cameras = feed.cameras.filter((c) => engine.getAdventure().views.some((v) => v.id === c.view));
  const camera = cameras[Math.min(cam, cameras.length - 1)];


  const switchTo = (d: number) => {
    if (cameras.length < 2) return;
    setCam((c) => (c + d + cameras.length) % cameras.length);
    setStaticUntil(performance.now() + 280);
  };
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'ArrowRight') switchTo(1);
      else if (e.key === 'ArrowLeft') switchTo(-1);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cameras.length]);

  if (!camera) return null;
  const showStatic = performance.now() < staticUntil && feed.static;
  const staticFrame = Math.floor(performance.now() / 70) % (feed.static?.columns ?? 1);

  return (
    <div data-cctv={camera.view} style={styles.root}>
      <FeedPicture engine={engine} viewId={camera.view} filter={feed.filter} />
      {showStatic && (
        <div style={{ ...styles.fill, zIndex: 3000, backgroundImage: `url(${resolveAsset(adventureId, feed.static!.file)})`,
          backgroundSize: `${feed.static!.columns * 100}% 100%`, backgroundPosition: `${(staticFrame / Math.max(1, feed.static!.columns - 1)) * 100}% 0` }} />
      )}
      {feed.overlay && <img src={resolveAsset(adventureId, feed.overlay)} alt="" style={{ ...styles.fill, zIndex: 3001 }} draggable={false} />}
      {cameras.length > 1 && (
        <div style={styles.controls} onClick={(e) => e.stopPropagation()}>
          <button data-cctv-prev style={styles.btn} onClick={() => switchTo(-1)} aria-label="Previous camera">◀</button>
          <span data-cctv-label style={styles.label}>{camera.label ?? `${cameras.indexOf(camera) + 1}`}</span>
          <button data-cctv-next style={styles.btn} onClick={() => switchTo(1)} aria-label="Next camera">▶</button>
        </div>
      )}
    </div>
  );
}

const styles: Record<string, CSSProperties> = {
  root: { position: 'absolute', inset: 0, overflow: 'hidden', zIndex: 1, background: '#020806' },
  picture: { position: 'absolute', inset: 0, overflow: 'hidden' },
  bg: { position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', pointerEvents: 'none' },
  fill: { position: 'absolute', inset: 0, width: '100%', height: '100%', pointerEvents: 'none' },
  controls: { position: 'absolute', left: '50%', top: 12, transform: 'translateX(-50%)', zIndex: 3100, display: 'flex',
    alignItems: 'center', gap: 10, padding: '4px 10px', borderRadius: 6, background: 'rgba(0,20,12,0.65)', border: '1px solid rgba(120,255,180,0.35)' },
  btn: { background: 'transparent', border: 'none', color: '#a8ffc8', fontSize: 18, cursor: 'pointer', padding: '2px 6px' },
  miniGlass: { position: 'absolute', inset: 0, pointerEvents: 'none', zIndex: 3000, boxShadow: 'inset 0 0 10px 3px rgba(0,0,0,0.7)',
    background: 'repeating-linear-gradient(0deg, rgba(0,0,0,0.22) 0px, rgba(0,0,0,0.22) 1px, transparent 1px, transparent 3px), radial-gradient(ellipse at 30% 20%, rgba(220,255,240,0.16), transparent 55%), radial-gradient(ellipse at center, transparent 55%, rgba(0,0,0,0.55) 100%)' },
  glass: { position: 'absolute', inset: 0, pointerEvents: 'none', boxShadow: 'inset 0 0 60px 12px rgba(0,0,0,0.7)',
    background: 'repeating-linear-gradient(0deg, rgba(0,0,0,0.18) 0px, rgba(0,0,0,0.18) 1px, transparent 1px, transparent 3px), radial-gradient(ellipse at center, transparent 60%, rgba(0,0,0,0.5) 100%)' },
  caption: { position: 'absolute', left: '3%', top: '4%', color: '#a8ffc8', fontFamily: 'ui-monospace, Menlo, monospace',
    fontSize: 'clamp(11px, 1.6vw, 22px)', letterSpacing: '0.12em', textShadow: '0 0 6px rgba(120,255,180,0.6)', pointerEvents: 'none' },
  label: { color: '#a8ffc8', fontFamily: 'ui-monospace, Menlo, monospace', fontSize: 14, minWidth: 18, textAlign: 'center' },
};
