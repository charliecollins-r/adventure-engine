"""advkit.refs: true-size reference pictures, read from the scenario so they never lie about size.

Gemini draws a figure at whatever size the reference shows (docs/ART_GUIDE.md -> Reference Pictures at True Size).
A reference made by hand copies the floor's depth formula and drifts when the floor changes; this one reads
`character.scale`, the sprite set's frame and `walk_area.depth_scale` from scenario.json, draws the room the way
the game does (with any state sprites laid on), pastes each figure at its in-game size with its feet where you say,
and crops and enlarges the result for the prompt.

    from advkit import refs
    img = refs.true_size("scenario.json", "attic", at=(392, 462),               # Tilly on the door's threshold
                         layers=["door_open", "chest_open"],                     # objects drawn as in the game
                         extras=[("biscuit_loaf", (858, 660))],                  # another sprite object, placed
                         crop=(380, 250, 840, 560), zoom=2)
    img.save("sprites/raw/ref_door_walkout.png")

Positions are 960x720 units (feet = bottom centre). `crop` is a box in 960x720 units. `guides=True` draws thin
lines at the hero's head and soles across the crop (for a pose that must line up with him). `scale_at=(x, y)` sizes
the hero by the floor at another spot: for a pose standing ON furniture, put `at` on its top and `scale_at` on the
floor in front of it. Pixel-art games
(`setting.pixel_art`) are scaled with nearest-neighbour and whole factors. Needs Pillow.
"""
import json
import os

from PIL import Image, ImageDraw

__all__ = ["depth_at", "hero_height", "true_size"]


def depth_at(walk_area, x, y):
    """The floor's depth scale at (x, y): walk_area.depth_scale (far/near with far_y/near_y, or far_at/near_at
    points), times walk_area.scale; 1 without one. The same formula the engine uses."""
    wa = walk_area or {}
    ds = wa.get("depth_scale")
    k = wa.get("scale", 1)
    if not ds:
        return k
    if ds.get("far_at") and ds.get("near_at"):
        (fx, fy), (nx, ny) = ds["far_at"], ds["near_at"]
        dx, dy = nx - fx, ny - fy
        t = ((x - fx) * dx + (y - fy) * dy) / ((dx * dx + dy * dy) or 1)
    else:
        t = (y - ds["far_y"]) / ((ds["near_y"] - ds["far_y"]) or 1)
    t = max(0.0, min(1.0, t))
    return k * (ds["far"] + (ds["near"] - ds["far"]) * t)


def _set(scenario, name=None):
    ch = scenario["character"]
    sets = ch.get("sprite_sets", {})
    ss = sets.get(name) or sets.get("idle") or next(iter(sets.values()))
    fw = ss.get("frame_width", ch.get("frame_width"))
    fh = ss.get("frame_height", ch.get("frame_height"))
    return ss, fw, fh, ss.get("scale", ch.get("scale", 1))


def hero_height(scenario, view_id, at, sprite_set=None):
    """The hero's drawn height at `at` in 960x540 viewport pixels (frame height x scale x depth there)."""
    view = next(v for v in scenario["views"] if v["id"] == view_id)
    _, _, fh, sc = _set(scenario, sprite_set or (view.get("character") or {}).get("sprite_set"))
    return fh * sc * depth_at(view.get("walk_area"), *at)


def _frame(path, fw, fh, col=0, row=0):
    return Image.open(path).convert("RGBA").crop((col * fw, row * fh, (col + 1) * fw, (row + 1) * fh))


def true_size(scenario, view_id, at=None, sprite_set=None, col=0, row=0, layers=(), extras=(), crop=None, zoom=2,
              guides=False, root=None, scale_at=None):
    """The room as the game draws it, the hero pasted at his in-game size with his feet at `at` (None: no hero),
    sized by the floor's depth at `scale_at` (default `at`; give the floor spot in front of a chest or chair when the
    feet stand on top of it, so he keeps the size he has standing beside it),
    `layers` (object ids) drawn at their anchors, `extras` [(object id, (x, y))] drawn moved to (x, y), cropped to
    `crop` (960x720 box) and enlarged `zoom` times. Returns an RGB PIL image."""
    if isinstance(scenario, str):
        root = root or os.path.dirname(os.path.abspath(scenario))
        with open(scenario, encoding="utf-8") as f:
            scenario = json.load(f)
    root = root or "."
    pixel = bool((scenario.get("setting") or {}).get("pixel_art"))
    rs = Image.NEAREST if pixel else Image.LANCZOS
    view = next(v for v in scenario["views"] if v["id"] == view_id)
    room = Image.open(os.path.join(root, view["background_file"])).convert("RGBA")
    W, H = room.size
    ux, uy = W / 960, H / 720          # painting pixels per 960x720 unit
    vp = W / 960                       # painting pixels per 960x540 viewport pixel (a 16:9 painting)
    objs = {o["id"]: o for o in scenario.get("objects", [])}

    def paste(img, fig, x, y, k):
        w, h = fig.width * k * vp, fig.height * k * vp
        if pixel and abs(w / fig.width - round(w / fig.width)) < 0.05:
            w, h = fig.width * round(w / fig.width), fig.height * round(h / fig.height)
        f = fig.resize((max(1, round(w)), max(1, round(h))), rs)
        img.alpha_composite(f, (round(x * ux - f.width / 2), round(y * uy - f.height)))
        return f.height

    def draw_obj(oid, pos=None):
        o = objs[oid]
        sp = o["sprite"]
        fig = _frame(os.path.join(root, sp["file"]), sp["frame_width"], sp["frame_height"])
        x, y = pos or (o["position"]["x"], o["position"]["y"])
        paste(room, fig, x, y, sp.get("scale", 1))

    for oid in layers:
        draw_obj(oid)
    for oid, pos in extras:
        draw_obj(oid, pos)
    head = sole = None
    if at is not None:
        ss, fw, fh, sc = _set(scenario, sprite_set or (view.get("character") or {}).get("sprite_set"))
        fig = _frame(os.path.join(root, ss["file"]), fw, fh, col, row)
        h = paste(room, fig, at[0], at[1], sc * depth_at(view.get("walk_area"), *(scale_at or at)))
        sole = at[1] * uy
        head = sole - h
    img = room.convert("RGB")
    if guides and head is not None:
        d = ImageDraw.Draw(img)
        for yy, colr in ((head, (255, 60, 60)), (sole, (60, 220, 255))):
            d.line([(0, yy), (W, yy)], fill=colr, width=max(1, round(W / 960)))
    if crop:
        x0, y0, x1, y1 = crop
        img = img.crop((round(x0 * ux), round(y0 * uy), round(x1 * ux), round(y1 * uy)))
    if zoom and zoom != 1:
        img = img.resize((round(img.width * zoom), round(img.height * zoom)), Image.NEAREST if pixel else Image.LANCZOS)
    return img
