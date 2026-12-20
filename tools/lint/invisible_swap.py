#!/usr/bin/env python3
"""A swap nobody can see: the image half of the validator's invisible-swap lint (tools/lint/invisible-swap.mjs runs it).

    python3 tools/lint/invisible_swap.py adventures/<id>/adventure.json [--prefix p] [--json]

A beat that hides one sprite and shows another in the same spot stands for something happening (he turns, she nods,
the lid opens). When the two pictures are nearly the same, the words say it and the screen doesn't (the Marguerite's
round 9: "He turns his helmet toward the sound" swapped Sully's crouch for a copy with the helmet mirrored, and the
panel saw no turn). This finds every effect list (an interaction's `then`, a sequence beat, an event, a widget's
on_solve: any list of effects, however deep) that hides an object with a sprite and shows another with a sprite whose
anchors are within 32 units of each other, draws both first frames where they stand, at their scale, and compares
them at the game's grid (two screen pixels a cell, in the 960x540 picture): a cell counts as changed when its opacity
differs by half or more, or its colour (premultiplied over black) by more than 12% of full range. A pair is reported
when fewer than 2% of the cells either picture covers changed, or fewer than 16 cells: a few pixels on a figure.
(The panel asked for 5%: a hammer swung up in one hand on a kneeling man measures about 4.5%, so 5% would flag a
deed the eye reads at once.) A swap can still change enough pixels and read wrong (the old turn changed 12% by moving
a port across a near-symmetric helmet): that is a by-eye check, not this one.

Sprite paths that leave the adventure's folder are skipped (never read). Needs Pillow and NumPy. Exit 0 always.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

NEAR = 32            # adventure units: how far apart two anchors can stand and still be "the same spot"
CELL = 2             # screen pixels a game cell (480x270 in the 960x540 picture)
COLOUR_TOL = 0.12    # a colour change bigger than this share of full range counts
MIN_SHARE = 0.02     # under this share of the cells changed, nobody sees the swap
MIN_CELLS = 16       # nor under this many cells


def effect_lists(node, out):
    """Every list of effects in the adventure (a list whose items are dicts with a `type`), however deep."""
    if isinstance(node, list):
        if node and all(isinstance(e, dict) and 'type' in e for e in node):
            out.append(node)
        for x in node:
            effect_lists(x, out)
    elif isinstance(node, dict):
        for v in node.values():
            effect_lists(v, out)
    return out


def first_frame(root, sprite):
    """The sprite's first shown frame (sequence[0] when it has one), RGBA, or None if it can't be read safely."""
    f = sprite.get('file')
    if not isinstance(f, str):
        return None
    path = os.path.realpath(os.path.join(root, f))
    if not path.startswith(os.path.realpath(root) + os.sep) or not os.path.isfile(path):
        return None
    try:
        im = np.asarray(Image.open(path).convert('RGBA'))
    except Exception:
        return None
    fw, fh = int(sprite.get('frame_width') or im.shape[1]), int(sprite.get('frame_height') or im.shape[0])
    seq = sprite.get('sequence') or [0]
    k = int(seq[0]) if isinstance(seq[0], (int, float)) else 0
    cols = max(1, im.shape[1] // max(1, fw))
    x, y = (k % cols) * fw, (k // cols) * fh
    fr = im[y:y + fh, x:x + fw]
    return fr if fr.size else None


def drawn(frame, scale, pos):
    """The frame drawn at `scale` (nearest neighbour, as the game draws pixel art), bottom-centre on the anchor:
    (rgba, left, top) in screen pixels of the 960x540 picture."""
    w, h = max(1, int(round(frame.shape[1] * float(scale or 1)))), max(1, int(round(frame.shape[0] * float(scale or 1))))
    big = np.asarray(Image.fromarray(frame).resize((w, h), Image.NEAREST)) if (w, h) != frame.shape[1::-1] else frame
    x, y = float(pos.get('x', 0)), float(pos.get('y', 0)) * 0.75
    return big, int(round(x - big.shape[1] / 2)), int(round(y - big.shape[0]))


def compare(a, b):
    """(share of cells changed, cells changed, cells covered) for two drawn sprites, each (rgba, left, top)."""
    (ia, xa, ya), (ib, xb, yb) = a, b
    x0, y0 = min(xa, xb), min(ya, yb)
    x1, y1 = max(xa + ia.shape[1], xb + ib.shape[1]), max(ya + ia.shape[0], yb + ib.shape[0])
    w, h = ((x1 - x0 + CELL - 1) // CELL) * CELL, ((y1 - y0 + CELL - 1) // CELL) * CELL

    def canvas(im, x, y):
        c = np.zeros((h, w, 4), float)
        c[y - y0:y - y0 + im.shape[0], x - x0:x - x0 + im.shape[1]] = im
        al = c[..., 3:] / 255.0
        rgb = c[..., :3] * al
        cells = lambda v: v.reshape(h // CELL, CELL, w // CELL, CELL, -1).mean((1, 3))
        return cells(rgb), cells(al)[..., 0]

    ra, aa = canvas(ia, xa, ya)
    rb, ab = canvas(ib, xb, yb)
    covered = np.maximum(aa, ab) > 0.05
    d = np.sqrt(((ra - rb) ** 2).sum(-1)) / (255 * np.sqrt(3))
    changed = covered & ((np.abs(aa - ab) >= 0.5) | (d > COLOUR_TOL))
    n, total = int(changed.sum()), int(covered.sum())
    return (n / total if total else 0.0), n, total


def check(adv_path, prefix=''):
    root = os.path.dirname(os.path.abspath(adv_path))
    s = json.load(open(adv_path, encoding='utf-8'))
    objs = {o.get('id'): o for o in s.get('objects') or [] if isinstance(o, dict)}
    in_scope = {oid for v in s.get('views') or [] if str(v.get('id', '')).startswith(prefix) for oid in v.get('objects') or []}
    accepted = ((s.get('metadata') or {}).get('lint') or {}).get('invisible_swap') or {}
    seen, found = set(), []
    for es in effect_lists(s, []):
        hides = [e.get('object') for e in es if e.get('type') == 'hide_object']
        shows = [e.get('object') for e in es if e.get('type') == 'show_object']
        for h in hides:
            for sh in shows:
                if h == sh or (h, sh) in seen or f'{h}>{sh}' in accepted:
                    continue
                oh, os_ = objs.get(h), objs.get(sh)
                if not oh or not os_ or not oh.get('sprite') or not os_.get('sprite'):
                    continue
                if prefix and not (h in in_scope and sh in in_scope):
                    continue
                ph, ps = oh.get('position') or {}, os_.get('position') or {}
                if abs(ph.get('x', 0) - ps.get('x', 0)) > NEAR or abs(ph.get('y', 0) - ps.get('y', 0)) > NEAR:
                    continue
                seen.add((h, sh))
                fa, fb = first_frame(root, oh['sprite']), first_frame(root, os_['sprite'])
                if fa is None or fb is None:
                    continue
                share, n, total = compare(drawn(fa, oh['sprite'].get('scale', 1), ph),
                                          drawn(fb, os_['sprite'].get('scale', 1), ps))
                if share < MIN_SHARE or n < MIN_CELLS:
                    found.append({'hide': h, 'show': sh, 'files': [oh['sprite']['file'], os_['sprite']['file']],
                                  'share': round(share, 4), 'cells': n, 'covered': total})
    return found


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    prefix = argv[argv.index('--prefix') + 1] if '--prefix' in argv else ''
    if prefix in args:
        args.remove(prefix)
    found = check(args[0], prefix)
    if '--json' in argv:
        print(json.dumps(found))
    else:
        for f in found:
            print(f"{f['hide']} -> {f['show']}: {f['share'] * 100:.1f}% of the cells changed ({f['cells']} of "
                  f"{f['covered']}), {f['files'][0]} vs {f['files'][1]}")


if __name__ == '__main__':
    main(sys.argv[1:])
