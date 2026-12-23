/**
 * What co-op draws: the other players' cursors over the picture (in the adventure's 960x720 space, inside GameView so
 * they move with the room) and a small chip with who is playing. Names are printed as text, never as HTML.
 */
import { memo, useState } from 'react';
import { PLAYER_COLOURS, type Cmd, type Control, type Mode, type Player } from './protocol';
import { cursorSet } from '../cursors';
import { cursorTagText } from './labels';

/** A thing under a cursor, as this screen sees it: its name mid-sentence, and what one smart click on it means. */
export interface Thing { name: string; smart: 'hand' | 'move' | 'look' }

const VERB_WORD: Record<string, string> = { look: 'Look', move: 'Walk', hand: 'Hand', talk: 'Talk', auto: '' };

/** cs: the cursor set the player wears (cursorSets.ts), cosmetic only; anything not in the catalog draws the default. */
export interface RemoteCursor { slot: number; x: number; y: number; verb: string; item?: string; obj?: string; key?: number; cs?: string; at: number }

/** What a player is about to do with the thing under their cursor, in words ("Look at the toy chest"). */
export function cursorAction(c: Pick<RemoteCursor, 'verb' | 'item' | 'obj'>, itemName: (id: string) => string,
  thing: (id: string) => Thing | null): string {
  const t = c.obj ? thing(c.obj) : null;
  if (c.item) return t ? `Use ${itemName(c.item)} on ${t.name}` : `Use ${itemName(c.item)}`;
  if (!t) return VERB_WORD[c.verb] ?? '';
  switch (c.verb === 'auto' ? t.smart : c.verb) {
    case 'look': return `Look at ${t.name}`;
    case 'move': return `Go to ${t.name}`;
    case 'hand': return `Use ${t.name}`;
    case 'talk': return `Talk to ${t.name}`;
    default: return t.name;
  }
}

/** A suggestion as one line of words ("Look at the rocking horse", "Use magnet on yo-yo", "Press Red"). */
export function suggestionText(cmd: Cmd, h: { itemName: (id: string) => string; thing: (id: string) => Thing | null;
  choice?: (i: number) => string | null; key?: (i: number) => string | null; action?: (id: string) => string | null }): string {
  switch (cmd.k) {
    case 'click': return cursorAction({ verb: cmd.verb === 'use_item' ? 'hand' : cmd.verb, item: cmd.item, obj: cmd.obj }, h.itemName, h.thing) || 'Click here';
    case 'walk': return 'Walk here';
    case 'combine': return `Use ${h.itemName(cmd.a)} on ${h.itemName(cmd.b)}`;
    case 'examine': return `Look at ${h.itemName(cmd.item)}`;
    case 'choose': { const c = h.choice?.(cmd.i); return c ? `Say “${c}”` : 'Pick an answer'; }
    case 'wkey': { const k = cmd.i !== undefined ? h.key?.(cmd.i) : null; return k ? `Press ${k}` : 'Press a key'; }
    case 'action': return h.action?.(cmd.id) ?? 'Do that';
    default: return '';
  }
}

export interface ShownSuggestion { id: number; by: number; cmd: Cmd; x: number; y: number; text: string; at: number }

/**
 * Driver mode: what the players who aren't driving suggest, each at the spot they pointed at, in their colour, with
 * a slow pulse. The driver's screen gives each one a Do it button (the driver plays it as their own click).
 */
export const SuggestionMarks = memo(function SuggestionMarks({ suggestions, players, canTake, onTake, onDismiss }: {
  suggestions: ShownSuggestion[]; players: Player[]; canTake: boolean;
  onTake: (s: ShownSuggestion) => void; onDismiss: (id: number) => void;
}) {
  return (
    <div data-coop-suggestions style={{ position: 'absolute', inset: 0, pointerEvents: 'none', zIndex: 41, overflow: 'hidden' }}>
      {suggestions.map((sg) => {
        const colour = PLAYER_COLOURS[sg.by] ?? '#fff';
        const name = players.find((p) => p.slot === sg.by)?.name ?? `Player ${sg.by + 1}`;
        const right = sg.x > 600, low = sg.y > 560;
        return (
          <div key={sg.id} data-coop-suggestion={sg.by} data-suggestion-cmd={sg.cmd.k}
            style={{ position: 'absolute', left: `${(sg.x / 960) * 100}%`, top: `${(sg.y / 720) * 100}%` }}>
            <span aria-hidden className="ae-suggest-ring" style={{ position: 'absolute', left: -18, top: -18, width: 36, height: 36, borderRadius: '50%',
              border: `3px solid ${colour}`, boxShadow: `0 0 12px ${colour}, inset 0 0 8px ${colour}` }} />
            <div role="status" style={{ position: 'absolute', ...(right ? { right: 24 } : { left: 24 }), ...(low ? { bottom: 8 } : { top: -12 }),
              display: 'flex', alignItems: 'center', gap: 6, whiteSpace: 'nowrap', pointerEvents: 'auto',
              background: 'rgba(16,11,6,0.86)', border: `2px solid ${colour}`, borderRadius: 7, padding: '4px 6px 4px 9px',
              font: '600 13px/1.25 system-ui, sans-serif', color: '#f6ead0', boxShadow: '0 2px 8px rgba(0,0,0,0.6)' }}>
              <span><span style={{ color: colour }}>{name}</span> suggests: {sg.text}</span>
              {canTake && (
                <button data-suggestion-take onClick={(e) => { e.stopPropagation(); onTake(sg); }}
                  style={{ ...btn, background: colour, color: '#1a1208', border: 'none', fontWeight: 700 }}>Do it</button>
              )}
              <button data-suggestion-dismiss aria-label="Dismiss" onClick={(e) => { e.stopPropagation(); onDismiss(sg.id); }}
                style={{ ...btn, padding: '0 6px', background: 'transparent', border: 'none' }}>✕</button>
            </div>
          </div>
        );
      })}
      <style>{'@keyframes ae-suggest-pulse { 0% { transform: scale(0.7); opacity: 1; } 70% { transform: scale(1.25); opacity: 0.55; } 100% { transform: scale(0.7); opacity: 1; } }'
        + ' .ae-suggest-ring { animation: ae-suggest-pulse 1.4s ease-in-out infinite; }'
        + ' @media (prefers-reduced-motion: reduce) { .ae-suggest-ring { animation: none; } }'}</style>
    </div>
  );
});

/** The click point of each verb cursor, in its 34 px image (cursors.ts draws a 16 px grid at 2x). */
const HOT: Record<string, [number, number]> = { look: [16, 14], move: [14, 30], hand: [10, 0], talk: [10, 28], auto: [10, 0] };

/**
 * The other players' cursors, each the cursor that player sees: the verb's pixel-art icon (eye, walk, hand, talk),
 * or the item they are holding, ringed in their colour, with their name and what a click would do there.
 */
/** The other players' cursors are drawn at half strength (the owner's call): clearly there, never mistaken for
 *  this player's own pointer. Their outline and shadow keep them readable on a dark room and a light one.
 *  Suggestion pins are not cursors: they stay solid. */
export const REMOTE_CURSOR_OPACITY = 0.5;

export const RemoteCursors = memo(function RemoteCursors({ cursors, players, itemName, itemIcon, thing, suggesting }: {
  cursors: RemoteCursor[]; players: Player[]; itemName: (id: string) => string;
  itemIcon?: (id: string) => string | null; thing?: (id: string) => Thing | null;
  /** the slots whose suggestion pill is showing: their tag keeps only the name (the pill says the rest) */
  suggesting?: readonly number[];
}) {
  const now = Date.now();
  return (
    <div data-coop-cursors aria-hidden style={{ position: 'absolute', inset: 0, pointerEvents: 'none', zIndex: 40, overflow: 'hidden' }}>
      {cursors.filter((c) => now - c.at < 8000).map((c) => {
        const colour = PLAYER_COLOURS[c.slot] ?? '#fff';
        const name = players.find((p) => p.slot === c.slot)?.name ?? `Player ${c.slot + 1}`;
        const doing = cursorAction(c, itemName, thing ?? (() => null));
        const icon = c.item ? (itemIcon?.(c.item) ?? null) : null;
        // simple verbs: the icon of what the one smart click does on the thing under it (else the hand)
        const verb = c.verb === 'auto' && c.obj ? (thing?.(c.obj)?.smart ?? 'hand') : c.verb;
        const set = cursorSet(c.cs); // their own set: the same shapes and click points as the default, never their meaning
        const verbIcon = set.icons[verb] ?? set.icons.hand;
        const [hx, hy] = c.item ? [22, 22] : (HOT[verb] ?? HOT.hand);
        return (
          <div key={c.slot} data-coop-cursor={c.slot} data-coop-verb={c.item ? 'item' : verb} data-coop-cursor-set={set.id}
            style={{ position: 'absolute', left: `${(c.x / 960) * 100}%`, top: `${(c.y / 720) * 100}%`, opacity: REMOTE_CURSOR_OPACITY, transition: 'left 80ms linear, top 80ms linear' }}>
            {c.item ? (
              <div style={{ position: 'absolute', left: -hx, top: -hy, width: 44, height: 44, borderRadius: '50%', display: 'grid', placeItems: 'center',
                background: 'rgba(10,8,5,0.55)', boxShadow: `0 0 0 3px ${colour}` }}>
                <img src={icon ?? set.icons.use} alt="" style={{ width: icon ? 34 : 30, height: icon ? 34 : 30, objectFit: 'contain', imageRendering: icon ? 'auto' : 'pixelated' }} />
              </div>
            ) : (
              <img src={verbIcon} alt="" width={34} height={34} style={{ position: 'absolute', left: -hx, top: -hy, display: 'block',
                filter: `drop-shadow(0 0 1.5px ${colour}) drop-shadow(0 0 1.5px ${colour}) drop-shadow(0 1px 2px rgba(0,0,0,0.8))` }} />
            )}
            {/* the tag reads to the right of the cursor, or to its left in the right third so it never runs off the screen */}
            <div data-cursor-tag style={{ position: 'absolute', ...(c.x > 620 ? { right: hx + 6 } : { left: (c.item ? 44 : 34) - hx }), top: (c.item ? 26 : 22) - hy, whiteSpace: 'nowrap', font: '600 12px/1.2 system-ui, sans-serif',
              color: '#1a1208', background: colour, borderRadius: 4, padding: '1px 6px', boxShadow: '0 1px 3px rgba(0,0,0,0.6)' }}>
              {cursorTagText(name, doing, suggesting?.includes(c.slot) ?? false)}
            </div>
          </div>
        );
      })}
    </div>
  );
});

/** A small steering wheel: who drives. */
const Wheel = ({ colour }: { colour: string }) => (
  <svg data-coop-wheel width="13" height="13" viewBox="0 0 16 16" aria-label="driving" role="img" style={{ flex: 'none' }}>
    <circle cx="8" cy="8" r="6.2" fill="none" stroke={colour} strokeWidth="2.2" />
    <circle cx="8" cy="8" r="1.8" fill={colour} />
    <path d="M8 9.8V14M6.3 7.2 2.2 6M9.7 7.2 13.8 6" stroke={colour} strokeWidth="1.8" />
  </svg>
);

export function CoopChip({ players, mySlot, status, statusOk, role, onInvite, onLeave, control, onPass, onAsk, onMode, asking, onGive, onDecline }: {
  players: Player[]; mySlot: number; status: string; statusOk: boolean; role: 'host' | 'guest';
  onInvite?: () => void; onLeave: () => void;
  control?: Control; onPass?: (slot: number) => void; onAsk?: () => void; onMode?: (m: Mode) => void;
  /** the driver's screen: another player asks for the wheel */
  asking?: { slot: number; name: string }; onGive?: (slot: number) => void; onDecline?: () => void;
}) {
  const [passOpen, setPassOpen] = useState(false);
  const driving = control?.mode === 'driver';
  const iDrive = driving && control!.driver === mySlot;
  const others = players.filter((p) => p.slot !== mySlot);
  return (
    <div data-coop-chip style={{ position: 'fixed', left: 12, bottom: 12, zIndex: 2700, display: 'flex', gap: 6, alignItems: 'center',
      background: 'rgba(20,14,8,0.82)', border: '1px solid rgba(200,160,90,0.55)', borderRadius: 8, padding: '5px 8px',
      font: '600 12px/1.2 system-ui, sans-serif', color: '#f3e6c8' }}>
      {players.map((p) => (
        <span key={p.slot} data-coop-player={p.slot} style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
          <span style={{ width: 9, height: 9, borderRadius: '50%', background: PLAYER_COLOURS[p.slot] }} />
          {p.name}{p.slot === 0 ? ' (host)' : ''}{p.slot === mySlot ? ' · you' : ''}
          {driving && control!.driver === p.slot && <Wheel colour={PLAYER_COLOURS[p.slot]} />}
        </span>
      ))}
      {iDrive && others.length > 0 && onPass && (
        <span style={{ position: 'relative' }}>
          <button data-coop-pass onClick={() => (others.length === 1 ? onPass(others[0].slot) : setPassOpen((o) => !o))} style={btn}
            title="Let another player drive">{others.length === 1 ? `Pass to ${others[0].name}` : 'Pass the wheel'}</button>
          {passOpen && others.length > 1 && (
            <span data-coop-pass-menu style={{ position: 'absolute', bottom: '120%', left: 0, display: 'grid', gap: 4, padding: 6, borderRadius: 7,
              background: 'rgba(20,14,8,0.95)', border: '1px solid rgba(200,160,90,0.55)' }}>
              {others.map((p) => (
                <button key={p.slot} data-coop-pass-to={p.slot} onClick={() => { setPassOpen(false); onPass(p.slot); }} style={{ ...btn, textAlign: 'left', whiteSpace: 'nowrap' }}>
                  <span style={{ display: 'inline-block', width: 9, height: 9, borderRadius: '50%', background: PLAYER_COLOURS[p.slot], marginRight: 6 }} />{p.name}
                </button>
              ))}
            </span>
          )}
        </span>
      )}
      {driving && !iDrive && role !== 'host' && onAsk && <button data-coop-ask onClick={onAsk} style={btn} title="Ask the driver for the wheel">Ask to drive</button>}
      {driving && !iDrive && role === 'host' && onPass && (
        <button data-coop-take onClick={() => onPass(0)} style={btn} title="Take the wheel back">Take the wheel</button>
      )}
      {role === 'host' && onMode && control && (
        <button data-coop-mode={control.mode} onClick={() => onMode(control.mode === 'driver' ? 'free' : 'driver')} style={btn}
          title={control.mode === 'driver' ? 'Let everyone click (no suggestions)' : 'One player drives, the others suggest'}>
          {control.mode === 'driver' ? 'Let everyone drive' : 'Back to one driver'}
        </button>
      )}
      {asking && onGive && (
        <span data-coop-asking={asking.slot} style={{ display: 'inline-flex', alignItems: 'center', gap: 5, marginLeft: 4 }}>
          <span style={{ color: PLAYER_COLOURS[asking.slot] }}>{asking.name}</span> asks to drive
          <button data-coop-give onClick={() => onGive(asking.slot)} style={{ ...btn, background: PLAYER_COLOURS[asking.slot], color: '#1a1208', border: 'none' }}>Give</button>
          {onDecline && <button data-coop-decline onClick={onDecline} style={btn} aria-label="Keep driving">✕</button>}
        </span>
      )}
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
