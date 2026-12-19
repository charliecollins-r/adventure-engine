/**
 * ☰ → Test: go to a room… (a TEMPORARY testing aid, see client/src/testStarts.ts): every room of the adventure, each
 * started fresh in a state the winning route had there, and the two endings. Drawn like the Save screen; a scrolling
 * list that fits a phone; Esc or ‹ Back closes it.
 */
import { useEffect, useRef, type CSSProperties } from 'react';
import { playUiSound } from '../uiSound';
import type { TestStart } from '../testStarts';

const MONO = 'ui-monospace, Menlo, Consolas, monospace';
const SERIF = '"Georgia", "Times New Roman", serif';

export function TestStartsPanel({ adventure, starts, onPick, onClose }: {
  adventure: string;
  starts: TestStart[];
  onPick: (s: TestStart) => void;
  onClose: () => void;
}) {
  const first = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const opener = document.activeElement as HTMLElement | null;
    first.current?.focus();
    return () => { opener?.focus?.(); };
  }, []);
  const close = () => { playUiSound('back'); onClose(); };
  return (
    <div data-test-starts-backdrop style={st.backdrop} onMouseDown={(e) => { if (e.target === e.currentTarget) close(); }}
      onKeyDown={(e) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); } }}>
      <style>{CSS}</style>
      <div data-test-starts role="dialog" aria-modal="true" aria-labelledby="ae-test-starts-title" style={st.panel}>
        <div style={st.kicker}>{adventure} · testing aid</div>
        <div id="ae-test-starts-title" style={st.title}>Go to a room</div>
        <div style={st.lead}>A fresh game in each room, as the winning route had it there.</div>
        <div style={st.list}>
          {starts.map((s, i) => (
            <button key={i} ref={i === 0 ? first : undefined} data-test-start={s.view} data-test-start-label={s.label} style={st.row}
              onClick={() => { playUiSound('select'); onPick(s); }}>
              <span style={st.room}>{s.label}</span>
              {s.hint && <span style={st.meta}>{s.hint}</span>}
            </button>
          ))}
        </div>
        <button data-test-starts-close onClick={close} style={st.back}>‹ Back</button>
      </div>
    </div>
  );
}

const CSS = `
[data-test-start]:hover, [data-test-start]:focus-visible { border-color: #f0d27a !important; background: rgba(240,210,122,0.12) !important; outline: none; }
[data-test-starts-close]:hover, [data-test-starts-close]:focus-visible { color: #f0d27a !important; border-color: #f0d27a !important; outline: none; }
`;

const st: Record<string, CSSProperties> = {
  backdrop: { position: 'fixed', inset: 0, zIndex: 1010, background: 'rgba(4,6,14,0.82)', backdropFilter: 'blur(3px)', display: 'grid', placeItems: 'center', padding: '16px', boxSizing: 'border-box' },
  panel: { width: 'min(560px, 100%)', maxHeight: 'calc(100dvh - 32px)', boxSizing: 'border-box', padding: 'clamp(14px, 3vh, 24px) clamp(14px, 3vw, 26px)', display: 'grid', gridTemplateRows: 'auto auto auto minmax(0, 1fr) auto', gap: '10px', justifyItems: 'center', textAlign: 'center',
    background: 'linear-gradient(180deg, #1a2a6c 0%, #101a48 55%, #0a1030 100%)', border: '4px double #e8e4ff', borderRadius: '6px', boxShadow: '0 0 0 3px #0a1030, 0 24px 70px rgba(0,0,0,0.75)', color: '#e8e4ff' },
  kicker: { fontFamily: MONO, fontSize: '11px', letterSpacing: '3px', textTransform: 'uppercase', color: '#e09030' },
  title: { fontFamily: SERIF, fontSize: 'clamp(22px, 4vw, 30px)', color: '#f0d27a', letterSpacing: '1px', textShadow: '0 3px 0 #0a1030' },
  lead: { fontSize: '13px', lineHeight: 1.4, color: '#c8ccf0', maxWidth: '44ch' },
  list: { width: '100%', display: 'grid', gap: '5px', overflowY: 'auto', alignContent: 'start', minHeight: 0, paddingRight: '2px' },
  row: { display: 'grid', gap: '2px', textAlign: 'left', padding: '8px 12px', background: 'rgba(6,10,34,0.6)', border: '1px solid #33408a', borderRadius: '4px', color: '#e8e4ff', cursor: 'pointer' },
  room: { fontFamily: SERIF, fontSize: '15px', color: '#fff6d0' },
  meta: { fontSize: '11px', color: '#a8b0e0', overflow: 'hidden', textOverflow: 'ellipsis', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical' },
  back: { fontFamily: MONO, fontSize: '12px', letterSpacing: '2px', textTransform: 'uppercase', padding: '0.8em 1.4em', background: 'transparent', color: '#c8ccf0', border: '2px solid #4a5aa8', borderRadius: '4px', cursor: 'pointer' },
};
