import { useEffect, useCallback, useState, type CSSProperties } from 'react';
import type { PixelArtSetting } from '../engine/types';
import { closeupPixelWidth } from '../pixelArt';

interface CloseupOverlayProps {
  imageSrc: string;
  /** Images drawn over it, bottom first (show_closeup layers: a map's scratched routes). */
  layerSrcs?: string[];
  onClose: () => void;
  /** A line is on screen: the "click anywhere to close" hint steps aside so it never sits under the subtitle. */
  lineShowing?: boolean;
  /** setting.pixel_art: the picture is drawn at a whole number of device pixels per game pixel (closeupPixelWidth),
   *  so words set on the game grid stay sharp instead of losing every other pixel. */
  pixelArt?: PixelArtSetting;
}

const styles: Record<string, CSSProperties> = {
  backdrop: {
    position: 'fixed',
    top: 0,
    left: 0,
    width: '100vw',
    height: '100vh',
    backgroundColor: 'rgba(0, 0, 0, 0.75)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 500,
    cursor: 'pointer',
    animation: 'closeup-fade-in 0.3s ease-out',
  },
  frame: {
    position: 'relative',
    maxWidth: '720px',
    maxHeight: '80vh',
    border: '3px solid #3a2a18',
    borderRadius: '4px',
    boxShadow: '0 0 40px rgba(192, 160, 48, 0.15), 0 8px 32px rgba(0, 0, 0, 0.6)',
    overflow: 'hidden',
    animation: 'closeup-scale-in 0.3s ease-out',
  },
  image: {
    display: 'block',
    width: '100%',
    height: 'auto',
    maxHeight: '80vh',
    objectFit: 'contain',
  },
  closeHint: {
    position: 'absolute',
    bottom: '8px',
    right: '10px',
    fontSize: '11px',
    fontFamily: 'monospace',
    color: 'rgba(192, 160, 48, 0.5)',
    pointerEvents: 'none',
    textShadow: '0 1px 3px rgba(0, 0, 0, 0.8)',
  },
};

const KEYFRAMES = `
@keyframes closeup-fade-in {
  from { opacity: 0; }
  to { opacity: 1; }
}
@keyframes closeup-scale-in {
  from { opacity: 0; transform: scale(0.92); }
  to { opacity: 1; transform: scale(1); }
}
`;

let closeupStylesInjected = false;

export function CloseupOverlay({ imageSrc, layerSrcs, onClose, lineShowing, pixelArt }: CloseupOverlayProps) {
  const measure = () => closeupPixelWidth(pixelArt, window.innerWidth, window.innerHeight, window.devicePixelRatio || 1);
  const [pixelWidth, setPixelWidth] = useState<number | null>(measure);
  useEffect(() => {
    if (!pixelArt) return;
    const on = () => setPixelWidth(measure());
    window.addEventListener('resize', on);
    return () => window.removeEventListener('resize', on);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pixelArt?.width, pixelArt?.height]);

  useEffect(() => {
    if (!closeupStylesInjected) {
      closeupStylesInjected = true;
      const el = document.createElement('style');
      el.textContent = KEYFRAMES;
      document.head.appendChild(el);
    }
  }, []);

  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (e.key === 'Escape' || e.key === ' ' || e.key === 'Enter') {
        e.preventDefault();
        onClose();
      }
    },
    [onClose],
  );

  useEffect(() => {
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [handleKeyDown]);

  // A click anywhere closes it, the picture included, as the hint says: a show_closeup picture holds no hotspots
  // (a close-up with things to click is a view with `back_label`, drawn by GameView, never this overlay).
  return (
    <div style={styles.backdrop} onClick={onClose} data-closeup-backdrop>
      <div
        style={pixelWidth ? { ...styles.frame, maxWidth: 'none', maxHeight: 'none', width: pixelWidth, boxSizing: 'content-box' } : styles.frame}
        data-closeup
      >
        <img
          src={imageSrc}
          alt="Close-up view"
          style={pixelWidth ? { ...styles.image, maxHeight: 'none', imageRendering: 'pixelated' } : styles.image}
          onError={(e) => {
            (e.target as HTMLElement).style.display = 'none';
          }}
        />
        {(layerSrcs ?? []).map((src) => (
          <img key={src} src={src} alt="" data-closeup-layer style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'contain', pointerEvents: 'none' }} />
        ))}
        {!lineShowing && <div style={styles.closeHint}>click anywhere to close</div>}
      </div>
    </div>
  );
}
