#!/usr/bin/env python3
"""Wearable anchors on the figure: the image half of the validator's wearable-anchor lint
(tools/lint/wearable-anchor.mjs runs it).

    python3 tools/lint/wearable_anchor.py adventures/<id>/adventure.json [--json]

A worn thing (`items[].wearable` with an `anchor`) is drawn on a named point of each frame of every sprite set that
gives that point (`sprite_sets.<set>.anchors.<name>`). When a sheet is redrawn and its points are not measured again,
the point lands on the wrong part of the figure (the Marguerite's round 7: the lamp's chest point, measured as the
upright figure's middle column, sat on her faceplate on every prone swim frame) or off the figure altogether. This
reads every frame and reports, per set:
  - a point outside its frame, or on a transparent pixel with nothing of the figure within 2 pixels (off the figure);
  - a point within 6 pixels of the set's `head` point (a worn thing that isn't a hat sits on the head or face;
    `metadata.lint.wearable_anchor`: {item: why} accepts an item worn on the head on purpose);
  - a point list whose shape is not the sheet's rows x columns (a stale sidecar: the sheet was redrawn).
Needs Pillow and NumPy. Exit 0 always (warnings only).
"""
import json
import os
import sys

import numpy as np
from PIL import Image


def frames_of(path, fw, fh, cols, rows):
    im = np.asarray(Image.open(path).convert('RGBA'))
    return [[im[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw] for c in range(cols)] for r in range(rows)]


def check(adv_path):
    root = os.path.dirname(os.path.abspath(adv_path))
    s = json.load(open(adv_path, encoding='utf-8'))
    ch = s.get('character') or {}
    sets = ch.get('sprite_sets') or {}
    worn = {}
    on_head_ok = ((s.get('metadata') or {}).get('lint') or {}).get('wearable_anchor') or {}
    for it in s.get('items') or []:
        w = it.get('wearable') or {}
        if w.get('anchor'):
            worn.setdefault(w['anchor'], []).append(it.get('id'))
    out = []
    for set_id, st in sets.items():
        anchors = st.get('anchors') or {}
        fw = st.get('frame_width') or ch.get('frame_width')
        fh = st.get('frame_height') or ch.get('frame_height')
        cols, rows = st.get('columns') or 1, st.get('rows') or 1
        path = os.path.join(root, st.get('file') or '')
        if not (fw and fh and os.path.isfile(path)):
            continue
        frames = None
        for name, items in worn.items():
            pts = anchors.get(name)
            if not pts:
                continue
            who = ', '.join(i for i in items if i)
            if len(pts) != rows or any(len(r) != cols for r in pts):
                out.append({'set': set_id, 'anchor': name, 'items': who, 'kind': 'stale',
                            'detail': f'{len(pts)} row(s) of {[len(r) for r in pts]} points for a {rows}x{cols} sheet'})
                continue
            if frames is None:
                frames = frames_of(path, fw, fh, cols, rows)
            # a hat (`head`) belongs there, and so does anything the builder says sits on the head on purpose
            head = anchors.get('head') if name != 'head' and not all(i in on_head_ok for i in items) else None
            bad, face = [], []
            for r in range(rows):
                for c in range(cols):
                    x, y = (int(round(v)) for v in pts[r][c])
                    f = frames[r][c]
                    if not (0 <= x < fw and 0 <= y < fh):
                        bad.append(f'{r}:{c} ({x}, {y}) outside the frame')
                        continue
                    a = f[max(0, y - 2):y + 3, max(0, x - 2):x + 3, 3]
                    if not (a > 0).any():
                        bad.append(f'{r}:{c} ({x}, {y})')
                    if head and len(head) > r and len(head[r]) > c:
                        hx, hy = head[r][c]
                        if abs(hx - x) <= 6 and abs(hy - y) <= 6:
                            face.append(f'{r}:{c}')
            if bad:
                out.append({'set': set_id, 'anchor': name, 'items': who, 'kind': 'off',
                            'detail': ', '.join(bad[:4]) + (f' and {len(bad) - 4} more' if len(bad) > 4 else '')})
            if face:
                out.append({'set': set_id, 'anchor': name, 'items': who, 'kind': 'head',
                            'detail': f"frame(s) {', '.join(face[:6])}"})
    return out


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    found = check(args[0])
    if '--json' in sys.argv:
        print(json.dumps(found))
    else:
        for f in found:
            print(f"{f['set']}.{f['anchor']} ({f['items']}): {f['kind']}: {f['detail']}")
