"""The override's mark: one glyph of the ship's own script, drawn twice so the words "the same mark as on the big red
button in Security" are true in the picture.

Reads ui/glyph_eyehook.png (traced from the owner's glyph screens by scripts/extract_glyphs.py; the eye on a hook is
not one of the terminal's four code characters). Writes:
  sprites/override_glyph_screen.png  the mark in the alarm's red, as on the unlocked lab terminal's screen
                                     (the engine's sprite.glow makes it pulse; no halo baked in)
  sprites/override_glyph_cap.png     the same mark pressed into the override's red cap: a darker red, squashed to the
                                     cap's top face (seen from above at about 50 degrees)
  scripts/override_glyph.json        each sprite's frame size, read by scripts/first_floor/ (no numbers copied by hand)

  cd adventures/the-harvest && python3 scripts/build_override_glyph.py
"""
import json
import os

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
SRC = os.path.join(SCN, "ui", "glyph_eyehook.png")


def mark(rgb, squash=1.0, alpha=1.0, thicken=0):
    g = Image.open(SRC).convert("RGBA")
    g = g.crop(g.getbbox())
    if thicken:   # a pressed mark reads at a dozen screen pixels only with a bolder stroke
        g.putalpha(g.getchannel("A").filter(ImageFilter.MaxFilter(thicken)))
    a = np.asarray(g)[..., 3].astype(float) * alpha
    out = np.zeros(a.shape + (4,), np.uint8)
    out[..., :3] = rgb
    out[..., 3] = np.clip(a, 0, 255).astype(np.uint8)
    im = Image.fromarray(out)
    if squash != 1.0:
        im = im.resize((im.width, max(1, round(im.height * squash))), Image.LANCZOS)
    return im


def main():
    screen = mark((255, 58, 40))
    cap = mark((70, 4, 4), squash=0.62, alpha=0.85, thicken=7)
    meta = {}
    for name, im in (("override_glyph_screen", screen), ("override_glyph_cap", cap)):
        im.save(os.path.join(SCN, "sprites", name + ".png"))
        meta[name] = {"frame_width": im.width, "frame_height": im.height}
    with open(os.path.join(HERE, "override_glyph.json"), "w") as f:
        json.dump(meta, f, indent=2)
        f.write("\n")
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
