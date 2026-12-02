import { describe, it, expect, afterEach } from 'vitest';
import { zipSync, strToU8 } from 'fflate';
import { openAdventureFile, PackageError } from './packageLoader';
import { resolveAsset, unloadPackage, hasPackage, normalizeAssetPath } from './engine/assetResolver';

const scenarioJson = (id = 'pkg-test') => JSON.stringify({ metadata: { id, title: 'T' }, views: [{ id: 'room', background_file: 'backgrounds/room.webp' }] });
const zipFile = (entries: Record<string, string>, name = 'adv.zip') =>
  new File([zipSync(Object.fromEntries(Object.entries(entries).map(([k, v]) => [k, strToU8(v)])))], name, { type: 'application/zip' });

afterEach(() => unloadPackage());

describe('adventure packages', () => {
  it('serves every file of a zip from blob: URLs, scenario.json at the root', async () => {
    const { scenario, files } = await openAdventureFile(zipFile({ 'scenario.json': scenarioJson(), 'backgrounds/room.webp': 'img' }));
    expect(scenario.metadata.id).toBe('pkg-test');
    expect(files).toBe(2);
    expect(resolveAsset('pkg-test', 'backgrounds/room.webp')).toMatch(/^blob:/);
    expect(resolveAsset('pkg-test', './backgrounds/room.webp')).toMatch(/^blob:/);
    expect(resolveAsset('pkg-test', 'sprites/none.png')).toBe('/__package-missing/sprites/none.png');
    expect(resolveAsset('other', 'a.png')).toBe('/scenarios/other/a.png');
  });

  it('finds scenario.json inside one top folder', async () => {
    await openAdventureFile(zipFile({ 'my-adv/scenario.json': scenarioJson('top'), 'my-adv/audio/a.mp3': 'x', '__MACOSX/my-adv/._a.mp3': 'junk' }));
    expect(hasPackage('top')).toBe(true);
    expect(resolveAsset('top', 'audio/a.mp3')).toMatch(/^blob:/);
  });

  it('refuses a zip without scenario.json, or with broken JSON', async () => {
    await expect(openAdventureFile(zipFile({ 'readme.md': 'hi' }))).rejects.toThrow(/no scenario\.json/);
    await expect(openAdventureFile(zipFile({ 'scenario.json': '{ nope' }))).rejects.toBeInstanceOf(PackageError);
    await expect(openAdventureFile(zipFile({ 'scenario.json': '{"metadata":{"id":"x"},"views":[]}' }))).rejects.toThrow(/no views/);
    await expect(openAdventureFile(zipFile({ 'a/b/c/scenario.json': scenarioJson() }))).rejects.toThrow(/too deep/);
    await expect(openAdventureFile(new File(['not a zip'], 'x.zip'))).rejects.toThrow(/could not be unzipped/);
  });

  it('still opens a bare scenario.json (served from the server, no package)', async () => {
    const { scenario, files } = await openAdventureFile(new File([scenarioJson('bare')], 'scenario.json', { type: 'application/json' }));
    expect(scenario.metadata.id).toBe('bare');
    expect(files).toBe(0);
    expect(hasPackage()).toBe(false);
  });

  it('unloading forgets the package', async () => {
    await openAdventureFile(zipFile({ 'scenario.json': scenarioJson() }));
    unloadPackage();
    expect(resolveAsset('pkg-test', 'scenario.json')).toBe('/scenarios/pkg-test/scenario.json');
  });

  it('normalizes paths', () => {
    expect(normalizeAssetPath('/a//b/./c.png')).toBe('a/b/c.png');
    expect(normalizeAssetPath('./x.png')).toBe('x.png');
  });
});
