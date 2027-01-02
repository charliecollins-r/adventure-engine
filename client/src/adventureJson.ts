/**
 * The one way the menu, the lobby and Play together read an adventure's adventure.json from where it is served
 * (`/adventures/<id>/adventure.json`, under the build's base path). A Workshop item (`ws-<item>`) is a stranger's
 * package (owner, Dec 27 2026: "never trust text from developers"), so it is made safe here the way the desktop app
 * makes it before serving it (desktop/workshop.cjs adventureFor): every string and key cleaned (cleanPackage),
 * metadata.id pinned to the item's id, and what only a shipped adventure may use removed. In the desktop app that has
 * already happened once; doing it again changes nothing. The Workshop preview (workshopPreview.ts) serves its stand-in
 * item from a real adventure's folder, so this is also what puts that folder's words through the stranger's path.
 */
import type { Adventure } from './engine/types';
import { adventureFolder } from './engine/assetResolver';
import { cleanPackage, cleanPackageText, PACKAGE_TEXT } from './untrustedText';
import { publicUrl } from './publicUrl';
import { isWorkshopId } from './workshop';
import { markServed } from './telemetry';

/** A plain relative path inside the package, as desktop/workshop.cjs's SAFE_REF: no `..`, no leading slash, plain characters. */
const SAFE_REF = /^(?!.*\.\.)(?![\\/])[A-Za-z0-9_\-./ ]{1,200}$/;

/**
 * A Workshop item's parsed adventure.json as the game is given it, or null when it isn't an adventure (an object with
 * a metadata object, a title and at least one view). Changes `data` in place.
 */
export function workshopAdventure(data: unknown, id: string): Adventure | null {
  if (!data || typeof data !== 'object' || Array.isArray(data)) return null;
  try { cleanPackage(data); } catch { return null; }
  const s = data as { metadata?: Record<string, unknown>; views?: unknown; setting?: unknown };
  const meta = s.metadata;
  if (!meta || typeof meta !== 'object' || Array.isArray(meta)) return null;
  if (!Array.isArray(s.views) || s.views.length === 0) return null;
  if (typeof meta.title !== 'string' || !meta.title.trim()) return null;
  meta.id = id;
  meta.title = cleanPackageText(meta.title.trim(), PACKAGE_TEXT.title);
  if (typeof meta.tagline === 'string') meta.tagline = cleanPackageText(meta.tagline, PACKAGE_TEXT.tagline);
  for (const k of ['showcase', 'highlight', 'menu_audio', 'menu_audio_volume']) delete meta[k];
  if (meta.cover !== undefined && !(typeof meta.cover === 'string' && SAFE_REF.test(meta.cover))) delete meta.cover;
  if (meta.cover_video !== undefined) {
    const list = (Array.isArray(meta.cover_video) ? meta.cover_video : [meta.cover_video]).filter((v): v is string => typeof v === 'string' && SAFE_REF.test(v));
    if (list.length) meta.cover_video = list; else delete meta.cover_video;
  }
  if (s.setting && typeof s.setting === 'object' && !Array.isArray(s.setting)) delete (s.setting as Record<string, unknown>).dev_skip;
  return data as Adventure;
}

/** Where adventure `id`'s adventure.json is served. */
export function adventureJsonUrl(id: string): string {
  return publicUrl(`/adventures/${encodeURIComponent(adventureFolder(id))}/adventure.json`);
}

/** Adventure `id`'s adventure.json, parsed (a Workshop item's made safe); throws when it can't be read. */
export async function fetchAdventureJson(id: string, fetchImpl: typeof fetch = fetch): Promise<Adventure> {
  const r = await fetchImpl(adventureJsonUrl(id));
  if (r.ok === false) throw new Error(`adventure.json: ${r.status}`);
  const data = await r.json();
  if (!isWorkshopId(id)) { if (data && typeof data === 'object') markServed(data); return data as Adventure; }
  const s = workshopAdventure(data, id);
  if (!s) throw new Error('not an adventure');
  return s;
}
