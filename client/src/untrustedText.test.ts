import { describe, expect, it } from 'vitest';
import { cleanPackage, cleanPackageText, PACKAGE_TEXT } from './untrustedText';

describe('a stranger’s words', () => {
  it('lose bidi overrides, zero-width, control and format characters, keeping newlines, tabs and emoji', () => {
    expect(cleanPackageText('\u202Egnp.exe\u200B\u2066x\u2069\u0007\u00AD\n\tok\u2028')).toBe('gnp.exex\n\tok');
    expect(cleanPackageText('👨\u200D👩')).toBe('👨\u200D👩');
    expect(cleanPackageText('q\u0301\u0301\u0301\u0301\u0301\u0301')).toBe('q\u0301\u0301\u0301');
    expect(cleanPackageText('a\uD800b')).toBe('ab');
  });
  it('keep markup as plain characters (it is only ever shown as text)', () => {
    for (const t of ['<img src=x onerror=alert(1)>', '<script>alert(1)</script>', 'javascript:alert(1)', '"><svg onload=alert(1)>', "{{constructor.constructor('alert(1)')()}}"])
      expect(cleanPackageText(t)).toBe(t);
  });
  it('are cut to length, a megabyte title to the card’s', () => {
    const s = cleanPackage({ metadata: { title: 'T'.repeat(1_000_000), tagline: 'g'.repeat(5000) }, views: [{ id: 'v', name: 'n'.repeat(10_000) }] });
    expect(Array.from(s.metadata.title).length).toBe(PACKAGE_TEXT.title);
    expect(Array.from(s.metadata.tagline).length).toBe(PACKAGE_TEXT.tagline);
    expect(Array.from(s.views[0].name).length).toBe(PACKAGE_TEXT.any);
  });
  it('clean keys the same way (ids still match) and drop __proto__', () => {
    const s = cleanPackage(JSON.parse('{"metadata":{"title":"t"},"items":{"ke\u200By":1},"ref":"ke\u200By","o":{"__proto__":{"polluted":1}}}'));
    expect(Object.keys(s.items)).toEqual(['key']);
    expect(s.ref).toBe('key');
    expect(Object.keys(s.o)).toEqual([]);
    expect(({} as Record<string, unknown>).polluted).toBeUndefined();
  });
  it('survive a very deep file', () => {
    let deep: unknown = 'x\u202E';
    for (let i = 0; i < 100_000; i++) deep = [deep];
    expect(() => cleanPackage({ metadata: { title: 't' }, deep })).not.toThrow();
  });
});
