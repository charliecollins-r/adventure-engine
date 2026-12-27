import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from 'react';
import type { DialogueChoice, Portrait } from '../engine/types';
import { PortraitFrame } from './PortraitFrame';

interface DialogueOverlayProps {
  prompt: string;
  choices: DialogueChoice[];
  onSelect: (index: number) => void;
  /**
   * How many screen pixels one picture pixel is (the full-screen stage's scale; 1 in the framed layout).
   * The text is sized like the subtitles (about 2.2% of the picture's height) and the box about 55% of
   * the picture's width, so a dialogue reads the same at 1080p as in the 960x540 frame.
   */
  scale?: number;
  /** Where the hero is drawn (fractions of the picture, his feet): the box moves to the side away from him, and up
   *  when he is in the lower half, so a conversation never covers his pose (the panel's round 12: the box sat over
   *  Gus kneeling at the bowl). Null or unset: centred. */
  avoid?: { x: number; y: number } | null;
  /** show_dialogue.portrait: the speaker's talking head, framed beside the box. */
  portrait?: Portrait;
  adventureId?: string;
  pixelArt?: boolean;
  /** co-op driver mode: choices another player suggests (by index), marked in their colour with their name */
  suggested?: { i: number; colour: string; name: string }[];
  /** A returning conversation's way out (show_dialogue.return): listed last, picked as index `choices.length`; Esc too. */
  leave?: string;
  /** The index Esc picks in a returning conversation (its way out); unset: Esc does nothing. */
  escape?: number;
  /** A returning conversation's choices already picked (engine getDialogue().asked, by index): dimmed, with a check. */
  asked?: boolean[];
}

/**
 * A branching conversation: the prompt, then the choices. Mouse, number keys (1-9) or the arrow keys and
 * Enter choose. The highlighted choice is gold; the rest are a warm off-white.
 */
export function DialogueOverlay({ prompt, choices: asked, onSelect, scale = 1, avoid, portrait, adventureId, pixelArt, suggested, leave, escape, asked: done }: DialogueOverlayProps) {
  // the way out of a returning conversation is the last item, one past the author's choices
  const choices: (DialogueChoice & { leave?: boolean })[] = leave ? [...asked, { label: leave, then: [], leave: true }] : asked;
  const [active, setActive] = useState<number | null>(null);
  const buttons = useRef<(HTMLButtonElement | null)[]>([]);
  const chosen = useRef(false);
  // A long list on a short screen scrolls (a phone held sideways shows seven of Don Tito's nine questions): the
  // returning conversation's way out stays pinned under the scroll area (when it is the last choice), and while more
  // choices lie below, the list's bottom edge fades and a ▾ shows, gone once scrolled to the end (Follow the Water's
  // polish round 10: the list didn't show that it scrolled, and "Thank you, Don Tito." was one of the hidden two).
  const scroller = useRef<HTMLDivElement | null>(null);
  const [more, setMore] = useState(false);
  const exitAt = choices.length > 1 && choices[choices.length - 1].leave ? choices.length - 1 : -1;
  useLayoutEffect(() => {
    const el = scroller.current;
    if (!el) return;
    const check = () => setMore(choicesBelow(el));
    check();
    el.addEventListener('scroll', check, { passive: true });
    const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(check) : null;
    ro?.observe(el);
    if (el.firstElementChild) ro?.observe(el.firstElementChild);
    window.addEventListener('resize', check);
    return () => { el.removeEventListener('scroll', check); ro?.disconnect(); window.removeEventListener('resize', check); };
  }, [choices.length, scale]);

  // Keyboard: 1-9 pick a choice at once; arrows move the highlight; Enter or Space picks it.
  useEffect(() => {
    chosen.current = false;
    const pick = (i: number) => { if (chosen.current) return; chosen.current = true; onSelect(i); };
    const onKey = (e: KeyboardEvent) => {
      if (e.altKey || e.ctrlKey || e.metaKey) return;
      if (e.key === 'Escape' && escape !== undefined && escape < choices.length) { e.preventDefault(); e.stopPropagation(); pick(escape); return; }
      const n = Number(e.key);
      if (Number.isInteger(n) && n >= 1 && n <= choices.length) {
        e.preventDefault(); e.stopPropagation(); pick(n - 1); return;
      }
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault(); e.stopPropagation();
        setActive((a) => {
          const d = e.key === 'ArrowDown' ? 1 : -1;
          const next = a === null ? (d > 0 ? 0 : choices.length - 1) : (a + d + choices.length) % choices.length;
          buttons.current[next]?.focus();
          return next;
        });
        return;
      }
      if (e.key === 'Enter' || e.key === ' ') {
        // a focused button gets its own click from the browser; only handle Enter with nothing focused
        const focusedChoice = buttons.current.some((b) => b && b === document.activeElement);
        if (focusedChoice) return;
        setActive((a) => { if (a !== null) { e.preventDefault(); e.stopPropagation(); pick(a); } return a; });
      }
    };
    window.addEventListener('keydown', onKey, true);
    return () => window.removeEventListener('keydown', onKey, true);
  }, [choices.length, asked, leave, escape, onSelect]);

  // Subtitles are 540 x scale x 2.2%; never smaller than a comfortable 15px.
  const font = Math.max(15, Math.round(540 * scale * 0.022));
  const width = Math.round(960 * scale * 0.55);
  const vw = typeof window === 'undefined' ? 960 * scale : window.innerWidth;
  const beside = avoid ? roomBeside(avoid, scale, vw) : null;

  return (
    <div style={{ ...styles.backdrop, ...clearOf(avoid, edgePad(scale, vw)) }} data-dialogue data-dialogue-side={avoid ? sideOf(avoid) : 'centre'}>
      <div data-dialogue-portrait-side={portrait ? portraitSide(portrait.side, avoid) : undefined} style={{ display: 'flex', alignItems: 'flex-end', gap: Math.round(font * 0.8), flexDirection: portrait && portraitSide(portrait.side, avoid) === 'right' ? 'row-reverse' : 'row', maxWidth: beside === null ? '96vw' : `min(96vw, ${beside}px)` }}>
      {portrait && adventureId && <PortraitFrame portrait={portrait} adventureId={adventureId} height={Math.round(540 * scale * 0.36)} maxHeight={Math.round(540 * scale * 0.42)} pixelArt={pixelArt} />}
      <style>{'[data-choice-num]::before { content: attr(data-choice-num); display: inline-block; min-width: 1.2em; margin-right: 0.35em; font-family: monospace; font-size: 0.8em; opacity: 0.6; text-align: right; } [data-dialogue] button:focus { outline: none; } @keyframes ae-dialogue-more { 0%,100% { transform: translate(-50%, 0) } 50% { transform: translate(-50%, 3px) } } @media (prefers-reduced-motion: reduce) { [data-dialogue-more-cue] { animation: none !important } }'}</style>
      {/* never taller than the screen (the backdrop's 6vh padding each side): on a phone held sideways (844x390) nine
          choices ran off the bottom with the portrait under them (Follow the Water's polish round 8); it scrolls */}
      <div data-dialogue-panel style={{ ...styles.panel, width: `min(${Math.max(480, width)}px, 94vw)`, padding: `${Math.round(font * 1.1)}px ${Math.round(font * 1.4)}px`, maxHeight: '88vh', display: 'flex', flexDirection: 'column' }}>
        <div style={{ ...styles.prompt, flexShrink: 0, fontSize: `${font}px`, marginBottom: Math.round(font * 0.8), paddingBottom: Math.round(font * 0.7) }}>{prompt}</div>
        <div style={{ minHeight: 0, flex: '1 1 auto', display: 'flex', flexDirection: 'column' }}>
        <div style={{ position: 'relative', minHeight: 0, flex: '1 1 auto', display: 'flex', flexDirection: 'column' }}>
        <div ref={scroller} data-dialogue-scroll data-dialogue-more={more ? 'yes' : 'no'}
          style={{ minHeight: 0, overflowY: 'auto', overscrollBehavior: 'contain',
            ...(more ? { WebkitMaskImage: fade(font), maskImage: fade(font) } : {}) }}>
        <div style={styles.choices}>
          {choices.map((choice, i) => i === exitAt ? null : renderChoice(choice, i))}
        </div>
        </div>
        {more && (
          <button type="button" data-dialogue-more-cue aria-label="More choices below" tabIndex={-1}
            onClick={() => scroller.current?.scrollBy({ top: scroller.current.clientHeight * 0.8, behavior: 'smooth' })}
            style={{ ...styles.moreCue, fontSize: `${Math.round(font * 0.9)}px` }}>▾</button>
        )}
        </div>
        {exitAt >= 0 && <div style={{ flexShrink: 0, display: 'flex', flexDirection: 'column' }}>{renderChoice(choices[exitAt], exitAt)}</div>}
        </div>
      </div>
      </div>
    </div>
  );

  function renderChoice(choice: (DialogueChoice & { leave?: boolean }), i: number) {
            const on = active === i;
            // asked before (a returning conversation): dimmed, with a check where the marker was; still pickable
            const was = !choice.leave && !!done?.[i];
            return (
              <button
                key={i}
                ref={(el) => { buttons.current[i] = el; }}
                data-choice={i}
                data-choice-leave={choice.leave ? '' : undefined}
                data-choice-asked={was ? '' : undefined}
                aria-label={was ? `${choice.label} (asked)` : undefined}
                data-choice-num={choices.length > 1 ? `${i + 1}` : undefined}
                style={{
                  ...styles.choiceButton,
                  fontSize: `${font}px`,
                  padding: `${Math.round(font * 0.45)}px ${Math.round(font * 0.7)}px`,
                  ...(was ? styles.choiceAsked : {}),
                  ...(on ? styles.choiceHover : {}),
                  ...(choice.leave ? { marginTop: Math.round(font * 0.35), fontStyle: 'italic', opacity: on ? 1 : 0.82 } : {}),
                }}
                onMouseEnter={() => setActive(i)}
                onMouseLeave={() => setActive((a) => (a === i ? null : a))}
                onFocus={() => setActive(i)}
                onClick={() => { if (chosen.current) return; chosen.current = true; onSelect(i); }}
              >
                {was
                  ? <span aria-hidden style={{ ...styles.choiceMarker, color: on ? '#f0c850' : '#9a8a64' }}>&#10003;</span>
                  : <span style={{ ...styles.choiceMarker, color: on ? '#f0c850' : '#8a7448' }}>&rsaquo;</span>}
                <span>{choice.label}</span>
                {suggested?.filter((sg) => sg.i === i).slice(0, 1).map((sg) => (
                  <span key={sg.name} data-choice-suggested={sg.name} style={{ marginLeft: 'auto', paddingLeft: '0.8em', whiteSpace: 'nowrap', fontSize: '0.72em',
                    fontFamily: 'system-ui, sans-serif', fontWeight: 600, color: '#1a1208', background: sg.colour, borderRadius: 4, padding: '1px 6px', alignSelf: 'center' }}>
                    {sg.name} suggests
                  </span>
                ))}
              </button>
            );
  }
}

/** True while choices lie below the scroll area's bottom edge (a pixel of slack for fractional scroll positions). */
export function choicesBelow(el: { scrollHeight: number; scrollTop: number; clientHeight: number }): boolean {
  return el.scrollHeight - el.scrollTop - el.clientHeight > 2;
}

const fade = (font: number) => `linear-gradient(to bottom, #000 calc(100% - ${Math.round(font * 2.2)}px), transparent)`;

/** Which way the box goes to keep clear of the hero: away from his side when he stands off-centre, else centred. */
export function sideOf(at: { x: number; y: number }): 'left' | 'right' | 'centre' {
  return at.x < 0.42 ? 'right' : at.x > 0.58 ? 'left' : 'centre';
}

/** The portrait's side of the box: the box's outer side when it moves away from the hero (so the face never reaches
 *  back over him), else the author's `portrait.side`. */
export function portraitSide(side: 'left' | 'right' | undefined, avoid?: { x: number; y: number } | null): 'left' | 'right' {
  const away = avoid ? sideOf(avoid) : 'centre';
  return away === 'centre' ? side ?? 'left' : away;
}

/** How wide (CSS px) the box and its portrait may be when it moves aside from the hero (sideOf: left or right), so it
 *  stops short of his figure instead of running over his head and back (Blackmarsh's polish round 9: Gus at Ruiz's
 *  table, x 0.76, talked headless under a box and portrait that reached 0.8 of the picture). The picture is `960 *
 *  scale` wide, centred in a viewport `vw` wide; his figure is kept HERO_HALF of the picture each side of his feet,
 *  and the backdrop's 3vw padding is counted. Never under ROOM_MIN of the picture (the words stay readable); null when
 *  the box is centred (he stands mid-picture: it goes up or down instead). */
export const HERO_HALF = 0.07;
export const ROOM_MIN = 0.45;
export function roomBeside(at: { x: number; y: number }, scale: number, vw: number): number | null {
  const side = sideOf(at);
  if (side === 'centre') return null;
  const picW = 960 * scale, off = (vw - picW) / 2, hero = off + at.x * picW, pad = edgePad(scale, vw);
  const room = side === 'left' ? hero - HERO_HALF * picW - pad : vw - hero - HERO_HALF * picW - pad;
  return Math.round(Math.max(ROOM_MIN * picW, room));
}

/** How far (CSS px) a box moved aside keeps from the screen's side: 3vw, or inside the picture when it is pillarboxed
 *  (a 1.5% margin past the picture's edge), so neither the box nor its portrait sits in the black side bar
 *  (Blackmarsh's first-room panel: on an 844x390 phone Shoes's portrait stood in the left bar beside the box). */
export function edgePad(scale: number, vw: number): number {
  const picW = 960 * scale;
  return Math.max(0.03 * vw, (vw - picW) / 2 + 0.015 * picW);
}

function clearOf(at: { x: number; y: number } | null | undefined, pad: number): CSSProperties {
  if (!at) return {};
  const side = sideOf(at);
  return {
    justifyContent: side === 'right' ? 'flex-end' : side === 'left' ? 'flex-start' : 'center',
    // up top while he is in the lower half (his figure rises from his feet); centred on him otherwise
    alignItems: at.y > 0.45 ? 'flex-start' : 'center',
    padding: `6vh ${Math.round(pad)}px`,
    boxSizing: 'border-box',
  };
}

const styles: Record<string, CSSProperties> = {
  backdrop: {
    position: 'fixed',
    top: 0,
    left: 0,
    width: '100vw',
    height: '100vh',
    backgroundColor: 'rgba(0, 0, 0, 0.55)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 50,
  },
  panel: {
    backgroundColor: 'rgba(16, 12, 6, 0.95)',
    border: '1.5px solid rgba(192, 160, 48, 0.6)',
    borderRadius: '8px',
    boxSizing: 'border-box',
    boxShadow: '0 8px 40px rgba(0, 0, 0, 0.7), 0 0 30px rgba(192, 160, 48, 0.12)',
  },
  prompt: {
    fontFamily: '"Georgia", serif',
    color: '#e8cf86',
    lineHeight: 1.5,
    borderBottom: '1px solid rgba(192, 160, 48, 0.3)',
    textShadow: '0 1px 2px #000',
  },
  choices: {
    display: 'flex',
    flexDirection: 'column',
    gap: '4px',
  },
  choiceButton: {
    display: 'flex',
    alignItems: 'baseline',
    gap: '0.5em',
    fontFamily: '"Georgia", serif',
    color: '#f2e8d2',
    backgroundColor: 'transparent',
    borderWidth: 1, borderStyle: 'solid', borderColor: 'transparent',   // not the shorthand: the hover style changes borderColor
    borderRadius: '4px',
    cursor: 'pointer',
    textAlign: 'left' as const,
    lineHeight: 1.4,
    textShadow: '0 1px 2px #000',
    transition: 'color 120ms ease, background-color 120ms ease, border-color 120ms ease',
  },
  choiceHover: {
    color: '#ffd666',
    backgroundColor: 'rgba(192, 160, 48, 0.14)',
    borderColor: 'rgba(224, 186, 72, 0.6)',
  },
  // a choice already asked: a quieter colour (still 4.5:1 on the box), the check in the marker's place
  choiceAsked: {
    color: '#a99f8a',
  },
  choiceMarker: {
    flexShrink: 0,
  },
  moreCue: {
    position: 'absolute', left: '50%', bottom: 2, transform: 'translateX(-50%)', margin: 0, padding: '0 0.6em', lineHeight: 1.1,
    color: '#f0c850', background: 'rgba(16, 12, 6, 0.85)', border: '1px solid rgba(192, 160, 48, 0.5)', borderRadius: 10,
    cursor: 'pointer', textShadow: '0 1px 2px #000', animation: 'ae-dialogue-more 1.4s ease-in-out infinite',
  },
};
