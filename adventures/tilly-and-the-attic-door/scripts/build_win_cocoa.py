"""The win screen's picture: the owner's Gemini painting of the cocoa ending (Grandpa, Tilly and Biscuit in the
kitchen at the bottom of the twisty stairs), runbook "Tilly: pictures still needed", Step 1.
  closeups/raw/win_cocoa_raw.webp   as received (1376x768)
  closeups/win_cocoa.webp           scaled to 1600 wide (the end card fills the window with it, image_fit cover)
It replaces the stand-in (build_win_standin.py, kept for reference; its output is no longer used).
Run from the adventure folder: python3 scripts/build_win_cocoa.py (Pillow)."""
from PIL import Image

im = Image.open('closeups/raw/win_cocoa_raw.webp').convert('RGB')
W = 1600
out = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
out.save('closeups/win_cocoa.webp', quality=92, method=6)
print('closeups/win_cocoa.webp', out.size)
