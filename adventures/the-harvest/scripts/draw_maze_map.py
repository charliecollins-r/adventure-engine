"""The maze map, drawn by code (no Gemini): the colony's routes scratched into a plate of bone, with the pilot's pencilled
names, in the game's gouache palette; plus one you-are-here layer per walking maze view (REVAMP.md section 3).

  cd adventures/the-harvest && python3 scripts/draw_maze_map.py

Writes closeups/maze_map.png (1376x960) and closeups/maze_map_here_<view>.png (the same size, transparent but for a red
pencil ring round that room), for `show_closeup` with `layers: [{image, when: view_is}]`. The rooms and passages are
the NODES and LINKS tables below (the REVAMP diagram's layout): change a table and run it again. Deterministic (a fixed
seed), so a rebuild changes nothing.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
W, H = 1376, 960
FONT = os.path.join(HERE, '..', '..', '..', 'client', 'node_modules', '@fontsource', 'fraunces', 'files',
                    'fraunces-latin-{w}-italic.woff')

# view id: (x, y, pencilled name, zone). Sub-views (Her Last Hide, the Archivist, the Vault) open from their rooms.
NODES = {
    'act1_ventilation_shaft': (560, 78, 'up the shaft', 0),
    'act1_vent_gas_chamber': (330, 178, 'Gas Chamber', 0),
    'act1_vent_junction': (560, 178, 'The Junction', 0),
    'act1_vent_scald': (820, 178, 'Scald Duct', 0),
    'act1_vent_collapsed': (1080, 178, 'Collapsed Duct', 0),
    'act1_vent_lever': (820, 262, 'Lever Room', 0),
    'act1_gut_ledge': (330, 372, 'The Warren', 1),
    'act1_gut_vera': (590, 372, "Vera's Alcove", 1),
    'act1_gut_hollow': (132, 466, "Archivist's Hollow", 1),
    'act1_gut_bridge': (330, 466, 'Sinew Bridge', 1),
    'act1_gut_camp': (590, 466, "Escapee's Camp", 1),
    'act1_gut_eggs': (330, 560, 'Egg Sacs', 1),
    'act1_gut_brood': (590, 560, 'Brood Chamber', 1),
    'act1_gut_queen': (850, 560, 'The Queen', 1),
    'act1_gut_valve': (330, 646, 'Heart Valve', 1),
    'act1_core_office': (132, 748, 'Over the Office', 2),
    'act1_core_duct': (330, 748, 'Core Duct', 2),
    'act1_core_cache': (590, 748, 'The Cache', 2),
    'act1_core_heart': (330, 852, 'Purge Heart', 2),
    'act1_core_root': (590, 852, 'Siphon Root', 2),
    'act1_vent_exit': (850, 852, 'Exit Passage', 2),
    'act1_airlock_bay': (1100, 852, 'the hatch: Airlock', 2),
}
# (a, b, kind): kind '' a passage, 'seal' shut until the lever, 'valve' shut until kin, 'hatch' the way down
LINKS = [
    ('act1_ventilation_shaft', 'act1_vent_junction', ''), ('act1_vent_gas_chamber', 'act1_vent_junction', ''),
    ('act1_vent_junction', 'act1_vent_scald', ''), ('act1_vent_scald', 'act1_vent_collapsed', ''),
    ('act1_vent_scald', 'act1_vent_lever', ''), ('act1_vent_gas_chamber', 'act1_gut_ledge', 'seal'),
    ('act1_gut_ledge', 'act1_gut_vera', ''), ('act1_gut_ledge', 'act1_gut_bridge', ''),
    ('act1_gut_bridge', 'act1_gut_camp', ''), ('act1_gut_bridge', 'act1_gut_hollow', ''),
    ('act1_gut_bridge', 'act1_gut_eggs', ''), ('act1_gut_eggs', 'act1_gut_brood', ''),
    ('act1_gut_brood', 'act1_gut_queen', ''), ('act1_gut_eggs', 'act1_gut_valve', 'valve'),
    ('act1_gut_valve', 'act1_core_duct', ''), ('act1_core_duct', 'act1_core_office', ''),
    ('act1_core_duct', 'act1_core_cache', ''), ('act1_core_duct', 'act1_core_heart', ''),
    ('act1_core_heart', 'act1_core_root', ''), ('act1_core_root', 'act1_vent_exit', ''),
    ('act1_vent_exit', 'act1_airlock_bay', 'hatch'),
]
ZONES = [  # name, band top, band bottom, wash colour (the rooms' own: red duct skin, green gut, orange core)
    ('Outer Ducts', 40, 300, (178, 74, 48)),
    ('The Gut', 312, 690, (92, 132, 70)),
    ('Purge Core', 700, 925, (212, 118, 40)),
]
# the walking views that get a you-are-here layer (not the shaft or the bay: first floor and ending)
HERE_VIEWS = [v for v in NODES if v not in ('act1_ventilation_shaft', 'act1_airlock_bay')]

SCRATCH = (84, 52, 34)      # the cut, dark umber
LIGHT = (246, 236, 212)     # the cut's lit lip
PENCIL = (58, 56, 66)
RED = (196, 40, 30)


def font(size, weight=500):
    try:
        return ImageFont.truetype(FONT.format(w=weight), size)
    except OSError:
        return ImageFont.truetype('DejaVuSerif-Italic.ttf', size)


def blur_noise(rng, scale, sigma):
    n = rng.random((H // scale + 2, W // scale + 2)).astype(np.float32)
    im = Image.fromarray((n * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(sigma))
    return np.asarray(im, np.float32) / 255


def plate(rng):
    """Bone: ivory with a mottled gouache wash, pores, a few hairline cracks, browned at the edges."""
    base = np.array([222, 208, 176], np.float32)
    m = 0.55 * blur_noise(rng, 40, 18) + 0.3 * blur_noise(rng, 12, 4) + 0.15 * blur_noise(rng, 4, 1)
    img = base[None, None] * (0.86 + 0.24 * m[..., None])
    yy, xx = np.mgrid[0:H, 0:W]
    for name, y0, y1, col in ZONES:  # the zone's wash, soft-edged
        band = np.clip(np.minimum(yy - y0, y1 - yy) / 40.0, 0, 1) * (0.55 + 0.45 * blur_noise(rng, 30, 10))
        img = img * (1 - 0.22 * band[..., None]) + np.array(col, np.float32) * 0.22 * band[..., None]
    pores = rng.random((H, W)) > 0.9965
    img[pores] *= 0.72
    d = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy)).astype(np.float32)
    edge = np.clip(1 - d / 90.0, 0, 1) ** 1.6
    img = img * (1 - 0.5 * edge[..., None]) + np.array([96, 62, 36], np.float32) * 0.5 * edge[..., None]
    out = Image.fromarray(img.clip(0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(out)
    for _ in range(9):  # hairline cracks
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        a = rng.uniform(0, 2 * np.pi)
        pts = [(x, y)]
        for _ in range(int(rng.integers(6, 14))):
            a += rng.normal(0, 0.5)
            x, y = x + 14 * np.cos(a), y + 14 * np.sin(a)
            pts.append((x, y))
        dr.line(pts, fill=(150, 124, 96), width=1)
    # the plate's ragged outline, on the dark of the frame
    mask = Image.new('L', (W, H), 0)
    md = ImageDraw.Draw(mask)
    pts = []
    for t in np.linspace(0, 2 * np.pi, 220, endpoint=False):
        rx, ry = W / 2 - 14 + rng.normal(0, 2.5), H / 2 - 14 + rng.normal(0, 2.5)
        c, s = np.cos(t), np.sin(t)
        k = (abs(c) ** 7 + abs(s) ** 7) ** (-1 / 7)  # a rounded rectangle (superellipse)
        pts.append((W / 2 + rx * k * c, H / 2 + ry * k * s))
    md.polygon(pts, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.2))
    bg = Image.new('RGB', (W, H), (28, 20, 16))
    return Image.composite(out, bg, mask)


def scratch_line(dr, a, b, rng, width=5, double=True):
    """A gouged line: a dark cut with a lit lip below-right, wobbling, in two passes like a claw."""
    (x0, y0), (x1, y1) = a, b
    n = max(4, int(np.hypot(x1 - x0, y1 - y0) / 18))
    for k, off in enumerate((-4, 4) if double else (0,)):
        nx, ny = -(y1 - y0), x1 - x0
        L = np.hypot(nx, ny) or 1
        nx, ny = nx / L * off, ny / L * off
        pts = [(x0 + (x1 - x0) * t + nx + rng.normal(0, 1.4), y0 + (y1 - y0) * t + ny + rng.normal(0, 1.4))
               for t in np.linspace(0, 1, n)]
        dr.line([(x + 1.5, y + 1.5) for x, y in pts], fill=LIGHT, width=width - 2)
        dr.line(pts, fill=SCRATCH, width=width - 2 - k)


def scratch_ring(dr, x, y, rx, ry, rng, width=5):
    """A room: a gouged oval, drawn round twice and not quite closed, the way a claw would."""
    for k in range(2):
        t0 = rng.uniform(0, 2 * np.pi)
        ts = np.linspace(t0, t0 + 2 * np.pi * rng.uniform(0.9, 1.04), 60)
        pts = [(x + (rx + rng.normal(0, 1.6)) * np.cos(t), y + (ry + rng.normal(0, 1.6)) * np.sin(t)) for t in ts]
        dr.line([(a + 1.5, b + 1.5) for a, b in pts], fill=LIGHT, width=width - 2)
        dr.line(pts, fill=SCRATCH, width=width - 2 - k)


def draw_map():
    rng = np.random.default_rng(1953)
    img = plate(rng)
    dr = ImageDraw.Draw(img)
    rx, ry = 82, 30
    for a, b, kind in LINKS:
        (xa, ya, *_), (xb, yb, *_) = NODES[a], NODES[b]
        # from rim to rim, not centre to centre
        d = np.hypot(xb - xa, yb - ya)
        ux, uy = (xb - xa) / d, (yb - ya) / d
        ka = 1 / np.hypot(ux / rx, uy / ry)
        p0, p1 = (xa + ux * ka, ya + uy * ka), (xb - ux * ka, yb - uy * ka)
        scratch_line(dr, p0, p1, rng)
        mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        if kind in ('seal', 'valve'):  # a bar across: shut until opened
            for o in (-5, 5):
                scratch_line(dr, (mx - uy * 22 + ux * o, my + ux * 22 + uy * o),
                             (mx + uy * 22 + ux * o, my - ux * 22 + uy * o), rng, width=7, double=False)
        if kind == 'hatch':  # an arrow head: the way out
            for s in (-1, 1):
                scratch_line(dr, p1, (p1[0] - ux * 22 - uy * 12 * s, p1[1] - uy * 22 + ux * 12 * s), rng, 5, False)
    for v, (x, y, name, zone) in NODES.items():
        if v in ('act1_ventilation_shaft', 'act1_airlock_bay'):
            scratch_ring(dr, x, y, 18, 14, rng, width=4)
        else:
            scratch_ring(dr, x, y, rx, ry, rng)
    # the colony's sign in each room it marked: three short claw strokes (the Outer Ducts' teaching)
    for v in ('act1_vent_junction', 'act1_vent_collapsed', 'act1_gut_ledge', 'act1_gut_queen', 'act1_core_root'):
        x, y = NODES[v][:2]
        for k in range(3):
            scratch_line(dr, (x + 66 + 9 * k, y - 46), (x + 60 + 9 * k, y - 30), rng, width=4, double=False)
    # the pilot's pencil: room names under the rings, the zone names at the left
    for v, (x, y, name, zone) in NODES.items():
        if v in ('act1_ventilation_shaft', 'act1_airlock_bay'):  # beside the little ring
            dr.text((x + 26, y - 12), name, font=font(19, 500), fill=PENCIL)
            continue
        f = font(19 if len(name) < 16 else 16, 600)
        w = dr.textlength(name, font=f)
        dr.text((x - w / 2, y - 11), name, font=f, fill=PENCIL)
    fz = font(30, 600)
    for name, y0, y1, col in ZONES:
        dark = tuple(int(c * 0.55) for c in col)
        dr.text((W - 70 - dr.textlength(name, font=fz), y0 + 8), name, font=fz, fill=dark)
    return img.filter(ImageFilter.UnsharpMask(1.2, 40, 2))


def here_layer(view):
    """A red pencil ring round one room, pressed hard, with a dot in the middle: the pilot marking where he stands."""
    rng = np.random.default_rng(sum(map(ord, view)))  # stable across runs (hash() is salted)
    x, y = NODES[view][:2]
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    for k in range(3):
        t0 = rng.uniform(0, 2 * np.pi)
        ts = np.linspace(t0, t0 + 2 * np.pi * 1.08, 70)
        pts = [(x + (100 + rng.normal(0, 2)) * np.cos(t), y + (44 + rng.normal(0, 2)) * np.sin(t)) for t in ts]
        dr.line(pts, fill=RED + (225,), width=4 - k)
    dr.ellipse((x - 92, y - 6, x - 80, y + 6), fill=RED + (235,))
    return img.filter(ImageFilter.GaussianBlur(0.5))


def main():
    out = os.path.join(ROOT, 'closeups')
    draw_map().save(os.path.join(out, 'maze_map.png'), optimize=True)
    print('closeups/maze_map.png', W, 'x', H)
    for v in HERE_VIEWS:
        here_layer(v).save(os.path.join(out, f'maze_map_here_{v}.png'), optimize=True)
    print(f'{len(HERE_VIEWS)} you-are-here layers: closeups/maze_map_here_<view>.png for', ', '.join(HERE_VIEWS))


if __name__ == '__main__':
    sys.exit(main())
