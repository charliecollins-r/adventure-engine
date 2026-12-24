#!/usr/bin/env python3
"""A stray row above the head: the image half of the validator's stray-row lint (tools/lint/stray-row.mjs runs it).

    python3 tools/lint/stray_row.py adventures/<id>/adventure.json [--json]

A frame built in code by shifting part of another frame (np.roll) wraps what falls off one edge round to the other:
Follow the Water's round 28 found the idle's boot soles, rolled down two rows, floating as a 13-pixel dark bar over
her hair on every torch walk (`nell_walk_torch` frames 0 and 2). This reads every frame of the hero's sprite sets and
reports opaque pixels in a frame's top rows (a band at most MAX_BAND rows tall, starting in the frame's top
TOP_ROWS) cut off from the rest of the figure by at least one fully empty row. Something the hero holds up is joined
to the figure, so it never counts. `metadata.lint.stray_row`: {set: why} accepts a set drawn that way on purpose.
Needs Pillow and NumPy. Exit 0 always (warnings only).
"""
import json
import os
import sys

import numpy as np
from PIL import Image

TOP_ROWS = 6     # the band starts this close to the frame's top
MAX_BAND = 4     # ... and is at most this many rows tall


def stray(alpha):
    """The stray band's (first row, last row, pixel count) in one frame's alpha (bool array), or None."""
    rows = np.nonzero(alpha.any(1))[0]
    if len(rows) < 2 or rows[0] >= TOP_ROWS:
        return None
    gaps = np.nonzero(np.diff(rows) > 1)[0]
    if not len(gaps):
        return None
    end = rows[gaps[0]]                 # the band's last row; an empty row follows it
    if end - rows[0] + 1 > MAX_BAND or rows[-1] - rows[gaps[0] + 1] < 2 * MAX_BAND:
        return None                     # a thick top part, or nothing much under the gap: not a stray band
    return int(rows[0]), int(end), int(alpha[rows[0]:end + 1].sum())


def check(adv_path):
    root = os.path.dirname(os.path.abspath(adv_path))
    s = json.load(open(adv_path, encoding='utf-8'))
    ch = s.get('character') or {}
    ok = ((s.get('metadata') or {}).get('lint') or {}).get('stray_row') or {}
    out = []
    for set_id, st in (ch.get('sprite_sets') or {}).items():
        if set_id in ok or not isinstance(st, dict):
            continue
        fw = st.get('frame_width') or ch.get('frame_width')
        fh = st.get('frame_height') or ch.get('frame_height')
        path = os.path.join(root, st.get('file') or '')
        if not (fw and fh and os.path.isfile(path)):
            continue
        im = np.asarray(Image.open(path).convert('RGBA'))[..., 3] > 0
        cols, rows = st.get('columns') or im.shape[1] // fw, st.get('rows') or im.shape[0] // fh
        hits = []
        for r in range(rows):
            for c in range(cols):
                f = im[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw]
                band = stray(f) if f.size else None
                if band:
                    hits.append(f'{r}:{c} (rows {band[0]}-{band[1]}, {band[2]} px)')
        if hits:
            out.append({'set': set_id, 'file': st.get('file'), 'frames': hits})
    return out


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    found = check(args[0])
    if '--json' in sys.argv:
        print(json.dumps(found))
    else:
        for f in found:
            print(f"{f['set']} ({f['file']}): {', '.join(f['frames'])}")
