"""True-size reference pictures for the round-2 owner art asks (attach them to the Gemini prompts in owner_art.md):
  sprites/raw/ref_door_walkout.png  the open round door with Tilly standing on its threshold at her true size there
  sprites/raw/ref_pouf_to_door.png  Biscuit on her pouf and the open door, both at their true size (she trots across)
Each is a crop of the attic as the game draws it (the open door and chest laid on), Tilly and Biscuit pasted at their
in-game size, blown up 2x so Gemini sees the detail. Run from the scenario folder: python3 scripts/build_references_r2.py"""
from PIL import Image

room = Image.open('backgrounds/attic.webp').convert('RGBA')
room.alpha_composite(Image.open('sprites/door_open.png').convert('RGBA'), (451, 285))
room.alpha_composite(Image.open('sprites/chest_open.png').convert('RGBA'), (61, 314))
W, H = room.size
PX, PY = W / 960, H / 720                      # painting pixels per 960x720 unit

def frame(sheet, fw, fh, col=0):
    return Image.open(sheet).convert('RGBA').crop((col * fw, 0, (col + 1) * fw, fh))

def paste_feet(img, fig, x, y, screen_scale):
    """fig's bottom centre at (x, y) in 960x720 units, drawn at screen_scale (screen px per sprite px)."""
    s = screen_scale * W / 960                 # sprite px -> painting px (the painting is drawn ~960 wide)
    f = fig.resize((round(fig.width * s), round(fig.height * s)), Image.LANCZOS)
    img.alpha_composite(f, (round(x * PX - f.width / 2), round(y * PY - f.height)))

tilly = frame('sprites/tilly_idle.png', 307, 545)
depth = lambda y: 0.64 + 0.36 * (y - 440) / (712 - 440)          # the attic floor's depth_scale
a = room.copy(); paste_feet(a, tilly, 392, 462, 0.293 * depth(462))
a.crop((380, 250, 840, 560)).resize((920, 620), Image.LANCZOS).save('sprites/raw/ref_door_walkout.png')

biscuit = frame('sprites/biscuit_loaf.png', 318, 320)
b = room.copy(); paste_feet(b, biscuit, 858, 660, 0.22)
b.crop((420, 250, 1376, 768)).resize((1434, 777), Image.LANCZOS).save('sprites/raw/ref_pouf_to_door.png')
print('sprites/raw/ref_door_walkout.png sprites/raw/ref_pouf_to_door.png')
