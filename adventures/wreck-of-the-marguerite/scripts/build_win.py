#!/usr/bin/env python3
"""The Wreck of the Marguerite: the win card's picture, drawn from the finale's last moment (round 6: "the win painting
is the launch at sunset with nobody on it"). No new picture: the sunset room without its far launch
(backgrounds/source/sunset_low.png, build_rooms.py) with the finale's sprites laid on it in game pixels where the finale
leaves them (scripts/finale_spots.py): Odile on the coiled hose holding Pomme, Ida bareheaded beside her, Teo bent over
the Edison with Anton's cylinder on it, and the Corbetts' launch alongside with Sully cap in hand, its hull's last rows
under the sea (round 7). Also writes the finale's sea band, `sprites/sea_band_sunset.png` and its sidecar (the
painting's own sea, drawn in front of the launch in the game too) and `sprites/sea_moored_sunset.png` (round 18:
the sea round her once she lies at rest: the band's colour from the sea behind her, a broken reflection under her
keel, three gold glints at her bow). Each sprite gets the sunset view's warm
`sprite_filter` (sepia 0.25, saturate 1.1, brightness 0.92), as the game draws them, and the people on the card a
little more into the sun's orange (sunset_card, polish round 4).

    python3 scripts/build_win.py      # backgrounds/win_card.webp (1920x1080), read by build_adventure.py

Reads: backgrounds/source/sunset_low.png, sprites/source/odile_doll.png, ida_bare.png, teo.png, sully_boat_cap.png,
edison_cylinder.png.
"""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import finale_spots as FS


def sunset_filter(rgb):
    """CSS sepia(0.25) saturate(1.1) brightness(0.92), per pixel (the W3C filter matrices)."""
    a = 0.25
    sep = np.array([[0.393 + 0.607 * (1 - a), 0.769 - 0.769 * (1 - a), 0.189 - 0.189 * (1 - a)],
                    [0.349 - 0.349 * (1 - a), 0.686 + 0.314 * (1 - a), 0.168 - 0.168 * (1 - a)],
                    [0.272 - 0.272 * (1 - a), 0.534 - 0.534 * (1 - a), 0.131 + 0.869 * (1 - a)]])
    s = 1.1
    sat = np.array([[0.213 + 0.787 * s, 0.715 - 0.715 * s, 0.072 - 0.072 * s],
                    [0.213 - 0.213 * s, 0.715 + 0.285 * s, 0.072 - 0.072 * s],
                    [0.213 - 0.213 * s, 0.715 - 0.715 * s, 0.072 + 0.928 * s]])
    out = rgb.astype(float) @ sep.T @ sat.T * 0.92
    return np.clip(out, 0, 255).round().astype(np.uint8)


# Polish round 4 (the figures stood cool and neutral against the orange sunset: the view's mild filter alone): on the
# card the people are lit by the low sun too, the filter's result pulled 40% of the way toward its own lightness in
# the sunset's orange, so a white blouse reads peach and a grey suit warm khaki, their shading kept
SUN = np.array([1.0, 0.72, 0.5])
SUN_MIX = 0.4


def sunset_card(rgb):
    out = sunset_filter(rgb).astype(float)
    lum = out @ np.array([0.299, 0.587, 0.114])
    warm = lum[..., None] * SUN / (SUN @ np.array([0.299, 0.587, 0.114]))
    return np.clip(out * (1 - SUN_MIX) + warm * SUN_MIX, 0, 255).round().astype(np.uint8)


def frame(name, col=0, flip=False):
    folder = os.path.join(SCN, 'sprites', 'source' if name == 'odile_doll' else '')   # a build input (round 11)
    im = np.asarray(Image.open(os.path.join(folder, f'{name}.png')).convert('RGBA'))
    meta = json.load(open(os.path.join(folder, f'{name}.json')))
    fw = meta['frame_width']
    cell = im[:meta['frame_height'], col * fw:(col + 1) * fw]
    return cell[:, ::-1] if flip else cell


def lay(room, cell, at, grade=sunset_filter):
    """A sprite with its bottom-centre at `at` (960x720 units) onto the 480x270 room, graded by `grade`."""
    x, y = round(at[0] / 2), round(at[1] * 0.375)
    h, w = cell.shape[:2]
    x0, y0 = x - w // 2, y - h
    for r in range(h):
        for c in range(w):
            yy, xx = y0 + r, x0 + c
            if 0 <= yy < room.shape[0] and 0 <= xx < room.shape[1] and cell[r, c, 3] > 0:
                room[yy, xx] = grade(cell[r, c, :3][None, None])[0, 0]
    return room


def sea_band(pic):
    """The sea in front of the Corbetts' launch (round 7: its flat bottom sat on top of the water with a dotted fringe):
    the painting's own sea from just above the launch's waterline down past its keel, only where the painting is sea
    (purple, never the rail's wood or the Edison's brass), the top edge rolling a row up and down like the swell. Drawn
    after the launch (its feet are lower), so the hull's last rows are under the water wherever it glides."""
    b = FS.SEA_BAND
    top, bot, x0, x1 = b['top'], b['bottom'], b['x0'], b['x1']
    xs = np.arange(x0, x1)
    # -1, 0 or 1; round 17 (the panel: the hull's foot read as cut out): two swells out of step, so the edge rolls
    # unevenly along the hull instead of on a regular beat
    wave = np.clip(np.round(np.sin(xs * 0.55) * 0.6 + np.sin(xs * 0.19 + 1.3) * 0.7), -1, 1).astype(int)
    rows = np.arange(top, bot)[:, None]
    px = pic[top:bot, x0:x1].astype(int)
    sea = px[..., 2] > 0.6 * px[..., 0]
    band = np.zeros((bot - top, len(xs), 4), np.uint8)
    band[..., :3] = pic[top:bot, x0:x1]
    band[..., 3] = np.where((rows >= top + 1 + wave[None, :]) & sea, 255, 0)
    return band


def moored(pic, band):
    """Round 18 (the panel: the launch at rest still read as a cut-out): what the sea does round her once she lies off
    the rail, an overlay drawn over the sea band (shown, fading in, as Sully takes off his cap; the win card too):
    where the band covers her hull's foot, the sea's colour is taken from the sea just above it in the painting (the
    sea behind her), not the paler swell under the sun's track; under her keel a darker reflection of the hull, broken
    by the swell and fading in three rows; and three bright gold glints on the water at her bow, toward the sun."""
    b = FS.SEA_BAND
    top, x0, x1 = b['top'], b['x0'], b['x1']
    h = b['moored_bottom'] - top
    out = np.zeros((h, x1 - x0, 4), np.uint8)
    boat = frame('sully_boat_cap')
    bx = round(FS.BOAT_AT[0] / 2) - boat.shape[1] // 2      # her hull's columns and last row on the low grid
    keel = round(FS.BOAT_AT[1] * 0.375)                      # the first row under her
    hull_cols = [x for x in range(x0, x1) if 0 <= x - bx < boat.shape[1] and boat[-1, x - bx, 3] > 0]
    # the swell breaks the reflection in runs of uneven length, shorter and sparser row by row (never a regular stitch)
    rng = np.random.default_rng(1901)
    gaps = set()
    for k in range(3):
        x = x0
        while x < x1:
            x += int(rng.integers(3, 9 - 2 * k))
            for g in range(int(rng.integers(1, 2 + k))):
                gaps.add((x + g, k))
            x += 2
    for x in hull_cols:
        c = x - x0
        # the sea behind her: the median of the painting's sea cells a little above the waterline in this column
        col = pic[top - 11:top, x].astype(int)
        sea = col[col[:, 2] > 0.6 * col[:, 0]]
        behind = np.median(sea, 0) if len(sea) else pic[top, x].astype(float)
        for r in range(band.shape[0]):
            if band[r, c, 3] and top + r < keel:
                out[r, c, :3] = np.clip(behind, 0, 255).astype(np.uint8)
                out[r, c, 3] = 255
        # the reflection: three rows under the keel, darker, broken where the swell catches the light
        for k, dark in enumerate((0.58, 0.68, 0.8)):
            y = keel + k
            if y - top >= h or (x, k) in gaps:
                continue
            px = pic[y, x].astype(float)
            if px[2] > 0.6 * px[0]:                            # only on the sea
                out[y - top, c, :3] = np.clip(px * dark, 0, 255).astype(np.uint8)
                out[y - top, c, 3] = 255
    # three glints at her bow's waterline, the sun's side: bright gold, one a cell longer
    if hull_cols:
        bow = min(hull_cols)
        for gx, gy in ((bow + 4, keel - 1), (bow + 5, keel - 1), (bow + 11, keel), (bow + 19, keel - 1)):
            if x0 <= gx < x1 and 0 <= gy - top < h:
                out[gy - top, gx - x0] = (255, 222, 138, 255)
    return out


room = np.asarray(Image.open(os.path.join(SCN, 'backgrounds', 'source', 'sunset_low.png')).convert('RGB')).copy()
band = sea_band(room)
over = moored(room, band)
Image.fromarray(over, 'RGBA').save(os.path.join(SCN, 'sprites', 'sea_moored_sunset.png'))
json.dump({'file': 'sprites/sea_moored_sunset.png', 'frame_width': over.shape[1], 'frame_height': over.shape[0],
           'columns': 1, 'rows': 1, 'frame_rate': 0, 'scale': 2.0,
           'anchor': [(FS.SEA_BAND['x0'] + FS.SEA_BAND['x1']) / 2 * 2, round(FS.SEA_BAND['moored_bottom'] / 0.375, 3)]},
          open(os.path.join(SCN, 'sprites', 'sea_moored_sunset.json'), 'w'), indent=2)
Image.fromarray(band, 'RGBA').save(os.path.join(SCN, 'sprites', 'sea_band_sunset.png'))
json.dump({'file': 'sprites/sea_band_sunset.png', 'frame_width': band.shape[1], 'frame_height': band.shape[0],
           'columns': 1, 'rows': 1, 'frame_rate': 0, 'scale': 2.0,
           'anchor': [(FS.SEA_BAND['x0'] + FS.SEA_BAND['x1']) / 2 * 2, round(FS.SEA_BAND['bottom'] / 0.375, 3)]},
          open(os.path.join(SCN, 'sprites', 'sea_band_sunset.json'), 'w'), indent=2)
room = lay(room, frame('sully_boat_cap'), FS.BOAT_AT)
x0, y0 = FS.SEA_BAND['x0'], FS.SEA_BAND['top']
on = band[..., 3] > 0
room[y0:y0 + band.shape[0], x0:x0 + band.shape[1]][on] = band[..., :3][on]       # the painting's own sea, unfiltered
on = over[..., 3] > 0                                                              # and the sea round her at rest
room[y0:y0 + over.shape[0], x0:x0 + over.shape[1]][on] = over[..., :3][on]
for name, at, kw in (('teo', FS.TEO, {'flip': True}), ('edison_cylinder', FS.CYLINDER, {}),
                     ('odile_doll', FS.ODILE, {}), ('ida_bare', FS.IDA, {})):
    room = lay(room, frame(name, **kw), at, sunset_card)
big = np.repeat(np.repeat(room, 4, 0), 4, 1)
Image.fromarray(big).save(os.path.join(SCN, 'backgrounds', 'win_card.webp'), lossless=True)
print('win card: the finale\'s last moment -> backgrounds/win_card.webp')
