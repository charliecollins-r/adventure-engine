import { describe, expect, it } from 'vitest';
import { basePath, publicUrl } from './publicUrl';

describe('publicUrl', () => {
  it('leaves root-relative paths alone at the root', () => {
    expect(publicUrl('/menu/splash.webp', '/')).toBe('/menu/splash.webp');
    expect(basePath('/')).toBe('');
  });
  it('prefixes the sub-path once', () => {
    expect(publicUrl('/adventures/manifest.json', '/adventure-engine/')).toBe('/adventure-engine/adventures/manifest.json');
    expect(publicUrl('/adventure-engine/menu/a.webp', '/adventure-engine/')).toBe('/adventure-engine/menu/a.webp');
  });
  it('never touches relative, protocol-relative or absolute URLs', () => {
    for (const p of ['sprites/a.png', 'blob:http://x/1', 'https://example.com/a', '//cdn/a', 'app://game/a'])
      expect(publicUrl(p, '/adventure-engine/')).toBe(p);
  });
  it('uses the build base by default (the root in tests)', () => {
    expect(publicUrl('/menu/sfx/begin.mp3')).toBe('/menu/sfx/begin.mp3');
  });
});
