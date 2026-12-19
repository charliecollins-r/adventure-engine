"""The Keth-Vari's escape on the Security Hub's middle monitor (scripts/first_floor/security_hub.py): the cage's energy
barrier flaring and dying on the feed, drawn by code (no new painting).

    cd adventures/the-harvest && python3 scripts/build_feed_escape.py

Writes sprites/feed_barrier_flicker.png: 5 frames of a violet doorway of light the size of the barrier as the monitor
shows it (the feed draws the Feeding Station at 0.1704 of the stage, so the barrier, about 80 x 213 units in its room,
is about 14 x 36 units on the screen). Played once (sprite.loop false): bright, gone, bright, a fading flare, gone. The
security_hub module places it over the barrier on the feed and runs a small Keth-Vari off the screen after it.
"""
import numpy as np
from PIL import Image, ImageFilter

W, H, PAD = 64, 152, 12          # one frame, drawn at about 4x the size it shows (scale 0.25)
LEVELS = (1.0, 0.0, 0.85, 0.4, 0.0)


def frame(level):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if level <= 0:
        return img
    a = np.zeros((H, W), np.float32)
    a[PAD:H - PAD, PAD:PAD + 5] = 1           # the two posts of the doorway and its lintel
    a[PAD:H - PAD, W - PAD - 5:W - PAD] = 1
    a[PAD:PAD + 5, PAD:W - PAD] = 1
    rng = np.random.default_rng(int(level * 100))
    a[PAD + 5:H - PAD, PAD + 5:W - PAD - 5] = 0.35 + 0.15 * rng.random((H - 2 * PAD - 5, W - 2 * PAD - 10))   # the sheet of light
    glow = Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))
    core = Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1))
    alpha = np.maximum(np.asarray(glow, np.float32) * 0.9, np.asarray(core, np.float32)) * level
    rgb = np.zeros((H, W, 3), np.float32)
    rgb[...] = (190, 140, 255)
    rgb += (np.asarray(core, np.float32)[..., None] / 255) * (60, 110, 0)     # white-hot at the posts
    out = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0, 255)]).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')


sheet = Image.new('RGBA', (W * len(LEVELS), H), (0, 0, 0, 0))
for i, lv in enumerate(LEVELS):
    sheet.paste(frame(lv), (i * W, 0))
sheet.save('sprites/feed_barrier_flicker.png', optimize=True)
print('wrote sprites/feed_barrier_flicker.png', sheet.size)
