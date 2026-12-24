#!/usr/bin/env python3
"""Key blue in the hero: the image half of the validator's key-blue lint (tools/lint/key-blue.mjs runs it).

    python3 tools/lint/key_blue.py adventures/<id>/adventure.json [--json]

Sprites are drawn on the key's pure blue and keyed out; a keyed edge read as figure keeps the key's own colour, a
navy no figure is painted in (R and G near 0, B up from black: #000047). Follow the Water's round 30 found a 5-cell
row of it capping Nell's hair on every torch walk frame, and the same blue in the outlines of a dozen of her sheets.
This reads every frame of the hero's sprite sets and reports opaque pixels (alpha 128 or more: a faint fringe in a painted sprite is not seen) with R < 6, G < 6 and B > 45. Recolour
them to the neighbouring outline when the sheet is saved (Follow the Water's build_sprites.py `no_key_blue`), or
accept a set whose figure really is that blue in `metadata.lint.key_blue`: {set: why}.
Needs Pillow and NumPy. Exit 0 always (warnings only).
"""
import json
import os
import sys

import numpy as np
from PIL import Image


def key_blue(rgba):
    """Opaque pixels in the key's own blue."""
    a = np.asarray(rgba).astype(int)
    return (a[..., 3] >= 128) & (a[..., 0] < 6) & (a[..., 1] < 6) & (a[..., 2] > 45)


def check(adv_path):
    root = os.path.dirname(os.path.abspath(adv_path))
    s = json.load(open(adv_path, encoding='utf-8'))
    ch = s.get('character') or {}
    ok = ((s.get('metadata') or {}).get('lint') or {}).get('key_blue') or {}
    out, seen = [], {}
    for set_id, st in (ch.get('sprite_sets') or {}).items():
        if set_id in ok or not isinstance(st, dict):
            continue
        fw = st.get('frame_width') or ch.get('frame_width')
        fh = st.get('frame_height') or ch.get('frame_height')
        path = os.path.join(root, st.get('file') or '')
        if not (fw and fh and os.path.isfile(path)):
            continue
        if path not in seen:
            seen[path] = key_blue(np.asarray(Image.open(path).convert('RGBA')))
        m = seen[path]
        cols, rows = st.get('columns') or m.shape[1] // fw, st.get('rows') or m.shape[0] // fh
        hits, total = [], 0
        for r in range(rows):
            for c in range(cols):
                n = int(m[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw].sum())
                if n:
                    hits.append(f'{r}:{c} ({n} px)')
                    total += n
        if hits:
            out.append({'set': set_id, 'file': st.get('file'), 'pixels': total, 'frames': hits})
    return out


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    found = check(args[0])
    if '--json' in sys.argv:
        print(json.dumps(found))
    else:
        for f in found:
            print(f"{f['set']} ({f['file']}): {f['pixels']} px in {', '.join(f['frames'])}")
