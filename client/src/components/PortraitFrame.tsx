import { useState, type CSSProperties } from 'react';
import type { Portrait } from '../engine/types';
import { resolveAsset } from '../engine/assetResolver';

interface PortraitFrameProps {
  portrait: Portrait;
  adventureId: string;
  /** About how tall to draw it, in CSS px. */
  height: number;
  /** Pixel-art adventure (setting.pixel_art): hard pixels, and the picture drawn at a whole multiple of its own size. */
  pixelArt?: boolean;
}

/**
 * A Sierra-style talking head: the speaker's picture in a dark bevelled frame, beside a subtitle or a dialogue box
 * (message.portrait, show_dialogue.portrait).
 */
export function PortraitFrame({ portrait, adventureId, height, pixelArt }: PortraitFrameProps) {
  const [natural, setNatural] = useState<{ w: number; h: number } | null>(null);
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
    <div data-portrait={portrait.image} style={styles.frame}>
      <img src={resolveAsset(adventureId, portrait.image)} alt={portrait.name ?? ''} style={img}
        onLoad={(e) => { const el = e.currentTarget; setNatural({ w: el.naturalWidth, h: el.naturalHeight }); }} />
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
