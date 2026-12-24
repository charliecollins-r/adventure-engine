// Wearable anchors on the figure (the Marguerite's round 7: the lamp's chest point sat on her faceplate on every prone
// swim frame, measured on the upright figure and never again when the swim sheet was redrawn). A worn item's
// `wearable.anchor` is drawn on that named point of every frame of each sprite set that gives it; this warns on a
// point off the figure (outside its frame, or nothing drawn within 2 pixels), on one within 6 pixels of the set's
// `head` point (a worn thing that isn't a hat, on the face; `metadata.lint.wearable_anchor`: {item: why} accepts one
// worn on the head on purpose), and on a point list whose shape isn't the sheet's rows x
// columns (a stale sidecar: the sheet was redrawn), and, for a thing held in the hand (slot or anchor "hand"), on a frame
// facing us or away where more than a third of the held picture away from its grip lies over the figure (Follow the Water's torch up
// her forearm, round 18), and, for a thing worn on the front (slot or anchor "chest"), on a point drawn on the back: a
// row facing up with no `back` picture, or the back half of the figure side-on (the Marguerite's polish round 1). An
// empty row of points is allowed (nothing drawn on it). The pictures are read by tools/lint/wearable_anchor.py. Re-measure
// the points from the frames in the script that draws the sheet (advkit.sprites.save_sheet(..., anchors=...)).
import { spawnSync } from 'child_process';
import { dirname, join } from 'path';
import { fileURLToPath } from 'url';

const SCRIPT = join(dirname(fileURLToPath(import.meta.url)), 'wearable_anchor.py');
const WHAT = {
  off: 'falls off the figure on',
  head: 'sits on the head (within 6 px of its `head` point) on',
  stale: 'does not match its sheet:',
  back: 'is drawn on the back (a front-worn thing on a row facing up with no `back` picture; give that row no points) on',
  rear: 'sits on the back half of the figure side-on (a front-worn thing belongs on its front edge) on',
  over: 'puts the held picture over the figure (more than a third of it, away from the grip: out of the hand, not up the arm) on',
};

export function check(s, ctx = {}) {
  if (!ctx.file) return [];
  if (!(s.items || []).some((i) => i?.wearable?.anchor)) return [];
  const r = spawnSync('python3', [SCRIPT, ctx.file, '--json'], { encoding: 'utf8', maxBuffer: 8 * 2 ** 20 });
  if (r.status !== 0 || r.error) return r.error?.code === 'ENOENT' ? [] : [`wearable anchor: could not read the sheets (${(r.stderr || '').trim().split('\n').pop()})`];
  let found;
  try { found = JSON.parse(r.stdout); } catch { return []; }
  return found.map((f) => `wearable anchor: ${f.anchor} point of sprite set ${f.set} (worn by ${f.items}) ${WHAT[f.kind]} ${f.detail}. ` +
    'Measure the point again from the frames in the script that draws the sheet');
}
