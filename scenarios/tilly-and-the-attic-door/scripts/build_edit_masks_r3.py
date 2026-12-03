"""Magenta masks for the round-3 owner asks (attach them to the Gemini prompts in the review's owner asks):
  backgrounds/edit_masks/chest_closeup_drawing_masked.png   the chest close-up with Grandpa's drawing and its five pins
                                                            filled solid magenta (repaint ONLY that: the empty lid)
The box is build_lid_lining.py's (the paper and its pins, fully covered) grown by 6 px.
Run from the scenario folder: python3 scripts/build_edit_masks_r3.py (Pillow)."""
from PIL import Image, ImageDraw

PX0, PX1, PY0, PY1 = 480, 950, 126, 448          # the paper and its pins, in painting pixels (build_lid_lining.py)
im = Image.open('backgrounds/chest_closeup.webp').convert('RGB')
ImageDraw.Draw(im).rectangle((PX0 - 6, PY0 - 6, PX1 + 6, PY1 + 6), fill=(255, 0, 255))
im.save('backgrounds/edit_masks/chest_closeup_drawing_masked.png')
print('backgrounds/edit_masks/chest_closeup_drawing_masked.png', im.size)
