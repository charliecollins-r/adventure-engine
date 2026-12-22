#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: Commodore's reactions, drawn in code from his own loaf frames (whole-pixel edits on the
house grid, nothing resampled, no new picture). Run from anywhere (make.py art runs it after build_sprites.py).

Every way the player touches the cat gets an answer on screen, not only in words (owner, Dec 21 2026: "what the words
say, the screen shows"; Follow the Water's capuchin is the model). build_adventure.py plays each reaction as a hidden
prop shown in the cat's place for the length of a pose (play_pose `also`/`instead_of`), so none of it is game state.

Reads:  sprites/raw/cat_eat.png (his eating frames), sprites/cat_loaf.png (build_sprites.py: 0 eyes half open, 1 shut, 2 an ear back)
Writes: sprites/cat_after.png (his supper once: eating, a lick, curled up; played once) and
        sprites/cat_react.png and its sidecar, one row of frames on the loaf's own cells:
          0 shut   1 an ear back   2 one eye open   3 one eye open, nose twitching (a sniff)
          4 ears flat   5 ears flat, one eye open (a growl)   6 a pixel flatter and wider (he becomes heavier)
"""
import os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
d = HERE
while os.path.dirname(d) != d and not os.path.isdir(os.path.join(d, 'tools', 'advkit')):
    d = os.path.dirname(d)
sys.path.insert(0, os.path.join(d, 'tools'))
from advkit import sprites as S
os.chdir(SCN)

FW = 43
sheet = np.asarray(Image.open('sprites/cat_loaf.png').convert('RGBA')).copy()
shut, ear = sheet[:, FW:2 * FW].copy(), sheet[:, 2 * FW:3 * FW].copy()

LID, AMBER, AMBER_LO, PUPIL = (36, 18, 4, 255), (246, 206, 70, 255), (196, 152, 44, 255), (18, 12, 6, 255)
OUTLINE = (17, 0, 0, 255)                                   # the loaf's own darkest outline colour

def eye_open(c):
    """His far eye (the shut line at row 9, x 9-10) opened a slit: a lid line over amber and a pupil."""
    c = c.copy()
    c[8, 9], c[8, 10] = LID, LID
    c[9, 9], c[9, 10] = AMBER, PUPIL
    c[10, 9], c[10, 10] = AMBER_LO, AMBER_LO
    return c

def sniff(c):
    """The muzzle's front column lifted a pixel: the nose twitching at the smell."""
    c = c.copy()
    col = c[8:13, 1].copy()
    c[8:12, 1] = col[1:]
    c[12, 1] = c[12, 2]
    return c

def ears_flat(c):
    """Both ears laid back: the top three pixels of each ear column (rows 0-4) taken off and the new tip outlined."""
    c = c.copy()
    for x in list(range(0, 5)) + list(range(10, 14)):
        rows = np.nonzero(c[:, x, 3])[0]
        if not len(rows) or rows[0] > 3:
            continue
        top = rows[0]
        c[top:min(top + 3, 5), x] = 0
        nxt = min(top + 3, 5)
        if c[nxt, x, 3]:
            c[nxt, x] = OUTLINE
    return c

def squash(c):
    """A pixel flatter and a pixel wider: every row but the feet down one, the middle column doubled."""
    c = c.copy()
    out = np.zeros_like(c)
    out[1:25] = c[0:24]
    out[25] = c[25]
    wide = np.zeros_like(out)
    wide[:, :21] = out[:, :21]
    wide[:, 21:] = out[:, 20:-1]                             # columns 40-42 are empty, so nothing falls off
    return wide

assert not shut[:, 40:, 3].any(), 'the loaf reaches the cell edge: squash would cut it'
frames = [shut, ear, eye_open(shut), sniff(eye_open(shut)), ears_flat(shut), eye_open(ears_flat(shut)), squash(shut)]
S.save_sheet(frames, 'sprites/cat_react.png', scale=2.0, frame_rate=4)
print(f'sprites/cat_react.png: {len(frames)} frames of {FW}x{shut.shape[0]}')

# ── his supper, once (round 19, the Designer: he ate forever while the win card has him back on the wick box): the
# eating frames for six seconds, then he licks his chops twice over, then curls up by his dish with his eyes shut and
# stays so (one sheet, played once: `loop: false` holds the last frame). The eating cells and the loaf's on one cell
# size, the loaf set at the eating cat's right (by the dish, not in it), feet on the same row.
TONGUE = (226, 118, 128, 255)
eat = np.asarray(Image.open('sprites/raw/cat_eat.png').convert('RGBA'))
EW, EH = 55, eat.shape[0]
def cell(src, x0):
    c = np.zeros((EH, EW, 4), np.uint8)
    h, w = src.shape[:2]
    c[EH - h:, x0:x0 + w] = src
    return c
def lick(c):
    """His tongue out over the front of his muzzle, a pixel pink at the lips."""
    c = c.copy()
    c[11, 0], c[11, 1], c[12, 0], c[12, 1] = TONGUE, TONGUE, TONGUE, (176, 80, 92, 255)
    return c
loaf_open = sheet[:, 0:FW].copy()
after = [eat[:, 0:EW], eat[:, EW:2 * EW], cell(lick(loaf_open), EW - FW), cell(loaf_open, EW - FW),
         cell(shut, EW - FW)]
after = [a if a.shape[:2] == (EH, EW) else cell(a, 0) for a in after]
S.save_sheet(after, 'sprites/cat_after.png', scale=2.0, frame_rate=3, loop=False,
             sequence=[0, 0, 1] * 6 + [3, 2, 3, 2, 3, 3, 4])
print('sprites/cat_after.png: eat, lick, curl up, once')
