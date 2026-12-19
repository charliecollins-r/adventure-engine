#!/usr/bin/env python3
"""A gull hanging in the wind over the launch, drawn in code on the game's grid (two frames: wings up, wings down).
Writes sprites/gull.png and its sidecar (advkit.sprites.save_sheet); build_adventure.py's LIFE places two over the launch.
No picture was generated for it: a bird this small is a dozen pixels, cheaper and truer drawn by hand."""
import os, sys
import numpy as np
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
from advkit import sprites as S

PAL = {'.': (0, 0, 0, 0), 'o': (52, 48, 64, 255), 'w': (246, 244, 236, 255), 'g': (168, 176, 190, 255),
       'k': (40, 36, 44, 255), 'y': (236, 178, 60, 255)}
UP = ["o.........o.",
      "go.......og.",
      ".gwo...owg..",
      "..gwwowwg...",
      "...owwwwyo..",
      "....oooo....",
      "............"]
DOWN = ["............",
        "............",
        "....owwwo...",
        "..owwwwwwyo.",
        ".owwgoowgo..",
        "og.o....go..",
        "o.........o."]

def cell(rows):
    return np.array([[PAL[c] for c in r] for r in rows], dtype=np.uint8)

if __name__ == '__main__':
    os.chdir(SCN)
    S.save_sheet([cell(UP), cell(DOWN)], 'sprites/gull.png', frame_rate=2.2, scale=2.0)
    print('wrote sprites/gull.png')
