// A swap nobody can see (the Marguerite's round 9): a beat hides one sprite and shows another in the same spot to
// stand for something happening ("He turns his helmet toward the sound"), but the two pictures are nearly the same,
// so the words say it and the screen doesn't. tools/lint/invisible_swap.py draws both first frames where they stand
// and compares them at the game's grid; a pair under 2% of its cells changed (or under 16 cells) is reported with
// both files. Draw the change bigger (move the feature, not only its shading), play it as a pose or animation, or, if
// the swap is meant to be quiet, accept it in metadata.lint.invisible_swap: {"<hidden>><shown>": "why"}.
// A swap is never a deed for the told-deed lint (tools/lint/told-deed.mjs): the hero's own deed is shown on him.
import { spawnSync } from 'child_process';
import { dirname, join } from 'path';
import { fileURLToPath } from 'url';

const SCRIPT = join(dirname(fileURLToPath(import.meta.url)), 'invisible_swap.py');

export function check(s, ctx = {}) {
  if (!ctx.file) return [];
  const args = [SCRIPT, ctx.file, '--json', ...(ctx.prefix ? ['--prefix', ctx.prefix] : [])];
  const r = spawnSync('python3', args, { encoding: 'utf8', maxBuffer: 8 * 2 ** 20 });
  if (r.status !== 0 || r.error) return r.error?.code === 'ENOENT' ? [] : [`invisible swap: could not read the sprites (${(r.stderr || '').trim().split('\n').pop()})`];
  let found;
  try { found = JSON.parse(r.stdout); } catch { return []; }
  return found.map((f) => `invisible swap: hiding ${f.hide} and showing ${f.show} changes ${(f.share * 100).toFixed(1)}% of ` +
    `the picture (${f.cells} of ${f.covered} game cells; ${f.files[0]} vs ${f.files[1]}): a swap no one can see. Draw ` +
    'the change so it reads, play it as a pose or animation, or accept it in metadata.lint.invisible_swap with why');
}
