import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from 'react';
import type { KeypadKey, PuzzleWidget, WidgetSubmitResult } from '../engine/types';
import { resolveAsset } from '../engine/assetResolver';
import { crispStep } from '../crispScale';

const reducedMotion = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

interface KeypadWidgetProps {
  widget: PuzzleWidget;
  adventureId: string;
  onKeyPress: () => void;
  onSubmit: (entry: string[]) => WidgetSubmitResult;
  onClose: () => void;
  /** Plays a key's sound or the fail sound (a setting.sounds key or a file path). */
  playSound?: (sound: string) => void;
  /** config.reference's picture when its conditions hold (the player has the clue with them). */
  referenceImage?: string;
  /** config.reference.marks whose conditions hold: a pulsing ring over a spot of the picture (Tilly's first balloon as
   *  she says "The first one is..."), `at` in fractions of the picture, `radius` a fraction of its width. */
  referenceMarks?: { at: [number, number]; radius: number }[];
  /** The prompt as it reads now (config.prompt_variants, engine.widgetPrompt); else config.prompt. */
  prompt?: string;
  /** Pixel art (setting.pixel_art): the reference picture is drawn only at a crisp step of its file (1x, 1/2 …, never
   *  in between: crispScale.ts), and a tap shows it as big as the window allows (a phone's panel is too small to read it). */
  crispReference?: boolean;
  /**
   * Co-op: one entry for everyone. Keys go to the host, which orders them (two players pressing at once both count, in
   * the order they reached it) and every screen shows the same entry, each glyph ringed in its presser's colour. The
   * submit runs on every screen as the last key lands (AdventurePlayer's coopKeypadPress), so this widget only shows.
   */
  shared?: SharedKeypad;
}

export interface PadPress { i: number; slot: number }
export interface SharedKeypad {
  entry: PadPress[];
  /** a wrong entry, shown red for a moment after the entry itself was cleared */
  flash: PadPress[] | null;
  feedback: string | null;
  /** bumps on every press (the twin keys' glow) */
  seq: number;
  onPress(i: number): void;
  onClear(): void;
  colour(slot: number): string;
  /** the other players' pointers resting on a key (by index) */
  pointers?: { i: number; colour: string; name: string }[];
  /** driver mode: keys another player suggests (by index), shown as a pulsing glow in their colour */
  suggested?: { i: number; colour: string; name: string }[];
}

const normalize = (k: string | KeypadKey): KeypadKey => (typeof k === 'string' ? { value: k, label: k } : k);
/** A keypad widget's keys, each as an object. */
export const keypadKeys = (w: PuzzleWidget): KeypadKey[] => (w.config.keys ?? []).map(normalize);
/** How many keys make an entry. */
export function keypadLength(w: PuzzleWidget): number {
  const sol = w.config.solution;
  return w.config.code_length ?? (typeof sol === 'string' ? sol.length : Array.isArray(sol) ? sol.length : 4);
}

export function KeypadWidget({ widget, adventureId, onKeyPress, onSubmit, onClose, playSound, referenceImage, referenceMarks, crispReference, shared, prompt }: KeypadWidgetProps) {
  const cfg = widget.config;
  const keys = keypadKeys(widget);
  const length = keypadLength(widget);
  const [ownEntry, setEntry] = useState<string[]>([]);
  const [ownPressed, setPressed] = useState<KeypadKey[]>([]);   // the keys themselves (two keys may share a value)
  const wood = cfg.look === 'wood';
  const [ownFeedback, setFeedback] = useState<string | null>(null);
  const [ownFlash, setFlash] = useState(false);
  const shown = shared ? (shared.flash ?? shared.entry) : null;
  const entry = shown ? shown.map((p) => keys[p.i]?.value ?? '') : ownEntry;
  const pressed = shown ? shown.map((p) => keys[p.i]) : ownPressed;
  const feedback = shared ? shared.feedback : ownFeedback;
  const flash = shared ? !!shared.flash : ownFlash;
  const [hovered, setHovered] = useState<number | null>(null);
  const [lit, setLit] = useState<{ value: string; seq: number } | null>(null);   // keys sharing the pressed key's value glow together

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') { if (enlargedRef.current) setEnlarged(false); else onClose(); } };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  const enlargedRef = useRef(false);
  const byValue = (v: string) => keys.find((k) => k.value === v);

  // The whole panel always fits the window: with a reference picture on a landscape screen it sits beside the keys
  // (stacked above them, a 1280x720 laptop cut off the title and the buttons), and whatever is still too big is
  // scaled down to fit (a phone, a short window).
  const panelRef = useRef<HTMLDivElement>(null);
  const landscape = () => typeof window !== 'undefined' && window.innerWidth > window.innerHeight * 1.15;
  const [wide, setWide] = useState(landscape);
  const [fit, setFit] = useState(1);
  useLayoutEffect(() => {
    const p = panelRef.current;
    if (!p) return;
    const measure = () => {
      setWide(landscape());
      const s = Math.min(1, (window.innerHeight - 24) / Math.max(1, p.offsetHeight), (window.innerWidth - 24) / Math.max(1, p.offsetWidth));
      setFit((f) => (Math.abs(f - s) < 0.005 ? f : s));
    };
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(p);
    window.addEventListener('resize', measure);
    return () => { ro.disconnect(); window.removeEventListener('resize', measure); };
  }, [referenceImage]);
  const side = !!referenceImage && wide;

  // Crisp reference (pixel art): its box is sized from the window (beside the keys: up to 38% of the width), the picture
  // inside it drawn at the largest crisp step that fits the box as the panel is finally drawn (its fit scale and the
  // screen's pixel ratio included), and the box shrinks to it while the panel needs no scaling
  const [natural, setNatural] = useState<{ w: number; h: number } | null>(null);
  const [enlarged, setEnlarged] = useState(false);
  enlargedRef.current = enlarged;
  const [win, setWin] = useState(() => ({ w: typeof window !== 'undefined' ? window.innerWidth : 1280, h: typeof window !== 'undefined' ? window.innerHeight : 720 }));
  useEffect(() => {
    if (!crispReference) return;
    const on = () => setWin({ w: window.innerWidth, h: window.innerHeight });
    window.addEventListener('resize', on);
    return () => window.removeEventListener('resize', on);
  }, [crispReference]);
  const dpr = typeof window !== 'undefined' ? window.devicePixelRatio || 1 : 1;
  const crisp = (() => {
    if (!crispReference || !natural) return null;
    const asp = natural.h / natural.w;
    const nominal = Math.max(160, side ? Math.min(win.w * 0.38, (win.h - 280) / asp, natural.w * 2 / dpr) : Math.min(win.w * 0.7, 360));
    const step = crispStep(natural.w, natural.h, nominal * fit * dpr, nominal * asp * fit * dpr, 1.08);
    const imgW = (natural.w * step) / (dpr * fit);   // its css width under the panel's fit scale: exactly step x the file on screen
    // never smaller than the picture: the step's 8% slack let it spill out of a nominal box, over the Clear row below
    // (the Marguerite's Morse card on a phone, polish round 9)
    const boxW = fit >= 0.999 ? imgW : Math.max(nominal, imgW);
    const big = crispStep(natural.w, natural.h, (win.w - 24) * dpr, (win.h - 24) * dpr);
    return { step, imgW, imgH: imgW * asp, boxW, boxH: boxW * asp, big, bigW: (natural.w * big) / dpr, bigH: (natural.h * big) / dpr };
  })();

  // co-op: the last press (anyone's) lights its twin keys, as a press of your own does
  const lastShared = shared?.entry[shared.entry.length - 1];
  useEffect(() => {
    if (!shared || !lastShared) return;
    const k = keys[lastShared.i];
    if (k) setLit((l) => ({ value: k.value, seq: (l?.seq ?? 0) + 1 }));
  }, [shared?.seq]);   // eslint-disable-line react-hooks/exhaustive-deps

  const press = (k: KeypadKey, index: number) => {
    if (shared) { if (shared.entry.length < length) shared.onPress(index); return; }
    if (entry.length >= length) return;
    onKeyPress();
    const keySound = k.sound ?? cfg.press_sound;
    if (keySound) playSound?.(keySound);
    setLit((l) => ({ value: k.value, seq: (l?.seq ?? 0) + 1 }));
    const next = [...entry, k.value];
    setEntry(next);
    setPressed((p) => [...p, k]);
    setFeedback(null);
    if (next.length === length) {
      setTimeout(() => {
        const result = onSubmit(next);
        if (!result.solved) {
          if (cfg.fail_sound) playSound?.(cfg.fail_sound);
          setFeedback(result.feedback ?? 'Nothing happens.');
          setFlash(true);
          setTimeout(() => { setFlash(false); setEntry([]); setPressed([]); }, 450);
        }
      }, 250);
    }
  };

  const renderGlyph = (k: KeypadKey | undefined, size: number) =>
    k?.color ? (
      <span style={{ width: size * 0.82, height: size * 0.82, borderRadius: '50%', pointerEvents: 'none',
        background: `radial-gradient(circle at 35% 30%, rgba(255,255,255,0.75) 0%, rgba(255,255,255,0) 28%), ${k.color}`,
        boxShadow: 'inset 0 -4px 6px rgba(0,0,0,0.28), 0 2px 3px rgba(0,0,0,0.35)', border: '2px solid rgba(60,35,15,0.55)' }} />
    ) : k?.image ? (
      <img src={resolveAsset(adventureId, k.image)} alt={k.label ?? k.value} style={{ width: size, height: size, objectFit: 'contain', pointerEvents: 'none' }} />
    ) : (
      <span style={{ fontSize: size * 0.45 }}>{k?.label ?? k?.value}</span>
    );

  const refSrc = referenceImage ? resolveAsset(adventureId, referenceImage) : '';
  // the marks over the picture: drawn in a box exactly the picture's size, so `at` lands where it points at any size
  const marks = referenceMarks?.length ? (
    <span data-keypad-reference-marks aria-hidden style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>
      <style>{'@keyframes ae-ref-mark { 0%, 100% { opacity: 0.35; transform: translate(-50%, -50%) scale(0.92); } 50% { opacity: 1; transform: translate(-50%, -50%) scale(1.06); } }'}</style>
      {referenceMarks.map((m, i) => (
        <span key={i} data-keypad-reference-mark style={{ position: 'absolute', left: `${m.at[0] * 100}%`, top: `${m.at[1] * 100}%`,
          width: 0, height: 0, paddingTop: `${m.radius * 200}%`, paddingLeft: `${m.radius * 200}%`, borderRadius: '50%',
          border: '3px solid rgba(255, 226, 120, 0.95)', boxShadow: '0 0 10px 3px rgba(255, 210, 90, 0.8), inset 0 0 8px rgba(255, 230, 140, 0.7)',
          transform: 'translate(-50%, -50%)', animation: reducedMotion() ? undefined : 'ae-ref-mark 1.1s ease-in-out infinite' }} />
      ))}
    </span>
  ) : null;
  const reference = referenceImage && (crispReference ? (
    // a box that holds the picture's place in the layout; the picture drawn at its crisp size inside it, and a tap
    // (when the window can show it bigger) opens it as big as the window allows
    <div data-keypad-reference-box style={{ ...(side ? { alignSelf: 'center' } : { margin: '2px 0 12px' }), position: 'relative', flex: 'none',
      width: crisp ? crisp.boxW : (side ? 360 : 230), height: crisp ? crisp.boxH : undefined, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <span style={{ position: 'relative', display: 'block', flex: 'none' }}>
      <img data-keypad-reference data-crisp-step={crisp ? String(+crisp.step.toFixed(3)) : undefined} src={refSrc} alt=""
        onLoad={(e) => { const im = e.currentTarget; if (im.naturalWidth) setNatural({ w: im.naturalWidth, h: im.naturalHeight }); }}
        onClick={(e) => { e.stopPropagation(); if (crisp && crisp.step < 1 && crisp.big > crisp.step) setEnlarged(true); }}
        title={crisp && crisp.step < 1 && crisp.big > crisp.step ? 'Tap to read it closer' : undefined}
        style={{ display: 'block', flex: 'none', borderRadius: 4, boxShadow: '0 3px 10px rgba(0,0,0,0.4)',
          width: crisp ? crisp.imgW : '100%', height: crisp ? crisp.imgH : 'auto', visibility: crisp ? 'visible' : 'hidden',
          imageRendering: crisp && crisp.step >= 1 ? 'pixelated' : 'auto', cursor: crisp && crisp.step < 1 && crisp.big > crisp.step ? 'zoom-in' : 'default' }} />
      {marks}
      </span>
      {/* drawn under 1x (a laptop, a phone): a tap shows it bigger; the badge beside the card, never on it (on the
          Marguerite's Morse card a corner badge covered two rows of letters, polish round 9): to its left when it sits
          beside the keys, to its right above them */}
      {crisp && crisp.step < 1 && crisp.big > crisp.step && (
        <span data-keypad-reference-zoom aria-hidden style={{ position: 'absolute', top: 4, whiteSpace: 'nowrap',
          ...(side ? { right: 'calc(100% + 6px)' } : { left: 'calc(100% + 6px)' }), pointerEvents: 'none', font: '600 11px/1 system-ui, sans-serif',
          color: '#1a1208', background: 'rgba(240, 220, 160, 0.92)', borderRadius: 3, padding: '3px 5px' }}>Tap to read</span>
      )}
    </div>
  ) : (
    <span style={{ ...styles.reference, ...(side ? styles.referenceSide : {}), position: 'relative', display: 'block', flex: 'none' }}>
      <img data-keypad-reference src={refSrc} alt="" style={{ display: 'block', width: '100%', borderRadius: 8 }} />
      {marks}
    </span>
  ));
  const enlargedCard = enlarged && crisp && (
    <div data-keypad-reference-enlarged onClick={(e) => { e.stopPropagation(); setEnlarged(false); }}
      style={{ position: 'fixed', inset: 0, zIndex: 2, background: 'rgba(0,0,0,0.9)', display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'zoom-out' }}>
      <img src={refSrc} alt="" style={{ width: crisp.bigW, height: crisp.bigH, imageRendering: crisp.big >= 1 ? 'pixelated' : 'auto', borderRadius: 4 }} />
    </div>
  );
  const slots = (
    <>
      <div style={{ ...styles.display, ...(wood ? woodStyles.display : {}), ...(flash ? styles.displayFail : {}) }}>
        {Array.from({ length }).map((_, i) => (
          <div key={i} data-slot-by={shown?.[i]?.slot} style={{ ...styles.slot, ...(wood ? woodStyles.slot : {}),
            ...(shown?.[i] ? { boxShadow: `inset 0 0 0 3px ${shared!.colour(shown[i].slot)}` } : {}) }}>{entry[i] !== undefined && renderGlyph(pressed[i] ?? byValue(entry[i]), 44)}</div>
        ))}
      </div>
      <div style={styles.feedback}>{feedback ?? '\u00a0'}</div>
    </>
  );
  const grid = (
    <>
      <div style={{ ...styles.grid, ...(side ? styles.gridSide : {}), gridTemplateColumns: `repeat(${cfg.columns ?? 4}, 76px)` }}>
        {keys.map((k, i) => (
          <button
            key={`${k.value}-${i}`}
            title={k.label ?? k.value}
            aria-label={k.label ?? k.value}
            data-key={k.value}
            data-key-index={i}
            data-key-lit={lit?.value === k.value && keys.filter((o) => o.value === k.value).length > 1 ? lit.seq : undefined}
            style={{ ...styles.key, ...(wood ? woodStyles.key : {}), ...(hovered === i ? (wood ? woodStyles.keyHover : styles.keyHover) : {}),
              ...(lit?.value === k.value && keys.filter((o) => o.value === k.value).length > 1 ? { animation: `ae-key-twin-${lit!.seq % 2} 0.7s ease-out` } : {}) }}
            onMouseEnter={() => setHovered(i)}
            onMouseLeave={() => setHovered(null)}
            onClick={() => press(k, i)}
          >
            {renderGlyph(k, 56)}
            {shared?.suggested?.filter((p) => p.i === i).slice(0, 1).map((p) => (
              <span key={`s-${p.name}`} data-key-suggested={p.name} aria-hidden className="ae-key-suggest" style={{ position: 'absolute', inset: -2, borderRadius: 10,
                boxShadow: `0 0 0 3px ${p.colour}, 0 0 18px ${p.colour}`, pointerEvents: 'none' }}>
                <span style={{ position: 'absolute', left: '50%', top: -8, transform: 'translate(-50%, -100%)', whiteSpace: 'nowrap', font: '600 11px/1.2 system-ui, sans-serif',
                  color: '#1a1208', background: p.colour, borderRadius: 4, padding: '1px 5px', zIndex: 2 }}>{p.name} suggests</span>
              </span>
            ))}
            {shared?.pointers?.filter((p) => p.i === i).map((p, n) => (
              <span key={p.name} data-key-pointer={p.name} aria-hidden style={{ position: 'absolute', inset: -4 - n * 4, borderRadius: 12, border: `3px solid ${p.colour}`, pointerEvents: 'none' }}>
                {n === 0 && <span style={{ position: 'absolute', left: '50%', bottom: -10, transform: 'translate(-50%, 100%)', whiteSpace: 'nowrap', font: '600 11px/1.2 system-ui, sans-serif',
                  color: '#1a1208', background: p.colour, borderRadius: 4, padding: '1px 5px', zIndex: 2 }}>{p.name}</span>}
              </span>
            ))}
          </button>
        ))}
      </div>

      <style>{[0, 1].map((n) => `@keyframes ae-key-twin-${n} { 0% { transform: scale(1.12); box-shadow: 0 0 22px rgba(255, 230, 150, 0.95); } 100% { transform: scale(1); } }`).join(' ')
        + ' @keyframes ae-key-suggest { 50% { opacity: 0.45; } } .ae-key-suggest { animation: ae-key-suggest 1.2s ease-in-out infinite; }'
        + ' @media (prefers-reduced-motion: reduce) { .ae-key-suggest { animation: none; } }'}</style>
    </>
  );
  const actions = (
      <div style={styles.actions}>
        <button style={{ ...styles.action, ...(wood ? woodStyles.action : {}) }} onClick={() => { if (shared) { shared.onClear(); return; } setEntry([]); setPressed([]); setFeedback(null); }} aria-label="Clear" data-keypad-clear><span aria-hidden style={styles.actionIcon}>↺</span> Clear</button>
        <button style={{ ...styles.action, ...(wood ? woodStyles.action : {}) }} onClick={onClose} aria-label="Step away" data-keypad-close><span aria-hidden style={styles.actionIcon}>✕</span> Step away</button>
      </div>
  );

  return (
    <div style={styles.backdrop} onClick={onClose}>
      {enlargedCard}
      <div ref={panelRef} data-keypad-look={wood ? 'wood' : 'console'} data-keypad-layout={side ? 'side' : 'stack'} data-keypad-fit={fit.toFixed(2)}
        style={{ ...styles.panel, ...(wood ? woodStyles.panel : {}), ...(fit < 1 ? { transform: `scale(${fit})` } : {}) }} onClick={(e) => e.stopPropagation()}>
        {cfg.title && <div style={{ ...styles.title, ...(wood ? woodStyles.title : {}) }}>{cfg.title}</div>}
        {(prompt ?? cfg.prompt) && <div style={{ ...styles.prompt, ...(wood ? woodStyles.prompt : {}) }}>{prompt ?? cfg.prompt}</div>}
        {side ? (
          // the answer slots centred over both columns, then the picture beside the keys (as tall as they are),
          // then the actions: no empty quarter (round 12 re-review: the picture sat low left, the slots high right)
          <>
            {slots}
            <div style={styles.sideRow}>
              {reference}
              {grid}
            </div>
            {actions}
          </>
        ) : (
          <>
            {reference}
            {slots}
            {grid}
            {actions}
          </>
        )}
      </div>
    </div>
  );
}

const styles: Record<string, CSSProperties> = {
  // imageRendering 'auto': the picture is usually drawn smaller than its file, and a pixel-art stage's inherited
  // 'pixelated' drops whole columns when it shrinks (the Marguerite's Morse card lost CODE's "C", round 15)
  reference: { width: '230px', maxWidth: '70vw', margin: '2px 0 12px', borderRadius: '8px', boxShadow: '0 3px 10px rgba(0,0,0,0.4)', pointerEvents: 'none', imageRendering: 'auto' },
  // beside the keys (a landscape window): bigger, since it has the panel's height to itself
  referenceSide: { width: '360px', maxWidth: '34vw', margin: '0', alignSelf: 'center' },
  sideRow: { display: 'flex', alignItems: 'center', gap: '28px', margin: '4px 0 14px' },
  gridSide: { margin: '0' },
  actionIcon: { fontSize: '1.35em', lineHeight: 1, verticalAlign: '-0.12em', marginRight: '4px' },
  backdrop: {
    position: 'fixed', inset: 0, backgroundColor: 'rgba(0, 0, 0, 0.84)',
    display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 50,
    // dark enough that only the lock reads (no tip boxes or room detail showing through)
  },
  panel: {
    background: 'radial-gradient(ellipse at 50% 0%, #22302c 0%, #141a18 60%, #0d100f 100%)',
    border: '2px solid #2f4a42', borderRadius: '14px', padding: '22px 28px 18px',
    boxShadow: '0 0 50px rgba(80, 220, 190, 0.12), inset 0 0 30px rgba(0, 0, 0, 0.6)',
    display: 'flex', flexDirection: 'column', alignItems: 'center', minWidth: '380px',
    width: 'max-content', flex: 'none',   // its own size, so the fit scale is measured right (13 Morse slots ran past a phone's panel)
  },
  title: { fontFamily: 'Georgia, serif', color: '#c0a030', letterSpacing: '3px', fontSize: '15px', textTransform: 'uppercase' },
  prompt: { color: '#9fb3ab', fontFamily: 'Georgia, serif', fontStyle: 'italic', fontSize: '14px', margin: '6px 0 14px', maxWidth: '340px', textAlign: 'center' },
  display: {
    display: 'flex', gap: '10px', padding: '10px 14px', borderRadius: '10px',
    background: '#071311', border: '1px solid #1f3d36', boxShadow: 'inset 0 0 14px rgba(70, 220, 180, 0.15)',
    transition: 'background 0.15s, box-shadow 0.15s',
  },
  displayFail: { background: '#2a0c0c', boxShadow: 'inset 0 0 18px rgba(255, 60, 60, 0.45)' },
  slot: {
    width: '54px', height: '54px', borderRadius: '6px', background: 'rgba(40, 80, 70, 0.25)',
    border: '1px solid #234a40', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#8ff0d6',
  },
  feedback: { color: '#e07a5f', fontFamily: 'Georgia, serif', fontSize: '19px', minHeight: '26px', margin: '8px 0 6px', textAlign: 'center', maxWidth: '360px', textShadow: '0 1px 2px rgba(0,0,0,0.5)' },
  grid: { display: 'grid', gap: '10px', margin: '4px 0 14px' },
  key: {
    width: '76px', height: '76px', borderRadius: '12px', cursor: 'pointer', padding: 0, position: 'relative',
    background: 'radial-gradient(circle at 40% 30%, #4a4e4c 0%, #2c302f 70%, #1e2120 100%)',
    border: '1px solid #151817', boxShadow: '0 3px 0 #0b0d0c, inset 0 1px 0 rgba(255,255,255,0.08)',
    display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#8ff0d6',
  },
  keyHover: { boxShadow: '0 3px 0 #0b0d0c, 0 0 14px rgba(110, 240, 200, 0.35), inset 0 1px 0 rgba(255,255,255,0.1)' },
  actions: { display: 'flex', gap: '12px' },
  action: {
    background: 'transparent', color: '#c0a030', border: '1px solid rgba(192,160,48,0.4)', borderRadius: '4px',
    padding: '6px 14px', fontFamily: 'Georgia, serif', letterSpacing: '1px', cursor: 'pointer',
  },
};

/** look: "wood": a warm wooden panel with a cream face, for storybook rooms. */
const woodStyles: Record<string, CSSProperties> = {
  panel: {
    background: 'linear-gradient(180deg, #8a5a34 0%, #6e4426 55%, #5a3620 100%)',
    border: '3px solid #c9a24a', boxShadow: '0 0 40px rgba(255, 200, 120, 0.18), inset 0 0 24px rgba(40, 20, 5, 0.55)',
  },
  title: { color: '#ffe7a8' },
  prompt: { color: '#f3dcb8' },
  display: { background: '#e9dcc2', border: '2px solid #a07a3c', boxShadow: 'inset 0 2px 8px rgba(80, 50, 20, 0.35)' },
  // the entered digits in the keys' own dark brown: inherited from the panel they were pale on the cream face, unseen
  // until a wrong code turned the display red
  slot: { background: 'rgba(160, 120, 70, 0.18)', border: '1px solid #b8955a', color: '#4a2e18' },
  feedback: { color: '#ffe0a0' },
  key: {
    background: 'radial-gradient(circle at 40% 30%, #efe3c8 0%, #d9c7a3 70%, #c4ad84 100%)',
    border: '1px solid #8c6a3a', boxShadow: '0 3px 0 #4a2e18, inset 0 1px 0 rgba(255,255,255,0.5)', color: '#4a2e18',
  },
  keyHover: { boxShadow: '0 3px 0 #4a2e18, 0 0 16px rgba(255, 220, 140, 0.6), inset 0 1px 0 rgba(255,255,255,0.5)' },
  action: { color: '#ffe7a8', border: '1px solid rgba(255, 231, 168, 0.5)' },
};
