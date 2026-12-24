"""advkit.keying: soft chroma keys for painterly sprites on a flat blue (#0000FF) or green (#00FF00) screen.

The key measures how far the screen's channel rises above the other two (its "lead": b - max(r, g) on blue). The
screen leads by about 250; a figure leads by far less, even a blue-grey one. Alpha falls from 1 to 0 as the lead rises:

    soft=(150, 70)   alpha = clip((150 - lead) / 70, 0, 1): opaque below a lead of 80, clear above 150
    hard=85          alpha = 1 where lead < 85, else 0 (hard edges, e.g. for figures matched to a placeholder bar)

Then the spill: edge pixels keep a blue (green) cast from the screen, which shows as a fringe on a dark room. Despill
pulls the screen's channel down to at most max(other two) + `despill`, everywhere (`despill_where="all"`) or only on
the soft edge (`"edge"`, alpha < 1), or by a share of its lead (`despill_lead=0.15`: channel = others + 0.15 * lead,
where it leads).

    from advkit import keying
    rgb, alpha = keying.screen_key(raw_rgb)                          # the default blue screen, soft edge, +12 despill
    sheet = keying.rgba(rgb, alpha)                                  # uint8 RGBA
    sheet = keying.drop_specks(sheet, min_px=60)                     # islands of keyed noise gone
    mask = keying.fill_holes_keep_screen(figure, screen)             # holes filled, the gaps that show the screen kept open

advkit.sprites.key_blue is the hard mask for pixel art (no soft edge, no despill); use this for painterly sheets
(The Harvest's walk, rope, drone, vent creatures, intro poses). After keying: the cleaning, splitting and aligning
steps of advkit.sprites.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

__all__ = ["screen_key", "rgba", "key_file", "drop_specks", "fill_holes_keep_screen"]


def screen_key(rgb, screen="blue", soft=(150, 70), hard=None, despill=12, despill_where="all", despill_lead=None):
    """Key a flat-screen picture. rgb: (h, w, 3) array (any dtype). Returns (rgb float32 with the spill pulled out,
    alpha float32 0..1). `soft` (lo, width): alpha = clip((lo - lead) / width); `hard` (a lead): alpha 1 below it, 0
    above (overrides soft). `despill`: cap the screen channel at max(others) + despill (None: no cap), where
    `despill_where` is "all" or "edge" (alpha < 1). `despill_lead`: instead, the channel becomes others + share * lead
    wherever it leads."""
    a = np.asarray(rgb)[..., :3].astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    if screen == "blue":
        ch, other = 2, np.maximum(r, g)
    elif screen == "green":
        ch, other = 1, np.maximum(r, b)
    else:
        raise ValueError(f"screen must be 'blue' or 'green', not {screen!r}")
    lead = a[..., ch] - other
    if hard is not None:
        alpha = (lead < hard).astype(np.float32)
    else:
        lo, width = soft
        alpha = np.clip((lo - lead) / width, 0, 1)
    out = a.copy()
    if despill_lead is not None:
        out[..., ch] = np.where(lead > 0, other + lead * despill_lead, a[..., ch])
    elif despill is not None:
        capped = np.minimum(a[..., ch], other + despill)
        out[..., ch] = capped if despill_where == "all" else np.where(alpha < 1, capped, a[..., ch])
    return out, alpha


def rgba(rgb, alpha):
    """Keyed colour and alpha (0..1) as one uint8 RGBA array."""
    return np.dstack([rgb, alpha * 255]).clip(0, 255).astype(np.uint8)


def key_file(path, **kw):
    """Load a raw picture and key it (screen_key's options): returns a uint8 RGBA array."""
    return rgba(*screen_key(np.asarray(Image.open(path).convert("RGB")), **kw))


def drop_specks(img, min_px=60, solid=40):
    """Clear the alpha of every island of opaque pixels (alpha > `solid`, 4-connected) smaller than `min_px`: keyed
    noise round a figure. Returns a new uint8 RGBA array."""
    out = np.array(img, copy=True)
    s = out[..., 3] > solid
    lab, n = ndimage.label(s)
    if n:
        sizes = ndimage.sum(s, lab, range(1, n + 1))
        for i, sz in enumerate(sizes, 1):
            if sz < min_px:
                out[lab == i, 3] = 0
    return out


def fill_holes_keep_screen(figure, screen, min_px=4):
    """A figure mask with its holes filled (an eye's white or a highlight that came out near the key stays part of
    him) except the holes that show the screen: the gap between an arm and the body, between legs that touch below,
    inside a bent arm. A plain `binary_fill_holes` makes those gaps opaque, and the screen's colour inside them is then
    darkened to the outline colour as fringe: a dark slab of background behind him (Blackmarsh's Gus, Dec 24 2026).

    figure, screen: (h, w) bool arrays (the figure's pixels; where the raw is the key colour). A hole region (8-way
    connected) keeps its screen pixels clear when it has `min_px` or more of them; smaller specks (noise in a dark
    outline) are filled. Returns a new bool mask."""
    figure = np.asarray(figure, bool)
    screen = np.asarray(screen, bool)
    holes = ndimage.binary_fill_holes(figure) & ~figure
    out = figure | holes
    lab, n = ndimage.label(holes & screen, structure=np.ones((3, 3), bool))
    if n:
        sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
        big = np.zeros(n + 1, bool)
        big[1:] = sizes >= min_px
        out &= ~big[lab]
    return out
