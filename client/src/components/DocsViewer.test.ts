import { describe, expect, it } from 'vitest';
import { anchorHeadings, slug } from './DocsViewer';

describe('guide reader anchors', () => {
  it('slugs headings as GitHub does', () => {
    expect(slug('Fast path: a playable one-room adventure in minutes')).toBe('fast-path-a-playable-one-room-adventure-in-minutes');
    expect(slug('Quick Start — Your First Adventure')).toBe('quick-start--your-first-adventure');
    expect(slug('`setting.passwords`')).toBe('settingpasswords');
  });
  it('gives headings ids, repeats numbered, and lists h2/h3', () => {
    const { html, toc } = anchorHeadings('<h1>Guide</h1><h2>Steps</h2><h3>A <code>x</code></h3><h2>Steps</h2>');
    expect(html).toContain('<h2 id="steps">Steps</h2>');
    expect(html).toContain('<h2 id="steps-1">Steps</h2>');
    expect(toc.map((t) => [t.id, t.level])).toEqual([['steps', 2], ['a-x', 3], ['steps-1', 2]]);
  });
  it('anchors h4 for links (as GitHub does) but leaves it out of "On this page"', () => {
    const { html, toc } = anchorHeadings('<h3>Checklist</h3><h4>At a glance: the classes</h4>');
    expect(html).toContain('<h4 id="at-a-glance-the-classes">At a glance: the classes</h4>');
    expect(toc.map((t) => t.id)).toEqual(['checklist']);
  });
});
