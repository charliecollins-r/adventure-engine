#!/usr/bin/env python3
"""The marsh ending's figures: Gus wading out and raising the white king, and the drone over him.

The owner's marsh painting is now empty (backgrounds/raw/ending_marsh_raw.webp: Gus and the drone edited out of the
first one, in git history as ending_marsh_raw_v1.webp), so the people in it are sprites the ending can move:

  sprites/gus_king.png      Gus from behind, wading out, raising the bread king (the owner's four-frame sheet,
                            sprites/raw/gus_king_raw.webp): arms down, hand to his chest pocket, the king half up, the king
                            held high. Keyed off its blue, read on the sheet's own grid (about 3.56 raw px a cell) at
                            KING_STEP raw px a game pixel (one sprite pixel per game pixel, scale 2.0), cut at the water
                            (CUT, his knees) so he stands in the marsh; the frames share his hanging left arm's column.
  sprites/marsh_drone.png   the drone over the marsh: its two rotor frames (sprites/source/drone.png, made by
                            build_props.py) without the sock it carried into the yard.
  backgrounds/ending_marsh_card.webp   the win card's picture: the marsh with Gus (arms down) and the drone pasted at their
                            places in the game, on the marsh's own 5x cells (each sprite pixel drawn 4x4, as in the game).
Run from the scenario folder, after build_backgrounds.py and build_props.py. Prints the sprite fields for the generator.
"""
import numpy as np
from PIL import Image
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import build_props as B   # noqa: E402  (the sheets' keyer and grid reader: keyed, components, rgba, shrink, paste)

UX, UY = 2.0, 720 / 270                   # 960x720 units per game pixel
CUT = 540                                 # raw row of the waterline on the king sheet (his knees)
KING_STEP = 5.9                           # raw px a game pixel: his size in the owner's first marsh painting
GUS_AT = (715, 577)                       # where the first painting had him: bottom centre (the waterline), 960x720
DRONE_AT = (614, 160)                     # the drone hovering over him (bottom centre), 960x720

def king_frames():
    a, mask = B.keyed('sprites/raw/gus_king_raw.webp')
    fs = []
    for sl, m in B.components(mask, 3000):                 # left to right: the four frames
        sl2 = (slice(sl[0].start, CUT), sl[1])
        fs.append(B.shrink(B.rgba(a, sl2, m[:CUT - sl[0].start]), a, 1 / KING_STEP, B.off(sl2)))
    H = max(f.shape[0] for f in fs)
    # line the frames up on his hanging left arm: the leftmost opaque column in the bottom third
    lefts = [int(np.nonzero(f[-f.shape[0] // 3:, :, 3].any(0))[0].min()) for f in fs]
    L = max(lefts)
    W = max(L - l + f.shape[1] for f, l in zip(fs, lefts))
    cells = []
    for f, l in zip(fs, lefts):
        c = np.zeros((H, W, 4), np.uint8)
        B.paste(c, f, L - l, H - f.shape[0])
        cells.append(c)
    body = [int(np.nonzero(c[-1, :, 3])[0].mean()) for c in cells[:1]][0]   # his body's centre on the bottom row
    return cells, W, H, body

def drone_frames():
    sheet = np.asarray(Image.open('sprites/source/drone.png').convert('RGBA'))
    fw = sheet.shape[1] // 2
    body = next(y for y in range(sheet.shape[0] - 1, -1, -1) if (sheet[y, :, 3] > 0).sum() > 0.5 * fw) + 1
    return [sheet[:body, i * fw:(i + 1) * fw] for i in range(2)], fw, body

if __name__ == '__main__':
    cells, W, H, body = king_frames()
    sheet = np.concatenate(cells, axis=1)
    Image.fromarray(sheet, 'RGBA').save('sprites/gus_king.png')
    # the anchor is the sheet's bottom centre: shift so his body (not the cell) stands at GUS_AT
    gx = GUS_AT[0] + (W / 2 - body - 0.5) * UX
    print(f'gus_king: frame {W}x{H}, 4 columns, position ({gx:.1f}, {GUS_AT[1]}), scale 2.0')
    drones, dw, dh = drone_frames()
    Image.fromarray(np.concatenate(drones, axis=1), 'RGBA').save('sprites/marsh_drone.png')
    print(f'marsh_drone: frame {dw}x{dh}, 2 columns, position {DRONE_AT}, scale 2.0')
    # the win card: the marsh (1920x1080, 4 screen px a game pixel at the game's 480x270) with both pasted in
    card = np.asarray(Image.open('backgrounds/ending_marsh.webp').convert('RGBA')).copy()
    def put(f, bx, by):   # bottom centre in 960x720 units -> 1920x1080 px, each sprite pixel 4x4
        big = np.repeat(np.repeat(f, 4, 0), 4, 1)
        x0 = int(round(bx * 2 - big.shape[1] / 2)); y0 = int(round(by * 1.5)) - big.shape[0]
        B.paste(card, big, x0, y0)
    put(cells[0], gx, GUS_AT[1])
    put(drones[0], *DRONE_AT)
    Image.fromarray(card[..., :3]).save('backgrounds/ending_marsh_card.webp', lossless=True)
    print('wrote backgrounds/ending_marsh_card.webp')
