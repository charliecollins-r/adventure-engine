"""advkit.anchors: points on a character's body, per frame, for a sprite set's `anchors` (ADVENTURE_SCHEMA → Character
Sprite → Wearables that follow the body). A wearable with `anchor: "head"` is drawn on the current frame's point, so one
helmet picture follows the walk's bob and the idle's breath instead of being pasted into duplicate sheets.

    from advkit import anchors as A
    pts, widths = A.head_points("sprites/character_walk.png", 300, 410)
    set["anchors"] = {"head": pts}            # rows x columns of [x, y]: the top-centre of the head, frame pixels
"""
import numpy as np
from PIL import Image

__all__ = ["head_points", "frames"]


def frames(sheet, frame_width, frame_height):
    """The sheet's frames as rows of RGBA arrays (sheet: a path, a PIL image or an array)."""
    if isinstance(sheet, str):
        sheet = Image.open(sheet)
    a = np.asarray(sheet.convert("RGBA") if isinstance(sheet, Image.Image) else sheet)
    rows, cols = a.shape[0] // frame_height, a.shape[1] // frame_width
    return [[a[r * frame_height:(r + 1) * frame_height, c * frame_width:(c + 1) * frame_width] for c in range(cols)]
            for r in range(rows)]


def head_points(sheet, frame_width, frame_height, head_rows=50, alpha=40):
    """The top-centre of the head in every frame: ([[ [x, y] per column ] per row], [[width per column] per row]).

    The head is the top `head_rows` rows of the figure (alpha > `alpha`); its left and right edges are the medians of
    each row's extent (so a raised hand or a stray pixel doesn't widen it), x is their middle and y the figure's top
    row. An empty frame gets the previous frame's point (or [frame_width / 2, 0])."""
    pts, widths = [], []
    for row in frames(sheet, frame_width, frame_height):
        rp, rw = [], []
        for f in row:
            a = f[..., 3] > alpha
            ys = np.nonzero(a.any(axis=1))[0]
            if not len(ys):
                rp.append(list(rp[-1]) if rp else [frame_width / 2, 0]); rw.append(rw[-1] if rw else 0)
                continue
            top = int(ys[0])
            spans = [np.nonzero(a[y])[0] for y in range(top, min(top + head_rows, frame_height))]
            spans = [s for s in spans if len(s)]
            left = float(np.median([s.min() for s in spans]))
            right = float(np.median([s.max() for s in spans]))
            rp.append([round((left + right) / 2, 1), top])
            rw.append(round(right - left + 1, 1))
        pts.append(rp)
        widths.append(rw)
    return pts, widths
