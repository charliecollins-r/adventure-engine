import { useLayoutEffect, useRef, useState, type CSSProperties } from 'react';
import type { Adventure, Portrait } from '../engine/types';
import { resolveAsset } from '../engine/assetResolver';

interface PortraitFrameProps {
  portrait: Portrait;
  adventureId: string;
  /** About how tall to draw it, in CSS px. */
  height: number;
  /** Pixel-art adventure (setting.pixel_art): hard pixels, and the picture drawn at a whole multiple of its own size. */
  pixelArt?: boolean;
}

/** The portraits fetched ahead (by URL). */
const loaded = new Map<string, { w: number; h: number }>();
/** The pictures being fetched, kept so the browser doesn't drop them before they load. */
const fetching = new Map<string, HTMLImageElement>();

/** Every portrait picture an adventure can show: its speakers' faces (and their variants) and every `portrait` on a
 *  line or a dialogue. */
export function portraitImages(adventure: Adventure): string[] {
  const out = new Set<string>();
  const add = (p: unknown) => {
    if (typeof p === 'string') out.add(p);
    else if (p && typeof p === 'object' && typeof (p as Portrait).image === 'string') out.add((p as Portrait).image);
  };
  for (const sp of Object.values(adventure.setting?.speakers ?? {})) {
    add(sp.portrait);
    for (const v of sp.variants ?? []) add(v.portrait);
  }
  (function walk(x: unknown) {
    if (Array.isArray(x)) x.forEach(walk);
    else if (x && typeof x === 'object') {
      for (const [k, v] of Object.entries(x)) { if (k === 'portrait') add(v); else walk(v); }
    }
  })([adventure.objects, adventure.views, adventure.events, adventure.phases, adventure.items, adventure.setting]);
  return [...out];
}

/** Fetch an adventure's portraits ahead (round 6, the Marguerite: Teo's first line showed an empty black frame while
 *  his face loaded). Safe to call again: a picture is fetched once. */
export function preloadPortraits(adventureId: string, images: string[]) {
  for (const image of images) {
    const src = resolveAsset(adventureId, image);
    if (loaded.has(src) || fetching.has(src)) continue;
    const el = new Image();
    el.onload = () => { loaded.set(src, { w: el.naturalWidth, h: el.naturalHeight }); fetching.delete(src); };
    el.onerror = () => { fetching.delete(src); };
    fetching.set(src, el);
    el.src = src;
  }
}

/**
 * A Sierra-style talking head: the speaker's picture in a dark bevelled frame, beside a subtitle or a dialogue box
 * (message.portrait, show_dialogue.portrait).
 */
export function PortraitFrame({ portrait, adventureId, height, pixelArt }: PortraitFrameProps) {
  const src = resolveAsset(adventureId, portrait.image);
  // never an empty frame: the frame appears with its picture (preloadPortraits fetched it ahead, so that is at once)
  const [seen, setSeen] = useState<{ src: string; w: number; h: number } | null>(null);
  const ref = useRef<HTMLImageElement>(null);
  // the frame shows once this <img> has its picture (at once when it was fetched ahead and is in the cache)
  useLayoutEffect(() => {
    const el = ref.current;
    if (el && el.complete && el.naturalWidth > 0 && seen?.src !== src) setSeen({ src, w: el.naturalWidth, h: el.naturalHeight });
  });
  const natural = seen?.src === src ? seen : null;
  let h = height;
  let w: number | undefined;
  if (natural) {
    // pixel art: a whole number of screen pixels per picture pixel, so every pixel is the same size
    const k = pixelArt ? Math.max(1, Math.round(height / natural.h)) : height / natural.h;
    h = natural.h * k;
    w = natural.w * k;
  }
  const img: CSSProperties = {
    display: 'block', height: h, width: w, imageRendering: pixelArt ? 'pixelated' : 'auto',
    visibility: natural ? 'visible' : 'hidden',
  };
  return (
    <div data-portrait={portrait.image} style={{ ...styles.frame, visibility: natural ? 'visible' : 'hidden' }}>
      <img ref={ref} src={src} alt={portrait.name ?? ''} style={img}
        onLoad={(e) => { const el = e.currentTarget; const size = { w: el.naturalWidth, h: el.naturalHeight }; loaded.set(src, size); setSeen({ src, ...size }); }} />
      {portrait.name && <div style={{ ...styles.name, fontSize: Math.max(11, Math.round(height * 0.055)) }}>{portrait.name}</div>}
    </div>
  );
}

const styles: Record<string, CSSProperties> = {
  frame: {
    flex: '0 0 auto', alignSelf: 'flex-end', padding: 4, background: '#14110c',
    border: '2px solid #8a7444', boxShadow: 'inset 0 0 0 2px #2a2216, 0 4px 14px rgba(0,0,0,0.6)', borderRadius: 2,
    pointerEvents: 'none',
  },
  name: { color: '#d9c48a', textAlign: 'center', marginTop: 3, fontFamily: 'Georgia, serif', letterSpacing: '0.5px' },
};
