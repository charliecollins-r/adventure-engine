import { useEffect, useState, type CSSProperties, type MouseEvent } from 'react';
import { marked } from 'marked';

/**
 * The creator guides, read in the app (?docs=<id>): the Markdown files in the repository, served by Vite through
 * the symlinks in client/public/guide/, rendered with marked. Links to the other guides open here; images under
 * docs/images resolve to /guide/images.
 */
export const GUIDES = [
  { id: 'builder', file: 'ADVENTURE_BUILDER.md', title: "Builder's guide", blurb: 'Make an adventure from scratch, step by step' },
  { id: 'schema', file: 'SCENARIO_SCHEMA.md', title: 'Scenario reference', blurb: 'Every field of scenario.json' },
  { id: 'art', file: 'ART_GUIDE.md', title: 'Art guide', blurb: 'Painted rooms, pixel-art sprites, the prompts that work' },
  { id: 'hotspots', file: 'HOTSPOT_POSITIONING_GUIDE.md', title: 'Placing hotspots', blurb: 'From painting pixels to clickable boxes' },
] as const;

const SERIF = '"Georgia", "Times New Roman", serif';
const styles: Record<string, CSSProperties> = {
  page: { minHeight: '100vh', background: '#0b0a08', color: '#e2d8bf', fontFamily: SERIF, display: 'flex' },
  nav: { width: '260px', flexShrink: 0, padding: '28px 20px', borderRight: '1px solid #2a241a', position: 'sticky', top: 0, height: '100vh', boxSizing: 'border-box', overflowY: 'auto' },
  brand: { fontSize: '13px', letterSpacing: '4px', textTransform: 'uppercase', color: '#d9b54a', textDecoration: 'none', display: 'block', marginBottom: '28px' },
  link: { display: 'block', padding: '8px 10px', borderRadius: '4px', color: '#b8a878', textDecoration: 'none', marginBottom: '4px' },
  linkOn: { background: '#1d1810', color: '#f0d27a' },
  blurb: { display: 'block', fontSize: '12px', color: '#7a6c4c', marginTop: '2px' },
  main: { flex: 1, minWidth: 0, padding: '32px clamp(16px, 5vw, 64px) 80px', maxWidth: '920px', lineHeight: 1.65, fontSize: '16px' },
};

const CSS = `
[data-docs] h1, [data-docs] h2, [data-docs] h3 { color: #f0d27a; line-height: 1.25; }
[data-docs] h1 { font-size: 34px; } [data-docs] h2 { font-size: 24px; margin-top: 2em; border-bottom: 1px solid #2a241a; padding-bottom: 6px; }
[data-docs] a { color: #d9b54a; }
[data-docs] code { font-family: ui-monospace, Menlo, monospace; font-size: 0.88em; background: #17140e; padding: 1px 5px; border-radius: 3px; color: #e8d9a8; }
[data-docs] pre { background: #14110c; border: 1px solid #2a241a; border-radius: 6px; padding: 14px; overflow-x: auto; }
[data-docs] pre code { background: none; padding: 0; }
[data-docs] table { border-collapse: collapse; display: block; overflow-x: auto; margin: 1em 0; }
[data-docs] th, [data-docs] td { border: 1px solid #2a241a; padding: 6px 10px; text-align: left; vertical-align: top; }
[data-docs] th { background: #17140e; color: #f0d27a; }
[data-docs] blockquote { border-left: 3px solid #d9b54a; margin: 1em 0; padding: 2px 16px; color: #cfc3a6; background: #120f0a; }
[data-docs] img { max-width: 100%; height: auto; border-radius: 4px; }
@media (max-width: 760px) { [data-docs-nav] { display: none; } }
`;

export function DocsViewer({ docId }: { docId: string }) {
  const guide = GUIDES.find((g) => g.id === docId) ?? GUIDES[0];
  const [html, setHtml] = useState('');
  const [error, setError] = useState(false);

  useEffect(() => {
    let live = true;
    setError(false);
    fetch(`/guide/${guide.file}`)
      .then((r) => (r.ok ? r.text() : Promise.reject(new Error(String(r.status)))))
      .then((md) => {
        const out = (marked.parse(md, { async: false }) as string)
          .replace(/(src|href)="(?:\.\/)?(?:docs\/)?images\//g, '$1="/guide/images/');
        if (live) { setHtml(out); document.title = `${guide.title} · Adventure Engine`; window.scrollTo(0, 0); }
      })
      .catch(() => live && setError(true));
    return () => { live = false; };
  }, [guide]);

  // Links between the guides stay in the reader; everything else behaves as a normal link.
  const onClick = (e: MouseEvent<HTMLDivElement>) => {
    const a = (e.target as HTMLElement).closest('a');
    const href = a?.getAttribute('href');
    if (!href) return;
    const target = GUIDES.find((g) => href.split('#')[0].endsWith(g.file));
    if (target) { e.preventDefault(); window.history.pushState(null, '', `?docs=${target.id}`); window.dispatchEvent(new PopStateEvent('popstate')); }
  };

  return (
    <div style={styles.page}>
      <style>{CSS}</style>
      <nav data-docs-nav style={styles.nav}>
        <a href="/" style={styles.brand}>Adventure Engine</a>
        {GUIDES.map((g) => (
          <a key={g.id} href={`?docs=${g.id}`} style={{ ...styles.link, ...(g.id === guide.id ? styles.linkOn : {}) }}>
            {g.title}<span style={styles.blurb}>{g.blurb}</span>
          </a>
        ))}
        <a href="/editor.html" style={{ ...styles.link, marginTop: '18px' }}>Visual editor<span style={styles.blurb}>Place hotspots and floors on your paintings</span></a>
      </nav>
      <main style={styles.main}>
        {error ? <p>This guide could not be loaded.</p> : <div data-docs onClick={onClick} dangerouslySetInnerHTML={{ __html: html }} />}
      </main>
    </div>
  );
}
