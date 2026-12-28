#!/usr/bin/env python3
"""The Wreck of the Marguerite: the opening's first shot at night, graded in code from the day sea it was drawn as.

First-room panel round 8 (Dec 27 2026, the director): the shot was the day painting under a near-black shade (0.84),
so for its first seconds the screen was nearly black, and the painting's dithered sky rows showed through the shade
as bands. This grades the picture itself, cell by cell on its own grid (never resampled), so the night reads without
a shade over it:
  - the sky is a smooth night gradient, one colour a row, deep blue at the top to a lighter blue at the horizon (the
    painting's sunset clouds and its dither rows go with the day sky);
  - a moon, drawn here in whole game cells, stands over the place she strikes, with a faint halo;
  - the island is a dark silhouette, a little green;
  - the sea keeps every stroke of its own texture, each cell mapped by its brightness onto a moonlit ramp, so the surf
    on the reef and the painting's glints come out as moonlight on the water.

Reads:  backgrounds/source/intro_sea_low.png (build_rooms.py: the opening's sea on its own 464-cell grid)
Writes: backgrounds/intro_night.webp (4x with hard pixels, as build_rooms.py writes the rooms), and
        backgrounds/source/intro_night_low.png
Run from anywhere: python3 scripts/build_intro_night.py (Pillow, NumPy).
"""
import os, sys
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
    return os.path.normpath(os.path.join(HERE, '../../..'))


sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
import numpy as np
from PIL import Image
from advkit import pixgrid as P

SKY_TOP, SKY_HORIZON = np.array((7, 11, 33)), np.array((36, 52, 96))
SKY_CURVE = 1.7                      # how late the sky lightens toward the horizon
ISLAND_BOX = (0, 110, 92)            # x below 110, rows from 92 to the horizon: the island and its palms
ISLAND_APART = 45                    # a cell this far from its row's sky colour is island, not sky
ISLAND_DARK = 170                    # and darker than this (the cream sky's dither rows and the clouds' feet are not)
# the sea's brightness (0.3 R + 0.59 G + 0.11 B) onto moonlit colours, interpolated between stops
SEA_RAMP = [(0, (2, 5, 16)), (90, (9, 22, 52)), (130, (18, 40, 80)), (180, (44, 70, 116)),
            (225, (120, 146, 188)), (255, (206, 220, 240))]
ISLAND_DIM, ISLAND_TINT = 0.55, np.array((0, 7, 2))
# The moon: over the strike (the liner stops at x 525 in 960x720 units, the shot's cover fit puts a cell at
# x = 2.687 c - 143.6, y = 2.687 r), low enough to stay in the camera's frame from the first frame to the push in
MOON = (228, 78, 5)                  # centre cell, radius in cells
MOON_CORE, MOON_RIM, MOON_SEA = np.array((236, 234, 212)), np.array((196, 198, 184)), np.array((210, 208, 190))
MOON_MARIA = [(-2, -1), (-1, -2), (1, 1), (2, 0), (0, 2)]   # the darker seas on her face, offsets from the centre
HALO = (8, 0.22, np.array((96, 116, 170)))                  # radius, mix, colour


def horizon_row(a):
    """The first row that is sea: deep blue (little red, much blue) across the open water right of the island."""
    for y in range(a.shape[0]):
        row = a[y, 150:].astype(int)
        if row[:, 0].mean() < 70 and (row[:, 2] - row[:, 0]).mean() > 60:
            return y
    raise SystemExit('build_intro_night: no horizon found')


def ramp(lum, stops):
    xs = np.array([s[0] for s in stops], float)
    cs = np.array([s[1] for s in stops], float)
    return np.stack([np.interp(lum, xs, cs[:, c]) for c in range(3)], -1)


def night(low):
    a = low.astype(float)
    h, w = a.shape[:2]
    hz = horizon_row(low)
    out = np.zeros_like(a)
    lum = a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11
    # the sea and the beach: each cell by its brightness
    out[hz:] = ramp(lum[hz:], SEA_RAMP)
    # the sky: one colour a row
    t = (np.arange(hz) / max(1, hz - 1)) ** SKY_CURVE
    out[:hz] = (SKY_TOP[None] * (1 - t[:, None]) + SKY_HORIZON[None] * t[:, None])[:, None, :]
    # the island against it: cells far from their row's sky colour, inside its box
    x1, y0 = ISLAND_BOX[1], ISLAND_BOX[2]
    sky = np.median(a[:hz, 150:], axis=1)
    apart = (np.abs(a[:hz] - sky[:, None, :]).sum(-1) > ISLAND_APART) & (lum[:hz] < ISLAND_DARK)
    island = np.zeros((hz, w), bool)
    island[y0:, :x1] = apart[y0:, :x1]
    pad = np.pad(island, 1)                     # a lone cell with no island beside it is a speck of the day sky
    near = sum(np.roll(np.roll(pad, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1))[1:-1, 1:-1] - island
    island &= near > 0
    out[:hz][island] = ramp(lum[:hz][island], SEA_RAMP) * ISLAND_DIM + ISLAND_TINT
    # the moon and its halo
    cx, cy, r = MOON
    ys, xs = np.mgrid[0:h, 0:w]
    d = np.hypot(xs - cx, ys - cy)
    hr, hmix, hcol = HALO
    halo = (d > r + 0.5) & (d <= hr) & (ys < hz)
    out[halo] = out[halo] * (1 - hmix) + hcol * hmix
    disc = d <= r + 0.5
    out[disc] = MOON_RIM
    out[d <= r - 0.5] = MOON_CORE
    for dx, dy in MOON_MARIA:
        out[cy + dy, cx + dx] = MOON_SEA
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def main():
    low = np.asarray(Image.open(os.path.join(SCN, 'backgrounds', 'source', 'intro_sea_low.png')).convert('RGB'))
    n = night(low)
    Image.fromarray(n).save(os.path.join(SCN, 'backgrounds', 'source', 'intro_night_low.png'))
    P.save(P.upscale(n, 4), os.path.join(SCN, 'backgrounds', 'intro_night.webp'))
    print(f'intro_night: {n.shape[1]}x{n.shape[0]} cells, horizon at row {horizon_row(low)} -> backgrounds/intro_night.webp')


if __name__ == '__main__':
    main()
