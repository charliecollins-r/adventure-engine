"""The player's talking frames: sprites/character_talk.png, the sprite set `talk` that `idle` names as its `talk`.

    cd scenarios/the-harvest && python3 scripts/build_talk_sheet.py

Built from the idle sheet's rest frame in each direction (column 0 of `sprites/character_idle.png`: row 0 faces right,
row 1 faces the camera). Each row holds four mouth shapes, closed to widest (the player picks one by how loud his
voice is at that moment): the beard and chin below the mouth line drop by 0, 2, 4 and 5 sheet pixels and the gap
becomes a dark mouth with a sliver of teeth at the top. A stand-in until hand-drawn talk frames replace it at the
same path and layout (4 columns x 2 rows, 300x410 cells, feet on the bottom row).
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

FW, FH = 300, 410
DROPS = [0, 2, 4, 5]               # jaw drop per column, in sheet pixels (about a third of a screen pixel each)
# per direction row: mouth centre, mouth width, and the jaw block (left, right, bottom) that moves with the chin
MOUTH = {
    0: {'c': (179, 179), 'w': 9, 'jaw': (164, 196, 200)},   # facing right (three-quarter view)
    1: {'c': (162, 177), 'w': 9, 'jaw': (148, 177, 188)},   # facing the camera (the front walk's standing frame)
}
LIP = (58, 24, 22, 255)
TEETH = (214, 204, 188, 255)

idle = Image.open('sprites/character_idle.png').convert('RGBA')
sheet = Image.new('RGBA', (FW * len(DROPS), FH * 2), (0, 0, 0, 0))
for row in (0, 1):
    base = idle.crop((0, row * FH, FW, row * FH + FH))
    m = MOUTH[row]
    (mx, my), mw, (jx0, jx1, jy1) = m['c'], m['w'], m['jaw']
    for col, d in enumerate(DROPS):
        f = base.copy()
        if d:
            jaw = base.crop((jx0, my, jx1, jy1))
            # soften the jaw block's sides so the moved beard blends into the cheeks
            mask = Image.new('L', jaw.size, 0)
            ImageDraw.Draw(mask).ellipse([0, -jaw.height, jaw.width - 1, jaw.height - 1], fill=255)
            mask = Image.fromarray(np.minimum(np.asarray(mask), np.asarray(jaw.getchannel('A')))).filter(ImageFilter.GaussianBlur(0.8))
            f.paste(jaw, (jx0, my + d), mask)
            # the opening: a dark oval between the lips, teeth along its top once it is open enough
            mouth = Image.new('RGBA', f.size, (0, 0, 0, 0))
            dm = ImageDraw.Draw(mouth)
            w = mw - (1 if d < 3 else 0)
            dm.ellipse([mx - w / 2, my - 1, mx + w / 2, my + d + 0.5], fill=LIP)
            if d >= 2:
                dm.line([(mx - w / 2 + 2, my - 0.5), (mx + w / 2 - 2, my - 0.5)], fill=TEETH, width=1)
            f.alpha_composite(mouth.filter(ImageFilter.GaussianBlur(0.35)))
        sheet.alpha_composite(f, (col * FW, row * FH))
sheet.save('sprites/character_talk.png', optimize=True)
print('sprites/character_talk.png', sheet.size)
