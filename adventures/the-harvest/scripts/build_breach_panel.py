"""The corridor's status panel, in the Choir's script (the pilot can't read English on an alien ship, and neither can
its panels). Three states, all drawn over the painted screen, whose English lettering they cover:

  sprites/breach_panel_green.png     calm: rows of glyphs on a green screen, until the patrol starts
                                     (the Curator glimpse) or the override is pressed
  sprites/breach_panel_alarm.png     breach: one symbol repeating, on a red screen that pulses (2 frames)
  sprites/breach_panel_override.png  after the override: the repeating symbol crossed out, strobing orange (2 frames)

    cd adventures/the-harvest && python3 scripts/build_breach_panel.py

Cuts the screen out of backgrounds/act1_containment_corridor.webp, paints the red English out (inpainting the bright
red strokes, keeping the cracked glass), recolours it and draws glyphs from the keypad set (ui/glyph_*.png) with a
soft glow. Only the keypad's decoys are used (spiral, eyehook, twinbranch, trident, zigzag): the code's glyphs
(fern, curl, sprout) must stay where the player is meant to find them. Drawn 1:1 with the painting: scale 960/1376,
bottom-centre anchor printed below.
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

bg = cv2.imread('backgrounds/act1_containment_corridor.webp')
H, W = bg.shape[:2]
SX0, SY0, SX1, SY1 = 1219, 354, 1329, 460      # the screen inside its frame, painting px
M = 12                                          # plus the frame around it, whose red glow is recoloured too
X0, Y0, X1, Y1 = SX0 - M, SY0 - M, SX1 + M, SY1 + M
scr = bg[Y0:Y1, X0:X1].copy()
b, g, r = [scr[..., i].astype(int) for i in range(3)]
text = ((r > 175) & (g < 150) & (r - g > 70)).astype(np.uint8) * 255   # the glowing red letters (the cracks are paler)
inner = np.zeros_like(text); inner[M:-M, M:-M] = 255
text &= inner
text = cv2.dilate(text, np.ones((3, 3), np.uint8), iterations=2)
clean = cv2.inpaint(scr, text, 5, cv2.INPAINT_TELEA).astype(float)
R, G, B = clean[..., 2], clean[..., 1], clean[..., 0]
redness = np.clip((R - G - 8) / 35, 0, 1)[..., None]          # only red-lit pixels change (the frame's metal stays)
redness[M:-M, M:-M] = 1


def screen(bgr, gain=1.0):
    """The cleaned screen relit: bgr(R, G, B) gives the new colour from the old channels."""
    out = np.clip(np.stack(bgr(R, G, B), -1) * gain, 0, 255)
    out = out * redness + clean * (1 - redness)
    return Image.fromarray(cv2.cvtColor(out.astype(np.uint8), cv2.COLOR_BGR2RGB)).convert('RGBA')


def glyph(name, h):
    """A keypad glyph's shape as a mask, `h` px tall (drawn 4x and shrunk, for smooth strokes)."""
    a = Image.open(f'ui/glyph_{name}.png').convert('RGBA').getchannel('A')
    a = a.crop(a.getbbox())
    return a.resize((max(1, round(a.width * h / a.height)), h), Image.LANCZOS)


S = 4
IW, IH = (SX1 - SX0) * S, (SY1 - SY0) * S


def lettering(rows, cross=False):
    """Rows of glyphs, centred on the screen: rows = [(names, height in screen px), ...]. Returns a mask."""
    layer = Image.new('L', (IW, IH), 0)
    total = sum(h for _, h in rows) * S + (len(rows) - 1) * 7 * S
    y = (IH - total) // 2
    big = None
    for names, h in rows:
        gl = [glyph(n, h * S) for n in names]
        gap = 4 * S
        x = (IW - sum(g.width for g in gl) - gap * (len(gl) - 1)) // 2
        for i, g in enumerate(gl):
            layer.paste(255, (x, y), g)
            if h == max(hh for _, hh in rows) and i == len(gl) // 2:
                big = (x, y, x + g.width, y + g.height)        # the big row's middle glyph
            x += g.width + gap
        y += h * S + 7 * S
    if cross and big:                                           # the repeating symbol, crossed out
        d = ImageDraw.Draw(layer)
        x0, y0, x1, y1 = big
        p = 5 * S
        d.line([(x0 - p, y0 - p), (x1 + p, y1 + p)], fill=255, width=4 * S)
        d.line([(x1 + p, y0 - p), (x0 - p, y1 + p)], fill=255, width=4 * S)
    out = Image.new('L', (scr.shape[1], scr.shape[0]), 0)
    out.paste(layer.resize(((SX1 - SX0), (SY1 - SY0)), Image.LANCZOS), (M, M))
    return out


def lit(base, mask, glow_rgb, ink_rgb, glow_a=0.6):
    im = base.copy()
    def tint(m, rgb, a):
        t = Image.new('RGBA', im.size, rgb + (0,)); t.putalpha(m.point(lambda v: int(v * a))); return t
    im.alpha_composite(tint(mask.filter(ImageFilter.GaussianBlur(3)), glow_rgb, glow_a))
    im.alpha_composite(tint(mask, ink_rgb, 1.0))
    edge = Image.new('L', im.size, 0)
    ImageDraw.Draw(edge).rounded_rectangle([3, 3, im.width - 4, im.height - 4], 8, fill=255)
    im.putalpha(edge.filter(ImageFilter.GaussianBlur(3)))      # feather the outer edge into the painting
    return im


def save(frames, path):
    sheet = Image.new('RGBA', (frames[0].width * len(frames), frames[0].height), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        sheet.alpha_composite(f, (i * f.width, 0))
    sheet.save(path, optimize=True)
    print(path, f'{len(frames)} x {frames[0].size}')


# calm: three short rows of "text", nothing shouting
green = screen(lambda R, G, B: (B * 0.5 + R * 0.18, R * 0.85 + G * 0.15, G * 0.35 + R * 0.12), 0.8)
calm = lettering([(['spiral', 'eyehook', 'twinbranch', 'zigzag'], 17), (['eyehook', 'twinbranch', 'spiral'], 17),
                  (['twinbranch', 'spiral', 'eyehook', 'eyehook'], 17)])
save([lit(green, calm, (90, 255, 140), (190, 255, 200), 0.5)], 'sprites/breach_panel_green.png')

# breach: one symbol, big, with the same symbol repeating above and below; the screen pulses
alarm_rows = [(['trident'] * 5, 15), (['zigzag', 'trident', 'zigzag'], 34), (['trident'] * 5, 15)]
alarm = lettering(alarm_rows)
red = screen(lambda R, G, B: (B * 0.4, G * 0.5, R), 1.0)
save([lit(red, alarm, (255, 70, 50), (255, 222, 200), 0.75),
      lit(screen(lambda R, G, B: (B * 0.35, G * 0.4, R * 0.8), 1.0), alarm, (255, 60, 40), (255, 160, 140), 0.45)],
     'sprites/breach_panel_alarm.png')

# after the override: the symbol crossed out, strobing orange
cross = lettering(alarm_rows, cross=True)
orange = screen(lambda R, G, B: (B * 0.25 + R * 0.05, R * 0.62 + G * 0.2, R * 1.05), 1.0)
save([lit(orange, cross, (255, 170, 40), (255, 236, 190), 0.8),
      lit(screen(lambda R, G, B: (B * 0.2, R * 0.35, R * 0.7), 1.0), cross, (255, 140, 30), (230, 160, 90), 0.4)],
     'sprites/breach_panel_override.png')
print(f'scale {960 / W:.4f}, anchor json ({(X0 + X1) / 2 * 960 / W:.0f}, {Y1 * 720 / H:.0f})')
