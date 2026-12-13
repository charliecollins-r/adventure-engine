import { useEffect, useState, type CSSProperties } from 'react';
import { DISPLAY, DIM, GOLD, INK, UI } from '../components/menuStyle';

/** After this long, the host may start without a player who hasn't arrived (closed the game, lost the connection). */
export const START_WITHOUT_MS = 20000;

interface Props {
  title: string;
  isHost: boolean;
  /** Everyone in the game so far, the host first. */
  here: string[];
  /** Host: the players from the lobby still loading. */
  waitingFor: string[];
  hostName?: string;
  onStartNow?: () => void;
}

/**
 * Co-op's start gate: nothing of the adventure plays (not its opening, music or first line) until every player is
 * here, so everyone sees the opening from its first frame together.
 */
export function CoopWaiting({ title, isHost, here, waitingFor, hostName, onStartNow }: Props) {
  const [canSkip, setCanSkip] = useState(false);
  useEffect(() => {
    const t = window.setTimeout(() => setCanSkip(true), START_WITHOUT_MS);
    return () => window.clearTimeout(t);
  }, []);
  const line = isHost
    ? waitingFor.length ? `Waiting for ${list(waitingFor)} to arrive…` : 'Everyone is here.'
    : `Waiting for ${hostName ?? 'the host'} to start…`;
  return (
    <div data-coop-waiting role="status" aria-live="polite" style={styles.veil}>
      <div style={styles.box}>
        <div style={styles.title}>{title}</div>
        <div style={styles.line}>{line}</div>
        <ul style={styles.list}>
          {here.map((n, i) => <li key={`h${i}`} style={styles.here}><span style={styles.dot(true)} />{n}</li>)}
          {waitingFor.map((n, i) => <li key={`w${i}`} style={styles.away}><span style={styles.dot(false)} />{n}</li>)}
        </ul>
        <div style={styles.note}>The adventure starts for everyone at once, from the very beginning.</div>
        {isHost && waitingFor.length > 0 && canSkip && onStartNow && (
          <button data-coop-start-now style={styles.button} onClick={onStartNow}>Start without them</button>
        )}
      </div>
    </div>
  );
}

function list(names: string[]): string {
  return names.length <= 1 ? names.join('') : `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`;
}

const styles = {
  veil: { position: 'fixed', inset: 0, zIndex: 5000, background: '#07060a', display: 'flex', alignItems: 'center',
    justifyContent: 'center', padding: 16, fontFamily: UI } as CSSProperties,
  box: { maxWidth: 440, width: '100%', textAlign: 'center', color: INK, padding: '28px 26px', borderRadius: 16,
    background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(242,200,107,0.25)', boxShadow: '0 10px 40px rgba(0,0,0,0.5)' } as CSSProperties,
  title: { fontFamily: DISPLAY, fontSize: '1.7rem', color: GOLD, marginBottom: 10 } as CSSProperties,
  line: { fontSize: '1rem', marginBottom: 14 } as CSSProperties,
  list: { listStyle: 'none', padding: 0, margin: '0 auto 14px', display: 'inline-block', textAlign: 'left' } as CSSProperties,
  here: { color: INK, padding: '3px 0', display: 'flex', alignItems: 'center', gap: 8 } as CSSProperties,
  away: { color: DIM, padding: '3px 0', display: 'flex', alignItems: 'center', gap: 8 } as CSSProperties,
  dot: (on: boolean): CSSProperties => ({ width: 8, height: 8, borderRadius: 4, background: on ? '#7bd389' : 'transparent',
    border: on ? 'none' : `1px solid ${DIM}`, animation: on ? undefined : 'none' }),
  note: { fontSize: '0.82rem', color: DIM } as CSSProperties,
  button: { marginTop: 16, fontFamily: UI, fontSize: '0.95rem', color: '#1a1206', background: GOLD, border: 'none',
    borderRadius: 999, padding: '9px 20px', cursor: 'pointer' } as CSSProperties,
};
