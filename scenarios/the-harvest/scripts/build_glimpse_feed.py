"""The Curator glimpse as a security feed: the player sees it on a Feeding Station monitor, not in a cutaway.

    cd scenarios/the-harvest && python3 scripts/build_glimpse_feed.py

Writes
  closeups/feed_stasis_hold.webp  the Stasis Hold painting as a monitor picture: green CCTV grade, soft, grainy
  sprites/feed_overlay.png        drawn over everything in the cutscene: scanlines, a dark rounded screen edge,
                                  a red "recording" dot and a glyph readout (1920x1080, scale 0.5 = the whole frame)
  sprites/feed_static.png         4 frames of static for the feed switching on and cutting out (480x270, scale 2)
The Curator sprite is tinted to match with a CSS filter in the cutscene (see setting.cutscenes.curator_glimpse).
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

rng = np.random.default_rng(11)
W, H = 1920, 1080

# ── the feed picture ──────────────────────────────────────────────────────────
src = Image.open('backgrounds/act1_stasis_hold.webp').convert('RGB').resize((W, H), Image.LANCZOS)
lum = np.asarray(src.convert('L')).astype(np.float32) / 255
lum = np.clip((lum - 0.04) * 1.35, 0, 1) ** 0.9                         # a little more contrast, lifted mids
dark, bright = np.array([6, 22, 16], np.float32), np.array([176, 255, 214], np.float32)
img = dark + lum[..., None] * (bright - dark)
img += rng.normal(0, 9, (H, W, 1))                                          # grain
band = 0.92 + 0.08 * np.sin(np.linspace(0, 9 * np.pi, H))[:, None, None]    # slow rolling brightness bands
img = np.clip(img * band, 0, 255).astype(np.uint8)
feed = Image.fromarray(img).filter(ImageFilter.GaussianBlur(1.1))
# a faint colour fringe, like a cheap camera
r, g, b = feed.split()
feed = Image.merge('RGB', (r.transform(feed.size, Image.AFFINE, (1, 0, -2, 0, 1, 0)), g, b))
feed.save('closeups/feed_stasis_hold.webp', quality=92)

# ── the overlay: scanlines, screen edge, readout ─────────────────────────────
ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
for y in range(0, H, 4):
    d.line([(0, y), (W, y)], fill=(0, 0, 0, 46), width=2)
# dark vignette and a rounded CRT edge
yy, xx = np.mgrid[0:H, 0:W]
r2 = ((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.66)) ** 2
vig = (np.clip(r2 - 0.55, 0, 1) * 300).astype(np.uint8)
ov.alpha_composite(Image.merge('RGBA', [Image.new('L', (W, H), 0)] * 3 + [Image.fromarray(vig)]))
edge = Image.new('L', (W, H), 255)
ImageDraw.Draw(edge).rounded_rectangle([34, 30, W - 34, H - 30], radius=90, fill=0)
ov.alpha_composite(Image.merge('RGBA', [Image.new('L', (W, H), 4)] * 3 + [edge.filter(ImageFilter.GaussianBlur(14))]))
# a red recording dot and a glyph readout top left (not letters: the Choir's script); top right stays clear for
# the player's skip button
d.ellipse([112, 94, 140, 122], fill=(255, 60, 50, 210))
gx, gy = 168, 96
for i in range(7):
    x = gx + i * 34
    shape = i % 3
    if shape == 0:
        d.line([(x, gy), (x + 10, gy + 22), (x + 20, gy)], fill=(190, 255, 220, 170), width=3)
    elif shape == 1:
        d.ellipse([x, gy + 2, x + 18, gy + 20], outline=(190, 255, 220, 170), width=3)
        d.line([(x + 9, gy + 2), (x + 9, gy + 26)], fill=(190, 255, 220, 170), width=3)
    else:
        d.arc([x, gy, x + 22, gy + 22], 200, 520, fill=(190, 255, 220, 170), width=3)
ov.save('sprites/feed_overlay.png', optimize=True)

# ── static: four frames of snow ──────────────────────────────────────────────
fw, fh = 480, 270
sheet = Image.new('RGBA', (fw * 4, fh), (0, 0, 0, 0))
for i in range(4):
    n = rng.integers(0, 255, (fh, fw), dtype=np.uint8)
    n = np.repeat(n[::2], 2, axis=0)[:fh]                                   # horizontal streaks
    rgb = np.stack([n * 0.75, n, n * 0.85], -1).astype(np.uint8)
    sheet.paste(Image.fromarray(rgb).convert('RGBA'), (i * fw, 0))
sheet.save('sprites/feed_static.png', optimize=True)
print('feed: closeups/feed_stasis_hold.webp, sprites/feed_overlay.png, sprites/feed_static.png')
