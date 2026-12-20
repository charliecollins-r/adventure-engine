#!/usr/bin/env python3
"""Prove a pixel-art game is crisp without looking at it: every picture is drawn with hard, whole game pixels.

    python3 tools/check-pixel-art.py adventures/<id>/adventure.json [--min 0.95] [--quiet]

For an adventure with `setting.pixel_art` ({width, height}: the picture in game pixels), it checks:
  - every background: its size is a whole multiple of width x height, and the share of its k x k blocks
    (k = background pixels per game pixel) that are one flat colour (advkit.pixgrid.flat_share) is at least --min;
  - every sprite sheet (object sprites and character sprite sets): its scale lands one sheet pixel block on one game
    pixel (p = (960 / width) / scale must be a whole number), its p x p blocks are flat, and it has no soft
    (half-transparent) edge pixels (a sheet that is mostly see-through, a light or a shade, is allowed them). A sheet
    listed in `metadata.lint.fine_sprites` ({file: n}) is drawn n sheet pixels to a game pixel on purpose (a small
    character the grid can't hold): its blocks are p / n.
  - every sprite frame for a figure cut off at the frame's edge (a warning, not a failure): opaque pixels along a
    frame's top, left or right edge that are not the figure's own dark outline (a sliced arm or head shows its fill
    colours there; a tightly trimmed figure shows its outline). A sprite that touches an edge on purpose (it enters
    from off screen, sits at the screen's edge, or is a bust cut by a counter in front) lists the edges in
    `sprite.edge_ok`, e.g. ["right"] or ["top", "left", "right"]; the engine ignores the field.
  - every sprite sheet for art drawn coarser than the game's grid (a warning): its smallest run of one opaque colour
    is 2 game pixels or more both across and down, everywhere on the sheet, so a small drawing was scaled up for a
    bigger version (ART_GUIDE -> Pixel-Art Games: code-drawn sprites are drawn at k=1). A sheet coarse on purpose is
    listed in `metadata.lint.coarse_sprites` ({file: reason}).
A picture that was averaged, resampled by a non-whole factor or installed straight from a soft Gemini edit fails.
Exit 1 when anything fails. Headless browsers hide GPU blur, so this, not a screenshot, is the proof
(docs/ART_GUIDE.md -> Pixel-Art Games). Needs Pillow and NumPy.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from advkit import pixgrid as P  # noqa: E402


EDGES = ("top", "left", "right")


def cut_edges(img, fw, fh, n, px=1, min_run=6, outline=90):
    """Per frame, the edges (top, left, right) where the figure looks sliced: at least `min_run` game pixels (`px` sheet
    pixels each) of opaque pixels on the edge whose brightest channel is above `outline` (fill colours, not the dark
    outline a whole figure ends in). Small props with no outline touch by a few pixels and are left alone."""
    cols = max(1, img.shape[1] // fw)
    found = {}
    for i in range(n):
        r, c = divmod(i, cols)
        f = img[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw]
        if f.shape[0] < 2 or f.shape[1] < 2:
            continue
        for edge, line in (("top", f[0]), ("left", f[:, 0]), ("right", f[:, -1])):
            lit = (line[:, 3] > 0) & (line[:, :3].max(1) > outline)
            if int(lit.sum()) >= min_run * px:
                found.setdefault(edge, []).append(i)
    return found


def min_run(img, axis):
    """The shortest run of one opaque colour along `axis` (1 = across, 0 = down), in sheet pixels; 0 if nothing is
    opaque. Runs end at a colour change, a see-through pixel or the sheet's edge."""
    a = img if axis == 1 else img.transpose(1, 0, 2)
    best = 0
    for row in a:
        op = row[:, 3] > 0
        if not op.any():
            continue
        change = np.ones(len(row) + 1, bool)
        change[1:-1] = (row[1:] != row[:-1]).any(1) | (op[1:] != op[:-1])
        edges = np.flatnonzero(change)
        starts, lens = edges[:-1], np.diff(edges)
        lens = lens[op[starts]]
        if len(lens):
            m = int(lens.min())
            best = m if not best else min(best, m)
            if best == 1:
                return 1
    return best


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
    # a small character the game grid can't hold, drawn finer on purpose: file -> sheet px per game px (ART_GUIDE ->
    # Pixel-Art Games); its blocks are judged on its own pixel, not the game's
    fine = ((s.get("metadata") or {}).get("lint") or {}).get("fine_sprites") or {}
    # sheets drawn coarser than the grid on purpose: file -> the reason
    coarse_ok = ((s.get("metadata") or {}).get("lint") or {}).get("coarse_sprites") or {}
    coarse = []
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
    frames = {}           # file -> (frame w, frame h, frame count, edges allowed to touch, sheet px per game px)
    for o in s.get("objects", []):
        sp = o.get("sprite")
        if sp and sp.get("file"):
            sheets.setdefault(sp["file"], set()).add(sp.get("scale", 1))
            if sp.get("frame_width") and sp.get("frame_height"):
                frames[sp["file"]] = (sp["frame_width"], sp["frame_height"],
                                      sp.get("frames") or sp.get("columns", 1) * sp.get("rows", 1), set(sp.get("edge_ok") or []),
                                      max(1, round(unit / sp.get("scale", 1) / fine.get(sp["file"], 1))))
    ch = s.get("character") or {}
    for k_, ss in (ch.get("sprite_sets") or {}).items():
        if ss.get("file"):
            sheets.setdefault(ss["file"], set()).add(ss.get("scale", ch.get("scale", 1)))
            fw, fh = ss.get("frame_width", ch.get("frame_width")), ss.get("frame_height", ch.get("frame_height"))
            if fw and fh:
                frames[ss["file"]] = (fw, fh, ss.get("frames") or ss.get("columns", 1) * ss.get("rows", 1), set(ss.get("edge_ok") or []),
                                      max(1, round(unit / ss.get("scale", ch.get("scale", 1)) / fine.get(ss["file"], 1))))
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
            p = max(1, round(p / fine.get(file, 1)))   # a declared fine sheet is judged on its own pixel
            share = P.flat_share(img, p)
            soft = P.soft_alpha(img)
            seen = int((img[..., 3] > 0).sum())
            glow = seen and soft > seen / 2          # a light or a shadow: see-through on purpose, judged on blocks only
            report(share >= least and (soft == 0 or glow),
                   f"{file} (scale {sc}): {share:.1%} of its {p}x{p} blocks flat, "
                   + ("see-through on purpose (a light or a shade)" if glow else f"{soft} soft-edged pixel(s)"))
            if file not in coarse_ok and file not in coarse:
                rx, ry = min_run(img, 1), min_run(img, 0)
                if rx >= 2 * p and ry >= 2 * p:
                    coarse.append(file)
                    print(f"warn  {file}: drawn coarser than the grid (its smallest run of one colour is {rx // p}x{ry // p} "
                          f"game pixels): a small drawing scaled up? Draw it at one cell per game pixel, or list it in "
                          f"metadata.lint.coarse_sprites with the reason")
    cut = []
    for file, (fw, fh, n, ok, px) in sorted(frames.items()):
        full = os.path.join(root, file)
        if not os.path.exists(full):
            continue
        found = {e: f for e, f in cut_edges(P.load_rgba(full), fw, fh, n, px).items() if e not in ok}
        for edge, which in found.items():
            cut.append(file)
            print(f"warn  {file}: frame(s) {', '.join(map(str, which))} cut off at the {edge} edge (fill colours on the frame's "
                  f"edge, not an outline); widen the cell, or list \"{edge}\" in sprite.edge_ok if it touches on purpose")
    if coarse:
        print(f"\n{len(coarse)} sprite sheet(s) drawn coarser than the grid (warnings)")
    if cut:
        print(f"\n{len(set(cut))} sprite sheet(s) look cut off at a frame edge (warnings)")
    print(f"\n{len(bad)} picture(s) fail" if bad else "\nevery picture is drawn in whole, hard game pixels")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
