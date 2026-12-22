/**
 * The front end's look (the splash, the menu doors, the lobby and its cards): frosted dark glass over the blurred
 * painting, covers edge to edge, one warm gold pill for the thing to press and quiet glass for everything else.
 * Fraunces for names and titles, Inter for every control. The fonts are local files (the desktop app is offline and its
 * Content-Security-Policy allows only its own fonts): the woff2 files alone, latin only, the weights used.
 */
import fraunces600 from '@fontsource/fraunces/files/fraunces-latin-600-normal.woff2?url';
import fraunces700 from '@fontsource/fraunces/files/fraunces-latin-700-normal.woff2?url';
import inter400 from '@fontsource/inter/files/inter-latin-400-normal.woff2?url';
import inter500 from '@fontsource/inter/files/inter-latin-500-normal.woff2?url';
import inter600 from '@fontsource/inter/files/inter-latin-600-normal.woff2?url';
import inter700 from '@fontsource/inter/files/inter-latin-700-normal.woff2?url';

export const DISPLAY = 'Fraunces, Georgia, "Times New Roman", serif';
export const UI = 'Inter, system-ui, -apple-system, "Segoe UI", sans-serif';
export const INK = '#f6efe1';
export const DIM = '#b7ab97';
export const GOLD = '#f2c86b';
export const STEAM = '#66c0f4';
/** Lantern Glass (Dec 22 2026): the fine gold hairline that frames glass, the title and the doors. */
export const HAIR = 'rgba(242,200,107,0.55)';

/**
 * The cheap path (Lantern Glass): no live backdrop blur where the browser has none, where the page is drawn in
 * software (a weak or missing GPU: SwiftShader, llvmpipe), on a machine with two cores or fewer, or when asked
 * (?lowfx, or localStorage ae.lowfx = 1). Glass then turns into a solid dark tint over the pre-blurred backdrops, and
 * the backdrop's slow drift stops. ?fullfx forces the full look (screenshots in a headless browser).
 */
let lowFxMemo: boolean | null = null;
export function lowFx(): boolean {
  if (lowFxMemo !== null) return lowFxMemo;
  let low = false;
  try {
    const q = new URLSearchParams(window.location.search);
    if (q.has('fullfx')) return (lowFxMemo = false);
    if (q.has('lowfx') || window.localStorage?.getItem('ae.lowfx') === '1') return (lowFxMemo = true);
    const css = typeof CSS !== 'undefined' && CSS.supports;
    if (css && !CSS.supports('backdrop-filter', 'blur(2px)') && !CSS.supports('-webkit-backdrop-filter', 'blur(2px)')) low = true;
    if ((navigator.hardwareConcurrency ?? 8) <= 2) low = true;
    if (!low) {
      const gl = document.createElement('canvas').getContext('webgl') as WebGLRenderingContext | null;
      const info = gl?.getExtension('WEBGL_debug_renderer_info');
      const name = info && gl ? String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL)) : gl ? '' : 'none';
      if (/swiftshader|llvmpipe|software|^none$/i.test(name)) low = true;
      gl?.getExtension('WEBGL_lose_context')?.loseContext();
    }
  } catch { /* keep the full look */ }
  return (lowFxMemo = low);
}

/** No tilt or parallax: a touch screen (a coarse pointer, no hover), or prefers-reduced-motion. */
export function stillPointer(): boolean {
  try {
    return window.matchMedia('(hover: none), (pointer: coarse)').matches || window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  } catch { return true; }
}

/**
 * The 3D tilt toward the cursor (a door or a card): sets --rx and --ry (degrees) on the element as the pointer moves
 * over it, and clears them as it leaves; CSS turns them into rotateX/rotateY with a spring. Writes CSS variables only
 * (no React state, no re-render). Nothing on touch, coarse pointers or reduced motion.
 */
export const tiltHandlers = (maxDeg: number) => ({
  onPointerMove: (e: { pointerType: string; clientX: number; clientY: number; currentTarget: EventTarget }) => {
    if (e.pointerType === 'touch' || stillPointer()) return;
    const el = e.currentTarget as HTMLElement;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) return;
    const x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
    el.style.setProperty('--ry', `${(x * 2 * maxDeg).toFixed(2)}deg`);
    el.style.setProperty('--rx', `${(-y * 2 * maxDeg * 0.6).toFixed(2)}deg`);
    el.style.setProperty('--mx', `${((x + 0.5) * 100).toFixed(1)}%`);
  },
  onPointerLeave: (e: { currentTarget: EventTarget }) => {
    const el = e.currentTarget as HTMLElement;
    el.style.removeProperty('--ry'); el.style.removeProperty('--rx'); el.style.removeProperty('--mx');
  },
});

const face = (family: string, weight: number, url: string) =>
  `@font-face { font-family: '${family}'; font-style: normal; font-display: swap; font-weight: ${weight}; src: url(${url}) format('woff2'); }`;

/** Rendered once by the menu (AdventureLoader). */
export const MENU_CSS = `
${face('Fraunces', 600, fraunces600)}
${face('Fraunces', 700, fraunces700)}
${face('Inter', 400, inter400)}
${face('Inter', 500, inter500)}
${face('Inter', 600, inter600)}
${face('Inter', 700, inter700)}
.ae-ui { font-family: ${UI}; color: ${INK}; -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; }
.ae-display { font-family: ${DISPLAY}; font-weight: 700; letter-spacing: -0.02em; }
.ae-dim { color: ${DIM}; }
.ae-glass { background: rgba(20,15,11,0.56); -webkit-backdrop-filter: blur(18px) saturate(1.4); backdrop-filter: blur(18px) saturate(1.4);
  border: 1px solid rgba(255,240,210,0.14); box-shadow: inset 0 1px 0 rgba(255,255,255,0.08), 0 10px 34px rgba(0,0,0,0.3); }

/* the cheap path (lowFx()): solid tinted glass, no live blur */
[data-lowfx] .ae-glass, [data-lowfx] .ae-pill, [data-lowfx] .ae-card-who { -webkit-backdrop-filter: none !important; backdrop-filter: none !important; background: rgba(20,15,10,0.88); }
@supports not ((backdrop-filter: blur(2px)) or (-webkit-backdrop-filter: blur(2px))) {
  .ae-glass, .ae-pill { background: rgba(20,15,10,0.88); }
}
/* a hidden tab: every animation in the menu waits (the canvases stop their own loops) */
[data-ae-hidden] [data-title-screen] *, [data-ae-hidden] [data-title-screen] *::before, [data-ae-hidden] [data-title-screen] *::after { animation-play-state: paused !important; }

/* the one thing to press: a warm gold pill */
.ae-cta, .ae-ghost, .ae-pill, .ae-round { display: inline-flex; align-items: center; justify-content: center; gap: 0.45em; border-radius: 999px;
  font-family: ${UI}; white-space: nowrap; cursor: pointer; box-sizing: border-box; text-decoration: none; -webkit-font-smoothing: antialiased;
  transition: transform 0.16s ease, filter 0.16s ease, box-shadow 0.2s ease, background-color 0.2s ease, border-color 0.2s ease, opacity 0.2s ease; }
.ae-cta { padding: 0.62em 1.45em; font-size: 1em; font-weight: 700; line-height: 1.15; color: #2a1a05; border: 0;
  background: linear-gradient(180deg, #ffdb8a, #e7a948); box-shadow: 0 0.3em 1.2em rgba(242,200,107,0.33), inset 0 1px 0 rgba(255,255,255,0.55); }
.ae-cta:hover:not(:disabled) { filter: brightness(1.06); transform: translateY(-1px); box-shadow: 0 0.45em 1.7em rgba(242,200,107,0.5), inset 0 1px 0 rgba(255,255,255,0.6); }
.ae-cta:active:not(:disabled) { transform: translateY(0) scale(0.98); }
.ae-cta:focus-visible { outline: 2px solid #fff1c8; outline-offset: 3px; }
.ae-cta:disabled { opacity: 0.45; cursor: default; box-shadow: none; filter: saturate(0.6); }
/* everything else: quiet glass */
.ae-ghost { padding: 0.58em 1.3em; font-size: 0.95em; font-weight: 600; line-height: 1.15; color: ${INK};
  background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.16); }
.ae-ghost:hover:not(:disabled):not([aria-disabled="true"]), .ae-ghost:focus-visible { background: rgba(255,255,255,0.14); border-color: rgba(242,200,107,0.6); outline: none; }
.ae-ghost:disabled { opacity: 0.5; cursor: default; }
.ae-pill { padding: 0.55em 1.15em; font-size: 13px; font-weight: 600; line-height: 1.2; color: ${INK};
  background: rgba(20,15,11,0.46); -webkit-backdrop-filter: blur(16px) saturate(1.4); backdrop-filter: blur(16px) saturate(1.4);
  border: 1px solid rgba(255,240,210,0.16); box-shadow: inset 0 1px 0 rgba(255,255,255,0.08); }
.ae-pill[aria-pressed="true"] { border-color: rgba(242,200,107,0.5); }
.ae-pill:hover, .ae-pill:focus-visible { border-color: rgba(242,200,107,0.75); background: rgba(40,31,20,0.7); outline: none; }
.ae-pill:focus-visible, .ae-ghost:focus-visible, .ae-round:focus-visible { box-shadow: 0 0 0 2px rgba(255,241,200,0.9); }
.ae-round { width: 2.35em; height: 2.35em; padding: 0; flex: none; font-size: 0.95em; font-weight: 700; color: ${DIM};
  background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.1); }
.ae-round:hover:not(:disabled), .ae-round:focus-visible { color: ${INK}; border-color: rgba(242,200,107,0.6); background: rgba(255,255,255,0.14); outline: none; }
.ae-chip { display: inline-flex; align-items: center; gap: 0.3em; font-family: ${UI}; font-size: 0.78em; font-weight: 600; line-height: 1.5; padding: 0.1em 0.65em;
  border-radius: 999px; background: rgba(255,255,255,0.13); color: ${INK}; white-space: nowrap; flex: none; }
.ae-chip[data-have] { background: rgba(155,227,122,0.2); color: #cdf3b8; }

/* a player's colour, as an avatar */
.ae-av { display: grid; place-items: center; border-radius: 50%; color: #1a1208; font-family: ${UI}; font-weight: 700; flex: none; }

/* a toast over the lobby */
@keyframes ae-toast-in { from { opacity: 0; transform: translate(-50%, 10px); } to { opacity: 1; transform: translate(-50%, 0); } }
.ae-toast { position: fixed; left: 50%; bottom: max(24px, 4vh); transform: translateX(-50%); z-index: 45; max-width: min(620px, calc(100vw - 32px)); box-sizing: border-box;
  display: flex; align-items: center; gap: 12px; padding: 12px 14px 12px 20px; border-radius: 18px; font-family: ${UI}; font-size: 14px; line-height: 1.45; color: ${INK};
  animation: ae-toast-in 0.25s ease-out both; }
.ae-toast[data-tone="error"] { border-color: rgba(255,140,110,0.55); }
@media (prefers-reduced-motion: reduce) {
  .ae-cta, .ae-ghost, .ae-pill, .ae-round { transition: none; }
  .ae-cta:hover:not(:disabled) { transform: none; }
  .ae-toast { animation: none; }
}
`;
