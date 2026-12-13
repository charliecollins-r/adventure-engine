/**
 * What co-op draws: the other players' cursors over the picture (in the scenario's 960x720 space, inside GameView so
 * they move with the room) and a small chip with who is playing. Names are printed as text, never as HTML.
 */
import { memo } from 'react';
import { PLAYER_COLOURS, type Player } from './protocol';

export interface RemoteCursor { slot: number; x: number; y: number; verb: string; item?: string; at: number }

const VERB_WORD: Record<string, string> = { look: 'Look', move: 'Walk', hand: 'Hand', talk: 'Talk', auto: '' };

export const RemoteCursors = memo(function RemoteCursors({ cursors, players, itemName }: {
  cursors: RemoteCursor[]; players: Player[]; itemName: (id: string) => string;
}) {
  const now = Date.now();
  return (
    <div data-coop-cursors aria-hidden style={{ position: 'absolute', inset: 0, pointerEvents: 'none', zIndex: 40, overflow: 'hidden' }}>
      {cursors.filter((c) => now - c.at < 8000).map((c) => {
        const colour = PLAYER_COLOURS[c.slot] ?? '#fff';
        const name = players.find((p) => p.slot === c.slot)?.name ?? `Player ${c.slot + 1}`;
        const doing = c.item ? `Use ${itemName(c.item)}` : VERB_WORD[c.verb] ?? '';
        return (
          <div key={c.slot} data-coop-cursor={c.slot} style={{ position: 'absolute', left: `${(c.x / 960) * 100}%`, top: `${(c.y / 720) * 100}%`,
            transition: 'left 80ms linear, top 80ms linear', filter: 'drop-shadow(0 1px 2px rgba(0,0,0,0.8))' }}>
            <svg width="22" height="26" viewBox="0 0 22 26" style={{ display: 'block' }}>
              <path d="M2 2 L2 21 L7 16.5 L10.5 24 L14 22.5 L10.5 15 L17.5 15 Z" fill={colour} stroke="#1a1208" strokeWidth="1.6" strokeLinejoin="round" />
            </svg>
            <div style={{ marginLeft: 14, marginTop: -6, whiteSpace: 'nowrap', font: '600 12px/1.2 system-ui, sans-serif', color: '#1a1208',
              background: colour, borderRadius: 4, padding: '1px 6px' }}>
              {name}{doing ? ` · ${doing}` : ''}
            </div>
          </div>
        );
      })}
    </div>
  );
});

export function CoopChip({ players, mySlot, status, statusOk, role, onInvite, onLeave }: {
  players: Player[]; mySlot: number; status: string; statusOk: boolean; role: 'host' | 'guest';
  onInvite?: () => void; onLeave: () => void;
}) {
  return (
    <div data-coop-chip style={{ position: 'fixed', left: 12, bottom: 12, zIndex: 2700, display: 'flex', gap: 6, alignItems: 'center',
      background: 'rgba(20,14,8,0.82)', border: '1px solid rgba(200,160,90,0.55)', borderRadius: 8, padding: '5px 8px',
      font: '600 12px/1.2 system-ui, sans-serif', color: '#f3e6c8' }}>
      {players.map((p) => (
        <span key={p.slot} data-coop-player={p.slot} style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
          <span style={{ width: 9, height: 9, borderRadius: '50%', background: PLAYER_COLOURS[p.slot] }} />
          {p.name}{p.slot === 0 ? ' (host)' : ''}{p.slot === mySlot ? ' · you' : ''}
        </span>
      ))}
      {status && <span data-coop-status style={{ color: statusOk ? '#bfe3a6' : '#ffb0a0', marginLeft: 4 }}>{status}</span>}
      {role === 'host' && onInvite && players.length < 4 && (
        <button data-coop-invite onClick={onInvite} style={btn}>Invite</button>
      )}
      <button data-coop-leave onClick={onLeave} style={btn}>{role === 'host' ? 'End co-op' : 'Leave'}</button>
    </div>
  );
}

const btn = { font: 'inherit', color: '#f3e6c8', background: 'rgba(120,80,30,0.6)', border: '1px solid rgba(220,180,110,0.6)',
  borderRadius: 5, padding: '2px 8px', cursor: 'pointer' } as const;
