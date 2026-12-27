#!/usr/bin/env python3
"""Teo's tobacco tin, open in the wheelhouse window, a woman's picture in its lid (the wheelhouse's second Look, the
`teo_tin` secret), drawn in code on the game's grid: a red tin with its lid up, a cream picture in the lid with a dark head
and shoulders in it. Writes sprites/teo_tin.png and its sidecar (advkit.sprites.save_sheet); build_adventure.py shows
it in the window once the line has said it (`visible_when` the flag the Look already sets: no new state).
First-room panel round 6 (the designer: the line found a tin and a picture nothing drew). No picture was generated
for it: a thing this small is a few dozen pixels, cheaper and truer drawn by hand."""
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

PAL = {'.': (0, 0, 0, 0), 'k': (34, 22, 20, 255), 'r': (176, 50, 38, 255), 'R': (122, 30, 26, 255),
       'y': (214, 170, 70, 255), 'c': (236, 222, 186, 255), 'h': (70, 46, 34, 255), 'l': (246, 238, 214, 255)}
TIN = [".kkkkkkkk.",          # the lid, up: red, the picture set in it
       "krrrrrrrrk",
       "krccccccrk",
       "krcchhccrk",          # her head
       "krcchhccrk",
       "krchhhhcrk",          # her shoulders
       "krrrrrrrrk",
       "kkkkkkkkkk",          # the hinge
       "kyrrrrrrRk",          # the tin, lit on its left
       "krrrrrrrRk",
       "kkkkkkkkkk"]

if __name__ == '__main__':
    os.chdir(SCN)
    cell = np.array([[PAL[c] for c in r] for r in TIN], dtype=np.uint8)
    S.save_sheet([cell], 'sprites/teo_tin.png', frame_rate=0, scale=2.0)
    print('wrote sprites/teo_tin.png')
