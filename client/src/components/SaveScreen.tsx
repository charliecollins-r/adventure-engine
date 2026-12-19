/**
 * Save game / Restore game (☰), Sierra style: a list of slots, each with the room, the score and when. Saving asks
 * before writing over a slot; restoring loads the game exactly as it was saved. Drawn in the password screen's
 * console blue. Keyboard first: Tab through the slots, Enter, Esc to close. See ADVENTURE_SCHEMA → Saved games.
 */
import { useEffect, useRef, useState, type CSSProperties } from 'react';
import { playUiSound } from '../uiSound';
import { SAVE_SLOTS, savedAgo, type SaveEntry, type SlotId } from '../saves';

const MONO = 'ui-monospace, Menlo, Consolas, monospace';
const SERIF = '"Georgia", "Times New Roman", serif';

export function SaveScreen({ mode, adventure, saves, fits, onSave, onRestore, onClose }: {
  mode: 'save' | 'restore';
  adventure: string;
  /** This adventure's saves (saves.listSaves). */
  saves: SaveEntry[];
  /** Can this save still load (saves.saveFits)? */
  fits: (e: SaveEntry) => boolean;
  /** Save into a slot; false if the browser refused. */
  onSave: (slot: number) => boolean;
  onRestore: (e: SaveEntry) => void;
  onClose: () => void;
}) {
  const [confirm, setConfirm] = useState<number | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const first = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const opener = document.activeElement as HTMLElement | null;
    first.current?.focus();
    return () => { opener?.focus?.(); };
  }, []);
  const close = () => { playUiSound('back'); onClose(); };
  const bySlot = (s: SlotId) => saves.find((e) => e.slot === s);
  const rows: SlotId[] = mode === 'restore' ? ['auto', ...Array.from({ length: SAVE_SLOTS }, (_, i) => i + 1)] : Array.from({ length: SAVE_SLOTS }, (_, i) => i + 1);
  const pick = (slot: SlotId) => {
    const e = bySlot(slot);
    if (mode === 'restore') {
      if (!e) return;
      if (!fits(e)) { setNote('That save is from an older version of this adventure and can\'t be loaded.'); playUiSound('back'); return; }
      playUiSound('select');
      onRestore(e);
      return;
    }
    const n = slot as number;
    if (e && confirm !== n) { setConfirm(n); setNote(`Slot ${n} holds a game. Click it again to save over it.`); return; }
    if (onSave(n)) playUiSound('select');
    else { setNote('This browser would not keep the save (private window, or storage full).'); playUiSound('back'); }
  };

  return (
    <div data-save-backdrop style={st.backdrop} onMouseDown={(e) => { if (e.target === e.currentTarget) close(); }}
      onKeyDown={(e) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); } }}>
      <style>{CSS}</style>
      <div data-save-screen={mode} role="dialog" aria-modal="true" aria-labelledby="ae-save-title" style={st.panel}>
        <div style={st.kicker}>{adventure}</div>
        <div id="ae-save-title" style={st.title}>{mode === 'save' ? 'Save game' : 'Restore game'}</div>
        <div style={st.lead}>{mode === 'save'
          ? 'Pick a slot. Saves stay in this browser on this computer.'
          : 'Pick a game to go back to. The autosave is kept each time you enter a room or score.'}</div>
        <div style={st.list}>
          {rows.map((slot, i) => {
            const e = bySlot(slot);
            const label = slot === 'auto' ? 'Autosave' : `Slot ${slot}`;
            const dead = mode === 'restore' && !e;
            return (
              <button key={String(slot)} ref={i === 0 ? first : undefined} data-save-slot={String(slot)} disabled={dead}
                style={{ ...st.slot, ...(dead ? st.slotEmpty : null), ...(confirm === slot ? st.slotConfirm : null) }} onClick={() => pick(slot)}>
                <span style={st.slotName}>{label}</span>
                {e ? (
                  <span style={st.slotInfo}>
                    <span style={st.room}>{e.room}</span>
                    <span style={st.meta}>{e.maxScore ? `${e.score} of ${e.maxScore}` : e.score ? `score ${e.score}` : ''}{e.maxScore || e.score ? ' · ' : ''}{savedAgo(e.at)}</span>
                  </span>
                ) : <span style={st.meta}>empty</span>}
              </button>
            );
          })}
        </div>
        <div data-save-note aria-live="polite" style={{ ...st.note, visibility: note ? 'visible' : 'hidden' }}>{note ?? ' '}</div>
        <button data-save-close onClick={close} style={st.back}>‹ Back</button>
      </div>
    </div>
  );
}

const CSS = `
[data-save-slot]:not(:disabled):hover, [data-save-slot]:not(:disabled):focus-visible { border-color: #f0d27a !important; background: rgba(240,210,122,0.12) !important; outline: none; }
[data-save-close]:hover, [data-save-close]:focus-visible { color: #f0d27a !important; border-color: #f0d27a !important; outline: none; }
`;

const st: Record<string, CSSProperties> = {
  backdrop: { position: 'fixed', inset: 0, zIndex: 1010, background: 'rgba(4,6,14,0.82)', backdropFilter: 'blur(3px)', display: 'grid', placeItems: 'center', padding: '16px', boxSizing: 'border-box' },
  panel: { width: 'min(560px, 100%)', maxHeight: '100%', overflowY: 'auto', boxSizing: 'border-box', padding: 'clamp(18px, 3vh, 28px) clamp(16px, 3vw, 30px)', display: 'grid', gap: '12px', justifyItems: 'center', textAlign: 'center',
    background: 'linear-gradient(180deg, #1a2a6c 0%, #101a48 55%, #0a1030 100%)', border: '4px double #e8e4ff', borderRadius: '6px', boxShadow: '0 0 0 3px #0a1030, 0 24px 70px rgba(0,0,0,0.75)', color: '#e8e4ff' },
  kicker: { fontFamily: MONO, fontSize: '11px', letterSpacing: '3px', textTransform: 'uppercase', color: '#9fb4ff' },
  title: { fontFamily: SERIF, fontSize: 'clamp(24px, 4vw, 34px)', color: '#f0d27a', letterSpacing: '1px', textShadow: '0 3px 0 #0a1030' },
  lead: { fontSize: '14px', lineHeight: 1.5, color: '#c8ccf0', maxWidth: '44ch' },
  list: { width: '100%', display: 'grid', gap: '6px' },
  slot: { display: 'flex', alignItems: 'center', gap: '14px', textAlign: 'left', padding: '10px 14px', background: 'rgba(6,10,34,0.6)', border: '1px solid #33408a', borderRadius: '4px', color: '#e8e4ff', cursor: 'pointer', fontSize: '14px' },
  slotEmpty: { opacity: 0.45, cursor: 'default' },
  slotConfirm: { borderColor: '#ffc8a0', background: 'rgba(255,200,160,0.1)' },
  slotName: { fontFamily: MONO, fontSize: '12px', letterSpacing: '2px', textTransform: 'uppercase', color: '#9fb4ff', minWidth: '7.5em' },
  slotInfo: { display: 'grid', gap: '2px' },
  room: { fontFamily: SERIF, fontSize: '16px', color: '#fff6d0' },
  meta: { fontSize: '12px', color: '#a8b0e0' },
  note: { minHeight: '1.4em', fontSize: '14px', lineHeight: 1.4, color: '#ffc8a0', maxWidth: '46ch' },
  back: { fontFamily: MONO, fontSize: '12px', letterSpacing: '2px', textTransform: 'uppercase', padding: '0.9em 1.4em', background: 'transparent', color: '#c8ccf0', border: '2px solid #4a5aa8', borderRadius: '4px', cursor: 'pointer' },
};
