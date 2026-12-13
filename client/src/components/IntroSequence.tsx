import { useState, useEffect, useCallback, useRef, type CSSProperties, type ReactNode } from 'react';

interface IntroSequenceProps {
  pages: string[];
  title: string;
  onComplete: () => void;
  /** A painting shown (dimmed, slowly drifting) behind the text instead of black. */
  backdrop?: string;
  /** Voice clip per page (same order as pages); played as each page appears. */
  voices?: (string | null | undefined)[];
  onVoice?: (clip: string) => void;
  onStopVoice?: () => void;
  /** Co-op: a click or key asks for the next page (the host turns it for everyone) instead of turning it; no skip. */
  onAdvance?: () => void;
  /** Co-op: each time this goes up, the next page (the host turned it). */
  advanceSignal?: number;
  /** The player character, drawn sharp over the blurred backdrop on a 960x540 stage laid out like the game's
   *  picture; at the end the painting comes into focus and the game starts on the same frame. */
  figure?: ReactNode;
}

const styles: Record<string, CSSProperties> = {
  overlay: {
    position: 'fixed',
    top: 0,
    left: 0,
    width: '100vw',
    height: '100vh',
    backgroundColor: '#000',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 2000,
    transition: 'opacity 1.2s ease-out',
    userSelect: 'none',
  },
  content: {
    maxWidth: '600px',
    padding: '40px',
    textAlign: 'center',
    transition: 'opacity 0.8s ease-in-out',
  },
  title: {
    fontSize: '2.2rem',
    fontFamily: '"Georgia", serif',
    color: '#c0a030',
    letterSpacing: '4px',
    marginBottom: '40px',
    textShadow: '0 0 20px rgba(192, 160, 48, 0.3)',
    textTransform: 'uppercase',
  },
  text: {
    fontSize: '1.05rem',
    fontFamily: '"Georgia", serif',
    color: '#a09070',
    lineHeight: '2',
    letterSpacing: '0.5px',
  },
  bottomPrompts: {
    position: 'absolute',
    bottom: '40px',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    gap: '12px',
  },
  prompt: {
    fontSize: '12px',
    fontFamily: 'monospace',
    color: '#4a3a2a',
    letterSpacing: '2px',
    animation: 'intro-pulse 2s ease-in-out infinite',
  },
  skipLink: {
    fontSize: '11px',
    fontFamily: 'monospace',
    color: '#3a2a1a',
    letterSpacing: '1px',
    cursor: 'pointer',
    background: 'none',
    border: 'none',
    padding: '4px 12px',
    transition: 'color 0.2s ease',
  },
};

const KEYFRAMES = `
@keyframes intro-drift {
  0% { transform: scale(1.04) translate(0, 0); }
  100% { transform: scale(1.12) translate(-1.5%, -1%); }
}
@keyframes intro-pulse {
  0%, 100% { opacity: 0.3; }
  50% { opacity: 0.8; }
}
`;

let introStylesInjected = false;

export function IntroSequence({ pages, title, onComplete, backdrop, voices, onVoice, onStopVoice, onAdvance, advanceSignal, figure }: IntroSequenceProps) {
  const staged = !!(backdrop && figure);
  const [focused, setFocused] = useState(false);   // staged: the painting comes into focus before play
  const [fit, setFit] = useState(1);
  useEffect(() => {
    if (!staged) return;
    const f = () => setFit(Math.min(window.innerWidth / 960, window.innerHeight / 540));
    f(); window.addEventListener('resize', f); return () => window.removeEventListener('resize', f);
  }, [staged]);
  const finish = useCallback((delay: number) => {
    if (!staged) { setExiting(true); setTimeout(onComplete, delay); return; }
    setFocused(true);                                 // text fades, the room sharpens, then play starts on it
    setTimeout(onComplete, 1500);
  }, [staged, onComplete]); // eslint-disable-line react-hooks/exhaustive-deps
  const [pageIndex, setPageIndex] = useState(-1);
  const [textVisible, setTextVisible] = useState(false);
  const [exiting, setExiting] = useState(false);
  const skippedRef = useRef(false);

  useEffect(() => {
    if (!introStylesInjected) {
      introStylesInjected = true;
      const el = document.createElement('style');
      el.textContent = KEYFRAMES;
      document.head.appendChild(el);
    }
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      setPageIndex(0);
      setTimeout(() => setTextVisible(true), 100);
    }, 800);
    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    const clip = pageIndex >= 0 ? voices?.[pageIndex] : null;
    if (clip && onVoice) onVoice(clip);
  }, [pageIndex]); // eslint-disable-line react-hooks/exhaustive-deps

  const advance = useCallback(() => {
    if (exiting) return;
    onStopVoice?.();

    setTextVisible(false);
    setTimeout(() => {
      const next = pageIndex + 1;
      if (next >= pages.length) {
        finish(1200);
      } else {
        setPageIndex(next);
        setTimeout(() => setTextVisible(true), 100);
      }
    }, 600);
  }, [pageIndex, pages.length, exiting, finish, onStopVoice]);

  const skip = useCallback(() => {
    if (skippedRef.current) return;
    skippedRef.current = true;
    onStopVoice?.();
    finish(600);
  }, [finish, onStopVoice]);

  const next = onAdvance ?? advance;
  const advanceRef = useRef(advance);
  advanceRef.current = advance;
  const signalSeen = useRef(advanceSignal ?? 0);
  useEffect(() => {
    if (advanceSignal === undefined || advanceSignal <= signalSeen.current) return;
    signalSeen.current = advanceSignal;
    advanceRef.current();
  }, [advanceSignal]);

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { if (!onAdvance) skip(); }
      else if (e.key === ' ' || e.key === 'Enter') next();
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [next, skip, onAdvance]);

  const handleClick = useCallback(
    (e: React.MouseEvent) => {
      const target = e.target as HTMLElement;
      if (target.closest('[data-skip-intro]')) return;
      if (pageIndex === -1) return;
      next();
    },
    [pageIndex, next],
  );

  const showTitle = pageIndex === -1;
  const currentPage = pageIndex >= 0 && pageIndex < pages.length ? pages[pageIndex] : null;

  if (staged) {
    const words = (showTitle || textVisible) && !focused;
    return (
      <div data-intro-backdrop="stage" style={{ ...styles.overlay, backgroundColor: '#0b0808', cursor: 'pointer' }} onClick={handleClick}>
        <div style={{ position: 'absolute', inset: 0, backgroundImage: `url("${backdrop}")`, backgroundSize: 'cover', backgroundPosition: 'center',
          filter: 'blur(24px) brightness(0.35)', transform: 'scale(1.1)' }} />
        <div style={{ position: 'absolute', left: '50%', top: '50%', width: 960, height: 540, marginLeft: -480, marginTop: -270,
          transform: `scale(${fit})`, overflow: 'hidden' }}>
          <div style={{ position: 'absolute', inset: 0, backgroundImage: `url("${backdrop}")`, backgroundSize: 'cover', backgroundPosition: 'center',
            filter: focused ? 'blur(0px) brightness(1)' : 'blur(5px) brightness(0.6)', transform: focused ? 'scale(1)' : 'scale(1.03)',
            transition: 'filter 1.4s ease-in-out, transform 1.4s ease-in-out' }} />
          <div data-intro-figure style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>{figure}</div>
          <div style={{ position: 'absolute', left: 0, right: 0, top: 34, display: 'flex', justifyContent: 'center', pointerEvents: 'none' }}>
            <div style={{ maxWidth: 640, padding: '18px 30px', textAlign: 'center', borderRadius: 14, background: showTitle ? 'transparent' : 'rgba(20, 12, 8, 0.55)',
              boxShadow: showTitle ? 'none' : '0 0 40px rgba(0,0,0,0.45)', opacity: words ? 1 : 0, transition: 'opacity 0.8s ease-in-out' }}>
              {showTitle && <div style={{ ...styles.title, marginBottom: 0, fontSize: '2.6rem', color: '#f2c75c', textShadow: '0 2px 12px rgba(0,0,0,0.85), 0 0 24px rgba(242,199,92,0.35)' }}>{title}</div>}
              {currentPage && <div style={{ ...styles.text, color: '#f6e6c8', fontSize: '1.25rem', lineHeight: 1.7, textShadow: '0 1px 6px rgba(0,0,0,0.9)' }}>{currentPage}</div>}
            </div>
          </div>
          {pageIndex >= 0 && !focused && (
            <div style={{ position: 'absolute', bottom: 14, left: 0, right: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6 }}>
              <div style={{ ...styles.prompt, color: '#e8d2a8' }}>click to continue</div>
              {!onAdvance && <button data-skip-intro style={{ ...styles.skipLink, color: '#c9ab80' }} onClick={skip}>skip intro</button>}
            </div>
          )}
        </div>
      </div>
    );
  }

  return (
    <div
      data-intro-backdrop={backdrop ? 'painting' : 'black'}
      style={{ ...styles.overlay, opacity: exiting ? 0 : 1 }}
      onClick={handleClick}
    >
      {backdrop && (
        <>
          <div style={{ position: 'absolute', inset: 0, overflow: 'hidden' }}>
            <div style={{ position: 'absolute', inset: 0, backgroundImage: `url("${backdrop}")`, backgroundSize: 'cover',
              backgroundPosition: 'center', filter: 'blur(2px) brightness(0.55) saturate(1.05)',
              animation: 'intro-drift 40s ease-in-out infinite alternate' }} />
          </div>
          <div style={{ position: 'absolute', inset: 0, background: 'radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0.15) 0%, rgba(0,0,0,0.6) 100%)' }} />
        </>
      )}
      <div style={{ ...styles.content, position: 'relative', opacity: showTitle || textVisible ? 1 : 0,
        ...(backdrop ? { background: 'rgba(20, 12, 8, 0.45)', borderRadius: 14, boxShadow: '0 0 60px rgba(0,0,0,0.5)' } : {}) }}>
        {showTitle && <div style={{ ...styles.title, ...(backdrop ? { color: '#f2c75c', marginBottom: 0, textShadow: '0 2px 12px rgba(0,0,0,0.8), 0 0 24px rgba(242,199,92,0.35)' } : {}) }}>{title}</div>}
        {currentPage && (
          <div style={{ ...styles.text, ...(backdrop ? { color: '#f6e6c8', fontSize: '1.2rem', textShadow: '0 1px 6px rgba(0,0,0,0.9)' } : {}) }}>
            {currentPage.split('\n').map((line, i) => (
              <span key={i}>
                {line}
                {i < currentPage.split('\n').length - 1 && <br />}
              </span>
            ))}
          </div>
        )}
      </div>

      {pageIndex >= 0 && !exiting && (
        <div style={styles.bottomPrompts}>
          <div style={{ ...styles.prompt, ...(backdrop ? { color: '#e8d2a8' } : {}) }}>click to continue</div>
          {!onAdvance && <button
            data-skip-intro
            style={{ ...styles.skipLink, ...(backdrop ? { color: '#b89a70' } : {}) }}
            onClick={skip}
            onMouseEnter={(e) => { (e.target as HTMLElement).style.color = backdrop ? '#f2d7a0' : '#6a5a3a'; }}
            onMouseLeave={(e) => { (e.target as HTMLElement).style.color = backdrop ? '#b89a70' : '#3a2a1a'; }}
          >
            skip intro
          </button>}
        </div>
      )}
    </div>
  );
}
