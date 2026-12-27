#!/usr/bin/env python3
"""Blackmarsh Supermax: every walking room's floor, made from its painting with no human in the loop.

For each room: advkit.floors.floor_mask_from_painting() flood-fills the open floor from a few seed points, reading the
installed 1920x1080 painting on its own 4x pixel grid (real 480x270 VGA pixels), so dithered concrete and tile read
as one colour and the dark outlines stop the fill. Furniture whose colour matches the floor, and the floor BEHIND
furniture (he is always drawn over the painting, CLAUDE.md rule 16), are cut out with `exclude` boxes; floor-level
things he may stand on (a drain grate, a puddle) are let in with `include`. The mask is written as the painting with
its floor pure magenta (backgrounds/floor_masks/<view>.png: the same file an owner would paint), and
advkit.floors.walk_area_from_mask() traces the walk_area 14 units inside it.

Writes scripts/floors.json ({"<view>": {"floor": [...], "blocked": [...]}}); build_adventure.py reads it. No
depth_scale: a pixel-art game never scales its sprites by a non-whole factor.

    python3 scripts/build_floors.py            # masks + floors.json, then checks every room
    python3 scripts/build_floors.py --check    # rebuild in a temp folder; exit 1 if floors.json or a mask would
                                               # change, or a stand point the game needs is off a floor
    python3 scripts/build_floors.py --compare  # also: each new floor against the one in adventure.json

Proof per room (also run by `make.py check`):
    node tools/preview-hotspots.mjs adventures/blackmarsh/adventure.json <view> --floors adventures/blackmarsh/scripts/floors.json \\
         --check --mask adventures/blackmarsh/backgrounds/floor_masks/<view>.png --clean --ghosts --out /tmp/<view>.png
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "../../../tools"))
from advkit import floors  # noqa: E402

BG = os.path.join(ROOT, "backgrounds")
MASKS = os.path.join(BG, "floor_masks")
OUT = os.path.join(HERE, "floors.json")
GRID = 4          # the rooms are 480x270 game pixels installed at 1920x1080: one game pixel = 4x4 painting pixels
# rule 16: 14 units inside the painted floor front and back; sideways about half his stance, because Gus is drawn at
# 2x and his sandals reach 40 units either side of the point his feet stand on (sprites/gus_idle.png, x 20..61 of 80)
INSET = (40, 14)

# Each room: the painting, seeds (960x720 units) on every differently lit patch of floor, and what to cut or add.
# A box is [x, y, w, h] in 960x720 units (a hotspot's box); a furniture box runs from its top down to its base, so
# the floor behind it is cut too.
ROOMS = {
    "cell": dict(
        painting="cell_day.webp",
        # read from the painting before the Dec 19 2026 redraw (the same layout to a fifth of a cell): the redraw's
        # cracks, stains and blue shadows would cut holes in the fill
        layout="raw/cell_day_original.webp",
        seeds=[(480, 640), (400, 690), (700, 640), (560, 560)],
        exclude=[
            # the bunk, from its mattress down to its legs and the floor under it; its right end runs in perspective
            # from the back leg (360, 540) to the front leg (262, 712)
            [[0, 400], [362, 400], [362, 545], [262, 712], [262, 720], [0, 720]],
            [604, 370, 94, 202],       # the toilet, down to its foot: never behind it
        ],
    ),
    # the same cell by night: one room, so it walks on the day painting's mask (the night painting is too dark to
    # tell floor from wall by colour); its mask file is the night painting with that floor in magenta
    "cell_night": dict(painting="cell_night.webp", same_as="cell"),
    "yard": dict(
        painting="yard.webp",
        # read from the painting before the Dec 19 2026 redraw (same layout to half a raw pixel): the redraw's court
        # lines, stains and damp patch round the drain break the concrete's flood
        layout="raw/yard_original.webp",
        seeds=[(480, 650), (300, 600), (650, 600), (480, 705)],
        # the cage's concrete is the floor's grey: cut along the base of the back wall and of both side fences
        exclude=[[0, 0, 960, 546], [[0, 0], [205, 0], [205, 546], [30, 720], [0, 720]],
                 [[755, 0], [960, 0], [960, 720], [795, 546]],
                 [255, 480, 62, 85],        # the dandelion at the wall's foot: never stand behind it
                 [760, 500, 58, 76]],       # the basketball
        include=[[440, 606, 87, 52]],  # the drain grate lies flat in the floor
    ),
    "showers": dict(
        painting="showers.webp",
        layout="raw/showers_original.webp",   # the painting before the Dec 19 2026 redraw (same layout): wet floor
        seeds=[(480, 690), (300, 690), (650, 650), (600, 620)],
        exclude=[[150, 262, 170, 399]],  # the mop cart, down to its wheels (a little wide: his elbow)
        include=[[446, 606, 74, 44]],
    ),
    "chow_hall": dict(
        painting="chow_hall.webp",
        # the floor is found on the owner's painting of the room, plain red and easy to fill: the room was redrawn on
        # exactly its layout (Dec 19 2026) with stains, a drain and teal shadows that would cut holes in the fill
        layout="raw/chow_hall_original.webp",
        seeds=[(540, 620), (540, 700), (420, 580), (700, 560)],
        exclude=[[0, 511, 328, 209],         # the left table and its stools
                 # the right table and its stools, but for a notch of open tile between the table's end and the
                 # near stool, so Gus talks to Ruiz from beside the table, not from the aisle (polish round 8: the
                 # notch 745-777 x 520-600, the walk area 40 units inside it reaching x 737)
                 # Polish round 10 (the independent panel: from the notch's edge his face was a hand from the standing
                 # CO's chest, about 170 units short of Ruiz): the notch runs on under the first stool's seat (it ends
                 # at y 577) and over the second's (it starts at 597), to x 818, so he can stand in front of the CO
                 # with the CO behind him and face Ruiz across the table's end (the walk area reaching x 775 at y 594)
                 [[777, 510], [960, 510], [960, 720], [745, 720], [745, 612], [818, 612], [818, 576], [777, 576]]],
        include=[[745, 520, 32, 80], [745, 576, 73, 36]],   # that notch (its shadow under the table would stop the fill)
    ),
    "chase": dict(
        painting="chase.webp",
        seeds=[(400, 660), (600, 660), (300, 620), (640, 604)],   # the last in the passage's orange light
        exclude=[[822, 380, 80, 312]],       # the right-hand pipe, down to where it meets the floor
    ),
    "chase_dark": dict(painting="chase_dark.webp", same_as="chase"),
}


def room_mask(view, cfg, done, mask_dir=MASKS):
    """The room's floor mask (960x720 bool); writes <mask_dir>/<view>.png. `done` holds the masks made so far."""
    painting = os.path.join(BG, cfg["painting"])
    path = os.path.join(mask_dir, f"{view}.png")
    if cfg.get("same_as"):
        m = done[cfg["same_as"]]
        floors.save_floor_mask(m, painting, path)
        return m
    if cfg.get("layout"):                       # a raw picture of the same layout, read onto the game grid like the room
        import build_backgrounds as BG_
        src = np.asarray(BG_.pixelate(np.asarray(Image.open(os.path.join(BG, cfg["layout"])).convert("RGB")), view))
        m = floors.floor_mask_from_painting(src, cfg["seeds"], grid=GRID, exclude=cfg.get("exclude", []),
                                            include=cfg.get("include", []), tolerance=cfg.get("tolerance", 28))
        floors.save_floor_mask(m, painting, path)
        return m
    return floors.floor_mask_from_painting(painting, cfg["seeds"], grid=GRID, exclude=cfg.get("exclude", []),
                                           include=cfg.get("include", []), tolerance=cfg.get("tolerance", 28), out=path)


def build(mask_dir=MASKS):
    os.makedirs(mask_dir, exist_ok=True)
    result, done = {}, {}
    for view, cfg in ROOMS.items():
        done[view] = room_mask(view, cfg, done, mask_dir)
        result[view] = floors.walk_area_from_mask(done[view], inset=INSET)
    return result


def dump(result):
    return "{\n" + ",\n".join(f'  "{v}": ' + json.dumps(wa, separators=(", ", ": ")) for v, wa in result.items()) + "\n}\n"


def stand_points(adventure, view_id):
    """[(what, x, y)]: where the game puts him in a view (start spot, walk_to, set_view "at" into it)."""
    objs = {o["id"]: o for o in adventure["objects"]}
    view = next(v for v in adventure["views"] if v["id"] == view_id)
    pts = [("start spot", view["character"]["x"], view["character"]["y"])]
    pts += [(f"{i} walk_to", objs[i]["walk_to"]["x"], objs[i]["walk_to"]["y"]) for i in view["objects"]
            if isinstance(objs.get(i, {}).get("walk_to"), dict)]

    def walk(node, where):
        if isinstance(node, dict):
            if node.get("type") == "set_view" and node.get("view") == view_id and isinstance(node.get("at"), dict):
                pts.append((f"set_view at ({where})", node["at"]["x"], node["at"]["y"]))
            for v in node.values():
                walk(v, where)
        elif isinstance(node, list):
            for v in node:
                walk(v, where)
    for o in adventure["objects"]:
        walk(o.get("interactions", []), o["id"])
    for v in adventure["views"]:
        walk(v.get("on_enter", []), v["id"])
    walk(adventure.get("events", []), "events")
    return pts


def on_floor(wa, x, y):
    return floors.point_in(x, y, wa["floor"]) and not any(floors.point_in(x, y, b) for b in wa.get("blocked", []))


def raster(wa):
    import cv2
    m = np.zeros((720, 960), np.uint8)
    cv2.fillPoly(m, [np.array(wa["floor"], np.int32)], 1)
    for b in wa.get("blocked", []):
        cv2.fillPoly(m, [np.array(b, np.int32)], 0)
    return m.astype(bool)


def compare(result, adventure):
    """Old (adventure.json) against new (mask) floors: areas, and where each reaches that the other doesn't."""
    from scipy import ndimage
    for view, wa in result.items():
        old = next(v for v in adventure["views"] if v["id"] == view).get("walk_area")
        if not old:
            print(f"{view}: no floor in adventure.json yet")
            continue
        a, b = raster(old), raster(wa)
        print(f"{view}: old {a.sum():,} sq units, new {b.sum():,} ({b.sum() / max(1, a.sum()):.1f}x); "
              f"new covers {100 * (a & b).sum() / max(1, a.sum()):.0f}% of the old")
        for name, d in (("only old", a & ~b), ("only new", b & ~a)):
            lab, n = ndimage.label(d)
            parts = []
            for i, sl in enumerate(ndimage.find_objects(lab), 1):
                size = int((lab[sl] == i).sum())
                if size >= 300:
                    parts.append(f"x {sl[1].start}-{sl[1].stop} y {sl[0].start}-{sl[0].stop} ({size:,})")
            if parts:
                print(f"    {name}: " + "; ".join(parts))


def main(argv):
    import tempfile
    adventure = json.load(open(os.path.join(ROOT, "adventure.json")))
    if "--check" in argv:
        with tempfile.TemporaryDirectory() as tmp:
            result = build(tmp)
            bad = []
            if not os.path.exists(OUT) or open(OUT).read() != dump(result):
                bad.append("scripts/floors.json is stale: run scripts/build_floors.py")
            for view in ROOMS:
                kept = os.path.join(MASKS, f"{view}.png")
                if not os.path.exists(kept) or not np.array_equal(floors.floor_mask(kept),
                                                                  floors.floor_mask(os.path.join(tmp, f"{view}.png"))):
                    bad.append(f"backgrounds/floor_masks/{view}.png is stale: run scripts/build_floors.py")
    else:
        result = build()
        with open(OUT, "w") as f:
            f.write(dump(result))
        bad = []
        print(f"wrote scripts/floors.json and backgrounds/floor_masks/ ({len(result)} rooms)")
    for view, wa in result.items():
        if not any(v["id"] == view for v in adventure["views"]):
            continue
        for what, x, y in stand_points(adventure, view):
            if not on_floor(wa, x, y):
                bad.append(f"{view}: {what} ({x}, {y}) is off the new floor")
    if "--compare" in argv:
        compare(result, adventure)
    for b in bad:
        print("FLOOR", b)
    print("floors: ok" if not bad else f"floors: {len(bad)} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
