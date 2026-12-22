#!/usr/bin/env python3
"""The Rising Song's two keys (ui/hum_long.png, ui/hum_short.png), drawn in code on the game's pixel grid: no Gemini.

The song is a keypad of two notes, a long hum and a short one (owner, Dec 22 2026: no timing puzzles; the song is a
clued sequence the frogs, the owl and the bees each teach a phrase of). Each key is 24x24 game pixels, written at 4
screen pixels a game pixel (96x96, like the item icons), in the Moon's silver with a night-blue outline.

    python3 scripts/build_song_keys.py        (from adventures/moon-in-the-millpond/; make.py art runs it)
"""
import os
from PIL import Image

SCN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(SCN, 'ui')
N, CELL = 24, 4
INK, SILVER, LIGHT, SHADE = (28, 34, 64, 255), (206, 214, 236, 255), (246, 248, 255, 255), (150, 160, 198, 255)


def blank():
    return [[None] * N for _ in range(N)]


def disc(g, cx, cy, r):
    """A filled pixel disc with a one-pixel outline, lit from the top left."""
    for y in range(N):
        for x in range(N):
            d = ((x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2) ** 0.5
            if d <= r - 1:
                g[y][x] = SILVER
            elif d <= r:
                g[y][x] = INK


def bar(g, x0, x1, y0, y1):
    """A long rounded bar (a held note) with a one-pixel outline."""
    r = (y1 - y0) / 2
    cy = (y0 + y1) / 2
    for y in range(N):
        for x in range(N):
            px, py = x + 0.5, y + 0.5
            nx = min(max(px, x0 + r), x1 - r)       # the nearest point on the bar's spine
            d = ((px - nx) ** 2 + (py - cy) ** 2) ** 0.5
            if d <= r - 1:
                g[y][x] = SILVER
            elif d <= r:
                g[y][x] = INK


def shade(g):
    """A light pixel run along the top inside edge and a shade along the bottom: lit from above."""
    for y in range(N):
        for x in range(N):
            if g[y][x] != SILVER:
                continue
            if y > 0 and g[y - 1][x] == INK:
                g[y][x] = LIGHT
            elif y < N - 1 and g[y + 1][x] == INK:
                g[y][x] = SHADE


def save(g, name):
    im = Image.new('RGBA', (N * CELL, N * CELL), (0, 0, 0, 0))
    for y in range(N):
        for x in range(N):
            if g[y][x]:
                im.paste(g[y][x], (x * CELL, y * CELL, (x + 1) * CELL, (y + 1) * CELL))
    os.makedirs(OUT, exist_ok=True)
    im.save(os.path.join(OUT, f'{name}.png'))
    print(f'ui/{name}.png')


g = blank(); bar(g, 2, 22, 8, 16); shade(g); save(g, 'hum_long')
g = blank(); disc(g, 12, 12, 5); shade(g); save(g, 'hum_short')
