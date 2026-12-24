// Key blue in the hero (Follow the Water's round 30: a 5-cell row of #000047, the key's own blue, capped Nell's hair on
// every torch walk frame, and the same navy sat in the outlines of a dozen of her sheets): a keyed edge read as
// figure keeps the key's colour. tools/lint/key_blue.py reads every frame of the hero's sprite sets and reports opaque
// pixels with R < 6, G < 6 and B > 45. Recolour them to the neighbouring outline as the sheet is saved, or accept a
// set whose figure really is that blue in metadata.lint.key_blue: {"<set>": "why"}.
import { spawnSync } from 'child_process';
import { dirname, join } from 'path';
import { fileURLToPath } from 'url';

const SCRIPT = join(dirname(fileURLToPath(import.meta.url)), 'key_blue.py');

export function check(s, ctx = {}) {
  if (!ctx.file || !s.character?.sprite_sets) return [];
  const r = spawnSync('python3', [SCRIPT, ctx.file, '--json'], { encoding: 'utf8', maxBuffer: 8 * 2 ** 20 });
  if (r.status !== 0 || r.error) return r.error?.code === 'ENOENT' ? [] : [`key blue in the hero: could not read the sprites (${(r.stderr || '').trim().split('\n').pop()})`];
  let found;
  try { found = JSON.parse(r.stdout); } catch { return []; }
  return found.map((f) => `key blue in the hero: sprite set ${f.set} (${f.file}) has ${f.pixels} opaque pixel(s) in the ` +
    `key's own blue (R and G under 6, B over 45) in frame(s) ${f.frames.slice(0, 8).join(', ')}${f.frames.length > 8 ? ` and ${f.frames.length - 8} more` : ''}: ` +
    'a keyed edge read as figure. Recolour them to the neighbouring outline as the sheet is saved, or accept the set in metadata.lint.key_blue with why');
}
