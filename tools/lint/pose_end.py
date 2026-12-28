#!/usr/bin/env python3
"""Feet of one frame of a sprite sheet, for tools/lint/pose-end.mjs: reads a JSON list on stdin,
[{"file": absolute path, "fw": frame width, "fh": frame height, "frame": column}], and prints a list of
{"fx", "fy"} in frame pixels (the median x of the opaque pixels in the figure's bottom 25 rows, and its bottom row),
or null for a frame with nothing opaque (or a file that can't be read)."""
import json, sys

import numpy as np
from PIL import Image

cache = {}
out = []
for q in json.load(sys.stdin):
    try:
        if q["file"] not in cache:
            cache[q["file"]] = np.asarray(Image.open(q["file"]).convert("RGBA"))[..., 3]
        a = cache[q["file"]]
        fw, fh, f = int(q["fw"]), int(q["fh"]), int(q["frame"])
        c = a[:fh, f * fw:(f + 1) * fw] > 128
        ys, xs = np.nonzero(c)
        if not len(ys):
            out.append(None)
            continue
        bottom = int(ys.max())
        out.append({"fx": float(np.median(xs[ys > bottom - 25])), "fy": bottom})
    except Exception:
        out.append(None)
print(json.dumps(out))
