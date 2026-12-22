"""advkit.anchors: points on a character's body, per frame, for a sprite set's `anchors` (ADVENTURE_SCHEMA → Character
Sprite → Wearables that follow the body). A wearable with `anchor: "head"` is drawn on the current frame's point, so one
helmet picture follows the walk's bob and the idle's breath instead of being pasted into duplicate sheets.

    from advkit import anchors as A
    pts, widths = A.head_points("sprites/character_walk.png", 300, 410)
    set["anchors"] = {"head": pts}            # rows x columns of [x, y]: the top-centre of the head, frame pixels
"""
import numpy as np
from PIL import Image

__all__ = ["head_points", "frames", "hand_point", "reach_spot", "grab_offset"]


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


def hand_point(sheet, frame_width=None, frame_height=None, frame=(0, 0), toward="right", low=True, alpha=40, inset=1.5):
    """Where the reaching hand is on a pose frame drawn facing `toward` (a kneel's fingers on the ground, a reach's
    fingers at the top): (x, y) in frame pixels, `inset` pixels back from the tip so the palm, not the nail, meets
    the thing. `low=True` takes the farthest pixel toward `toward` in the frame's lower half (a kneel, a stoop);
    `low=False` the highest pixel (an arm raised to a shelf). Frame size defaults to the whole picture."""
    if isinstance(sheet, str):
        sheet = Image.open(sheet)
    a = np.asarray(sheet.convert("RGBA") if isinstance(sheet, Image.Image) else sheet)
    fw, fh = frame_width or a.shape[1], frame_height or a.shape[0]
    r, c = frame
    f = a[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw, 3] > alpha
    ys, xs = np.nonzero(f)
    if not len(ys):
        raise ValueError("empty frame")
    if low:
        keep = ys >= fh / 2
        ys, xs = ys[keep], xs[keep]
        x = xs.max() if toward == "right" else xs.min()
        y = float(np.median(ys[xs == x]))
        return (float(x) + 0.5 - inset if toward == "right" else float(x) + 0.5 + inset, y + 0.5)
    y = ys.min()
    x = float(np.median(xs[ys == y]))
    return (x + 0.5, float(y) + 0.5 + inset)


def grab_offset(point, frame_width, frame_height, scale=2.0, unit=(2.0, 720 / 270)):
    """A frame point as an offset from the feet (the frame's bottom-centre) in 960x720 units, facing as drawn.
    `unit` is one game pixel in 960x720 units at scale 1 (a 480x270 pixel-art game: 2 across, 2.667 down; pass
    (2, 2) for a painted game, whose sheet pixels are 960x720 units at scale 1)."""
    x, y = point
    return ((x - frame_width / 2) * scale * unit[0] / 2.0, (y - frame_height) * scale * unit[1] / 2.0)


def reach_spot(grab, offset, facing):
    """Where the hero stands (bottom-centre, 960x720) so that a pose whose hand is `offset` from his feet (as drawn,
    facing right; `grab_offset`) puts that hand on `grab` while facing `facing` ("left" mirrors it)."""
    dx, dy = offset
    gx, gy = grab
    return (round(gx - dx) if facing != "left" else round(gx + dx), round(gy - dy))
