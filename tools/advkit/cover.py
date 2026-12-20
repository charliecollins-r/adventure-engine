"""Community-card covers: a room drawn as the player first sees it (`room_as_played`: the painting with every sprite
that is showing, at its in-game place, size and layer), a collage of rooms cut on a slant, and the hero drawn into a
painting at the size he is in the game. Used by each adventure's scripts/build_cover.py.

    from advkit.cover import room_as_played, collage
    attic = room_as_played("adventure.json", "attic", hero=True)          # props as the game starts, Tilly on her spot
    cell = room_as_played("adventure.json", "cell", state={"dev_skip": 0})  # the room after a dev_skip's effects
    collage([(attic, 960), (cell, 900)], "covers/cover_collage.webp")

A cover that leaves the pickups out gives the puzzle away (the owner: "show them with the sprites on, so we don't
give away that you can pick them up"), so every cover starts from `room_as_played`, never from the bare painting.
"""
import json
import math
import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .refs import depth_at

GOLD = (196, 160, 72)


def fit_height(img, h, nearest=False):
    """The painting scaled to `h` pixels tall (nearest for pixel art, so its pixels stay hard)."""
    if img.height == h:
        return img
    return img.resize((round(img.width * h / img.height), h), Image.NEAREST if nearest else Image.LANCZOS)


def hero(img, sheet, cols, rows, height, feet, row=0, col=0, nearest=False, shadow=(0.6, 0.15, 0.45)):
    """Draw one frame of a sprite sheet into `img` (RGB, changed in place) with its feet (bottom centre) at `feet`,
    scaled to `height` pixels tall. shadow = (width as a share of the frame's drawn width, height as a share of the
    shadow's width, opacity), a soft ellipse under the feet; None for none."""
    s = Image.open(sheet).convert('RGBA')
    fw, fh = s.width // cols, s.height // rows
    f = s.crop((col * fw, row * fh, (col + 1) * fw, (row + 1) * fh))
    w = round(fw * height / fh)
    f = f.resize((w, round(height)), Image.NEAREST if nearest else Image.LANCZOS)
    x, y = round(feet[0] - w / 2), round(feet[1] - height)
    if shadow:
        sw = w * shadow[0]; sh = sw * shadow[1]
        m = Image.new('L', img.size, 0)
        ImageDraw.Draw(m).ellipse([feet[0] - sw / 2, feet[1] - sh / 2, feet[0] + sw / 2, feet[1] + sh / 2], fill=round(255 * shadow[2]))
        m = m.filter(ImageFilter.GaussianBlur(sh / 3))
        img.paste(Image.new('RGB', img.size, (0, 0, 0)), (0, 0), m)
    img.paste(f, (x, y), f)
    return img


def collage(panels, out, size=None, slant=None, bg=(10, 9, 7), quality=92, layout="row", nearest=False):
    """Cut rooms onto one cover on a slant, divide them with a dark-gold line and save `out` (None: just return it).

    layout "row" (the landscape cover, size 1920x1080): panels are [(RGB image `size[1]` tall, the x in it that sits
    at the panel's centre)], side by side, cut on slanted vertical lines. One panel is a plain crop centred on its x.

    layout "stack" (the portrait cover the Play page's upright cards show, size 1080x1728 by default): panels are
    stacked top to bottom, cut on slanted horizontal lines, each a room scaled to the cover's width times its zoom.
    A panel is (room, cx) or (room, cx, cy) or (room, cx, cy, zoom), in the room's own pixels: (cx, cy) sits at the
    band's centre (cy defaults to the room's middle, zoom to 1: the whole width of the room; a room too short for its
    band at that zoom is zoomed in until it fills it). nearest: pixel art
    (scale nearest-neighbour; pick a width and zoom that keep its grid whole, e.g. 1440 for a 480-wide game drawn
    1920 wide).

    layout "card" (the cover the Play page's cards show today, size 686x1384 by default): ONE room, no cuts. A tall
    slice of it, centred on the panel's cx (room pixels), fills the card's top `CARD_ROOM_SHARE` and fades into `bg`
    under the card's title, chips and buttons. A room 1080 tall (room_as_played at zoom 2) is drawn at its own size,
    so pixel art keeps its grid; panel (room, cx) or (room, cx, cy, zoom) as in "stack". Zoomed in, the slice keeps
    the room's floor unless cy is given (room pixels, a spec panel's `middle`): then (cx, cy) sits at the slice's middle,
    so a card can be a close shot of a creature, a door or a window. Keep zoom a whole step of a pixel-art grid
    (a 480-wide game drawn 1920 wide: 1.25, 1.5, 2; 320 wide: 1.5, 2)."""
    if layout == "card":
        return _card(panels, out, size or CARD_SIZE, bg, quality, nearest)
    if layout == "stack":
        return _stack(panels, out, size or (1080, 1728), 70 if slant is None else slant, bg, quality, nearest)
    W, H = size or (1920, 1080)
    slant = 110 if slant is None else slant
    canvas = Image.new('RGB', (W, H), bg)
    n = len(panels)
    edges = [round(W * i / n) for i in range(n + 1)]
    for i, (room, cx) in enumerate(p[:2] for p in panels):
        mid = (edges[i] + edges[i + 1]) / 2
        shifted = Image.new('RGB', (W, H), bg)
        shifted.paste(room, (-int(round(cx - mid)), 0))
        lx0 = edges[i] + (slant / 2 if i else -slant); lx1 = edges[i] - (slant / 2 if i else slant)
        rx0 = edges[i + 1] + (slant / 2 if i < n - 1 else slant); rx1 = edges[i + 1] - (slant / 2 if i < n - 1 else -slant)
        mask = Image.new('L', (W, H), 0)
        ImageDraw.Draw(mask).polygon([(lx0, 0), (rx0, 0), (rx1, H), (lx1, H)], fill=255)
        canvas.paste(shifted, (0, 0), mask)
    d = ImageDraw.Draw(canvas)
    for x in edges[1:-1]:
        top, bot = (x + slant / 2, 0), (x - slant / 2, H)
        d.line([top, bot], fill=bg, width=14)
        d.line([top, bot], fill=GOLD, width=4)
    if out:
        canvas.save(out, quality=quality)
    return canvas


CARD_SIZE = (686, 1384)   # the card's shape (about 1:2); a 1080-tall room fills its top 78% unscaled
CARD_ROOM_SHARE = 1080 / 1384
CARD_FADE = 0.16          # the share of the room's slice that fades into the card's dark


def _card(panels, out, size, bg, quality, nearest):
    if len(panels) != 1:
        raise ValueError(f"the card layout shows one room, got {len(panels)} panels")
    p = panels[0]
    room, cx = p[0], p[1]
    zoom = p[3] if len(p) > 3 and p[3] is not None else 1.0
    W, H = size
    band = round(H * CARD_ROOM_SHARE)
    k = band * zoom / room.height
    rw, rh = round(room.width * k), round(room.height * k)
    if rw < W:
        raise ValueError(f"the room is {rw} px wide at this zoom, the card {W}: zoom in or make the card narrower")
    scaled = room if (rw, rh) == room.size else room.resize((rw, rh), Image.NEAREST if nearest else Image.LANCZOS)
    x0 = min(rw - W, max(0, round(cx * k - W / 2)))                    # never past the room's sides
    cy = p[2] if len(p) > 2 else None
    if cy is None:
        y0 = rh - band                                                 # zoomed in: keep the floor, crop the ceiling
    else:
        y0 = min(rh - band, max(0, round(cy * k - band / 2)))          # zoomed in on a subject: (cx, cy) at the middle
    canvas = Image.new('RGB', (W, H), bg)
    canvas.paste(scaled.crop((x0, y0, x0 + W, y0 + band)), (0, 0))
    fade = max(1, round(band * CARD_FADE))
    t = np.clip((np.arange(H) - (band - fade)) / max(1, fade - 1), 0, 1)[:, None, None]   # dark by the slice's last row
    a = np.asarray(canvas, dtype=np.float32)
    a = a * (1 - t) + np.array(bg, dtype=np.float32) * t
    canvas = Image.fromarray(np.round(a).astype(np.uint8))
    if out:
        canvas.save(out, quality=quality)
    return canvas


def _stack(panels, out, size, slant, bg, quality, nearest):
    W, H = size
    canvas = Image.new('RGB', (W, H), bg)
    n = len(panels)
    edges = [round(H * i / n) for i in range(n + 1)]
    # a divider runs from (0, y + slant/2) down-left to up-right (W, y - slant/2), as the row layout's lean
    for i, p in enumerate(panels):
        room, cx = p[0], p[1]
        cy = p[2] if len(p) > 2 and p[2] is not None else room.height / 2
        zoom = p[3] if len(p) > 3 and p[3] is not None else 1.0
        mid = (edges[i] + edges[i + 1]) / 2
        reach = min(H, edges[i + 1] + slant / 2) - max(0, edges[i] - slant / 2)   # the band's height, slant included
        k = W * zoom / room.width
        if room.height * k < reach - 0.5:                              # a short room would leave the band's corners bare
            if nearest:
                raise ValueError(f"panel {i}: the room is {room.height * k:.0f} px tall at this zoom, the band {reach:.0f}; "
                                 "make the cover shorter (size) or zoom in by a whole step of its pixel grid")
            k = reach / room.height
        rw, rh = round(room.width * k), round(room.height * k)
        scaled = room if (rw, rh) == room.size else room.resize((rw, rh), Image.NEAREST if nearest else Image.LANCZOS)
        x = round(W / 2 - cx * k)
        x = min(0, max(W - rw, x))                                     # never show past the room's sides
        y = round(mid - cy * k)
        top = max(0, edges[i] - slant / 2)                             # the band's reach on the cover, slant included
        y = min(round(top), max(round(top + reach) - rh, y))           # nor past its top or bottom
        shifted = Image.new('RGB', (W, H), bg)
        shifted.paste(scaled, (x, y))
        t0 = edges[i] + (slant / 2 if i else -slant); t1 = edges[i] - (slant / 2 if i else slant)
        b0 = edges[i + 1] + (slant / 2 if i < n - 1 else slant); b1 = edges[i + 1] - (slant / 2 if i < n - 1 else -slant)
        mask = Image.new('L', (W, H), 0)
        ImageDraw.Draw(mask).polygon([(0, t0), (W, t1), (W, b1), (0, b0)], fill=255)
        canvas.paste(shifted, (0, 0), mask)
    d = ImageDraw.Draw(canvas)
    for y in edges[1:-1]:
        left, right = (0, y + slant / 2), (W, y - slant / 2)
        d.line([left, right], fill=bg, width=14)
        d.line([left, right], fill=GOLD, width=4)
    if out:
        canvas.save(out, quality=quality)
    return canvas


def _panel(img, p):
    """The collage tuple for spec panel p: (room, centre) or, stacked, (room, centre, middle, zoom)."""
    return (img, p["centre"], p.get("middle"), p.get("zoom"))


def _collage_args(spec, pixel=False):
    layout = spec.get("layout", "row")
    return dict(layout=layout, size=tuple(spec["size"]) if spec.get("size") else None, slant=spec.get("slant"),
                nearest=pixel and layout in ("stack", "card"))


# ── The room as the game draws it ─────────────────────────────────────────────────────────────────────────────────
# Mirrors client/src/components/GameView.tsx, SpriteObject.tsx and CharacterSprite.tsx: the painting fills the
# 960x540 picture with object-fit cover (or view.background_fit "contain"); an object's sprite is drawn with its feet
# (bottom centre) at (x, y * 0.75), fw x fh x scale picture pixels; walking views sort sprites and the hero by their
# base (layer "floor" under everything, "front" over everything), other views draw them in the view's object order.

CHAR_FRONT_Z, OBJ_FRONT_Z = 1500, 1600


def _depth_z(y):
    return 10 + 2 * round(max(0, min(720, y)) * (540 / 720))


def _truthy_conditions(conds, st):
    return all(_condition(c, st) for c in (conds or []))


def _condition(c, st):
    t = c.get("type")
    if t == "flag_is":
        return st["flags"].get(c.get("flag")) == c.get("value", "true")
    if t == "flag_not":
        return st["flags"].get(c.get("flag")) != c.get("value", "true")
    if t == "object_state":
        return st["states"].get(c.get("object")) == c.get("state")
    if t == "has_item":
        return c.get("item") in st["items"]
    if t == "not_has_item":
        return c.get("item") not in st["items"]
    if t == "view_is":
        return st["view"] == c.get("view")
    if t == "not_in_view":
        return st["view"] != c.get("view")
    if t == "all_of":
        return all(_condition(x, st) for x in c.get("conditions", []))
    if t == "any_of":
        return any(_condition(x, st) for x in c.get("conditions", []))
    return False                     # clock, meters, patrols...: not modelled; a cover is a still moment


def _apply(effects, st):
    """The state-changing effects a cover cares about (flags, object states, visibility, items, conditionals)."""
    for e in effects or []:
        t = e.get("type")
        if t == "set_flag":
            st["flags"][e["flag"]] = e.get("value", "true")
        elif t == "set_state":
            st["states"][e["object"]] = e["state"]
        elif t == "show_object":
            st["visible"][e["object"]] = True
        elif t == "hide_object":
            st["visible"][e["object"]] = False
        elif t == "add_item":
            st["items"].add(e["item"])
        elif t == "remove_item":
            st["items"].discard(e["item"])
        elif t == "conditional_effect":
            _apply(e.get("then") if _truthy_conditions(e.get("when"), st) else e.get("else"), st)


def play_state(adventure, view_id, state=None, on_enter=True):
    """The game state a cover draws: flags, object states, visibility and items as the game starts (adventure.flags,
    initial_state, initially_visible), then `state`, then the view's on_enter effects (on_enter=True).
    state: {"dev_skip": n} (that setting.dev_skip entry's effects), {"effects": [...]}, and/or direct overrides
    {"flags": {...}, "states": {...}, "visible": {obj: bool}, "items": [...]}."""
    st = {"view": view_id, "flags": dict(adventure.get("flags") or {}), "items": set(),
          "states": {o["id"]: o.get("initial_state", "default") for o in adventure.get("objects", [])},
          "visible": {o["id"]: o.get("initially_visible") is not False for o in adventure.get("objects", [])}}
    state = state or {}
    if "dev_skip" in state:
        _apply(((adventure.get("setting") or {}).get("dev_skip") or [])[state["dev_skip"]].get("effects"), st)
    _apply(state.get("effects"), st)
    st["flags"].update(state.get("flags") or {})
    st["states"].update(state.get("states") or {})
    st["visible"].update(state.get("visible") or {})
    st["items"].update(state.get("items") or [])
    st["view"] = view_id                    # a dev_skip's set_view never moves the room being drawn
    if on_enter:
        view = next(v for v in adventure["views"] if v["id"] == view_id)
        _apply(view.get("on_enter"), st)
    return st


# CSS filter functions (Filter Effects spec matrices), for sprite.filter and view.sprite_filter
def _css_filter(rgb, spec):
    a = rgb.astype(np.float32) / 255
    for fn, arg in re.findall(r"([a-z-]+)\(([^)]*)\)", spec or ""):
        arg = arg.strip()
        v = float(arg[:-1]) / 100 if arg.endswith("%") else float(arg[:-3]) if arg.endswith("deg") else float(arg)
        if fn == "brightness":
            a = a * v
        elif fn == "contrast":
            a = (a - 0.5) * v + 0.5
        elif fn in ("saturate", "grayscale", "sepia", "hue-rotate"):
            if fn == "saturate":
                s = v
                m = [[.213 + .787 * s, .715 - .715 * s, .072 - .072 * s], [.213 - .213 * s, .715 + .285 * s, .072 - .072 * s],
                     [.213 - .213 * s, .715 - .715 * s, .072 + .928 * s]]
            elif fn == "grayscale":
                g = 1 - min(1, v)
                m = [[.2126 + .7874 * g, .7152 - .7152 * g, .0722 - .0722 * g], [.2126 - .2126 * g, .7152 + .2848 * g, .0722 - .0722 * g],
                     [.2126 - .2126 * g, .7152 - .7152 * g, .0722 + .9278 * g]]
            elif fn == "sepia":
                g = 1 - min(1, v)
                m = [[.393 + .607 * g, .769 - .769 * g, .189 - .189 * g], [.349 - .349 * g, .686 + .314 * g, .168 - .168 * g],
                     [.272 - .272 * g, .534 - .534 * g, .131 + .869 * g]]
            else:
                c, s = math.cos(math.radians(v)), math.sin(math.radians(v))
                m = [[.213 + c * .787 - s * .213, .715 - c * .715 - s * .715, .072 - c * .072 + s * .928],
                     [.213 - c * .213 + s * .143, .715 + c * .285 + s * .140, .072 - c * .072 - s * .283],
                     [.213 - c * .213 - s * .787, .715 - c * .715 + s * .715, .072 + c * .928 + s * .072]]
            a = a @ np.array(m, dtype=np.float32).T
        a = np.clip(a, 0, 1)
    return (a * 255 + 0.5).astype(np.uint8)


def _filtered(fig, spec):
    if not spec or spec == "none":
        return fig
    arr = np.asarray(fig).copy()
    arr[..., :3] = _css_filter(arr[..., :3], spec)
    return Image.fromarray(arr, "RGBA")


def _shadow(img, cx, cy, w, h, color_opacity, k):
    """The game's soft ellipse shadow (a radial gradient, solid to 40%), centred on (cx, cy) picture pixels x k."""
    if w <= 0 or h <= 0:
        return
    m = Image.new("L", img.size, 0)
    rx, ry = w * k / 2, h * k / 2
    ImageDraw.Draw(m).ellipse([cx * k - rx * 0.7, cy * k - ry * 0.7, cx * k + rx * 0.7, cy * k + ry * 0.7], fill=round(255 * color_opacity))
    m = m.filter(ImageFilter.GaussianBlur(max(0.5, ry * 0.35)))
    black = Image.new("RGBA", img.size, (0, 0, 0, 0))
    black.putalpha(m)
    img.alpha_composite(black)


def _rgba_alpha(color, default=0.5):
    mm = re.match(r"rgba?\(([^)]*)\)", color or "")
    if mm:
        parts = [p.strip() for p in mm.group(1).split(",")]
        return float(parts[3]) if len(parts) > 3 else 1.0
    return default


def _lights(canvas, lighting, t, zoom):
    """The room's ambient lighting (AmbientCanvas.tsx): soft radial glows laid over the painting, under the sprites,
    as they are `t` seconds in (pulse) on the first flicker step."""
    if not lighting or not lighting.get("lights"):
        return
    W, H = canvas.size
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    out = np.asarray(canvas).astype(np.float32) / 255
    rgb, a0 = out[..., :3], out[..., 3:]
    seed = 0.1
    mul = 0.92 + 0.08 * math.sin(seed * 7.3) * math.sin(seed * 13.1) if lighting.get("flicker") else 1
    for L in lighting["lights"]:
        ph = L.get("phase", 0) or 0
        sp, amt = float(L.get("pulse_speed", 0) or 0), float(L.get("pulse_amount", 0) or 0)
        pulse = (math.sin(t * sp * math.pi * 2 + ph) + math.sin(t * sp * 1.7 * math.pi * 2 + ph + 1.3) * 0.3) / 1.3
        alpha = (L["alpha"] + L["alpha"] * amt * pulse) * mul
        radius = L["radius"] * 960 * (1 + pulse * 0.08) * zoom
        if radius <= 0 or alpha <= 0:
            continue
        r = np.hypot(xs - L["x"] * W, ys - L["y"] * H) / radius
        a = np.where(r < 0.4, alpha * (1 - 0.5 * r / 0.4), np.where(r < 1, alpha * 0.5 * (1 - (r - 0.4) / 0.6), 0))[..., None]
        a = np.clip(a, 0, 1)
        rgb = rgb * (1 - a) + np.array(L["color"][:3], dtype=np.float32) / 255 * a
    canvas.paste(Image.fromarray((np.concatenate([rgb, a0], axis=2) * 255 + 0.5).astype(np.uint8), "RGBA"))


def _lighting_now(view, st):
    for v in view.get("lighting_variants") or []:
        if _truthy_conditions(v.get("when"), st):
            return v.get("lighting")
    return view.get("ambient_lighting")


def pick_size(ss, m, pixel_art):
    """The sheet that draws a sprite set (or object sprite) with `sizes` at size multiplier m, as the engine's
    pickSize() (client/src/engine/sizes.ts): the nearest size by ratio, the set itself being size 1. Returns the set
    with that sheet's file, frame size and the scale to draw it at: exactly its own scale in a pixel-art game, scaled
    on by m / size in a painted one."""
    k = m if m and m > 0 and math.isfinite(m) else 1
    best, size, gap = ss, 1, abs(math.log(k))
    for sz in ss.get("sizes") or []:
        if not (sz.get("size") or 0) > 0:
            continue
        d = abs(math.log(k / sz["size"]))
        if d < gap - 1e-9:
            gap, size = d, sz["size"]
            if sz.get("file"):
                best = {**ss, "file": sz["file"], "frame_width": sz.get("frame_width", ss["frame_width"]),
                        "frame_height": sz.get("frame_height", ss["frame_height"]), "scale": sz.get("scale", ss["scale"])}
            else:
                best = {**ss, "scale": sz.get("scale", ss["scale"] * sz["size"])}
    return best if pixel_art else {**best, "scale": best["scale"] * k / size}


def room_as_played(adventure, view_id, state=None, hero=None, zoom=2, t=0.0, on_enter=True, lighting=True, root=None):
    """The view as the player sees it: the painting filling the 960x540 picture, every object sprite that is
    showing in `state` (see play_state; default: as the game starts) at its in-game place, scale, frame and layer,
    with its shadow and filter. Returns an RGB image (960 x zoom) x (540 x zoom): zoom 2 is 1920x1080.

    lighting: draw view.ambient_lighting (or the lighting_variant the state picks) as the game does.
    t: seconds into the room, for the frame each animated sprite shows (0: every sprite on its first frame;
    frame_when picks a sprite's frame by state, as in the game).
    hero: None/False for no hero; True for the hero on the view's character spot; or a dict overriding it:
    {"at": (x, y), "facing": "right", "sprite_set": "idle", "frame": 0, "row": r, "flip": bool, "scale": k
    (times his depth scale, e.g. 0.9 for a spot a little behind the floor), "shadow": False, "tether": False}. The view's
    character.tether (a diver's hose) is drawn to him as the game draws it, unless "tether" is False. He is sorted
    among the sprites by his feet, like the game. Pixel-art games (setting.pixel_art) scale nearest-neighbour and
    snap to the game's pixel grid."""
    if isinstance(adventure, str):
        root = root or os.path.dirname(os.path.abspath(adventure))
        with open(adventure, encoding="utf-8") as f:
            adventure = json.load(f)
    root = root or "."
    setting = adventure.get("setting") or {}
    pa = setting.get("pixel_art")
    grid = 960 / pa["width"] if pa and pa.get("width") else None
    snap = (lambda v: round(v / grid) * grid) if grid else (lambda v: v)
    rs = Image.NEAREST if grid else Image.LANCZOS
    view = next(v for v in adventure["views"] if v["id"] == view_id)
    st = play_state(adventure, view_id, state, on_enter)
    W, H = round(960 * zoom), round(540 * zoom)
    bgc = ((setting.get("room_style") or {}).get("background_color") or "#0a1520").lstrip("#")
    canvas = Image.new("RGBA", (W, H), tuple(int(bgc[i:i + 2], 16) for i in (0, 2, 4)) + (255,))
    if view.get("background_file"):
        bg = Image.open(os.path.join(root, view["background_file"])).convert("RGBA")
        fit = view.get("background_fit", "cover")
        k = (max if fit == "cover" else min)(W / bg.width, H / bg.height)
        bw, bh = round(bg.width * k), round(bg.height * k)
        bg = bg.resize((bw, bh), rs) if (bw, bh) != bg.size else bg
        _composite_clipped(canvas, bg, (W - bw) // 2, (H - bh) // 2)
    if lighting:
        _lights(canvas, _lighting_now(view, st), t, zoom)
    painting = canvas.copy()                              # the lit painting, before sprites: view.foreground cuts from it
    room_filter = view.get("sprite_filter")
    objs = {o["id"]: o for o in adventure.get("objects", [])}
    layered = bool(view.get("walk_area") and view.get("character") and adventure.get("character"))
    draws = []                                            # (z, order, fn)

    def sprite_frame(sp):
        for fw_ in sp.get("frame_when") or []:
            if _truthy_conditions(fw_.get("when"), st):
                return fw_["frame"]
        rate, cols = sp.get("frame_rate", 0) or 0, sp.get("columns", 1)
        if rate <= 0 or t <= 0:
            return 0
        n = int(t * rate)
        return min(n, cols - 1) if sp.get("loop") is False else n % cols

    def put(fig, x, y, k, flip, filt, hanging=False):
        """fig drawn fw x fh x k picture pixels, feet (bottom centre) at (x, y) 960x720 units."""
        rw, rh = fig.width * k, fig.height * k
        sx, sy = snap(x), snap(y * 0.75)
        left, top = snap(sx - rw / 2), (sy if hanging else sy - rh)
        if flip:
            fig = fig.transpose(Image.FLIP_LEFT_RIGHT)
        fig = _filtered(fig, filt)
        f = fig.resize((max(1, round(rw * zoom)), max(1, round(rh * zoom))), rs)
        _composite_clipped(canvas, f, round(left * zoom), round(top * zoom))

    for i, oid in enumerate(view.get("objects", [])):
        o = objs.get(oid)
        if not o or not st["visible"].get(oid, True) or not o.get("sprite"):
            continue
        sp = o["sprite"]
        x, y = o["position"]["x"], o["position"]["y"]
        z = (2 if o.get("layer") == "floor" else OBJ_FRONT_Z if o.get("layer") == "front" else _depth_z(y)) if layered else 4

        def draw(o=o, sp=sp, x=x, y=y):
            fr = sprite_frame(sp)
            fig = Image.open(os.path.join(root, sp["file"])).convert("RGBA")
            fw, fh = sp["frame_width"], sp["frame_height"]
            fig = fig.crop((fr * fw, 0, (fr + 1) * fw, fh))
            k = sp.get("scale", 1)
            sh = o.get("shadow")
            if sh:
                w = sh.get("width", fw * k * 0.6)
                _shadow(canvas, snap(x) + sh.get("offset_x", 0), snap(y * 0.75) + sh.get("offset_y", 0), w, sh.get("height", 6),
                        sh.get("opacity", 0.6) * _rgba_alpha(sh.get("color")), zoom)
            put(fig, x, y, k, bool(sp.get("flip")), sp.get("filter", room_filter))
        draws.append((z, i, draw))

    if hero:
        ch = adventure["character"]
        place = dict(view.get("character") or {})
        h = hero if isinstance(hero, dict) else {}
        at = h.get("at") or (place.get("x", 480), place.get("y", 600))
        sets = ch.get("sprite_sets", {})
        ss = sets.get(h.get("sprite_set") or place.get("sprite_set") or "idle") or next(iter(sets.values()))
        fw, fh = ss.get("frame_width", ch.get("frame_width")), ss.get("frame_height", ch.get("frame_height"))
        depth = depth_at(view.get("walk_area"), at[0], at[1]) if layered else 1
        k = ss.get("scale", ch.get("scale", 1)) * place.get("scale", 1) * depth * h.get("scale", 1)
        if ss.get("sizes"):
            # drawn sizes: the sheet the engine picks for this size (pickSize), not the size-1 sheet scaled
            ss = pick_size({**ss, "scale": ss.get("scale", ch.get("scale", 1)), "frame_width": fw, "frame_height": fh},
                           place.get("scale", 1) * depth * h.get("scale", 1), bool(grid))
            fw, fh, k = ss["frame_width"], ss["frame_height"], ss["scale"]
        facing = h.get("facing") or place.get("facing") or "down"
        dirs = ss.get("directions") or ["down", "left", "right", "up"]
        row = h.get("row", max(0, dirs.index(facing)) if facing in dirs else 0)
        flip = h.get("flip", place.get("flip_h", False) or (facing == "left" and "left" not in dirs))
        col = h.get("frame", place.get("frame", 0))
        z = (CHAR_FRONT_Z if ch.get("draw_order") == "front" else _depth_z(at[1])) if layered else 5

        def draw_hero():
            sheet = Image.open(os.path.join(root, ss["file"])).convert("RGBA")
            fig = sheet.crop((col * fw, row * fh, (col + 1) * fw, (row + 1) * fh))
            sh = ch.get("shadow") if h.get("shadow", True) else None
            if sh:
                w = sh.get("width", fw * k * 0.6 / depth) * depth
                _shadow(canvas, snap(at[0]) + sh.get("offset_x", 0) * depth, snap(at[1] * 0.75) + sh.get("offset_y", 0) * depth, w,
                        sh.get("height", 6) * depth, sh.get("opacity", 0.6) * _rgba_alpha(sh.get("color")), zoom)
            put(fig, at[0], at[1], k, flip, room_filter)
        draws.append((z, 10 ** 6, draw_hero))
        teth = place.get("tether") if h.get("tether", True) else None
        if teth and teth.get("from"):
            hanging = ss.get("anchor") == "top"

            def draw_tether():
                # TetherLine.tsx: a quadratic curve from `from` to his clip point (the set's `anchor` point on this
                # frame, else `attach`), sagging `sag` below the lower end, a dark edge under the line's colour;
                # drawn just behind him
                pts = (ss.get("anchors") or {}).get(teth.get("anchor") or "") or []
                rp = pts[min(row, len(pts) - 1)] if pts else []
                pt = rp[min(col, len(rp) - 1)] if rp else None
                fx, fy = (pt[0] / fw, pt[1] / fh) if pt else tuple(teth.get("attach") or (0.5, 0.55))
                rw, rh = fw * k, fh * k
                sx, sy = snap(at[0]), snap(at[1] * 0.75)
                left, top = snap(sx - rw / 2), (sy if hanging else sy - rh)
                x2, y2 = left + ((1 - fx) if flip else fx) * rw, top + fy * rh
                x1, y1 = teth["from"][0], teth["from"][1] * 0.75
                cx, cy = (x1 + x2) / 2, max(y1, y2) + teth.get("sag", 30) * 0.75
                # the game draws it as a smooth SVG line: drawn here 4x and scaled down
                ss_k, n = 4, 64
                z4 = zoom * ss_k
                line = [(((1 - u) ** 2 * x1 + 2 * (1 - u) * u * cx + u * u * x2) * z4,
                         ((1 - u) ** 2 * y1 + 2 * (1 - u) * u * cy + u * u * y2) * z4) for u in (i / n for i in range(n + 1))]
                kd = 0.4 + 0.6 * depth
                w = teth.get("width", 2) * kd
                layer = Image.new("RGBA", (canvas.width * ss_k, canvas.height * ss_k), (0, 0, 0, 0))
                d = ImageDraw.Draw(layer)
                d.line(line, fill=(15, 10, 6, 217), width=max(1, round((w + 2 * kd) * z4)), joint="curve")
                d.line(line, fill=tuple(teth.get("color") or (225, 205, 150)) + (255,), width=max(1, round(w * z4)),
                       joint="curve")
                canvas.alpha_composite(layer.resize(canvas.size, Image.LANCZOS))
            draws.append((z, 10 ** 6 - 1, draw_tether))

    # view.foreground: the painting's own pixels inside each polygon drawn again over the sprites (GameView.tsx):
    # with a baseline it sorts like a sprite standing there, without one it is over the hero too but under
    # layer "front" objects
    for j, fg in enumerate(view.get("foreground") or []):
        if not _truthy_conditions(fg.get("when"), st) or len(fg.get("polygon") or []) < 3:
            continue
        base = fg.get("baseline")
        z = (_depth_z(base) if base is not None else OBJ_FRONT_Z - 1) if layered else 6

        def draw_fg(fg=fg):
            mask = Image.new("L", canvas.size, 0)
            ImageDraw.Draw(mask).polygon([(x * zoom, y * 0.75 * zoom) for x, y in fg["polygon"]], fill=255)
            canvas.paste(painting, (0, 0), mask)
        draws.append((z, 2 * 10 ** 6 + j, draw_fg))

    for _, _, fn in sorted(draws, key=lambda d: (d[0], d[1])):
        fn()
    return canvas.convert("RGB")


def _composite_clipped(canvas, f, x, y):
    """alpha_composite that accepts a picture hanging off any edge (Pillow refuses negative offsets)."""
    x0, y0 = max(0, -x), max(0, -y)
    x1, y1 = min(f.width, canvas.width - x), min(f.height, canvas.height - y)
    if x1 <= x0 or y1 <= y0:
        return
    canvas.alpha_composite(f.crop((x0, y0, x1, y1)), (x + x0, y + y0))


# ── An adventure's cover from one spec: the still and the live hover loop ────────────────────────────────────────────
# Each adventure's scripts/build_cover.py holds a SPEC and calls build_cover(SPEC); `--spec` prints it as JSON for
# tools/cover-video.mjs, which films the same panels in the running game, so the loop lines up with the still.
#
# SPEC = {"still": "covers/cover_collage.webp",            # metadata.cover
#         "video": "covers/cover_live",                    # metadata.cover_video is this + ".mp4" (and a .webm)
#         "panels": [{"view": "cell",                      # one slice per panel (one panel: a plain 16:9 crop)
#                     "centre": 760,                       # x in the 1920x1080 room that sits at the slice's centre
#                     "hero": False,                       # or True (his spot in the view) or a room_as_played hero dict
#                     "state": {...}}]}                    # play_state: dev_skip, effects, flags, states, visible

def _hero_arg(h):
    if isinstance(h, dict):
        h = dict(h)
        if "at" in h:
            h["at"] = tuple(h["at"])
    return h


def _painting(p, root):
    """A panel drawn from a painting alone (`"image": "backgrounds/intro_sea.webp"`): an opening or cutscene shot that
    is no view. Its path stays inside the adventure folder."""
    path = os.path.realpath(os.path.join(root, p["image"]))
    if os.path.commonpath([path, os.path.realpath(root)]) != os.path.realpath(root):
        raise ValueError(f"cover image {p['image']!r} is outside the adventure folder")
    return Image.open(path).convert("RGB")


def build_cover(spec, root=".", out=None):
    """The still: each panel drawn with room_as_played (props in, as the player first sees them) and cut on a slant
    with collage(). Writes spec["still"] (or `out`) under `root` and returns the image."""
    scen = os.path.join(root, spec.get("adventure", "adventure.json"))
    with open(scen, encoding="utf-8") as f:
        adventure = json.load(f)
    panels = [_panel(_painting(p, root) if "image" in p else
                     room_as_played(adventure, p["view"], state=p.get("state"), hero=_hero_arg(p.get("hero")), root=root), p)
              for p in spec["panels"]]
    out = out or os.path.join(root, spec["still"])
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    pixel = bool((adventure.get("setting") or {}).get("pixel_art"))
    return collage(panels, out, quality=spec.get("quality", 90), **_collage_args(spec, pixel))


def loop_frames(frames, fps, fade):
    """A seamless loop from a filmed run of frames: the run minus its first `fade` seconds, whose last `fade` seconds
    cross-fade into those first ones, so the last frame leads straight back to the first. Yields RGB images."""
    k = max(1, round(fade * fps))
    n = len(frames) - k
    if n <= k:
        raise ValueError(f"need more than {2 * k} frames for a {fade}s cross-fade, got {len(frames)}")
    load = lambda f: f if isinstance(f, Image.Image) else Image.open(f).convert("RGB")
    for i in range(n):
        a = load(frames[i + k])
        if i >= n - k:
            w = (i - (n - k) + 1) / (k + 1)
            a = Image.blend(a, load(frames[i - (n - k)]), w)
        yield a


def compose_loop(spec, frame_dirs, out_base, fps=25, fade=0.8, width=None, pixel=False, crf=(23, 33)):
    """The hover loop: frame_dirs[i] holds panel i's filmed frames (sorted PNG/JPEG, 1920x1080, from
    tools/cover-video.mjs). Each frame is cut on the same slant and layout as the still, looped seamlessly (loop_frames), scaled
    to `width` (the still's shape) and written as out_base.mp4 (H.264, muted, faststart) and out_base.webm (VP9). Needs ffmpeg."""
    import glob
    import subprocess
    import tempfile
    runs = [sorted(glob.glob(os.path.join(d, "*.png")) + glob.glob(os.path.join(d, "*.jpg"))) for d in frame_dirs]
    count = min(len(r) for r in runs)
    with tempfile.TemporaryDirectory() as tmp:
        cut = []
        for i in range(count):
            panels = [_panel(Image.open(r[i]).convert("RGB"), p) for r, p in zip(runs, spec["panels"])]
            path = os.path.join(tmp, f"c{i:05d}.png")
            img = collage(panels, None, **_collage_args(spec, pixel))
            img.save(path)
            cut.append(path)
        width = width or (img.width if spec.get("layout") == "card" else 960)   # a card: its own width, pixels whole
        width -= width % 2
        h = round(width * img.height / img.width / 2) * 2
        looped = os.path.join(tmp, "l%05d.png")
        for i, img in enumerate(loop_frames(cut, fps, fade)):
            img.resize((width, h), Image.BOX if pixel else Image.LANCZOS).save(looped % i)
        os.makedirs(os.path.dirname(out_base) or ".", exist_ok=True)
        common = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", looped, "-an"]
        subprocess.run(common + ["-c:v", "libx264", "-preset", "slow", "-crf", str(crf[0]), "-pix_fmt", "yuv420p",
                                 "-movflags", "+faststart", out_base + ".mp4"], check=True)
        subprocess.run(common + ["-c:v", "libvpx-vp9", "-b:v", "0", "-crf", str(crf[1]), "-row-mt", "1",
                                 "-pix_fmt", "yuv420p", out_base + ".webm"], check=True)
    return [out_base + ".mp4", out_base + ".webm"]


# What a filmed painting panel drops from its opening scene: words, sound, the camera's move and the scene's timing.
_FILM_DROP = ("lines", "camera", "loop", "loop_volume", "sound", "sounds", "music", "music_volume", "music_loop",
              "transition", "transition_seconds", "fade_in", "title_card", "hold", "tail", "feed")


def film_scene(adventure, image, root="."):
    """The one cinematic scene a painting panel (`image`) is filmed in: the opening's or a cutscene's scene drawn on
    that painting (its particles, lights and sprites), without its words, sound, camera move or timing, so
    tools/cover-video.mjs can play it alone and film the shot's life; a painting no scene uses is filmed still.
    Raises if the painting is outside the adventure folder."""
    path = os.path.realpath(os.path.join(root, image))
    if os.path.commonpath([path, os.path.realpath(root)]) != os.path.realpath(root):
        raise ValueError(f"cover image {image!r} is outside the adventure folder")
    setting = adventure.get("setting") or {}
    scenes = list(setting.get("intro_scenes") or [])
    for cut in (setting.get("cutscenes") or {}).values():
        scenes += list(cut or [])
    for sc in scenes:
        if isinstance(sc, dict) and sc.get("background") == image:
            return {**{k: v for k, v in sc.items() if k not in _FILM_DROP}, "fade_in": 0.05}
    return {"background": image, "fade_in": 0.05}


def resolved_spec(spec, root="."):
    """The spec plus, per panel, the state it is drawn in (play_state: the view's objects' visibility and states,
    and the flags), so the filmed game can be put in exactly that state; a painting panel carries the cinematic
    scene it is filmed in (film_scene)."""
    with open(os.path.join(root, spec.get("adventure", "adventure.json")), encoding="utf-8") as f:
        adventure = json.load(f)
    out = dict(spec)
    out["panels"] = []
    for p in spec["panels"]:
        if "image" in p:
            out["panels"].append({**p, "scene": film_scene(adventure, p["image"], root)})
            continue
        st = play_state(adventure, p["view"], p.get("state"))
        view = next(v for v in adventure["views"] if v["id"] == p["view"])
        ids = view.get("objects", [])
        hero = p.get("hero")
        if hero is True:
            hero = {}
        out["panels"].append({**p, "hero": hero if hero not in (None, False) else False, "resolved": {
            "visible": {i: st["visible"].get(i, True) for i in ids}, "states": {i: st["states"].get(i) for i in ids},
            "flags": st["flags"], "items": sorted(st["items"])}})
    return out


def cover_main(spec, argv=None):
    """The body of an adventure's scripts/build_cover.py: `--spec` prints the spec as JSON (for tools/cover-video.mjs),
    otherwise the still is built in the adventure folder (the script's parent's parent)."""
    import sys
    argv = sys.argv[1:] if argv is None else argv
    root = os.path.dirname(os.path.dirname(os.path.abspath(sys.modules["__main__"].__file__)))
    if "--spec" in argv:
        print(json.dumps(resolved_spec(spec, root)))
        return
    build_cover(spec, root)
    print(f"wrote {spec['still']}")
