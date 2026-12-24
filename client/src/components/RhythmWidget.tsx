import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from 'react';
import type { RhythmSetup } from '../engine/AdventureEngine';
import type { RhythmConfig, RhythmLines } from '../engine/types';

/** The widget's words: the adventure's `config.lines` over neutral defaults (no story of its own). */
export const RHYTHM_DEFAULT_LINES: Required<RhythmLines> = {
  start: 'Listen',
  call: 'Listen...',
  your_turn: 'Your turn.',
  good: 'Good.',
  wanted_long: 'That wanted a long beat.',
  wanted_short: 'That wanted a short beat.',
  off_beat: 'Off the beat.',
  solved: 'That\'s it.',
  failed: 'Not this time.',
};
export const RHYTHM_DEFAULT_TITLE = 'Answer the rhythm';
export const RHYTHM_DEFAULT_PROMPT = 'Listen to the phrase, then answer it: hold for a long beat, tap for a short one (mouse or Space).';

export function rhythmLines(config: Pick<RhythmConfig, 'lines'>): Required<RhythmLines> {
  const out = { ...RHYTHM_DEFAULT_LINES };
  for (const [k, v] of Object.entries(config.lines ?? {})) if (typeof v === 'string' && v.trim()) (out as Record<string, string>)[k] = v;
  return out;
}

/** The panel's zoom: the stage's scale (a 1080p full screen draws it twice as big, like the room), then whatever
 *  still doesn't fit the window is scaled down. `panelW`/`panelH` are its unzoomed size. */
export function rhythmZoom(stageScale: number, panelW: number, panelH: number, winW: number, winH: number): number {
  const want = Math.max(1, stageScale);
  const fit = Math.min((winW - 24) / Math.max(1, panelW), (winH - 24) / Math.max(1, panelH));
  return Math.max(0.1, Math.min(want, fit));
}

/**
 * The rhythm widget (widget_type "rhythm"): a phrase of long and short beats is played, then you answer it,
 * holding the mouse button (or Space) for a long beat and tapping for a short one, in time. Every word it shows
 * comes from the widget's config (`title`, `prompt`, `lines`), with neutral defaults.
 * Each phrase allows `maxErrors` mistakes (wrong length, or far off the beat); more and the attempt fails.
 */
interface Props {
  setup: RhythmSetup;
  /** Plays a beat sound (a setting.sounds key or file). */
  playSound: (key: string) => void;
  /** The stage's scale (full screen: the room's zoom); the panel grows with it and still fits the window. Default 1. */
  scale?: number;
  /** The resolved URL of setup.reference (the clue held up above the beats), if any. */
  referenceSrc?: string;
  onFinish: (solved: boolean) => void;
}

type Stage = 'intro' | 'call' | 'answer' | 'between' | 'done';

const box: CSSProperties = {
  position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.78)', zIndex: 600,
  display: 'flex', alignItems: 'center', justifyContent: 'center', userSelect: 'none',
};
const panel: CSSProperties = {
  width: 560, padding: '22px 26px', background: '#140c10', border: '2px solid #8a4a5a', borderRadius: 6,
  color: '#f4e8d4', fontFamily: 'Georgia, serif', textAlign: 'center', boxShadow: '0 0 40px rgba(220,140,60,0.15)',
};

export function RhythmWidget({ setup, playSound, onFinish, scale = 1, referenceSrc }: Props) {
  const { phrases, beatMs, longMs, maxErrors, hint, config } = setup;
  const lines = rhythmLines(config);
  const panelRef = useRef<HTMLDivElement>(null);
  const [zoom, setZoom] = useState(1);
  const zoomRef = useRef(1);
  useLayoutEffect(() => {
    const p = panelRef.current;
    if (!p) return;
    const measure = () => {
      // the drawn size divided by the zoom it was drawn at: the panel's own size, whatever the browser reports under zoom
      const r = p.getBoundingClientRect();
      const now = zoomRef.current;
      const z = rhythmZoom(scale, r.width / now, r.height / now, window.innerWidth, window.innerHeight);
      if (Math.abs(now - z) >= 0.005) { zoomRef.current = z; setZoom(z); }
    };
    measure();
    window.addEventListener('resize', measure);
    return () => window.removeEventListener('resize', measure);
  }, [scale]);
  const [stage, setStage] = useState<Stage>('intro');
  const [phrase, setPhrase] = useState(0);
  const [lit, setLit] = useState(-1);          // beat lit during her call
  const [answered, setAnswered] = useState<('ok' | 'bad')[]>([]);
  const [errors, setErrors] = useState(0);
  const [note, setNote] = useState('');
  const pressAt = useRef<number | null>(null);
  const answerStart = useRef(0);
  const st = useRef({ phrase: 0, answered: [] as ('ok' | 'bad')[], errors: 0, stage: 'intro' as Stage });
  st.current = { phrase, answered, errors, stage };
  const pattern = phrases[phrase] ?? '';

  // Her call: light and sound each beat in time; a long beat lasts two beats.
  useEffect(() => {
    if (stage !== 'call') return;
    const timers: number[] = [];
    let t = 400;
    [...pattern].forEach((b, i) => {
      timers.push(window.setTimeout(() => {
        setLit(i);
        const s = b === 'L' ? config.long_sound : config.short_sound;
        if (s) playSound(s);
      }, t));
      t += beatMs * (b === 'L' ? 2 : 1);
    });
    timers.push(window.setTimeout(() => { setLit(-1); answerStart.current = performance.now(); setStage('answer'); }, t + beatMs * 0.5));
    return () => timers.forEach(clearTimeout);
  }, [stage, pattern, beatMs, config, playSound]);

  // Where each of your beats is due, measured from the start of your answer.
  const due = (i: number) => [...pattern].slice(0, i).reduce((a, b) => a + beatMs * (b === 'L' ? 2 : 1), 0);

  const press = () => { if (st.current.stage === 'answer' && pressAt.current === null) pressAt.current = performance.now(); };
  const release = () => {
    if (st.current.stage !== 'answer' || pressAt.current === null) return;
    const held = performance.now() - pressAt.current;
    const started = pressAt.current - answerStart.current;
    pressAt.current = null;
    const i = st.current.answered.length;
    const want = pattern[i];
    const kind = held >= longMs ? 'L' : 'S';
    // Generous timing: within half a beat either side of where it was due (the first beat is free).
    const onBeat = i === 0 || Math.abs(started - due(i)) <= beatMs * 0.6 + (i * beatMs * 0.15);
    const ok = kind === want && onBeat;
    const nextAnswered = [...st.current.answered, ok ? 'ok' as const : 'bad' as const];
    const nextErrors = st.current.errors + (ok ? 0 : 1);
    setNote(ok ? '' : kind !== want ? (want === 'L' ? lines.wanted_long : lines.wanted_short) : lines.off_beat);
    if (!ok) {
      setErrors(nextErrors);
      if (nextErrors >= maxErrors) { setStage('done'); window.setTimeout(() => onFinish(false), 900); return; }
      // a mistake: the phrase is played again
      setAnswered([]);
      setStage('between');
      window.setTimeout(() => setStage('call'), 1100);
      return;
    }
    setAnswered(nextAnswered);
    if (nextAnswered.length === pattern.length) {
      if (st.current.phrase + 1 >= phrases.length) { setStage('done'); window.setTimeout(() => onFinish(true), 900); }
      else { setStage('between'); window.setTimeout(() => { setPhrase((p) => p + 1); setAnswered([]); setErrors(0); setStage('call'); }, 1300); }
    }
  };

  useEffect(() => {
    const down = (e: KeyboardEvent) => { if (e.code === 'Space') { e.preventDefault(); if (!e.repeat) press(); } if (e.key === 'Escape') onFinish(false); };
    const up = (e: KeyboardEvent) => { if (e.code === 'Space') { e.preventDefault(); release(); } };
    window.addEventListener('keydown', down); window.addEventListener('keyup', up);
    return () => { window.removeEventListener('keydown', down); window.removeEventListener('keyup', up); };
  });

  const beatDot = (b: string, i: number) => {
    const state = stage === 'call' ? (i === lit ? 'lit' : i < lit ? 'past' : 'idle') : answered[i] ?? (hint && stage === 'answer' && i === answered.length ? 'hint' : 'idle');
    const bg = state === 'lit' ? '#ffb040' : state === 'ok' ? '#70c070' : state === 'bad' ? '#c04040' : state === 'hint' ? '#6a4a20' : state === 'past' ? '#7a5020' : '#2a1a18';
    return <div key={i} data-beat={b} data-state={state} style={{ width: b === 'L' ? 64 : 26, height: 26, borderRadius: 13, background: bg, border: '1px solid #8a5a3a', transition: 'background 0.1s' }} />;
  };

  return (
    <div style={box} data-rhythm-widget onMouseDown={press} onMouseUp={release} onMouseLeave={release}>
      <div ref={panelRef} style={{ ...panel, zoom }} data-rhythm-zoom={zoom.toFixed(2)} onMouseDown={(e) => { e.stopPropagation(); press(); }}>
        <div style={{ fontSize: 20, color: '#f0c060', marginBottom: 6 }}>{config.title ?? RHYTHM_DEFAULT_TITLE}</div>
        <div style={{ fontSize: 15, color: '#ecdcc4', marginBottom: 16, lineHeight: 1.35 }}>
          {config.prompt ?? RHYTHM_DEFAULT_PROMPT}
        </div>
        {/* imageRendering 'auto': drawn smaller than its file, 'pixelated' would drop whole columns of a card's letters */}
        {referenceSrc && (
          <img data-rhythm-reference src={referenceSrc} alt="" style={{ width: 320, maxWidth: '100%', margin: '0 auto 12px', display: 'block',
            borderRadius: 4, boxShadow: '0 3px 10px rgba(0,0,0,0.45)', imageRendering: 'auto', pointerEvents: 'none' }} />
        )}
        <div style={{ fontSize: 13, color: '#d0b898', marginBottom: 10 }}>Phrase {phrase + 1} of {phrases.length}</div>
        <div style={{ display: 'flex', gap: 10, justifyContent: 'center', margin: '10px 0 16px' }}>{[...pattern].map(beatDot)}</div>
        <div style={{ minHeight: 22, fontSize: 16, color: stage === 'answer' ? '#ffe0a0' : '#e0c49c' }} data-rhythm-stage={stage}>
          {stage === 'intro' && <button style={btn} onMouseDown={(e) => e.stopPropagation()} onClick={() => setStage('call')} data-rhythm-start>{lines.start}</button>}
          {stage === 'call' && lines.call}
          {stage === 'answer' && (note || lines.your_turn)}
          {stage === 'between' && (note || lines.good)}
          {stage === 'done' && (errors >= maxErrors ? lines.failed : lines.solved)}
        </div>
        <div style={{ fontSize: 12, color: '#b89c7c', marginTop: 10 }}>Mistakes {errors} of {maxErrors} · Escape to step back</div>
      </div>
    </div>
  );
}

const btn: CSSProperties = { background: '#3a1a20', color: '#f0d090', border: '1px solid #8a5a3a', borderRadius: 4, padding: '6px 18px', fontFamily: 'Georgia, serif', fontSize: 15, cursor: 'pointer' };
