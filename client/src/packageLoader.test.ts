import { describe, it, expect, afterEach } from 'vitest';
import { zipSync, strToU8 } from 'fflate';
import { openAdventureFile, PackageError } from './packageLoader';
import { resolveAsset, unloadPackage, hasPackage, normalizeAssetPath } from './engine/assetResolver';

const adventureJson = (id = 'pkg-test') => JSON.stringify({ metadata: { id, title: 'T' }, views: [{ id: 'room', background_file: 'backgrounds/room.webp' }] });
const zipFile = (entries: Record<string, string>, name = 'adv.zip') =>
  new File([zipSync(Object.fromEntries(Object.entries(entries).map(([k, v]) => [k, strToU8(v)])))], name, { type: 'application/zip' });

afterEach(() => unloadPackage());

describe('adventure packages', () => {
  it('serves every file of a zip from blob: URLs, adventure.json at the root', async () => {
    const { adventure, files } = await openAdventureFile(zipFile({ 'adventure.json': adventureJson(), 'backgrounds/room.webp': 'img' }));
    expect(adventure.metadata.id).toBe('pkg-test');
    expect(files).toBe(2);
    expect(resolveAsset('pkg-test', 'backgrounds/room.webp')).toMatch(/^blob:/);
    expect(resolveAsset('pkg-test', './backgrounds/room.webp')).toMatch(/^blob:/);
    expect(resolveAsset('pkg-test', 'sprites/none.png')).toBe('/__package-missing/sprites/none.png');
    expect(resolveAsset('other', 'a.png')).toBe('/adventures/other/a.png');
  });

  it('finds adventure.json inside one top folder', async () => {
    await openAdventureFile(zipFile({ 'my-adv/adventure.json': adventureJson('top'), 'my-adv/audio/a.mp3': 'x', '__MACOSX/my-adv/._a.mp3': 'junk' }));
    expect(hasPackage('top')).toBe(true);
    expect(resolveAsset('top', 'audio/a.mp3')).toMatch(/^blob:/);
  });

  it('refuses a zip without adventure.json, or with broken JSON', async () => {
    await expect(openAdventureFile(zipFile({ 'readme.md': 'hi' }))).rejects.toThrow(/no adventure\.json/);
    await expect(openAdventureFile(zipFile({ 'adventure.json': '{ nope' }))).rejects.toBeInstanceOf(PackageError);
    await expect(openAdventureFile(zipFile({ 'adventure.json': '{"metadata":{"id":"x"},"views":[]}' }))).rejects.toThrow(/no views/);
    await expect(openAdventureFile(zipFile({ 'a/b/c/adventure.json': adventureJson() }))).rejects.toThrow(/too deep/);
    await expect(openAdventureFile(new File(['not a zip'], 'x.zip'))).rejects.toThrow(/could not be unzipped/);
  });

  it('still opens a bare adventure.json (served from the server, no package)', async () => {
    const { adventure, files } = await openAdventureFile(new File([adventureJson('bare')], 'adventure.json', { type: 'application/json' }));
    expect(adventure.metadata.id).toBe('bare');
    expect(files).toBe(0);
    expect(hasPackage()).toBe(false);
  });

  it('opens an older package that has scenario.json instead (before the rename), preferring adventure.json', async () => {
    const old = await openAdventureFile(zipFile({ 'scenario.json': adventureJson('old'), 'backgrounds/room.webp': 'img' }));
    expect(old.adventure.metadata.id).toBe('old');
    expect(resolveAsset('old', 'backgrounds/room.webp')).toMatch(/^blob:/);
    await openAdventureFile(zipFile({ 'old-top/scenario.json': adventureJson('oldtop'), 'old-top/a.png': 'x' }));
    expect(resolveAsset('oldtop', 'a.png')).toMatch(/^blob:/);
    const both = await openAdventureFile(zipFile({ 'scenario.json': adventureJson('legacy'), 'adventure.json': adventureJson('new') }));
    expect(both.adventure.metadata.id).toBe('new');
    await expect(openAdventureFile(zipFile({ 'a/b/c/scenario.json': adventureJson() }))).rejects.toThrow(/too deep/);
    const bare = await openAdventureFile(new File([adventureJson('bare-old')], 'scenario.json', { type: 'application/json' }));
    expect(bare.adventure.metadata.id).toBe('bare-old');
  });

  it('unloading forgets the package', async () => {
    await openAdventureFile(zipFile({ 'adventure.json': adventureJson() }));
    unloadPackage();
    expect(resolveAsset('pkg-test', 'adventure.json')).toBe('/adventures/pkg-test/adventure.json');
  });

  it('normalizes paths', () => {
    expect(normalizeAssetPath('/a//b/./c.png')).toBe('a/b/c.png');
    expect(normalizeAssetPath('./x.png')).toBe('x.png');
  });
});
