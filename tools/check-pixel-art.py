#!/usr/bin/env python3
"""Prove a pixel-art game is crisp without looking at it: every picture is drawn with hard, whole game pixels.

    python3 tools/check-pixel-art.py scenarios/<id>/scenario.json [--min 0.95] [--quiet]

For a scenario with `setting.pixel_art` ({width, height}: the picture in game pixels), it checks:
  - every background: its size is a whole multiple of width x height, and the share of its k x k blocks
    (k = background pixels per game pixel) that are one flat colour (advkit.pixgrid.flat_share) is at least --min;
  - every sprite sheet (object sprites and character sprite sets): its scale lands one sheet pixel block on one game
    pixel (p = (960 / width) / scale must be a whole number), its p x p blocks are flat, and it has no soft
    (half-transparent) edge pixels (a sheet that is mostly see-through, a light or a shade, is allowed them).
A picture that was averaged, resampled by a non-whole factor or installed straight from a soft Gemini edit fails.
Exit 1 when anything fails. Headless browsers hide GPU blur, so this, not a screenshot, is the proof
(docs/ART_GUIDE.md -> Pixel-Art Games). Needs Pillow and NumPy.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from advkit import pixgrid as P  # noqa: E402


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    least = float(argv[argv.index("--min") + 1]) if "--min" in argv else 0.95
    quiet = "--quiet" in argv
    path = args[0]
    root = os.path.dirname(os.path.abspath(path))
    with open(path, encoding="utf-8") as f:
        s = json.load(f)
    pa = (s.get("setting") or {}).get("pixel_art")
    if not pa:
        print("not a pixel-art game (no setting.pixel_art): nothing to check")
        return 0
    gw, gh = pa["width"], pa["height"]
    unit = 960 / gw
    bad = []

    def report(ok, what):
        if not ok:
            bad.append(what)
        if not quiet or not ok:
            print(("ok    " if ok else "FAIL  ") + what)

    for bg in sorted({v.get("background_file") for v in s["views"] if v.get("background_file")}):
        full = os.path.join(root, bg)
        if not os.path.exists(full):
            continue
        img = P.load(full)
        h, w = img.shape[:2]
        k = w / gw
        if w % gw or h % gh or w * gh != h * gw:
            report(False, f"{bg}: {w}x{h} is not a whole multiple of {gw}x{gh}")
            continue
        share = P.flat_share(img, int(k))
        report(share >= least, f"{bg}: {share:.1%} of its {int(k)}x{int(k)} blocks are one flat colour")

    sheets = {}
    for o in s.get("objects", []):
        sp = o.get("sprite")
        if sp and sp.get("file"):
            sheets.setdefault(sp["file"], set()).add(sp.get("scale", 1))
    ch = s.get("character") or {}
    for k_, ss in (ch.get("sprite_sets") or {}).items():
        if ss.get("file"):
            sheets.setdefault(ss["file"], set()).add(ss.get("scale", ch.get("scale", 1)))
    for file, scales in sorted(sheets.items()):
        full = os.path.join(root, file)
        if not os.path.exists(full):
            continue
        img = P.load_rgba(full)
        for sc in sorted(scales):
            p = unit / sc
            if abs(p - round(p)) > 0.01 or round(p) < 1:
                report(False, f"{file}: scale {sc} draws a sheet pixel as {unit / p:.2f} units, not whole game pixels "
                              f"({unit:g} / scale must be a whole number)")
                continue
            p = round(p)
            share = P.flat_share(img, p)
            soft = P.soft_alpha(img)
            seen = int((img[..., 3] > 0).sum())
            glow = seen and soft > seen / 2          # a light or a shadow: see-through on purpose, judged on blocks only
            report(share >= least and (soft == 0 or glow),
                   f"{file} (scale {sc}): {share:.1%} of its {p}x{p} blocks flat, "
                   + ("see-through on purpose (a light or a shade)" if glow else f"{soft} soft-edged pixel(s)"))
    print(f"\n{len(bad)} picture(s) fail" if bad else "\nevery picture is drawn in whole, hard game pixels")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
