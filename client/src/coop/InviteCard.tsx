import { useEffect, useRef, type CSSProperties } from 'react';
import { DISPLAY, DIM, GOLD, INK, UI } from '../components/menuStyle';

export interface InviteInfo {
  /** what taking the invitation leaves: the game on screen, this player's lobby with friends in it, or a friend's lobby */
  leaving: 'game' | 'lobby' | 'their-lobby';
  /** the other players there now */
  others: string[];
}

/**
 * A friend's invitation that would leave something behind: one card over whatever is on screen (a game, the menu)
 * saying what joining leaves, with Join (leaves it cleanly, then takes a seat in the friend's lobby) and Stay.
 * An invitation that leaves nothing (alone on the lobby page) never shows it: it joins at once.
 */
export function InviteCard({ invite, onJoin, onStay }: { invite: InviteInfo; onJoin(): void; onStay(): void }) {
  const join = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    join.current?.focus();
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.stopPropagation(); onStay(); } };
    window.addEventListener('keydown', key, true);
    return () => window.removeEventListener('keydown', key, true);
  }, [onStay]);
  const names = list(invite.others);
  const line = invite.leaving === 'game'
    ? `Joining ends the game you're playing${names ? ` with ${names}` : ''}.${names ? ' They are told you left.' : ''} Your saved games are kept.`
    : invite.leaving === 'lobby'
      ? `Joining closes your lobby. ${names || 'Your friends'} ${invite.others.length === 1 ? 'is' : 'are'} told right away.`
      : `Joining leaves the lobby you're in${names ? ` with ${names}` : ''}.`;
  return (
    <div data-invite-card role="dialog" aria-modal="true" aria-labelledby="invite-title" style={s.scrim}>
      <div style={s.card}>
        <h2 id="invite-title" style={s.title}>A friend invited you to play</h2>
        <p style={s.line}>{line}</p>
        <div style={s.row}>
          <button type="button" data-invite-stay style={s.ghost} onClick={onStay}>Stay here</button>
          <button type="button" data-invite-join ref={join} style={s.cta} onClick={onJoin}>Join their lobby →</button>
        </div>
      </div>
    </div>
  );
}

function list(names: string[]): string {
  if (names.length <= 1) return names[0] ?? '';
  return `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`;
}

const s: Record<string, CSSProperties> = {
  scrim: { position: 'fixed', inset: 0, zIndex: 10000, display: 'grid', placeItems: 'center', padding: 16, background: 'rgba(6,5,4,0.62)', fontFamily: UI },
  card: { width: 'min(440px, 100%)', borderRadius: 18, padding: '22px 24px 20px', color: INK, background: 'rgba(22,17,12,0.94)',
    border: '1px solid rgba(255,240,210,0.14)', boxShadow: '0 24px 60px rgba(0,0,0,0.6)' },
  title: { margin: '0 0 8px', fontFamily: DISPLAY, fontWeight: 700, fontSize: 24, lineHeight: 1.15, color: GOLD },
  line: { margin: '0 0 18px', fontSize: 15, lineHeight: 1.5, color: DIM },
  row: { display: 'flex', gap: 10, justifyContent: 'flex-end', flexWrap: 'wrap' },
  ghost: { font: `600 15px ${UI}`, color: INK, background: 'rgba(255,255,255,0.08)', border: '1px solid rgba(255,255,255,0.16)', borderRadius: 999, padding: '10px 18px', cursor: 'pointer' },
  cta: { font: `700 15px ${UI}`, color: '#2a1a05', background: 'linear-gradient(180deg,#ffdb8a,#e7a948)', border: 0, borderRadius: 999, padding: '10px 20px', cursor: 'pointer' },
};
