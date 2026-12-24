// A stray row above the head (Follow the Water's round 28: a 13-pixel dark bar floated over her hair on every torch
// walk): a frame built in code by shifting another (np.roll) wraps what falls off one edge to the other, so the boot
// soles of a frame moved down reappear at its top. tools/lint/stray_row.py reads every frame of the hero's sprite
// sets and reports opaque pixels in its top rows cut off from the figure by an empty row. Shift without wrapping
// (empty what the shift leaves behind), or accept a set drawn that way on purpose in metadata.lint.stray_row:
// {"<set>": "why"}.
import { spawnSync } from 'child_process';
import { dirname, join } from 'path';
import { fileURLToPath } from 'url';

const SCRIPT = join(dirname(fileURLToPath(import.meta.url)), 'stray_row.py');

export function check(s, ctx = {}) {
  if (!ctx.file || !s.character?.sprite_sets) return [];
  const r = spawnSync('python3', [SCRIPT, ctx.file, '--json'], { encoding: 'utf8', maxBuffer: 8 * 2 ** 20 });
  if (r.status !== 0 || r.error) return r.error?.code === 'ENOENT' ? [] : [`stray row above the head: could not read the sprites (${(r.stderr || '').trim().split('\n').pop()})`];
  let found;
  try { found = JSON.parse(r.stdout); } catch { return []; }
  return found.map((f) => `stray row above the head: sprite set ${f.set} (${f.file}) has opaque pixels in its top rows ` +
    `cut off from the figure by an empty row in frame(s) ${f.frames.join(', ')}: a shift that wrapped round (np.roll)? ` +
    'Empty what a shift leaves behind, or accept the set in metadata.lint.stray_row with why');
}
