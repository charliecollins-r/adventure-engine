// Sprites lit like their room: a sprite drawn much brighter than the painting behind it, or in the opposite colour
// cast, looks pasted on (round 7 of The Harvest: only the Art Director's eye caught it). The pictures are read by
// tools/lint/sprite_light.py (Pillow, NumPy: node-canvas can't read WebP); this module runs it and groups its findings
// by sprite, so one hero too bright in forty vent screens is one warning. The fix is the view's `sprite_filter` (or
// the sprite's `filter`; "none" for something that gives off its own light). Needs ctx.file (the validator passes it).
import { spawnSync } from 'child_process';
import { dirname, join } from 'path';
import { fileURLToPath } from 'url';
import { list } from './util.mjs';

const SCRIPT = join(dirname(fileURLToPath(import.meta.url)), 'sprite_light.py');

export function check(s, ctx = {}) {
  if (!ctx.file) return [];
  const r = spawnSync('python3', [SCRIPT, ctx.file, ...(ctx.prefix ? ['--views', ctx.prefix] : []), ...(ctx.exclude?.length ? ['--exclude', ctx.exclude.join(',')] : []), '--json'], { encoding: 'utf8', maxBuffer: 16 * 2 ** 20 });
  if (r.status !== 0 || r.error) return r.error?.code === 'ENOENT' ? [] : [`sprite-light: could not read the pictures (${(r.stderr || '').trim().split('\n').pop()})`];
  let found;
  try { found = JSON.parse(r.stdout); } catch { return []; }
  const byPicture = new Map();   // one picture too bright in forty vent screens is one warning
  for (const f of found) {
    const key = `${f.file}|${f.kind}`;
    if (!byPicture.has(key)) byPicture.set(key, []);
    byPicture.get(key).push(f);
  }
  const out = [];
  for (const fs of byPicture.values()) {
    const who = [...new Set(fs.map((f) => f.sprite))];
    if (fs[0].kind === 'box') {
      out.push(`sprite cut as a box: ${list(who, 3)} (${fs[0].file}) in ${list(fs.map((f) => f.view), 5)}: ${fs[0].detail} (transparent outside the change, as advkit.edits cuts it)`);
      continue;
    }
    const what = fs[0].kind === 'bright' ? 'is brighter than the painting behind it' : 'has the opposite colour cast to the room';
    out.push(`sprite not lit like its room: ${list(who, 3)} (${fs[0].file}) ${what} in ${fs.length} view(s): ${list(fs.map((f) => f.view), 5)} ` +
      `(${fs[0].view}: ${fs[0].detail}). Give the view a sprite_filter (ADVENTURE_SCHEMA → Views), or the sprite a filter ("none" if it gives off its own light)`);
  }
  return out;
}
