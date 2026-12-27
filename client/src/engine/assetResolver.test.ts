import { describe, expect, it } from 'vitest';
import { cssSafePath, resolveAsset } from './assetResolver';

// A builder's path is hostile (docs/STEAM.md → Untrusted builders): it must not close a CSS url(…) or lead with a scheme.
describe('resolveAsset with a hostile path', () => {
  it('can’t close a url() or a quoted attribute', () => {
    const u = resolveAsset('ws-1', 'x"), url(https://elsewhere.example/t.png');
    expect(u).not.toMatch(/["'()\s\\]/);
    expect(u.startsWith('/adventures/ws-1/')).toBe(true);
    expect(resolveAsset('ws-1', "a'b\\c\nd e\u3000f")).toBe('/adventures/ws-1/a%27b%5Cc%0Ad%20e%E3%80%80f');
  });
  it('never lets a scheme lead', () => {
    for (const p of ['javascript:alert(1)', 'data:text/html,<b>', '//elsewhere.example/x', 'https://elsewhere.example/x'])
      expect(resolveAsset('ws-1', p).startsWith('/adventures/ws-1/')).toBe(true);
  });
  it('leaves an ordinary path alone', () => {
    expect(cssSafePath('sprites/hero_walk-2.png')).toBe('sprites/hero_walk-2.png');
  });
});
