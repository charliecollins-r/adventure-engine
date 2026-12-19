"""The toy-chest close-up with its two agent edits merged in (round 21, Dec 17 2026; RUNBOOK steps 1 and 2 done by the
agent through the Gemini API, tools/advkit/imagegen.py, one call, logged in backgrounds/edit_raw/imagegen-log.jsonl):
  backgrounds/source/chest_closeup_original.webp        the painting as it came (kept, never written)
  backgrounds/edit_masks/chest_closeup_door_lantern_masked.png   the two magenta boxes the edit was asked to repaint
  backgrounds/edit_raw/chest_closeup_round_door_no_lantern.webp  the edit: Grandpa's drawing's little door ROUND like
                                                        the attic's (it was an arched door) and no lantern hanging
                                                        over the chest (the only lantern is in the attic's middle)
  backgrounds/chest_closeup.webp                         the original with ONLY those two boxes taken from the edit
Gemini re-renders every pixel softer, so the edit is lined up on the unchanged painting and merged box by box with a
feathered edge, then sharpened to the painting around it (advkit.edits.merge, sharpen). Run before build_lid_lining.py
and build_drawing_item.py (they read the close-up). Run from the adventure folder: python3 scripts/build_closeup_edits.py"""
import os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.edits import merge, magenta

orig = cv2.imread('backgrounds/source/chest_closeup_original.webp')
edit = cv2.imread('backgrounds/edit_raw/chest_closeup_round_door_no_lantern.webp')
mask = cv2.imread('backgrounds/edit_masks/chest_closeup_door_lantern_masked.png')
region = magenta(mask)
out, info = merge(orig, edit, region, feather=3.0, grow=4, sharpen=0.35)
print('merged: inliers', info.get('inliers'), 'resid', round(float(info.get('resid', 0)), 2))

# round 22: where the lantern hung, the edit painted the lid's top board a little warm (a brown lens where the lamp's
# base was); its low-frequency colour is matched to the same board's blue left and right of it, row by row, so the
# brushwork stays and the tint goes (between the two stars, which it doesn't reach).
X0, X1, Y0, Y1, F = 632, 806, 86, 136, 20          # the board under the old lantern, and the fade at its sides
f = out.astype(np.float32)
ref_l = f[Y0:Y1, 520:590].mean(axis=1)              # per row, BGR
ref_r = f[Y0:Y1, 850:910].mean(axis=1)
xs = np.linspace(0, 1, X1 - X0)[None, :, None]
target = ref_l[:, None, :] * (1 - xs) + ref_r[:, None, :] * xs
cur = cv2.GaussianBlur(f[Y0:Y1, X0:X1], (0, 0), sigmaX=14, sigmaY=2)
w = np.minimum(np.minimum(np.arange(X1 - X0), np.arange(X1 - X0)[::-1]) / F, 1)[None, :, None]
f[Y0:Y1, X0:X1] += (target - cur) * w
out = np.clip(f, 0, 255).astype(np.uint8)
cv2.imwrite('backgrounds/chest_closeup.webp', out, [cv2.IMWRITE_WEBP_QUALITY, 96])
print('backgrounds/chest_closeup.webp', out.shape[1], 'x', out.shape[0])
