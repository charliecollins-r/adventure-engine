/**
 * Opening an adventure package in the browser: a .zip of a scenario folder (scenario.json at the root or inside one
 * top folder, with backgrounds/, sprites/, audio/ …), or a bare scenario.json.
 *
 * The zip is unzipped here (fflate), every file becomes a blob: URL, and the asset resolver is pointed at them, so the
 * game loads its pictures and sounds straight from the package. App unloads the package (revoking the URLs) when the
 * player leaves the game.
 */
import { unzip, type Unzipped } from 'fflate';
import type { Scenario } from './engine/types';
import { registerPackage, unloadPackage } from './engine/assetResolver';

const MIME: Record<string, string> = {
  png: 'image/png', webp: 'image/webp', jpg: 'image/jpeg', jpeg: 'image/jpeg', gif: 'image/gif', svg: 'image/svg+xml', avif: 'image/avif',
  mp3: 'audio/mpeg', wav: 'audio/wav', ogg: 'audio/ogg', m4a: 'audio/mp4', aac: 'audio/aac', flac: 'audio/flac',
  mp4: 'video/mp4', webm: 'video/webm', json: 'application/json', md: 'text/markdown', txt: 'text/plain',
  woff: 'font/woff', woff2: 'font/woff2', ttf: 'font/ttf', otf: 'font/otf',
};

export class PackageError extends Error {}

export interface OpenedPackage {
  scenario: Scenario;
  /** number of files served from the package (0 for a bare scenario.json) */
  files: number;
}

const unzipAsync = (data: Uint8Array) =>
  new Promise<Unzipped>((resolve, reject) => unzip(data, (err, out) => (err ? reject(err) : resolve(out))));

function parseScenario(text: string, where: string): Scenario {
  let data: unknown;
  try {
    data = JSON.parse(text.replace(/^﻿/, ''));
  } catch (e) {
    throw new PackageError(`${where} is not valid JSON: ${(e as Error).message}`);
  }
  const s = data as Partial<Scenario> | null;
  if (!s || typeof s !== 'object' || Array.isArray(s)) throw new PackageError(`${where} doesn't describe an adventure (it should be a JSON object).`);
  if (!s.metadata || typeof s.metadata !== 'object') throw new PackageError(`${where} has no "metadata" section.`);
  if (!Array.isArray(s.views) || s.views.length === 0) throw new PackageError(`${where} has no views (rooms), so there is nothing to play.`);
  if (!s.metadata.id) (s.metadata as { id: string }).id = 'package';
  return s as Scenario;
}

/** Find scenario.json at the root or inside one top folder; returns that folder's prefix ("" or "my-adventure/"). */
function findRoot(names: string[]): string {
  const candidates = names
    .filter((n) => /(^|\/)scenario\.json$/i.test(n) && !n.startsWith('__MACOSX/'))
    .map((n) => n.slice(0, n.length - 'scenario.json'.length))
    .filter((prefix) => prefix.split('/').length <= 2); // "" or "top/"
  if (!candidates.length) {
    const deeper = names.find((n) => /scenario\.json$/i.test(n));
    throw new PackageError(deeper
      ? `This package keeps scenario.json too deep (${deeper}). Put it at the top of the zip, or inside one top folder.`
      : 'This package has no scenario.json. An adventure package is the scenario folder zipped: scenario.json plus its images and sounds.');
  }
  return candidates.sort((a, b) => a.length - b.length)[0];
}

async function openZip(file: File): Promise<OpenedPackage> {
  let entries: Unzipped;
  try {
    entries = await unzipAsync(new Uint8Array(await file.arrayBuffer()));
  } catch (e) {
    throw new PackageError(`${file.name} could not be unzipped (${(e as Error).message || 'not a zip file'}).`);
  }
  const names = Object.keys(entries).filter((n) => !n.endsWith('/'));
  const root = findRoot(names);
  const scenario = parseScenario(new TextDecoder().decode(entries[`${root}scenario.json`]), `${root}scenario.json`);
  const urls = new Map<string, string>();
  for (const name of names) {
    if (!name.startsWith(root) || name.startsWith('__MACOSX/') || /(^|\/)\.DS_Store$/.test(name)) continue;
    const rel = name.slice(root.length);
    const ext = rel.split('.').pop()?.toLowerCase() ?? '';
    urls.set(rel, URL.createObjectURL(new Blob([entries[name] as BlobPart], { type: MIME[ext] ?? 'application/octet-stream' })));
  }
  registerPackage(scenario.metadata.id, urls);
  return { scenario, files: urls.size };
}

/** Open a .zip package or a bare scenario.json. Throws PackageError with a message fit to show the player. */
export async function openAdventureFile(file: File): Promise<OpenedPackage> {
  const head = new Uint8Array(await file.slice(0, 4).arrayBuffer());
  const isZip = head[0] === 0x50 && head[1] === 0x4b; // "PK"
  if (isZip || /\.zip$/i.test(file.name)) return openZip(file);
  if (/\.json$/i.test(file.name) || file.type.includes('json')) {
    unloadPackage(); // a bare scenario.json: its files come from the server, if anywhere
    return { scenario: parseScenario(await file.text(), file.name), files: 0 };
  }
  throw new PackageError(`${file.name} isn't an adventure. Open a package (.zip) or a scenario.json.`);
}
