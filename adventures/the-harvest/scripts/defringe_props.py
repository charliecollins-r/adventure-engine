"""Take the chroma key's blue off four first-floor props (round 12: blue outlines and a blue ellipse the panel measured).

The props were keyed off a #0000FF ground long ago and only their final PNGs were kept. This script keeps the original
of each in sprites/source/ (copied there the first time, never written again) and rebuilds the sprite from it:
  - (advkit.sprites.despill) every opaque pixel within EDGE px of the transparent ground whose blue beats red and green by more than 40 is
    despilled (blue brought down to the larger of red and green), so a dark-blue rim becomes the dark outline it was
    meant to be;
  - instrument_rack.png: the saturated blue ellipse left behind the probe is cleared, and the sheet gets two frames
    (frame 0 the tray with the small scalpel, frame 1 without it: only the largest piece, the tray and its tools, as
    the scalpel lies apart beside it), so taking the scalpel leaves the tray on the table instead of hiding the whole rack.

  cd adventures/the-harvest && python3 scripts/defringe_props.py
"""
import os
import shutil

import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import sprites  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
SPR = os.path.join(SCN, "sprites")
SRC = os.path.join(SPR, "source")
EDGE = 5
NAMES = ["organic_growth", "nutrient_dispenser", "maintenance_hatch", "instrument_rack"]
WARM = {"organic_growth"}   # the painterly props whose navy outline is warmed (advkit.sprites.warm_edges)
RING_X = 790   # instrument_rack.png: right of this, the blue ellipse's dark outline is cleared too (the scalpel lies there)


def original(name):
    os.makedirs(SRC, exist_ok=True)
    src = os.path.join(SRC, name + ".png")
    if not os.path.exists(src):
        shutil.copy(os.path.join(SPR, name + ".png"), src)
    return np.asarray(Image.open(src).convert("RGBA")).astype(np.int32)


def despill(a, name):
    """advkit.sprites.despill on the edge band (blue pulled down to max(r, g) where it leads by more than 40), then, on
    the painterly props, advkit.sprites.warm_edges: the 1-2 px navy outline a blue screen leaves becomes a warm dark
    brown like the painting's ink (round 13: the growth's tentacles still read as cut-outs)."""
    clear = Image.fromarray(((a[..., 3] < 128) * 255).astype(np.uint8))
    band = np.asarray(clear.filter(ImageFilter.MaxFilter(2 * EDGE + 1))) > 0
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = band & (a[..., 3] >= 128) & (b > np.maximum(r, g) + 40)
    rgb = sprites.despill(a[..., :3], m, allowance=0)
    if name in WARM:
        # after the despill the rim is a cold dark teal (blue down to green's level), not blue: tip it to blue first so
        # warm_edges sees it, then warm_edges turns it into a dark brown of the same brightness
        cold = band & (a[..., 3] >= 128) & (np.maximum(rgb[..., 1], rgb[..., 2]) > rgb[..., 0] + 5) & (rgb.max(axis=2) < 70)
        rgb[..., 2] = np.where(cold, np.maximum(rgb[..., 2], rgb[..., 1] + 1) + 6, rgb[..., 2])
        rgb = sprites.warm_edges(rgb, a[..., 3] / 255.0, band=2)
    a[..., :3] = np.rint(rgb).astype(np.int32)
    return a, int(m.sum())


def main():
    for name in NAMES:
        a = original(name)
        cleared = 0
        if name == "instrument_rack":
            r, g, b = a[..., 0], a[..., 1], a[..., 2]
            ell = (b > 150) & (b > r + 70) & (b > g + 50) & (a[..., 3] > 0)
            xs = np.arange(a.shape[1])[None, :]
            ell |= (xs >= RING_X) & (b > r + 25) & (b >= g) & (a[..., 3] > 0)   # the ellipse's dark-blue outline
            a[..., 3] = np.where(ell, 0, a[..., 3])
            cleared = int(ell.sum())
        a, n = despill(a, name)
        out = a.clip(0, 255).astype(np.uint8)
        if name == "instrument_rack":
            # frame 1: the tray and its tools only (the largest piece); the small scalpel lies apart, right of it
            import cv2
            solid = (out[..., 3] > 40).astype(np.uint8)
            n_, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(solid, np.ones((5, 5), np.uint8)))
            tray = lab == (1 + np.argmax(st[1:, cv2.CC_STAT_AREA]))
            without = out.copy()
            without[..., 3] = np.where(tray, without[..., 3], 0)
            out = np.concatenate([out, without], axis=1)
            print(f"{name}: scalpel {int(((~tray) & (solid > 0)).sum())} px in frame 1 removed")
        Image.fromarray(out).save(os.path.join(SPR, name + ".png"))
        print(f"{name}: despilled {n} px, cleared {cleared} px")


if __name__ == "__main__":
    main()
