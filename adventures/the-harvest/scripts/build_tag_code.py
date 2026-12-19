"""The cataloguer's code, scratched on the back of the pilot's specimen tag (closeups/tag_code.webp).

    cd adventures/the-harvest && python3 scripts/build_tag_code.py

The tag's Look shows this close-up once he has scratched the four characters on it (flag tag_code_scratched, set at
the cataloguer's specimen displays). The characters are the keypad's own glyph art (ui/glyph_*.png, traced from the
painting by extract_glyphs.py), in the code's order, drawn as pale fingernail scratches in the tag's dark resin, so the
player never has to memorise them. Procedural: no art from the owner needed.
"""
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1200, 900
s = json.load(open('adventure.json'))
code = next(w for w in s['puzzle_widgets'] if w['id'] == 'lab_terminal_lock')['config']['solution']

rng = np.random.default_rng(7)
img = Image.new('RGB', (W, H), (14, 16, 18))
# the tag: a dark green resin slab with a worn copper rim and a hole for the cord, a little rotated
tag = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(tag)
box = (130, 170, 1070, 760)
d.rounded_rectangle(box, radius=90, fill=(92, 62, 34, 255))                                   # copper rim
d.rounded_rectangle((box[0] + 16, box[1] + 16, box[2] - 16, box[3] - 16), radius=76, fill=(22, 48, 42, 255))
d.ellipse((150 + 40, 400, 150 + 120, 480), fill=(14, 16, 18, 255), outline=(120, 84, 46, 255), width=10)   # cord hole
# resin mottling
noise = (rng.normal(0, 1, (H // 6, W // 6)) * 10).astype(np.int16)
noise = np.array(Image.fromarray(noise.astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.int16) - 0
arr = np.array(tag).astype(np.int16)
inside = arr[..., 1] == 48
for c in range(3):
    arr[..., c] = np.where(inside, np.clip(arr[..., c] + (noise % 14) - 7, 0, 255), arr[..., c])
tag = Image.fromarray(arr.astype(np.uint8), 'RGBA')

# four scratched characters, in order
x0, gap, size = 300, 185, 230
for i, g in enumerate(code):
    glyph = Image.open(f'ui/glyph_{g}.png').convert('RGBA').resize((size, size), Image.LANCZOS)
    a = np.array(glyph)[..., 3].astype(np.float32) / 255
    a = np.where(a > 0.45, 1.0, 0.0)                                  # the stroke only, not its glow
    for dx, dy, col, k in ((3, 3, (6, 14, 12), 0.9), (0, 0, (214, 222, 206), 1.0)):   # a dark groove, then the bright scratch
        layer = Image.new('RGBA', (size, size), col + (0,))
        jitter = a * (0.75 + 0.25 * rng.random(a.shape))
        layer.putalpha(Image.fromarray((jitter * 255 * k).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)))
        tag.alpha_composite(layer, (x0 + i * gap + dx, 465 - size // 2 + dy + (i % 2) * 6))
# a few stray scratches
d = ImageDraw.Draw(tag)
for _ in range(14):
    x, y = rng.integers(220, 1000), rng.integers(230, 700)
    d.line((x, y, x + rng.integers(-40, 40), y + rng.integers(-12, 12)), fill=(120, 138, 124, 90), width=2)

tag = tag.rotate(-4, resample=Image.BICUBIC, center=(W // 2, H // 2))
img.paste(tag, (0, 0), tag)
img = img.filter(ImageFilter.UnsharpMask(1.2, 60, 2))
img.save('closeups/tag_code.webp', quality=92)
print('closeups/tag_code.webp:', ' '.join(code))

# The keypad's reference strip (puzzle_widgets lab_terminal_lock config.reference, shown once he knows the code):
# the same scratches, cropped to a band, so the four characters sit above the keys he has to press.
strip = img.crop((290, 290, 1050, 610)).resize((664, 280), Image.LANCZOS)
strip.save('ui/code_reference.webp', quality=92)
print('ui/code_reference.webp')
