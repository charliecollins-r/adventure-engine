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
ink = np.median(box[page & (lum <= 210)], axis=0) if (page & (lum <= 210)).any() else paper * 0.7
edge = np.array([18, 34, 44])                           # the painting's own outline ink (the book's dark edge)
nxt = np.clip(paper * 0.8, 0, 255)                      # the next page, a clear shade under the torn one
out = np.zeros((Y1 - Y0, X1 - X0, 4), np.uint8)
out[page, :3] = nxt.astype(np.uint8)
out[page, 3] = 255
# round 14 (the panel: "a blank page swap"): the next page has writing of its own, the torn page's ink rows two rows
# down and dimmed, so it reads as another page of the ledger and not the same page wiped
text = page & (lum <= 210)
shifted = np.zeros_like(text)
shifted[2:] = text[:-2]
nt = shifted & page
out[nt, :3] = np.clip(ink * 0.78, 0, 255).astype(np.uint8)
# the stub: a ragged strip of the torn page along the gutter, the page's own white with its writing's ends, its torn
# edge drawn in the book's outline ink and a shadow pixel on the next page beside each tooth
for k, y in enumerate(range(Y0, Y1)):
    gx = int(round(gutter(y))) + 1
    wide = 3 + (k % 3 == 0) + 2 * (k % 5 == 1) - (k % 4 == 2)
    for dx in range(0, wide + 2):
        x = gx + dx
        if not (X0 <= x < X1 and page[y - Y0, x - X0]):
            continue
        if dx < wide:
            keep = box[y - Y0, x - X0]                  # the torn page itself: its paper and the start of its lines
            out[y - Y0, x - X0, :3] = keep.astype(np.uint8)
        elif dx == wide:
            out[y - Y0, x - X0, :3] = edge
        else:
            out[y - Y0, x - X0, :3] = np.clip(nxt * 0.7, 0, 255).astype(np.uint8)
        out[y - Y0, x - X0, 3] = 255
ys, xs = np.where(out[..., 3] > 0)
out = out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
ox, oy = X0 + xs.min(), Y0 + ys.min()
h, w = out.shape[:2]
# where it stands (bottom-centre, 960x720), so it lands on the painting's own pixels
at = [round((ox + w / 2) * 2), round((oy + h) * 720 / 270)]
S.save_sheet([out], os.path.join(SCN, 'sprites/ledger_torn.png'), frame_rate=0, scale=2.0, anchor=at)
print(f'ledger_torn: {w}x{h} game px at {at}')
