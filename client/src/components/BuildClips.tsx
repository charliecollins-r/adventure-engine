import { useEffect, useRef, useState, type CSSProperties, type RefObject } from 'react';

/**
 * The Build page's clips: each building block filmed live in one of the showcases (tools/make-build-clips.mjs writes
 * client/public/menu/clips/ and its index.json), so a builder sees what an effect does before reading its JSON. The
 * capability map (BuildMatrix.tsx) shows one on hover of a chip or a block; the "See it in action" tab shows them all.
 * Muted, looped, lazy: a poster first, the video only when it is on screen or hovered; under reduced motion the poster
 * alone.
 */
export type Clip = {
  key: string; keys: string[]; title: string; what: string;
  scenario: string; showcase: string; room: string;
  webm: string; mp4: string; poster: string;
};

let loading: Promise<Clip[]> | null = null;
/** The clips' index, fetched once per page. Empty until it arrives, and if it can't (the clips are optional). */
export function useClips(): Clip[] {
  const [clips, setClips] = useState<Clip[]>([]);
  useEffect(() => {
    let live = true;
    loading ??= fetch('/menu/clips/index.json').then((r) => (r.ok ? r.json() : [])).catch(() => []);
    loading.then((c) => { if (live && Array.isArray(c)) setClips(c); });
    return () => { live = false; };
  }, []);
  return clips;
}

/** The first clip that shows one of these keys (an effect, a condition, a JSON field), in the keys' order. */
export function clipFor(clips: Clip[], keys: string[]): Clip | undefined {
  for (const k of keys) { const c = clips.find((x) => x.keys.includes(k)); if (c) return c; }
  return undefined;
}

const reducedMotion = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

/** One clip: its poster, playing while `play` is true (never under reduced motion). */
export function ClipVideo({ clip, play, style }: { clip: Clip; play: boolean; style?: CSSProperties }) {
  const ref = useRef<HTMLVideoElement>(null);
  const still = reducedMotion();
  useEffect(() => {
    const v = ref.current; if (!v) return;
    if (play) { v.play().catch(() => { /* autoplay refused: the poster stays */ }); } else v.pause();
  }, [play, clip.key]);
  const box: CSSProperties = { display: 'block', width: '100%', aspectRatio: '16 / 9', objectFit: 'cover', background: '#0a0907', borderRadius: '4px', ...style };
  if (still) return <img data-clip-poster={clip.key} src={clip.poster} alt={`${clip.title}, in ${clip.showcase}`} style={box} />;
  return (
    <video ref={ref} data-clip={clip.key} key={clip.key} muted loop playsInline preload="none" poster={clip.poster} aria-label={`${clip.title}, in ${clip.showcase}`} style={box}>
      <source src={clip.webm} type="video/webm" />
      <source src={clip.mp4} type="video/mp4" />
    </video>
  );
}

/** Plays while at least half of it is on screen, so a page of tiles only runs what you can see. */
function useOnScreen<T extends Element>(): [RefObject<T | null>, boolean] {
  const ref = useRef<T>(null);
  const [on, setOn] = useState(false);
  useEffect(() => {
    const el = ref.current; if (!el || typeof IntersectionObserver === 'undefined') { setOn(true); return; }
    const io = new IntersectionObserver(([e]) => setOn(e.isIntersecting), { threshold: 0.5 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return [ref, on];
}

function Tile({ clip }: { clip: Clip }) {
  const [ref, on] = useOnScreen<HTMLDivElement>();
  return (
    <div ref={ref} data-clip-tile={clip.key} data-clip-effect={clip.keys[0]} style={s.tile}>
      <ClipVideo clip={clip} play={on} />
      <div style={s.cap}>
        <div style={s.head}><span style={s.title}>{clip.title}</span><code style={s.code}>{clip.keys[0]}</code></div>
        <div style={s.what}>{clip.what}</div>
        <div style={s.where}>{clip.showcase} · {clip.room}</div>
      </div>
    </div>
  );
}

/** The "See it in action" tab: every clip as a tile, each one naming its effect, its game and its room. */
export function SeeItInAction() {
  const clips = useClips();
  return (
    <div data-see-it style={s.outer}>
      <div style={s.intro}>
        <span style={s.kicker}>See it in action</span>
        <span style={s.lead}>Each building block, filmed in one of the three games. Everything you see is a line or two of scenario.json.</span>
      </div>
      {clips.length === 0
        ? <div style={s.lead}>The clips are on their way: they are made by tools/make-build-clips.mjs.</div>
        : <div data-clip-grid style={s.grid}>{clips.map((c) => <Tile key={c.key} clip={c} />)}</div>}
    </div>
  );
}

const MONO = 'ui-monospace, Menlo, monospace';
const s: Record<string, CSSProperties> = {
  outer: { display: 'flex', flexDirection: 'column', gap: '14px', padding: '4px 2px 10px' },
  intro: { display: 'flex', alignItems: 'baseline', gap: '14px', flexWrap: 'wrap' },
  kicker: { fontSize: '24px', color: '#f0d27a', letterSpacing: '0.5px' },
  lead: { fontSize: '15px', color: '#e2d6b8' },
  grid: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(250px, 1fr))', gap: '14px' },
  tile: { display: 'flex', flexDirection: 'column', gap: '8px', padding: '8px', background: 'rgba(10,8,5,0.78)', border: '1px solid rgba(201,165,90,0.45)', borderRadius: '6px' },
  cap: { display: 'flex', flexDirection: 'column', gap: '4px', padding: '0 2px 2px' },
  head: { display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', gap: '8px', flexWrap: 'wrap' },
  title: { fontSize: '16px', color: '#f4e6c0' },
  code: { fontFamily: MONO, fontSize: '11.5px', color: '#f0e2b8', background: 'rgba(0,0,0,0.5)', border: '1px solid rgba(201,165,90,0.4)', borderRadius: '4px', padding: '1px 6px' },
  what: { fontSize: '13.5px', color: '#d8cba8', lineHeight: 1.4 },
  where: { fontFamily: MONO, fontSize: '11px', letterSpacing: '1px', color: '#9a8a68', textTransform: 'uppercase' },
};
