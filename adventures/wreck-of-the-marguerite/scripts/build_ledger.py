"""The purser's ledger with its page torn out (round 13: "The page with the purser's note on it comes away in my glove"
said over a ledger that never changed). Reads backgrounds/source/purser_low.png (the room on its game grid); writes
sprites/ledger_torn.png + .json: the open ledger's right-hand page as it is once the note is taken, the next page
showing, nearly blank, with a ragged stub along the gutter. Whole game pixels, every colour the painting's own paper
and ink; shown over the painting from the moment the page is taken (visible_when page_taken)."""
import os
import sys

import numpy as np
from PIL import Image

SCN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SCN, '..', '..', 'tools'))
from advkit import sprites as S  # noqa: E402

room = np.asarray(Image.open(os.path.join(SCN, 'backgrounds/source/purser_low.png')).convert('RGB')).astype(int)
X0, X1, Y0, Y1 = 134, 182, 126, 157        # the right-hand page and its gutter, game pixels


def gutter(y):
    """The fold between the pages: it runs down and right across the open book."""
    return 136 + (y - 132) * 21 / 24


box = room[Y0:Y1, X0:X1]
lum = box.mean(axis=2)
yy, xx = np.mgrid[Y0:Y1, X0:X1]
right = xx >= np.vectorize(gutter)(yy) + 1
page = right & (lum > 130)
paper = np.median(box[page & (lum > 210)], axis=0)
nxt = np.clip(paper * 0.86, 0, 255)                    # the next page, a shade under the torn one, and blank
out = np.zeros((Y1 - Y0, X1 - X0, 4), np.uint8)
text = page & (lum <= 210)
out[text, :3] = nxt.astype(np.uint8)
out[text, 3] = 255
blank = page & (lum > 210)
out[blank, :3] = nxt.astype(np.uint8)
out[blank, 3] = 255
# a faint ruled line or two left on the next page, from the torn page's own ink, every fourth row
ink = np.median(box[text], axis=0) if text.any() else paper * 0.7
for r in range(4, Y1 - Y0, 5):
    row = page[r] & blank[r]
    cols = np.where(row)[0]
    if len(cols) > 6:
        out[r, cols[2:-3], :3] = np.clip((ink + nxt) / 2, 0, 255).astype(np.uint8)
# the stub: a ragged strip of the torn page along the gutter, its teeth one pixel into the next page
for k, y in enumerate(range(Y0, Y1)):
    gx = int(round(gutter(y))) + 1
    wide = 2 + (k % 3 == 0) + (k % 5 == 1)
    for dx in range(0, wide + 1):
        x = gx + dx
        if X0 <= x < X1 and page[y - Y0, x - X0]:
            # the torn page's own white, and its ragged edge a shadow line where it stands off the next page
            out[y - Y0, x - X0, :3] = (paper if dx < wide else nxt * 0.62).astype(np.uint8)
            out[y - Y0, x - X0, 3] = 255
ys, xs = np.where(out[..., 3] > 0)
out = out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
ox, oy = X0 + xs.min(), Y0 + ys.min()
h, w = out.shape[:2]
# where it stands (bottom-centre, 960x720), so it lands on the painting's own pixels
at = [round((ox + w / 2) * 2), round((oy + h) * 720 / 270)]
S.save_sheet([out], os.path.join(SCN, 'sprites/ledger_torn.png'), frame_rate=0, scale=2.0, anchor=at)
print(f'ledger_torn: {w}x{h} game px at {at}')
