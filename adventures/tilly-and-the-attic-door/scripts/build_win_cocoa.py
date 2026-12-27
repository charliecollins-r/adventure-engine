"""The win screen's picture: the owner's Gemini painting of the cocoa ending (Grandpa, Tilly and Biscuit in the
kitchen at the bottom of the twisty stairs), runbook "Tilly: pictures still needed", Step 1.
  closeups/raw/win_cocoa_raw.webp            as received (1376x768)
  closeups/edit_raw/win_cocoa_fridge.webp    the agent's Gemini edit (Dec 27 2026, logged in
                                             closeups/edit_raw/imagegen-log.jsonl): the upper fridge drawing a
                                             crayon Biscuit asleep on a pink cushion, the lower drawing painted out
                                             (the fridge's two balloon drawings were neither the clue's colours)
  closeups/win_cocoa.webp                    scaled to 1600 wide (the end card fills the window with it, image_fit
                                             cover), with ONLY the two fridge boxes taken from the edit
The same edit was asked for a chair under Tilly; that part failed (twice) and is not merged: the runbook's
win_chair step is the chair alone. Gemini re-renders every pixel softer, so the edit is lined up on the scaled
painting and merged box by box with a feathered edge and a light sharpen (advkit.edits.merge).
It replaces the stand-in (build_win_standin.py, kept for reference; its output is no longer used).
Run from the adventure folder: python3 scripts/build_win_cocoa.py (Pillow, OpenCV)."""
import os, sys
import cv2, numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.edits import merge

im = Image.open('closeups/raw/win_cocoa_raw.webp').convert('RGB')
W = 1600
out = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)

# The fridge's two drawings, in the scaled painting's pixels (the runbook mask's boxes, grown by its 3 px).
FRIDGE = [(1428, 96, 1572, 322), (1418, 448, 1584, 680)]
orig = cv2.cvtColor(np.asarray(out), cv2.COLOR_RGB2BGR)
edit = cv2.imread('closeups/edit_raw/win_cocoa_fridge.webp')
region = np.zeros(orig.shape[:2], np.uint8)
for x0, y0, x1, y1 in FRIDGE:
    region[y0 - 3:y1 + 3, x0 - 3:x1 + 3] = 1
merged, info = merge(orig, edit, region, feather=3.0, grow=4, sharpen=0.35)
print('fridge merged: inliers', info['inliers'], 'of', info['matches'], 'resid', round(info['resid'], 2))
out = Image.fromarray(cv2.cvtColor(merged, cv2.COLOR_BGR2RGB))
out.save('closeups/win_cocoa.webp', quality=92, method=6)
print('closeups/win_cocoa.webp', out.size)
