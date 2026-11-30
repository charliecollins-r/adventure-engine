import { useEffect, useState, type CSSProperties } from 'react';
import type { ScenarioEngine } from '../engine/ScenarioEngine';
import type { CctvFeed as CctvFeedDef } from '../engine/types';
import { depthScaleAt } from '../engine/walkable';
import { resolveAsset } from '../engine/assetResolver';
import { SpriteObject } from './SpriteObject';

/**
 * A security feed (view.cctv): another room, live, as its camera sees it. Draws that room's painting, its visible
 * sprite objects and any patrol walking through it right now, under a CCTV grade, with arrows to switch cameras.
 * It redraws itself every frame, so a patrol crosses the feed smoothly while the game clock runs.
 */
const SX = 960 / 960, SY = 540 / 720;
const depthZ = (y: number) => 10 + 2 * Math.round(Math.max(0, Math.min(720, y)) * (540 / 720));
const DEFAULT_FILTER = 'grayscale(1) sepia(1) hue-rotate(75deg) saturate(2.4) brightness(0.8) contrast(1.25)';

export function CctvFeed({ engine, feed }: { engine: ScenarioEngine; feed: CctvFeedDef }) {
  const [cam, setCam] = useState(0);
  const [staticUntil, setStaticUntil] = useState(0);
  const [, setTick] = useState(0);
  const scenarioId = engine.getScenario().metadata.id;
  const cameras = feed.cameras.filter((c) => engine.getScenario().views.some((v) => v.id === c.view));
  const camera = cameras[Math.min(cam, cameras.length - 1)];

  // redraw every frame: the patrol moves on the game clock
  useEffect(() => {
    let raf = 0;
    const loop = () => { setTick((t) => (t + 1) % 1_000_000); raf = requestAnimationFrame(loop); };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, []);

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
  const view = engine.getScenario().views.find((v) => v.id === camera.view)!;
  const area = engine.getWalkArea(camera.view);
  const objects = engine.getVisibleObjects(camera.view).filter((o) => o.sprite);
  const patrols = engine.getPatrolSightings(camera.view).filter((p) => p.sprite);
  const showStatic = performance.now() < staticUntil && feed.static;
  const staticFrame = Math.floor(performance.now() / 70) % (feed.static?.columns ?? 1);

  return (
    <div data-cctv={camera.view} style={styles.root}>
      <div style={{ ...styles.picture, filter: feed.filter ?? DEFAULT_FILTER }}>
        {view.background_file && <img src={resolveAsset(scenarioId, view.background_file)} alt="" style={styles.bg} draggable={false} />}
        {objects.map((o) => (
          <SpriteObject key={o.id} sprite={o.sprite!} shadow={o.shadow} scenarioId={scenarioId} x={o.position.x} y={o.position.y}
            scaleX={SX} scaleY={SY} cursor="default" onClick={() => {}} passThrough fixedFrame={engine.getSpriteFrame(o)}
            layerZ={area ? (o.layer === 'floor' ? 2 : depthZ(o.position.y)) : undefined} />
        ))}
        {patrols.map((p) => (
          <SpriteObject key={`patrol:${p.id}`} patrolId={p.id} passThrough opacity={p.opacity} scenarioId={scenarioId}
            sprite={{ ...p.sprite!, scale: p.sprite!.scale * (area ? depthScaleAt(area, p.y, p.x) : 1), flip: p.flip !== !!p.sprite!.flip }}
            shadow={p.shadow} x={p.x} y={p.y} scaleX={SX} scaleY={SY} cursor="default" onClick={() => {}} layerZ={area ? depthZ(p.y) : 5} />
        ))}
      </div>
      {showStatic && (
        <div style={{ ...styles.fill, zIndex: 3000, backgroundImage: `url(${resolveAsset(scenarioId, feed.static!.file)})`,
          backgroundSize: `${feed.static!.columns * 100}% 100%`, backgroundPosition: `${(staticFrame / Math.max(1, feed.static!.columns - 1)) * 100}% 0` }} />
      )}
      {feed.overlay && <img src={resolveAsset(scenarioId, feed.overlay)} alt="" style={{ ...styles.fill, zIndex: 3001 }} draggable={false} />}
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
  label: { color: '#a8ffc8', fontFamily: 'ui-monospace, Menlo, monospace', fontSize: 14, minWidth: 18, textAlign: 'center' },
};
