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
.ae-glass { background: rgba(22,17,12,0.58); -webkit-backdrop-filter: blur(18px) saturate(1.3); backdrop-filter: blur(18px) saturate(1.3);
  border: 1px solid rgba(255,240,210,0.12); box-shadow: inset 0 1px 0 rgba(255,255,255,0.06), 0 8px 30px rgba(0,0,0,0.25); }

/* the one thing to press: a warm gold pill */
.ae-cta, .ae-ghost, .ae-pill, .ae-round { display: inline-flex; align-items: center; justify-content: center; gap: 0.45em; border-radius: 999px;
  font-family: ${UI}; white-space: nowrap; cursor: pointer; box-sizing: border-box; text-decoration: none; -webkit-font-smoothing: antialiased;
  transition: transform 0.16s ease, filter 0.16s ease, box-shadow 0.2s ease, background-color 0.2s ease, border-color 0.2s ease, opacity 0.2s ease; }
.ae-cta { padding: 0.62em 1.45em; font-size: 1em; font-weight: 700; line-height: 1.15; color: #2a1a05; border: 0;
  background: linear-gradient(180deg, #ffdb8a, #e7a948); box-shadow: 0 0.3em 1.2em rgba(242,200,107,0.33), inset 0 1px 0 rgba(255,255,255,0.55); }
.ae-cta:hover:not(:disabled) { filter: brightness(1.06); transform: translateY(-1px); box-shadow: 0 0.45em 1.7em rgba(242,200,107,0.5), inset 0 1px 0 rgba(255,255,255,0.6); }
.ae-cta:focus-visible { outline: 2px solid #fff1c8; outline-offset: 3px; }
.ae-cta:disabled { opacity: 0.45; cursor: default; box-shadow: none; filter: saturate(0.6); }
/* everything else: quiet glass */
.ae-ghost { padding: 0.58em 1.3em; font-size: 0.95em; font-weight: 600; line-height: 1.15; color: ${INK};
  background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.16); }
.ae-ghost:hover:not(:disabled):not([aria-disabled="true"]), .ae-ghost:focus-visible { background: rgba(255,255,255,0.14); border-color: rgba(242,200,107,0.6); outline: none; }
.ae-ghost:disabled { opacity: 0.5; cursor: default; }
.ae-pill { padding: 0.5em 1.05em; font-size: 13px; font-weight: 600; line-height: 1.2; color: ${INK};
  background: rgba(22,17,12,0.58); -webkit-backdrop-filter: blur(14px) saturate(1.3); backdrop-filter: blur(14px) saturate(1.3);
  border: 1px solid rgba(255,240,210,0.14); box-shadow: inset 0 1px 0 rgba(255,255,255,0.06); }
.ae-pill:hover, .ae-pill:focus-visible { border-color: rgba(242,200,107,0.65); background: rgba(40,31,20,0.7); outline: none; }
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
