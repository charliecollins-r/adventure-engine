"""The helmet he wears in the vents, as one engine wearable that follows his head (ADVENTURE_SCHEMA → Character Sprite →
Wearables that follow the body), instead of two duplicate sheets with the helmet pasted on every frame.

Finds the top-centre of the head in every frame of the idle, walk and talk sheets (tools/advkit/anchors.py), and sizes
the helmet once from the median head width: HELMET_W_PER_HEAD x the head's width, the dome's centre (DOME_CX across the
art, DOME_TOP of its height above the head's top) on that point. Writes, at the size they are drawn in frame pixels:
  sprites/helmet_worn.png       the helmet seen from the front or the side (sprites/source/emergency_helmet.png, resized)
  sprites/helmet_worn_back.png  the dome from behind (sprites/source/emergency_helmet_back.png, scripts/build_helmet_back.py)
  scripts/helmet_wearable.json  each set's "head" anchors and the item's wearable block (pivots), which
                                scripts/first_floor/game.py and shared.py read.
Re-run after the idle, walk or talk sheets change.

  cd adventures/the-harvest && python3 scripts/build_helmet_anchors.py
"""
import json
import os
import sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'tools'))
from advkit import anchors as A  # noqa: E402

SPR = os.path.join(HERE, '..', 'sprites')
FW, FH = 300, 410
HELMET_W_PER_HEAD = 1.8   # helmet width relative to the head's width
HEAD_ROWS = 50            # rows from the top of the figure that count as head (hair to chin)
DOME_TOP = 0.13           # fraction of the helmet's height above the head's top
DOME_CX = 0.47            # where the dome's centre is across the helmet art (0..1)
SETS = {'idle': 'character_idle.png', 'walk': 'character_walk.png', 'talk': 'character_talk.png'}

anchors, widths = {}, []
for name, file in SETS.items():
    pts, w = A.head_points(os.path.join(SPR, file), FW, FH, head_rows=HEAD_ROWS)
    anchors[name] = pts
    widths += [x for row in w for x in row if x]
head_w = float(np.median(widths))

helmet = Image.open(os.path.join(SPR, 'source', 'emergency_helmet.png')).convert('RGBA')
helmet = helmet.crop(helmet.getbbox())
w = round(head_w * HELMET_W_PER_HEAD)
h = round(helmet.height * w / helmet.width)
helmet.resize((w, h), Image.LANCZOS).save(os.path.join(SPR, 'helmet_worn.png'), optimize=True)

# from behind: the dome alone, a touch bigger than the front art's dome so no hair shows below it
back = Image.open(os.path.join(SPR, 'source', 'emergency_helmet_back.png')).convert('RGBA')
k = w / helmet.width * 1.15
bw, bh = round(back.width * k), round(back.height * k)
back.resize((bw, bh), Image.LANCZOS).save(os.path.join(SPR, 'helmet_worn_back.png'), optimize=True)
back_y = DOME_TOP * h - 10 * k - 0.1 * bh            # how far above the head's top the back picture's top sits

wearable = {
    'slot': 'head', 'sprite_file': 'sprites/helmet_worn.png', 'frame_width': w, 'frame_height': h,
    'anchor': 'head', 'pivot': [round(DOME_CX * w, 1), round(DOME_TOP * h, 1)],
    'back': {'sprite_file': 'sprites/helmet_worn_back.png', 'frame_width': bw, 'frame_height': bh,
             'pivot': [round(bw / 2, 1), round(back_y, 1)]},
}
json.dump({'anchors': anchors, 'wearable': wearable}, open(os.path.join(HERE, 'helmet_wearable.json'), 'w'))
print(f'head width {head_w:.0f} px; helmet {w}x{h}, back {bw}x{bh}; anchors for', ', '.join(SETS))
