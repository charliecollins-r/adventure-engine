#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: the opening cinematic's pictures, made in code from pictures the game already has
(no new Gemini call).

    backgrounds/raw/ending_480.png the win card's raw picture (scripts/prompts/ending_480.txt): the tower lit, its beam
                                   on the schooner's sails, and the schooner as Gemini drew her, bow to the tower

Read on its own grid at the game's 480x270 (advkit.pixgrid, one value per cell, never averaged), then turned back in
time, game pixel by game pixel:
  - the schooner is cut out (the same outline build_room.py turns for the card) and her hole, grown 4 pixels past its
    rim, filled first from all the clear sky and sea, dark cloud bands included (patch_fill, the horizon kept on its
    row; round 11: a fill from the light sky alone left a lighter box with a straight seam down its right edge);
  - the beam is taken out of the sky, from the lantern's outline on (advkit.edits.patch_fill: whole pixels copied from
    clear sky at the same height, the border first, so the clouds carry on under it with no ghost and no seam);
  - the lantern's glass goes dark (the lamp is out), every warm pixel left in it and behind its rail taken to the
    dark glass's own colours, and a band of sea fog is dithered over the horizon;
  - the payoff's lit shot draws the beam back as a wedge, its lower edge sloping to the frame's edge above the fog,
    fading from the lantern out (0.55 to 0.15, eight dithered steps).

Writes:
    backgrounds/intro_sea.webp     the tower dark in the fog, no ship (drawn back 4x with hard pixels)
    sprites/intro_schooner.png     the schooner as a night silhouette heading for the ledge, two frames (her lantern
                                   bright, then dimmed as she rolls), one sheet pixel a game pixel (`scale` 2)
    backgrounds/intro_sea_lit.webp the same shot for the payoff cutscene: the lamp lit, the beam out, no ship
    sprites/intro_schooner_lit.png the schooner full size and lit, mirrored to sail away (the payoff's sprite)
    sprites/intro.json             the schooner sheet's frame size, where she was cut from, and her run in the
                                   opening (start and end, 960x720 units)
    backgrounds/source/intro_holes.npy  the ship's and the beam's filled pixels, the tower and the drawn beam (left out
                                   of the check): both shots are checked with advkit.edits.seam_report here, and again
                                   by make.py check on the shipped pictures
(The landing scene's figures, the keeper and every sprite the room shows as play begins, are the room's own objects,
laid out by build_adventure.py, so they can never disagree with the room.)
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage
from advkit import pixgrid as P, edits

GAME = (480, 270)
UP = 4                                           # the background is drawn back at 4x (1920x1080), like the rooms

raw = P.load(os.path.join(SCN, 'backgrounds/raw/ending_480.png'))
low = P.fit(P.sample(raw, *P.grid_of(raw)), GAME).astype(np.uint8)
H, W = low.shape[:2]
yy, xx = np.mgrid[0:H, 0:W]

# ── the schooner: the outline build_room.py turns for the card ──────────────────────────────────────────────────────
SHIP = [(300, 176), (330, 104), (356, 72), (364, 60), (402, 54), (424, 54), (438, 60), (438, 172), (432, 176),
        (424, 186), (420, 200), (410, 212), (330, 212), (310, 196)]
poly = np.zeros((H, W), np.uint8)
cv2.fillPoly(poly, [np.array(SHIP, np.int32)], 1)
rgb = low.astype(int)
lum = rgb.mean(2)
ship = poly.astype(bool) & ((lum < 60) | (rgb[..., 0] - rgb[..., 2] > 40))
ship = ndimage.binary_fill_holes(ndimage.binary_closing(ship, iterations=1)) & poly.astype(bool)
ship &= ~((rgb[..., 2] - rgb[..., 0] > 25) & (lum > 45) & (lum < 120))   # the sky between her sails stays sky
_lab, _n = ndimage.label(ship, structure=np.ones((3, 3)))           # only her: the cloud strokes the outline caught
ship = _lab == 1 + int(np.argmax(ndimage.sum(ship, _lab, range(1, _n + 1))))   # would sail along with her
LANTERN = (406, 176, 424, 196)                   # x0, y0, x1, y1: her stern lantern, the one light kept bright
lantern = np.zeros_like(ship)
lantern[LANTERN[1]:LANTERN[3], LANTERN[0]:LANTERN[2]] = True
lantern &= ship & (lum > 120)
HORIZON = 180                                    # where the fog band sits (the sky's pale foot)
SEA = 200                                        # the first row of open sea (measured on the picture)
# Where the sea cuts her hull (owner, Dec 17 2026: she was drawn above the water, floating): about a third of the way
# up her hull: row 202 of the card's picture (her deck at about 187, her keel at 210), and the game row her waterline
# sits on in each shot, a few rows into the open sea (row 200 on) so the sea shows behind her hull on both sides; a
# waterline on the sea's very edge reads as a ship standing on the horizon.
RAW_WL = 202
WL_AT = {'schooner': 205, 'schooner_lit': 209}

# ── the beam and the ship out of the picture ────────────────────────────────────────────────────────────────────
# The beam is the only warm thing in this sky (the clouds are blue and violet): the warm, bright pixels joined to the
# lantern's right edge (x 131, where its frame bar ends), grown two pixels for its dithered rim, but never onto the
# gallery rail below the lantern. Her hole is her whole outline, rigging, glow and the sky between, and her lantern's
# halo. Both are filled by advkit.edits.patch_fill: every pixel a whole pixel copied from clear sky (or open sea) of
# the same picture at about the same height, the hole's border first, each patch matched on the known pixels around
# it, so the clouds carry on with no ghost of the beam's dither and no box where she stood (round 10: a rank fill
# and a fixed 140-pixel shift showed both).
ROOT = 131                                       # the lantern's outline: the beam starts on the next column
warm = rgb[..., 0] - rgb[..., 2] > -24
hole = ndimage.binary_dilation(poly.astype(bool), iterations=3)
hole |= ndimage.binary_dilation(warm & (xx > 288) & (yy > 40) & (yy < 222), iterations=2)
core = warm & (lum > 60) & (xx >= ROOT) & (yy < HORIZON)
_lab, _n = ndimage.label(core, structure=np.ones((3, 3)))
_root = np.unique(_lab[36:60, ROOT:ROOT + 3])
core = np.isin(_lab, _root[_root > 0])           # only what touches the lantern: the beam, not a warm cloud
rail = (xx < 147) & (yy >= 55)                   # the gallery rail under the lantern, kept
fill = ndimage.binary_dilation(core, iterations=4) & (xx >= ROOT) & (yy < HORIZON + 2) & ~(rail & ~core) & ~hole
source = np.zeros((H, W), bool)
source[:HORIZON + 30, 152:] = True               # sky clear of the tower
source[HORIZON - 6:, 215:] = True                # open sea clear of the spray on the rocks
source &= ~((yy < SEA) & (lum > 170))            # and no fleck of spray carried up into the sky
# Her hole first, from all the clear sky and sea, dark cloud bands included: the sky round her has them, and a fill
# from the light sky alone came back a lighter, smoother box with a straight seam down its right edge (round 11). It
# is grown SHIP_RIM more pixels, so the rim her outline left (a pixel or two lighter where her glow was) goes too.
SHIP_RIM = 4
hole = ndimage.binary_dilation(hole, iterations=SHIP_RIM) & ~(rail & ~core)
fill &= ~hole
on_row = lambda y: HORIZON - 10 <= y <= SEA + 8                    # the horizon stays on its row
out = edits.patch_fill(low, hole, source & ~fill, half=4, row_window=8, same_row=on_row)
# then the beam, from the sky without the dark cloud bands: beside the lantern the beam crossed plain sky, and a dark
# band there reads as the beam's shadow
beam_source = source & ~((yy < HORIZON - 10) & (lum < 70)) & ~hole
out = edits.patch_fill(out, fill, beam_source, half=3, row_window=8, same_row=on_row)
# the check a reviewer makes at 200%: no straight seam on or in either filled hole, no box (advkit.edits.seam_report);
# make.py check runs it again on the shipped pictures
HOLES = {'ship': hole, 'beam': fill}
TOWER = rail | (xx < ROOT)                       # the lantern's frame and the rail: real edges, never a seam
def seams(img, holes, ignore, shot):
    for name, m in holes.items():
        bad = edits.seam_report(img, m, ignore=ignore)
        if bad:
            sys.exit(f'build_intro.py: the {name} fill in {shot} shows a seam or a box: {bad}')
# (checked as shipped, fog and all, below: the fog-free fill once read a dark cloud band carried into her hole as
# residue, a band the fog then softens into the sky round it, so the as-shipped check is the one that counts)

clean = out.copy()                                             # no beam, no ship, the lamp still lit (the payoff's base)

# ── the lamp out: the lantern's lit glass goes dark ─────────────────────────────────────────────────────────────────
LAMP = (96, 26, ROOT, 60)                        # the glass inside the lantern's frame, never the sky beside it
lit = np.zeros((H, W), bool)
lit[LAMP[1]:LAMP[3], LAMP[0]:LAMP[2]] = True
lit &= (lum > 110) | (rgb[..., 0] - rgb[..., 2] > 45)
GLASS = np.array([(30, 38, 52), (38, 48, 64), (46, 58, 76)])
shade = np.clip(((lum - 110) / 60).astype(int), 0, 2)
out[lit] = GLASS[shade[lit]]
# the lamp's glints on the gallery rail under it go out with it (they read as a light left on)
glint = rail & (xx >= ROOT - 14) & (xx < 150) & (yy < 70) & (lum > 90) & (rgb[..., 0] - rgb[..., 2] > -24)
glint &= ~(fill | hole)                          # the beam's own pixels there are sky now, not rail
out[glint] = GLASS[0]
# First-room panel round 2 (the Director: in the light-out shot the lantern's panes still read faint amber against "The
# lamp did not wait up for him"): what was left warm in the lantern and behind its gallery rail (the lower panes, the
# brass between the frame bars, the lit floor of the lantern room) goes cold too. Each such pixel takes the colour of
# the dark glass's own pixels (the same shot's cold panes) nearest it in brightness, held under the brightest pane, so
# every pixel is still a whole game pixel of a colour the painting already has; near-black iron stays as drawn.
PANES = (94, 26, 142, 67)                        # x0, y0, x1, y1: the lantern and the gallery behind its rail
pane_box = np.zeros((H, W), bool)
pane_box[PANES[1]:PANES[3], PANES[0]:PANES[2]] = True
pane_box &= ~(fill | hole)
o = out.astype(int)
o_lum = o.mean(2)
amber = pane_box & (o[..., 0] - o[..., 2] > 8) & (o_lum >= 24)
cold = pane_box & (o[..., 2] - o[..., 0] > 8) & (xx < ROOT)
pane_cols = np.unique(out[cold].reshape(-1, 3), axis=0).astype(int)
pane_lum = pane_cols.mean(1)
want = np.minimum(o_lum[amber], np.percentile(pane_lum, 80))
out[amber] = pane_cols[np.abs(pane_lum[None, :] - want[:, None]).argmin(1)].astype(np.uint8)

# ── sea fog: a band over the horizon, dithered on the game grid (ordered 4x4 Bayer), thinning upward ─────────────────
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
FOG = np.array([112, 126, 134])
d = np.abs(yy - HORIZON)
k = np.clip(0.5 - d / 130.0, 0, 0.5) + np.clip((HORIZON - yy) / 600.0, 0, 0.1)
k = np.where(yy > HORIZON + 28, k * 0.4, k)
step = np.floor(k * 4 + BAYER[yy % 4, xx % 4]) / 4.0            # four fog levels, dithered between
step = np.clip(step, 0, 0.5)[..., None]
def fog(img):
    return (img * (1 - step) + FOG * step).round().astype(np.uint8)
out = fog(out)
sea_dark = out.copy()
P.save(P.upscale(out, UP), os.path.join(SCN, 'backgrounds/intro_sea.webp'))

# ── the payoff's picture (setting.cutscenes.lamp_lit): the same shot, the lamp lit (the raw's own lantern) and the
# beam drawn back in code along the raw's own edges, run on to the frame's edge (she is a sprite that goes about, so
# there is no ship for it to stop on), and the same fog
# The raw's beam edges start at the lantern's outline (rows 39 and 56); its lower edge, run on at the raw's slope,
# would reach the horizon by x 366 and be cut flat along it to the frame's edge (round 11), so both edges are pitched
# up a little: the lower edge reaches the frame's edge at row 176, still above the fog band, sloping all the way.
BEAM_TOP, BEAM_BOT = ((ROOT, 39), (480, 122)), ((ROOT, 56), (480, 176))
cone = np.zeros((H, W), np.uint8)
cv2.fillPoly(cone, [np.array([BEAM_TOP[0], BEAM_TOP[1], BEAM_BOT[1], BEAM_BOT[0]], np.int32)], 1)
cone = cone.astype(bool) & (yy < HORIZON - 1) & (xx >= ROOT) & ~(rail & ~core)   # the rail stays in front
rim = cone & ~ndimage.binary_erosion(cone, iterations=2)
BEAM_RGB = np.array([250, 216, 150])
# First-room panel round 2 (the Critic and the Director: one even band to the frame's edge read as an overlay on the
# painting): the beam falls off from about 0.55 at the lantern to 0.15 at the frame's edge, in eight steps dithered
# between on the game grid (the fog's 4x4 Bayer), so every pixel is still one whole game pixel of one colour
BEAM_NEAR, BEAM_FAR, BEAM_STEPS = 0.55, 0.15, 8
reach = np.clip((xx - ROOT) / float(W - 1 - ROOT), 0, 1)
level = np.floor(reach * BEAM_STEPS + BAYER[yy % 4, xx % 4]) / BEAM_STEPS        # 0..1 in eighths, dithered
fall = BEAM_NEAR + (BEAM_FAR - BEAM_NEAR) * np.clip(level, 0, 1)
a = np.where(rim, np.where((xx + yy) % 2 == 0, fall * 0.9, 0.0), np.where(cone, fall, 0.0))[..., None]   # a dithered edge
lit_out = (clean * (1 - a) + BEAM_RGB * a).round().astype(np.uint8)
sea_lit = fog(lit_out)
# both shots checked as shipped (fog and all): the lit one with the drawn beam left out, its edges are meant
seams(sea_dark, HOLES, TOWER, 'intro_sea.webp')
seams(sea_lit, {'ship': hole}, TOWER | ndimage.binary_dilation(cone, iterations=2), 'intro_sea_lit.webp')
# the holes, for make.py check to run the same check on the shipped pictures (ship, beam, tower, beam drawn back)
np.save(os.path.join(SCN, 'backgrounds/source/intro_holes.npy'),
        np.stack([hole, fill, TOWER, ndimage.binary_dilation(cone, iterations=2)]))
P.save(P.upscale(sea_lit, UP), os.path.join(SCN, 'backgrounds/intro_sea_lit.webp'))

# ── the schooner sprite: a night silhouette, her lantern lit ────────────────────────────────────────────────────────
x0, x1 = np.nonzero(ship.any(0))[0][[0, -1]]
y0, y1 = np.nonzero(ship.any(1))[0][[0, -1]]
crop = rgb[y0:y1 + 1, x0:x1 + 1]
m = ship[y0:y1 + 1, x0:x1 + 1]
lm = lantern[y0:y1 + 1, x0:x1 + 1]
# She is farther out than the card's ship (the window's lantern must still be a far light when play begins), so she is
# drawn at half size: each 2x2 block of game pixels becomes one, opaque when two or more of its four are, its colour
# the mean of those (a dark silhouette, so the mean stays on the night palette), a lantern block kept lantern.
hh, ww = (crop.shape[0] + 1) // 2 * 2, (crop.shape[1] + 1) // 2 * 2
def pad(a):
    return np.pad(a, ((0, hh - a.shape[0]), (0, ww - a.shape[1])) + ((0, 0),) * (a.ndim - 2))
crop, m, lm = pad(crop), pad(m), pad(lm)
blk = lambda a: a.reshape(hh // 2, 2, ww // 2, 2, *a.shape[2:])
mc = blk(m).sum((1, 3))
col = (blk(crop * m[..., None]).sum((1, 3)) / np.maximum(mc, 1)[..., None])
lit_blk = blk(lm).any((1, 3))
lcol = blk(crop * lm[..., None]).sum((1, 3)) / np.maximum(blk(lm).sum((1, 3)), 1)[..., None]
m, lm = mc >= 2, lit_blk
crop = np.where(lm[..., None], lcol, col)
m |= lm
NIGHT = np.array([28, 34, 48])
dark = (crop * 0.24 + NIGHT * 0.76).round()                   # sails and hull in the dark, no beam on them
frames = []
for glow in (1.0, 0.7):
    f = np.zeros(crop.shape[:2] + (4,), np.uint8)
    f[..., :3] = np.where(lm[..., None], np.clip(crop * glow + (1 - glow) * NIGHT, 0, 255), dark)
    f[..., 3] = np.where(m, 255, 0)
    frames.append(f)
sheet = np.concatenate(frames, 1)
fh, fw = crop.shape[:2]
Image.fromarray(sheet).save(os.path.join(SCN, 'sprites/intro_schooner.png'))

# ── the lit schooner for the payoff: full size, her sails gold in the beam as the card's raw drew them, mirrored
# (bow to the right) so she is going about, away from the rocks: the card's own turned ship, as a sprite
full = np.zeros((y1 - y0 + 1, x1 - x0 + 1, 4), np.uint8)
full[..., :3] = rgb[y0:y1 + 1, x0:x1 + 1]
full[..., 3] = np.where(ship[y0:y1 + 1, x0:x1 + 1], 255, 0)
Image.fromarray(full[:, ::-1]).save(os.path.join(SCN, 'sprites/intro_schooner_lit.png'))

# ── the sea in front of her: a band of each shot's own sea, from her waterline down past her keel, drawn after her
# sprite, so the bottom third of her hull is under the water and a bob (2 units, under a game pixel) never lifts the
# keel clear. Its top edge rolls a row up and down like the swell; below it the band is the picture itself, so only
# her hull shows it.
X_FROM = 260                                     # her runs keep right of this
def band(pic, wl, keel_rows, name):
    top, bot = wl - 1, wl + keel_rows + 4
    xs = np.arange(X_FROM, W)
    wave = np.round(np.sin(xs * 0.55) * 0.75).astype(int)          # -1, 0 or 1
    b = np.zeros((bot - top, len(xs), 4), np.uint8)
    b[..., :3] = pic[top:bot, X_FROM:W]
    b[..., 3] = np.where(np.arange(top, bot)[:, None] >= wl + wave[None, :], 255, 0)
    Image.fromarray(b).save(os.path.join(SCN, f'sprites/{name}.png'))
    return {'file': f'sprites/{name}.png', 'frame_width': len(xs), 'frame_height': bot - top, 'columns': 1,
            'at': [(X_FROM + len(xs) / 2) * 2, round(bot * 720 / H, 3)]}
units_y = lambda row: round(row * 720 / H, 3)

# her run in the opening: in from beyond the right edge toward the ledge, her waterline on WL_AT, bottom-centre
# (960x720 units); the payoff's ship where the card has her, her waterline on the card's
lit_h = int(y1 - y0 + 1)
WL_ROW = {'schooner': (RAW_WL - int(y0)) // 2, 'schooner_lit': RAW_WL - int(y0)}   # her waterline, in sheet rows
far_y = units_y(WL_AT['schooner'] + (fh - WL_ROW['schooner']))
meta = {'schooner': {'file': 'sprites/intro_schooner.png', 'frame_width': fw, 'frame_height': fh,
                     'columns': 2, 'source': [int(x0), int(y0), int(x1), int(y1)],
                     'start': [1010, far_y], 'end': [700, far_y]},
        'schooner_lit': {'file': 'sprites/intro_schooner_lit.png', 'frame_width': int(x1 - x0 + 1),
                         'frame_height': lit_h, 'columns': 1,
                         'at': [round((x0 + x1 + 1) / 2 * 2), units_y(WL_AT['schooner_lit'] + (lit_h - WL_ROW['schooner_lit']))]},
        'sea_band': band(sea_dark, WL_AT['schooner'], fh - WL_ROW['schooner'], 'intro_sea_band'),
        'sea_band_lit': band(sea_lit, WL_AT['schooner_lit'], lit_h - WL_ROW['schooner_lit'], 'intro_sea_band_lit')}
json.dump(meta, open(os.path.join(SCN, 'sprites/intro.json'), 'w'), indent=2)
print(f"wrote backgrounds/intro_sea.webp, sprites/intro_schooner.png: the schooner {fw}x{fh} game pixels, "
      f"{int(fill.sum())} beam pixels taken out of the sky, {int(lit.sum())} lantern pixels darkened")
