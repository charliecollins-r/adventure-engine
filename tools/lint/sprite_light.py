#!/usr/bin/env python3
"""Sprites lit like their room: warn when a sprite is drawn much brighter than the painting behind it, or in the
opposite colour cast (a warm figure in a blue moonlit cell). The image half of the validator's sprite-light lint
(tools/lint/sprite-light.mjs runs it; the validator prints its lines as warnings).

    python3 tools/lint/sprite_light.py adventures/<id>/adventure.json [--views PREFIX] [--exclude PREFIX[,PREFIX]] [--json]

For every view, every object sprite in it (frame 0, through its `sprite.filter`, else the view's `sprite_filter`) is
compared with the painting around its box (the box and half its size again on each side), and the hero (frame 0 of
his idle set, through the view's `sprite_filter`) with the painting over the floor he walks on. A sprite is flagged
when its mean brightness is more than 50% (and 25 levels of 255) above the painting's, or when the painting has a
clear colour cast and the sprite the opposite one. Sprites with `filter: "none"` or a `glow` give off their own light
and are skipped, as are sprites too small to judge (a glint, a face in a door slot: under about 40 x 40 solid). The fix is the room's
`sprite_filter` (ADVENTURE_SCHEMA → Views): "brightness(0.62) saturate(0.7) sepia(0.2) hue-rotate(185deg)" for a
moonlit cell. CSS filters are applied as the browser does (Filter Effects matrices on sRGB values). Needs Pillow
and NumPy. Exit 0 always (warnings only).
"""
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image

LUM = np.array([0.2126, 0.7152, 0.0722])


def css_filter(rgb, spec):
    """Apply a CSS filter string (brightness, contrast, saturate, sepia, grayscale, hue-rotate, invert, opacity
    ignored) to an (N, 3) float array of 0..255 sRGB values, as the browser does."""
    x = rgb / 255.0
    for name, arg in filter_parts(spec):
        if name in ("drop-shadow", "blur", "opacity", "url"):
            continue   # no change to a pixel's colour (a shadow or blur around the figure, see-through)
        a = arg.strip()
        if name == "hue-rotate":
            v = float(re.sub(r"[a-z]+$", "", a) or 0) * (math.pi / 180 if a.endswith("deg") or not re.search(r"[a-z]", a) else 1)
            if a.endswith("turn"):
                v = float(a[:-4]) * 2 * math.pi
            c, s = math.cos(v), math.sin(v)
            m = np.array([[0.213 + c * 0.787 - s * 0.213, 0.715 - c * 0.715 - s * 0.715, 0.072 - c * 0.072 + s * 0.928],
                          [0.213 - c * 0.213 + s * 0.143, 0.715 + c * 0.285 + s * 0.140, 0.072 - c * 0.072 - s * 0.283],
                          [0.213 - c * 0.213 - s * 0.787, 0.715 - c * 0.715 + s * 0.715, 0.072 + c * 0.928 + s * 0.072]])
            x = x @ m.T
            continue
        v = float(a[:-1]) / 100 if a.endswith("%") else float(a or 1)
        if name == "brightness":
            x = x * v
        elif name == "contrast":
            x = (x - 0.5) * v + 0.5
        elif name == "saturate":
            m = np.array([[0.213 + 0.787 * v, 0.715 - 0.715 * v, 0.072 - 0.072 * v],
                          [0.213 - 0.213 * v, 0.715 + 0.285 * v, 0.072 - 0.072 * v],
                          [0.213 - 0.213 * v, 0.715 - 0.715 * v, 0.072 + 0.928 * v]])
            x = x @ m.T
        elif name in ("sepia", "grayscale"):
            v = min(1.0, v)
            if name == "sepia":
                full = np.array([[0.393, 0.769, 0.189], [0.349, 0.686, 0.168], [0.272, 0.534, 0.131]])
            else:
                full = np.array([[0.2126, 0.7152, 0.0722]] * 3)
            m = np.eye(3) * (1 - v) + full * v
            x = x @ m.T
        elif name == "invert":
            x = x * (1 - 2 * v) + v
        x = np.clip(x, 0, 1)
    return np.clip(x, 0, 1) * 255


def filter_parts(spec):
    """(name, argument) for each function in a CSS filter string, nested parentheses kept whole:
    "drop-shadow(0 0 3px rgba(0,0,0,.5)) brightness(0.8)" -> [("drop-shadow", "0 0 3px rgba(0,0,0,.5)"), ("brightness", "0.8")]."""
    out, i, spec = [], 0, spec or ""
    while True:
        m = re.compile(r"([a-z-]+)\(").search(spec, i)
        if not m:
            return out
        depth, j = 1, m.end()
        while j < len(spec) and depth:
            depth += {"(": 1, ")": -1}.get(spec[j], 0)
            j += 1
        out.append((m.group(1), spec[m.end():j - 1]))
        i = j


def cast(rgb):
    """The colour cast of a set of pixels: the mean of (R - B, G - (R + B) / 2), relative to their brightness."""
    m = rgb.mean(axis=0)
    lum = max(8.0, float(m @ LUM))
    return np.array([m[0] - m[2], m[1] - (m[0] + m[2]) / 2]) / lum


_imgs = {}


def load(path, alpha=False):
    key = (path, alpha)
    if key not in _imgs:
        im = Image.open(path)
        _imgs[key] = np.asarray(im.convert("RGBA" if alpha else "RGB")).astype(np.float64)
    return _imgs[key]


def judge(label, spr, bg, out, area, file=""):
    """Compare sprite pixels (N, 3, already filtered) with background pixels (M, 3); add a finding to `out`. `area`:
    the solid pixels' size on screen (960x720 units); below about a 40 x 40 figure (a glint, a face in a door slot)
    there is too little to judge."""
    if area < 1500 or len(bg) < 50:
        return
    ls, lb = float(spr.mean(axis=0) @ LUM), float(bg.mean(axis=0) @ LUM)
    if ls > lb * 1.5 and ls - lb > 25:
        out.append((label, file, "bright", f"{round(100 * (ls / max(lb, 1) - 1))}% brighter than the room behind it ({ls:.0f} vs {lb:.0f} of 255)"))
        return
    cb, cs = cast(bg), cast(spr)
    nb, ns = float(np.hypot(*cb)), float(np.hypot(*cs))
    if nb > 0.3 and ns > 0.25 and float(cb @ cs) / (nb * ns) < -0.5:
        out.append((label, file, "cast", f"{'warm' if cs[0] > 0 else 'cool'} in a {'warm' if cb[0] > 0 else 'cool'} room"))


def boxed(oid, o, sp, root, bg, sx, sy, out):
    """A sprite that is mostly an opaque rectangle cut from the painting behind it (a state swap made by copying the
    room and changing one part): the room's sprite_filter dims or tints the whole box, not just the changed part, and
    it shows as a lighter or darker rectangle. Flagged when over 60% of frame 0 is opaque and its opaque edge pixels
    match the painting under them within 12 levels of 255 on average."""
    fp = os.path.join(root, sp["file"])
    pos = o.get("position") or {}
    if not os.path.exists(fp) or "x" not in pos:
        return
    try:
        sheet = load(fp, alpha=True)
    except Exception:
        return
    fw, fh = int(sp.get("frame_width") or sheet.shape[1]), int(sp.get("frame_height") or sheet.shape[0])
    fr = sheet[:fh, :fw]
    if fw < 8 or fh < 8:
        return
    opaque = fr[:, :, 3] > 200
    if opaque.mean() <= 0.6:
        return
    sc = float(sp.get("scale") or 1)
    x0, y0 = pos["x"] - fw * sc / 2, pos["y"] - fh * sc
    ring = np.zeros_like(opaque)
    ring[:2, :] = ring[-2:, :] = ring[:, :2] = ring[:, -2:] = True
    ys, xs = np.nonzero(ring & opaque)
    if len(xs) < 20:
        return
    H, W = bg.shape[:2]
    bx = np.clip(((x0 + (xs + 0.5) * sc) * sx).astype(int), 0, W - 1)
    by = np.clip(((y0 + (ys + 0.5) * sc) * sy).astype(int), 0, H - 1)
    diff = float(np.abs(fr[ys, xs, :3] - bg[by, bx]).mean())
    if diff < 12:
        out.append((oid, sp["file"], "box", f"{round(100 * opaque.mean())}% of its frame is opaque and its edges match the painting (within {diff:.0f} of 255): the room's sprite_filter shows it as a box; key it to the part that changes"))


def main(argv):
    path = argv[0]
    prefix = argv[argv.index("--views") + 1] if "--views" in argv else ""
    exclude = [e for e in (argv[argv.index("--exclude") + 1] if "--exclude" in argv else "").split(",") if e]
    root = os.path.dirname(os.path.abspath(path))
    with open(path, encoding="utf-8") as f:
        s = json.load(f)
    objs = {o["id"]: o for o in s.get("objects", [])}
    ch = s.get("character") or {}
    sets = ch.get("sprite_sets") or {}
    idle = sets.get("idle") or next(iter(sets.values()), None)
    findings = []
    for v in s.get("views", []):
        if (prefix and not v["id"].startswith(prefix)) or any(v["id"].startswith(e) for e in exclude):
            continue
        bgf = v.get("background_file")
        if not bgf or not os.path.exists(os.path.join(root, bgf)):
            continue
        try:
            bg = load(os.path.join(root, bgf))
        except Exception:
            continue
        H, W = bg.shape[:2]
        sx, sy = W / 960, H / 720

        def patch(x0, y0, x1, y1):
            a, b = max(0, int(x0 * sx)), max(0, int(y0 * sy))
            c, d = min(W, int(x1 * sx)), min(H, int(y1 * sy))
            return bg[b:d, a:c].reshape(-1, 3) if c > a and d > b else np.zeros((0, 3))

        out = []
        vf = v.get("sprite_filter")
        for oid in v.get("objects", []):
            o = objs.get(oid)
            sp = (o or {}).get("sprite")
            if sp and sp.get("file") and (sp.get("filter") or vf or "none") != "none":
                boxed(oid, o, sp, root, bg, sx, sy, out)
            if not sp or not sp.get("file") or sp.get("glow") or (sp.get("filter") or vf or "") == "none" or sp.get("filter") == "none":
                continue
            fp = os.path.join(root, sp["file"])
            pos = o.get("position") or {}
            if not os.path.exists(fp) or "x" not in pos:
                continue
            try:
                sheet = load(fp, alpha=True)
            except Exception:
                continue
            fw, fh = int(sp.get("frame_width") or sheet.shape[1]), int(sp.get("frame_height") or sheet.shape[0])
            fr = sheet[:fh, :fw].reshape(-1, 4)
            solid = fr[fr[:, 3] > 200][:, :3]
            sc = float(sp.get("scale") or 1)
            w, h = fw * sc, fh * sc
            x, y = pos["x"] - w / 2, pos["y"] - h
            judge(oid, css_filter(solid, sp.get("filter") or vf), patch(x - w / 2, y - h / 2, x + w * 1.5, y + h * 1.5), out, len(solid) * sc * sc, sp["file"])
        wa = v.get("walk_area")
        pts = wa.get("floor") if isinstance(wa, dict) else None
        if idle and pts and ch.get("frame_height"):
            fp = os.path.join(root, idle["file"])
            if os.path.exists(fp):
                try:
                    sheet = load(fp, alpha=True)
                    fw, fh = int(idle.get("frame_width") or ch["frame_width"]), int(idle.get("frame_height") or ch["frame_height"])
                    fr = sheet[:fh, :fw].reshape(-1, 4)
                    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                    hh = fh * float(ch.get("scale") or 1)
                    solid = fr[fr[:, 3] > 200][:, :3]
                    sc = float(ch.get("scale") or 1)
                    judge("the hero", css_filter(solid, vf), patch(min(xs), min(ys) - hh, max(xs), max(ys)), out, len(solid) * sc * sc, idle["file"])
                except Exception:
                    pass
        for who, file, kind, detail in out:
            findings.append({"view": v["id"], "sprite": who, "file": file, "kind": kind, "detail": detail})
    if "--json" in argv:
        print(json.dumps(findings))
    else:
        for f in findings:
            print(f"{f['view']}: {f['sprite']} ({f['file']}): {dict(bright='brighter', cast='opposite colour cast', box='a box cut from the painting').get(f['kind'])}: {f['detail']}")
        print(f"{len(findings)} sprite(s) not lit like their room")


if __name__ == "__main__":
    main(sys.argv[1:])
