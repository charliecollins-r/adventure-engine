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
  - a point list whose shape is not the sheet's rows x columns (a stale sidecar: the sheet was redrawn); an empty row
    is fine: the engine draws nothing on that row (a chest lamp not drawn from behind);
  - for a thing worn on the front of the body (`slot` or `anchor` "chest"; the Marguerite's polish round 1: the lamp
    sat on her back on every walk away, and on her shoulder blade side-on): a point on a row facing up with no `back`
    picture (drawn on the back; give the row no points, or a `back` picture), and, on a row facing left or right, a
    point in the back half of the figure at its height (facing right the front is the right edge; left, the left);
  - for a thing held in the hand (`slot` or `anchor` "hand"), a frame facing us or away where more than a third of the
    held picture, away from its grip (over 3 pixels from the pivot), lies over the figure (side-on the near arm is in
    front of the body, so what it holds may cross it) (Follow the Water's round 18: the torch
    stood straight up from her fist over her forearm, "superimposed onto her wrist"). The picture is the one the
    engine draws for the row: `back` facing up, `side` facing left or right, else the front one (a set's
    `wear_facing` stands for every row's facing, as in the engine).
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


HELD_OVER = 1 / 3


def held_over(fig, pic, pivot, point):
    """The share of the held picture's pixels, away from its grip, that lie on the figure's (both RGBA arrays)."""
    ph, pw = pic.shape[:2]
    px, py = pivot if pivot else (pw / 2, ph / 2)
    ox, oy = int(round(point[0] - px)), int(round(point[1] - py))
    ys, xs = np.nonzero(pic[..., 3] > 0)
    far = (xs + 0.5 - px) ** 2 + (ys + 0.5 - py) ** 2 > 9
    xs, ys = xs[far] + ox, ys[far] + oy
    if not len(xs):
        return 0.0
    H, W = fig.shape[:2]
    inside = (xs >= 0) & (xs < W) & (ys >= 0) & (ys < H)
    on = np.zeros(len(xs), bool)
    on[inside] = fig[ys[inside], xs[inside], 3] > 0
    return float(on.mean())


def check(adv_path):
    root = os.path.dirname(os.path.abspath(adv_path))
    s = json.load(open(adv_path, encoding='utf-8'))
    ch = s.get('character') or {}
    sets = ch.get('sprite_sets') or {}
    worn, held, front = {}, {}, {}
    on_head_ok = ((s.get('metadata') or {}).get('lint') or {}).get('wearable_anchor') or {}
    for it in s.get('items') or []:
        w = it.get('wearable') or {}
        if w.get('anchor'):
            worn.setdefault(w['anchor'], []).append(it.get('id'))
            if 'hand' in (w.get('slot'), w['anchor']) and it.get('id') not in on_head_ok:
                held.setdefault(w['anchor'], []).append(w)
            if 'chest' in (w.get('slot'), w['anchor']) and it.get('id') not in on_head_ok:
                front.setdefault(w['anchor'], []).append(w)

    def pic_of(w, facing):
        p = w.get('back') if facing == 'up' else w.get('side') if facing in ('left', 'right') else None
        p = p or w
        f = os.path.join(root, p.get('sprite_file') or '')
        return (np.asarray(Image.open(f).convert('RGBA')), p.get('pivot')) if os.path.isfile(f) else (None, None)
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
            if len(pts) != rows or any(len(r) not in (0, cols) for r in pts):
                out.append({'set': set_id, 'anchor': name, 'items': who, 'kind': 'stale',
                            'detail': f'{len(pts)} row(s) of {[len(r) for r in pts]} points for a {rows}x{cols} sheet'})
                continue
            if frames is None:
                frames = frames_of(path, fw, fh, cols, rows)
            # a hat (`head`) belongs there, and so does anything the builder says sits on the head on purpose
            head = anchors.get('head') if name != 'head' and not all(i in on_head_ok for i in items) else None
            bad, face = [], []
            for r in range(rows):
                for c in range(len(pts[r])):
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
            dirs = st.get('directions') or ['down', 'left', 'right', 'up']
            back, rear = [], []
            for w in front.get(name, []):
                for r in range(rows):
                    facing = st.get('wear_facing') or (dirs[r] if r < len(dirs) else 'down')
                    if facing == 'up' and pts[r] and not w.get('back'):
                        back.append(f'row {r}')
                    if facing not in ('left', 'right'):
                        continue
                    for c in range(len(pts[r])):
                        x, y = (int(round(v)) for v in pts[r][c])
                        if not (0 <= y < fh):
                            continue
                        xs = np.nonzero(frames[r][c][y, :, 3] > 0)[0]
                        if len(xs) < 4:
                            continue
                        mid = (xs[0] + xs[-1]) / 2
                        if (x < mid) if facing == 'right' else (x > mid):
                            rear.append(f'{r}:{c} ({x}, {y}; the front edge is x {xs[-1] if facing == "right" else xs[0]})')
            if back:
                out.append({'set': set_id, 'anchor': name, 'items': who, 'kind': 'back',
                            'detail': ', '.join(back)})
            if rear:
                out.append({'set': set_id, 'anchor': name, 'items': who, 'kind': 'rear',
                            'detail': ', '.join(rear[:4]) + (f' and {len(rear) - 4} more' if len(rear) > 4 else '')})
            over = []
            for w in held.get(name, []):
                for r in range(rows):
                    facing = st.get('wear_facing') or (dirs[r] if r < len(dirs) else 'down')
                    if facing not in ('down', 'up'):
                        continue    # side-on the near arm is in front of the body: what it holds may cross it
                    pic, pivot = pic_of(w, facing)
                    if pic is None:
                        continue
                    for c in range(len(pts[r])):
                        share = held_over(frames[r][c], pic, pivot, pts[r][c])
                        if share > HELD_OVER:
                            over.append(f'{r}:{c} ({round(share * 100)}%)')
            if over:
                out.append({'set': set_id, 'anchor': name, 'items': who, 'kind': 'over',
                            'detail': ', '.join(over[:4]) + (f' and {len(over) - 4} more' if len(over) > 4 else '')})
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
