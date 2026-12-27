import { useEffect, useState, type CSSProperties, type MouseEvent } from 'react';
import { marked } from 'marked';
import { preloadUiSounds, playUiSound } from '../uiSound';
import { DISPLAY, MENU_CSS, UI } from './menuStyle';
import { publicUrl } from '../publicUrl';

/**
 * The creator guides, read in the app (?docs=<id>): the Markdown files in the repository, served by Vite through
 * the symlinks in client/public/guide/, rendered with marked. Links to the other guides open here; images under
 * docs/images resolve to /guide/images. The agent guide (.claude/skills/adventure-builder/SKILL.md) and the tools index
 * (tools/README.md) are here too, so a person can read what their agent reads; an agent can fetch the raw files at
 * /guide/AGENT_GUIDE.md and /guide/TOOLS.md. Under 760 px the side list becomes a top bar: ‹ Menu and a guide picker.
 */
export const GUIDES = [
  { id: 'builder', file: 'ADVENTURE_BUILDER.md', title: "Builder's guide", blurb: 'Make an adventure from scratch, step by step' },
  { id: 'schema', file: 'ADVENTURE_SCHEMA.md', title: 'Adventure reference', blurb: 'Every field of adventure.json' },
  { id: 'art', file: 'ART_GUIDE.md', title: 'Art guide', blurb: 'Painted rooms, pixel-art sprites, the prompts that work' },
  { id: 'hotspots', file: 'HOTSPOT_POSITIONING_GUIDE.md', title: 'Placing hotspots', blurb: 'From painting pixels to clickable boxes' },
  { id: 'agent', file: 'AGENT_GUIDE.md', title: 'Agent guide', blurb: 'What an AI agent follows to build a whole adventure' },
  { id: 'tools', file: 'TOOLS.md', title: 'Tools', blurb: 'The validator, soft-lock search and every build tool' },
] as const;

/** The menu, without its splash (the reader is opened from the menu, so the splash has been seen). */
const MENU_URL = '/?menu';

const SERIF = '"Georgia", "Times New Roman", serif';
const styles: Record<string, CSSProperties> = {
  page: { minHeight: '100vh', background: `linear-gradient(rgba(11,10,8,0.95), rgba(11,10,8,0.95)), #0b0a08 url(${publicUrl('/menu/build.webp')}) center / cover fixed`, color: '#e2d8bf', fontFamily: SERIF, display: 'flex' },
  nav: { width: '260px', flexShrink: 0, padding: '28px 20px', borderRight: '1px solid rgba(242,200,107,0.28)', background: 'rgba(14,12,9,0.72)', fontFamily: UI, position: 'sticky', top: 0, height: '100vh', boxSizing: 'border-box', overflowY: 'auto' },
  brand: { fontFamily: DISPLAY, fontWeight: 700, fontSize: '20px', letterSpacing: '-0.01em', color: '#f6efe1', textDecoration: 'none', display: 'block', marginBottom: '14px' },
  link: { display: 'block', padding: '8px 10px', borderRadius: '4px', color: '#b8a878', textDecoration: 'none', marginBottom: '4px' },
  linkOn: { background: 'rgba(242,200,107,0.12)', color: '#f2c86b', boxShadow: 'inset 0 0 0 1px rgba(242,200,107,0.35)', borderRadius: '10px' },
  blurb: { display: 'block', fontSize: '12px', color: '#7a6c4c', marginTop: '2px' },
  tocHead: { fontSize: '10px', letterSpacing: '2px', textTransform: 'uppercase', color: '#9a8c6c', margin: '18px 0 6px 10px' },
  toc: { display: 'block', padding: '3px 10px', color: '#a8986c', textDecoration: 'none', fontSize: '13px', lineHeight: 1.35 },
  main: { flex: 1, minWidth: 0, padding: '32px clamp(16px, 5vw, 64px) 80px', maxWidth: '920px', margin: '0 auto', boxSizing: 'border-box', lineHeight: 1.65, fontSize: '16px', background: 'rgba(14,12,9,0.6)', borderLeft: '1px solid rgba(217,181,74,0.16)', borderRight: '1px solid rgba(217,181,74,0.16)', minHeight: '100vh' },
  // phones: a slim sticky bar instead of the side list
  bar: { position: 'sticky', top: 0, zIndex: 2, display: 'none', alignItems: 'center', gap: '12px', padding: '10px 16px', background: 'rgba(11,10,8,0.96)', borderBottom: '1px solid #2a241a' },
  barMenu: { fontFamily: 'ui-monospace, Menlo, monospace', fontSize: '12px', letterSpacing: '2px', textTransform: 'uppercase', color: '#f0d27a', textDecoration: 'none', border: '1px solid rgba(217,181,74,0.5)', borderRadius: '3px', padding: '7px 10px', whiteSpace: 'nowrap' },
  barSelect: { flex: 1, minWidth: 0, fontFamily: SERIF, fontSize: '16px', color: '#f0d27a', background: '#17140e', border: '1px solid #3a3122', borderRadius: '4px', padding: '7px 8px' },
};

const CSS = `
[data-docs] h1, [data-docs] h2, [data-docs] h3 { color: #f2c86b; line-height: 1.25; scroll-margin-top: 64px; font-family: ${DISPLAY}; font-weight: 600; }
[data-docs-toc] a:hover { color: #f0d27a; }
[data-docs] h1 { font-size: 38px; letter-spacing: -0.015em; color: #f6efe1; }
[data-docs] h2 { font-size: 26px; letter-spacing: -0.01em; margin-top: 2em; border-bottom: 1px solid rgba(242,200,107,0.35); padding-bottom: 6px; }
[data-docs] a { color: #d9b54a; text-decoration: none; } [data-docs] a:hover { text-decoration: underline; }
[data-docs] code { font-family: ui-monospace, Menlo, monospace; font-size: 0.88em; background: #17140e; padding: 1px 5px; border-radius: 3px; color: #e8d9a8; }
[data-docs] pre { background: #14110c; border: 1px solid #2a241a; border-radius: 6px; padding: 14px; overflow-x: auto; }
[data-docs] pre code { background: none; padding: 0; }
[data-docs] table { border-collapse: collapse; display: block; overflow-x: auto; margin: 1em 0; }
[data-docs] th, [data-docs] td { border: 1px solid #2a241a; padding: 6px 10px; text-align: left; vertical-align: top; }
[data-docs] th { background: #17140e; color: #f0d27a; }
[data-docs] blockquote { border-left: 3px solid #d9b54a; margin: 1em 0; padding: 2px 16px; color: #cfc3a6; background: #120f0a; }
[data-docs] img { max-width: 100%; height: auto; border-radius: 4px; }
@media (max-width: 760px) { [data-docs-nav] { display: none; } [data-docs-page] { flex-direction: column; } [data-docs-bar] { display: flex !important; } [data-docs-main] { padding-top: 16px !important; } }
`;

/** A heading's anchor, GitHub's way ("Quick Start — Your First Adventure" -> "quick-start--your-first-adventure"), so links
 *  written for the repository (and ?docs=builder#…) land on the same heading here. */
export function slug(text: string): string {
  return text.toLowerCase().trim().replace(/<[^>]+>/g, '').replace(/&[a-z]+;|&#\d+;/g, '').replace(/[^\p{L}\p{N}\s_-]/gu, '').replace(/\s/g, '-');
}

interface TocEntry { id: string; text: string; level: number }

/** Give every h1-h4 an id (repeats get -1, -2 as on GitHub, which anchors h4 too) and list the h2/h3 for "On this page". */
export function anchorHeadings(html: string): { html: string; toc: TocEntry[] } {
  const seen = new Map<string, number>();
  const toc: TocEntry[] = [];
  const out = html.replace(/<h([1-4])>([\s\S]*?)<\/h\1>/g, (_m, lv: string, inner: string) => {
    const text = inner.replace(/<[^>]+>/g, '').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'");
    const base = slug(text);
    const n = seen.get(base) ?? 0;
    seen.set(base, n + 1);
    const id = n ? `${base}-${n}` : base;
    if (lv === '2' || lv === '3') toc.push({ id, text, level: Number(lv) });
    return `<h${lv} id="${id}">${inner}</h${lv}>`;
  });
  return { html: out, toc };
}

export function DocsViewer({ docId }: { docId: string }) {
  const guide = GUIDES.find((g) => g.id === docId) ?? GUIDES[0];
  const [html, setHtml] = useState('');
  const [toc, setToc] = useState<TocEntry[]>([]);
  const [error, setError] = useState(false);

  useEffect(() => {
    let live = true;
    setError(false);
    fetch(publicUrl(`/guide/${guide.file}`))
      .then((r) => (r.ok ? r.text() : Promise.reject(new Error(String(r.status)))))
      .then((md) => {
        const parsed = anchorHeadings((marked.parse(md, { async: false }) as string)
          .replace(/(src|href)="(?:\.\/)?(?:docs\/)?images\//g, `$1="${publicUrl('/guide/images/')}`));
        if (live) { setHtml(parsed.html); setToc(parsed.toc); document.title = `${guide.title} · Adventure Engine`; }
      })
      .catch(() => live && setError(true));
    return () => { live = false; };
  }, [guide]);

  // ?docs=agent#fast-path: once the guide is drawn, open at that heading (else at the top)
  useEffect(() => {
    if (!html) return;
    const id = decodeURIComponent(window.location.hash.slice(1));
    const el = id ? document.getElementById(id) : null;
    if (el) el.scrollIntoView(); else window.scrollTo(0, 0);
  }, [html]);

  useEffect(() => { preloadUiSounds(); }, []);
  // the menu's click sound (uiSound.ts): choosing a guide in the reader sounds like every other menu click
  const go = (id: string, hash = '') => { playUiSound('select'); window.history.pushState(null, '', `?docs=${id}${hash}`); window.dispatchEvent(new PopStateEvent('popstate')); };
  // Links between the guides stay in the reader; everything else behaves as a normal link.
  const onClick = (e: MouseEvent<HTMLDivElement>) => {
    const a = (e.target as HTMLElement).closest('a');
    const href = a?.getAttribute('href');
    if (!href) return;
    const [file, hash] = href.split('#');
    if (!file && hash) {   // a link to a heading on this page: keep the ?docs= address, mark the heading
      e.preventDefault();
      window.history.replaceState(null, '', `?docs=${guide.id}#${hash}`);
      document.getElementById(decodeURIComponent(hash))?.scrollIntoView();
      return;
    }
    const target = GUIDES.find((g) => file.endsWith(g.file));
    if (target) { e.preventDefault(); go(target.id, hash ? `#${hash}` : ''); }
  };

  return (
    <div data-docs-page style={styles.page}>
      <style>{MENU_CSS + CSS}</style>
      <div data-docs-bar style={styles.bar}>
        <a data-docs-menu href={MENU_URL} style={styles.barMenu}>‹ Menu</a>
        <select data-docs-select aria-label="Choose a guide" value={guide.id} style={styles.barSelect} onChange={(e) => go(e.target.value)}>
          {GUIDES.map((g) => <option key={g.id} value={g.id}>{g.title}</option>)}
        </select>
      </div>
      <nav data-docs-nav style={styles.nav}>
        <a href={MENU_URL} style={styles.brand}>Adventure Engine</a>
        <a data-docs-back href={MENU_URL} style={{ ...styles.barMenu, display: 'inline-block', marginBottom: '22px' }}>‹ Menu</a>
        {GUIDES.map((g) => (
          <a key={g.id} href={`?docs=${g.id}`} onClick={(e) => { if (e.button === 0 && !e.metaKey && !e.ctrlKey && !e.shiftKey) { e.preventDefault(); go(g.id); } }} style={{ ...styles.link, ...(g.id === guide.id ? styles.linkOn : {}) }}>
            {g.title}<span style={styles.blurb}>{g.blurb}</span>
          </a>
        ))}
        <a href={publicUrl('/editor.html')} style={{ ...styles.link, marginTop: '18px' }}>Visual editor<span style={styles.blurb}>Place hotspots and floors on your paintings</span></a>
        {toc.length > 0 && (
          <div data-docs-toc>
            <div style={styles.tocHead}>On this page</div>
            {toc.filter((t) => t.level === 2 || !toc.some((u) => u.level === 2)).map((t) => (
              <a key={t.id} href={`?docs=${guide.id}#${t.id}`} data-toc={t.id}
                onClick={(e) => { if (e.button === 0 && !e.metaKey && !e.ctrlKey) { e.preventDefault(); window.history.replaceState(null, '', `?docs=${guide.id}#${t.id}`); document.getElementById(t.id)?.scrollIntoView(); } }}
                style={{ ...styles.toc, paddingLeft: t.level === 3 ? 22 : 10, fontSize: t.level === 3 ? '12px' : '13px' }}>{t.text}</a>
            ))}
          </div>
        )}
      </nav>
      <main data-docs-main style={styles.main}>
        {error ? <p>This guide could not be loaded.</p> : <div data-docs onClick={onClick} dangerouslySetInnerHTML={{ __html: html }} />}
      </main>
    </div>
  );
}
