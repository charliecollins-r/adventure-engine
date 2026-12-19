"""advkit.refs: true-size reference pictures, read from the adventure so they never lie about size.

Gemini draws a figure at whatever size the reference shows (docs/ART_GUIDE.md -> Reference Pictures at True Size).
A reference made by hand copies the floor's depth formula and drifts when the floor changes; this one reads
`character.scale`, the sprite set's frame and `walk_area.depth_scale` from adventure.json, draws the room the way
the game does (with any state sprites laid on), pastes each figure at its in-game size with its feet where you say,
and crops and enlarges the result for the prompt.

    from advkit import refs
    img = refs.true_size("adventure.json", "attic", at=(392, 462),               # Tilly on the door's threshold
                         layers=["door_open", "chest_open"],                     # objects drawn as in the game
                         extras=[("biscuit_loaf", (858, 660))],                  # another sprite object, placed
                         crop=(380, 250, 840, 560), zoom=2)
    img.save("sprites/raw/ref_door_walkout.png")

Positions are 960x720 units (feet = bottom centre). `crop` is a box in 960x720 units. `guides=True` draws thin
lines at the hero's head and soles across the crop (for a pose that must line up with him). `scale_at=(x, y)` sizes
the hero by the floor at another spot: for a pose standing ON furniture, put `at` on its top and `scale_at` on the
floor in front of it. Pixel-art games
(`setting.pixel_art`) are scaled with nearest-neighbour and whole factors. Needs Pillow.

The walk guide: six stick-leg cells (stride near, settle, pass, stride far, settle, pass) with the head, chin and sole
lines ruled across, attached to a walk-sheet prompt so the legs and the height come out right the first time (the
agent guide, "Walking: the standard method"). The standing leg is drawn solid with its foot flat on the sole line,
the swinging leg lighter with its boot just off the ground. `gait()` is the same cycle as numbers (feet x and lift
per frame), shared with advkit.sprites.standin_hero so the stand-in hero walks the way the guide asks.

    refs.walk_guide(480, out="sprites/raw/walk_guide.png")     # a 480 px tall figure, six cells
"""
import json
import math
import os

from PIL import Image, ImageDraw

__all__ = ["depth_at", "hero_height", "true_size", "gait", "body_rise", "walk_guide", "WALK_FRAMES"]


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


def _set(adventure, name=None):
    ch = adventure["character"]
    sets = ch.get("sprite_sets", {})
    ss = sets.get(name) or sets.get("idle") or next(iter(sets.values()))
    fw = ss.get("frame_width", ch.get("frame_width"))
    fh = ss.get("frame_height", ch.get("frame_height"))
    return ss, fw, fh, ss.get("scale", ch.get("scale", 1))


def hero_height(adventure, view_id, at, sprite_set=None):
    """The hero's drawn height at `at` in 960x540 viewport pixels (frame height x scale x depth there)."""
    view = next(v for v in adventure["views"] if v["id"] == view_id)
    _, _, fh, sc = _set(adventure, sprite_set or (view.get("character") or {}).get("sprite_set"))
    return fh * sc * depth_at(view.get("walk_area"), *at)


def _frame(path, fw, fh, col=0, row=0):
    return Image.open(path).convert("RGBA").crop((col * fw, row * fh, (col + 1) * fw, (row + 1) * fh))


def true_size(adventure, view_id, at=None, sprite_set=None, col=0, row=0, layers=(), extras=(), crop=None, zoom=2,
              guides=False, root=None, scale_at=None):
    """The room as the game draws it, the hero pasted at his in-game size with his feet at `at` (None: no hero),
    sized by the floor's depth at `scale_at` (default `at`; give the floor spot in front of a chest or chair when the
    feet stand on top of it, so he keeps the size he has standing beside it),
    `layers` (object ids) drawn at their anchors, `extras` [(object id, (x, y))] drawn moved to (x, y), cropped to
    `crop` (960x720 box) and enlarged `zoom` times. Returns an RGB PIL image."""
    if isinstance(adventure, str):
        root = root or os.path.dirname(os.path.abspath(adventure))
        with open(adventure, encoding="utf-8") as f:
            adventure = json.load(f)
    root = root or "."
    pixel = bool((adventure.get("setting") or {}).get("pixel_art"))
    rs = Image.NEAREST if pixel else Image.LANCZOS
    view = next(v for v in adventure["views"] if v["id"] == view_id)
    room = Image.open(os.path.join(root, view["background_file"])).convert("RGBA")
    W, H = room.size
    ux, uy = W / 960, H / 720          # painting pixels per 960x720 unit
    vp = W / 960                       # painting pixels per 960x540 viewport pixel (a 16:9 painting)
    objs = {o["id"]: o for o in adventure.get("objects", [])}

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
        ss, fw, fh, sc = _set(adventure, sprite_set or (view.get("character") or {}).get("sprite_set"))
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


# ── the walk guide ───────────────────────────────────────────────────────────────────────────────────────────────
WALK_FRAMES = ("stride, near leg in front", "settle", "pass", "stride, far leg in front", "settle", "pass")

def gait(columns=6, stride=1.0, lift=0.06):
    """The standard walk cycle as numbers: per frame, ((near_x, near_lift), (far_x, far_lift), standing), feet x in
    units of `stride` from the hip (+ is forward, the way he walks), lift above the sole line in the same units as
    `lift`, `standing` "near" or "far" (the leg whose foot is planted). The planted foot moves back exactly stride /
    (columns / 2) a frame, so a footfall of walk_speed x (columns / 2) / frame_rate equal to the drawn stride never
    slides. Strides (both feet down, widest) on 0 and columns / 2: the near leg in front on 0, the far leg on
    columns / 2. In between, the back foot peels off heel first (settle), then swings through low and passes the
    standing leg (pass). `columns` is even, at least 4."""
    if columns < 4 or columns % 2:
        raise ValueError("gait: columns must be even and at least 4 (strides on 0 and columns / 2)")
    half = columns // 2

    def leg(k):
        """(x, lift, planted) of a leg that is the front leg of the stride on frame 0, at frame k of the cycle."""
        k %= columns
        if k <= half:                                   # planted: front of the stride to the back of the next
            return 0.5 - k / half, 0.0, k < half
        t = (k - half) / half                           # swinging back to front, 0 < t < 1
        x = -0.5 + t * t * (3 - 2 * t)                  # leaves slowly (heel first), passes quickly, reaches out
        # heel-first: low on the settle, highest (still low) as it passes the standing leg
        return x - 0.12 * (1 - t) * (t < 0.5), min(lift, lift * math.sin(math.pi * t) * 1.5 * t / 0.866), False

    out = []
    for k in range(columns):
        nx, nl, np_ = leg(k)
        fx, fl, _ = leg(k + half)
        out.append(((nx * stride, nl), (fx * stride, fl), "near" if np_ or k == 0 else "far"))
    return out


def _leg_points(hip, foot, seg, forward=1):
    """Hip, knee and ankle of a two-segment leg reaching from `hip` to `foot` (x, y; y down), the knee bent forward."""
    hx, hy = hip
    fx, fy = foot
    d = math.hypot(fx - hx, fy - hy)
    d = min(d, 2 * seg - 1e-6)
    mx, my = (hx + fx) / 2, (hy + fy) / 2
    h = math.sqrt(max(seg * seg - (d / 2) ** 2, 0))
    ux, uy = (fx - hx) / (d or 1), (fy - hy) / (d or 1)
    px, py = -uy, ux                                    # perpendicular; pick the side the knee bends to
    if px * forward < 0:
        px, py = -px, -py
    return (hx, hy), (mx + px * h, my + py * h), (fx, fy)


def body_rise(near_x, near_lift, far_x, far_lift, stride, height, hip_frac=0.53, foot_frac=0.035):
    """(rise, hip_y, seg) for one frame of gait() drawn on a figure `height` tall whose head top is at y 0 and soles at
    y `height`: the standing leg stays nearly straight, so the body rides up a little as it passes over it (`rise`,
    0 on a stride frame), the hip is at `hip_y` and each leg segment is `seg` long."""
    sole = height * (1 - foot_frac)
    hip_rest = hip_frac * height
    leg = math.hypot(stride / 2, sole - hip_rest)
    planted = [abs(x) for x, lift in ((near_x, near_lift), (far_x, far_lift)) if lift < 1e-6] or [stride / 2]
    hip_y = sole - math.sqrt(max(leg * leg - max(planted) ** 2, 1.0))
    return hip_rest - hip_y, hip_y, leg / 2 * 1.02


def walk_guide(height_px, head_frac=0.21, columns=6, out=None, stride_frac=0.25, lift_frac=0.05):
    """A stick-leg walk guide for a `height_px` tall figure: `columns` cells side by side (stride near, settle, pass,
    stride far, settle, pass for six), each with a head oval, a body line and two legs walking to the right, and three
    lines ruled across every cell: the top of the head (red), the chin (`head_frac` of the height down, orange) and
    the soles (blue). The near leg is dark and the far leg pale; the standing leg's foot is a solid block flat on the
    sole line, the swinging leg's boot an outline just off it (`lift_frac` of the height at most: a low swing). The
    stride between the feet on a stride frame is `stride_frac` of the height (a quarter: the agent guide's footfall).
    The body rides up a little over the standing leg (body_rise). No words or numbers on it (Gemini copies them). Returns an RGB PIL image; saved as PNG at `out` when given."""
    H = int(height_px)
    if H < 40:
        raise ValueError("walk_guide: height_px is too small to draw (at least 40)")
    cw = round(H * 0.62)
    top_pad, bot_pad = round(H * 0.08), round(H * 0.06)
    W, HH = cw * columns, H + top_pad + bot_pad
    img = Image.new("RGB", (W, HH), (255, 255, 255))
    d = ImageDraw.Draw(img)
    lw = max(2, round(H / 90))
    head_y, sole_y = top_pad, top_pad + H
    chin_y = head_y + round(head_frac * H)
    for y, c in ((head_y, (220, 50, 50)), (chin_y, (240, 150, 30)), (sole_y, (40, 110, 230))):
        d.line([(0, y), (W, y)], fill=c, width=lw)
    for i in range(1, columns):
        d.line([(i * cw, 0), (i * cw, HH)], fill=(200, 200, 200), width=1)
    stride = stride_frac * H
    foot_l, foot_h = round(H * 0.11), max(3, round(H * 0.035))
    for k, ((nx, nl), (fx, fl), standing) in enumerate(gait(columns, stride, lift_frac * H)):
        cx = k * cw + cw / 2 - stride * 0.05
        rise, hip_y, seg = body_rise(nx, nl, fx, fl, stride, H)
        hy, cy = head_y - rise, chin_y - rise
        hw = (chin_y - head_y) * 0.42
        d.ellipse([cx - hw, hy, cx + hw, cy], outline=(30, 30, 30), width=lw)
        d.line([(cx, cy), (cx, hip_y + top_pad)], fill=(30, 30, 30), width=lw * 2)
        for x, lift, near in ((fx, fl, False), (nx, nl, True)):
            col = (25, 25, 25) if near else (150, 150, 150)
            ax, ay = cx + x, sole_y - foot_h - lift
            h_, k_, a_ = _leg_points((cx, hip_y + top_pad), (ax, ay), seg)
            d.line([h_, k_, a_], fill=col, width=lw * 2, joint="curve")
            box = [ax - foot_l * 0.3, ay, ax + foot_l * 0.7, ay + foot_h]
            if lift < 0.5:                              # on the ground: the standing foot (both on a stride)
                d.rectangle(box, fill=col)
            else:
                d.rectangle(box, outline=col, width=max(1, lw // 2))
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        img.save(out)
    return img
