import { useEffect, type CSSProperties } from 'react';
import type { JournalEntry } from '../engine/AdventureEngine';

type Entry = JournalEntry & { viewName: string };

interface JournalProps {
  pinned: Entry[];
  recent: Entry[];
  onClose: () => void;
}

/** Game-clock seconds as m:ss. */
function clockLabel(s: number): string {
  const t = Math.max(0, Math.floor(s));
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}`;
}

function Line({ e }: { e: Entry }) {
  const tone: CSSProperties = e.style === 'radio' ? { fontStyle: 'italic', color: '#9ad0e0' }
    : e.style === 'telepathic' ? { fontStyle: 'italic', color: '#cdb8ff', textShadow: '0 0 8px rgba(160,120,255,0.45)' }
    : {};
  return (
    <div data-journal-entry={e.pinned ? 'pinned' : 'line'} style={styles.entry}>
      <div style={styles.meta}>
        {e.pinned && <span style={styles.pin}>★ </span>}
        {e.viewName}<span style={styles.dot}>·</span>{clockLabel(e.clock)}
        {e.style === 'radio' && <span style={styles.tag}>RADIO</span>}
      </div>
      <div style={{ ...styles.text, ...tone }}>{e.text}</div>
    </div>
  );
}

/**
 * The journal: every line shown this game, so a subtitle that faded can be read again. Key lines (message
 * `journal: true`) are pinned first, then the rest newest first. Escape, J or a click outside closes it.
 */
export function Journal({ pinned, recent, onClose }: JournalProps) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' || ((e.key === 'j' || e.key === 'J') && !e.ctrlKey && !e.metaKey && !e.altKey)) {
        e.preventDefault();
        e.stopImmediatePropagation();
        onClose();
      }
    };
    window.addEventListener('keydown', onKey, true);
    return () => window.removeEventListener('keydown', onKey, true);
  }, [onClose]);

  return (
    <div data-journal style={styles.backdrop} onClick={onClose} onContextMenu={(e) => { e.preventDefault(); onClose(); }}>
      <div role="dialog" aria-label="Journal" style={styles.panel} onClick={(e) => e.stopPropagation()}>
        <div style={styles.header}>
          <span style={styles.title}>Journal</span>
          <button data-journal-close aria-label="Close journal" style={styles.close} onClick={onClose}>✕</button>
        </div>
        <div style={styles.scroll}>
          {pinned.length > 0 && (
            <>
              <div style={styles.section}>Worth remembering</div>
              {pinned.map((e) => <Line key={`p${e.id}`} e={e} />)}
              <div style={styles.section}>Recently</div>
            </>
          )}
          {recent.length === 0 ? (
            <div style={{ ...styles.text, color: '#6a5a3a', fontStyle: 'italic', padding: '12px 0' }}>Nothing yet.</div>
          ) : recent.map((e) => <Line key={e.id} e={e} />)}
        </div>
        <div style={styles.footer}>Esc or J to close</div>
      </div>
    </div>
  );
}

const styles: Record<string, CSSProperties> = {
  backdrop: {
    position: 'fixed', inset: 0, backgroundColor: 'rgba(0, 0, 0, 0.7)', display: 'flex',
    alignItems: 'center', justifyContent: 'center', zIndex: 600, cursor: 'default',
  },
  panel: {
    display: 'flex', flexDirection: 'column', backgroundColor: '#1a1408', border: '2px solid #3a2a10', borderRadius: '8px',
    width: 'min(640px, 90vw)', maxHeight: '78vh',
    boxShadow: '0 0 40px rgba(192, 160, 48, 0.15), inset 0 0 20px rgba(0, 0, 0, 0.5)',
  },
  header: {
    display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '16px 24px 12px',
    borderBottom: '1px solid #2a1a08',
  },
  title: { fontFamily: '"Georgia", serif', fontSize: '20px', color: '#c0a030', letterSpacing: '1px' },
  close: {
    background: 'transparent', border: '1px solid #3a2a10', borderRadius: '3px', color: '#8a7a50',
    fontSize: '12px', padding: '2px 8px', cursor: 'pointer',
  },
  scroll: { overflowY: 'auto', padding: '4px 24px 8px' },
  section: {
    fontFamily: 'monospace', fontSize: '11px', letterSpacing: '2px', textTransform: 'uppercase', color: '#8a6a30',
    margin: '14px 0 4px',
  },
  entry: { padding: '8px 0', borderBottom: '1px solid rgba(58, 42, 16, 0.5)' },
  meta: { fontFamily: 'monospace', fontSize: '11px', color: '#6a5a3a', marginBottom: '3px' },
  pin: { color: '#e0c040' },
  dot: { margin: '0 6px' },
  tag: { marginLeft: '8px', letterSpacing: '2px', color: '#5a8a9a' },
  text: { fontFamily: '"Georgia", serif', fontSize: '15px', lineHeight: 1.55, color: '#d8c8a0' },
  footer: {
    fontFamily: 'monospace', fontSize: '11px', color: 'rgba(192, 160, 48, 0.45)', textAlign: 'right',
    padding: '8px 24px 12px', borderTop: '1px solid #2a1a08',
  },
};
