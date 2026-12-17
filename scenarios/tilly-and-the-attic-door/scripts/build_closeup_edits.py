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
and build_drawing_item.py (they read the close-up). Run from the scenario folder: python3 scripts/build_closeup_edits.py"""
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
cv2.imwrite('backgrounds/chest_closeup.webp', out, [cv2.IMWRITE_WEBP_QUALITY, 96])
print('backgrounds/chest_closeup.webp', out.shape[1], 'x', out.shape[0])
