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
  /** The tallest the picture may be drawn, in CSS px (full screen: PORTRAIT_MAX_H of the picture). */
  maxHeight?: number;
}

/** The tallest a full-screen portrait is drawn, as a fraction of the picture's height (Follow the Water's polish
 *  round 8: on a phone, 844x390, Don Tito's 198 px face was drawn at its own size, one picture pixel a screen pixel,
 *  60% of the picture over Nell and Tito both). A 2x pixel-art face at 1080p (396 px) still fits. */
export const PORTRAIT_MAX_H = 0.37;

/** How a portrait picture `natural` is drawn to about `height` px: pixel art at a whole multiple of its size, the
 *  largest that fits `maxHeight`; a picture taller than `maxHeight` at its own size is drawn smaller to `height`
 *  (smoothly: hard pixels at under one to one drop rows). */
export function portraitDraw(natural: { w: number; h: number }, height: number, pixelArt = false, maxHeight = Infinity): { w: number; h: number; smooth: boolean } {
  const cap = Math.max(1, maxHeight);
  if (pixelArt) {
    let k = Math.max(1, Math.round(height / natural.h));
    while (k > 1 && natural.h * k > cap) k--;
    if (natural.h * k <= cap) return { w: natural.w * k, h: natural.h * k, smooth: false };
  }
  const k = Math.min(height, cap) / natural.h;
  return { w: natural.w * k, h: natural.h * k, smooth: pixelArt };
}

/** The whole frame's height in CSS px as PortraitFrame draws it (picture, name, padding and border), so the subtitle
 *  band can test the face where it really is. A picture not fetched yet counts as `height` tall. */
export function portraitFrameHeight(adventureId: string, portrait: Portrait, height: number, pixelArt = false, maxHeight = Infinity): number {
  const natural = loaded.get(resolveAsset(adventureId, portrait.image));
  const h = natural ? portraitDraw(natural, height, pixelArt, maxHeight).h : Math.min(height, maxHeight);
  const name = portrait.name ? Math.max(11, Math.round(height * 0.055)) * 1.25 + 3 : 0;
  return h + name + 12;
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
export function PortraitFrame({ portrait, adventureId, height, pixelArt, maxHeight }: PortraitFrameProps) {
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
  let h = Math.min(height, maxHeight ?? Infinity);
  let w: number | undefined;
  let smooth = false;
  if (natural) ({ h, w, smooth } = portraitDraw(natural, height, pixelArt, maxHeight));
  const img: CSSProperties = {
    display: 'block', height: h, width: w, imageRendering: pixelArt && !smooth ? 'pixelated' : 'auto',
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
