"""The Security Hub's main view shows the Emergency Override on its console, like the close-up does.

    cd scenarios/the-harvest && python3 scripts/build_hub_override_button.py

Cuts the button housing (safety cover, striped plate, red button) out of closeups/security_closeup.webp with a
feathered mask, and writes two sprites: sprites/hub_override_dark.png (as painted) and sprites/hub_override_lit.png
(with sprites/override_button_lit.png laid over the button exactly where the close-up draws it).
"""
from PIL import Image, ImageDraw, ImageFilter

X0, Y0 = 100, 620                                   # crop origin in the 1920x1080 close-up
src = Image.open('closeups/security_closeup.webp').convert('RGBA').crop((X0, Y0, X0 + 320, Y0 + 420))
mask = Image.new('L', src.size, 0)
d = ImageDraw.Draw(mask)
d.rounded_rectangle([40, 180, 287, 408], radius=14, fill=255)   # the striped plate
d.ellipse([62, 38, 278, 330], fill=255)                         # the raised safety cover (its lower half is under the plate)
mask = mask.filter(ImageFilter.GaussianBlur(2))
dark = src.copy(); dark.putalpha(mask)
# the lit button: the close-up draws sprites/override_button_lit.png (177x164 at scale 0.5 on the 960x540 screen,
# i.e. 1:1 in this 1920-wide painting) bottom-centred at (130, 652) in 960x720 = (260, 978) here
lit_btn = Image.open('sprites/override_button_lit.png').convert('RGBA')
lit = src.copy()
lit.alpha_composite(lit_btn, (260 - lit_btn.width // 2 - X0, 978 - lit_btn.height - Y0))
lit.putalpha(Image.fromarray(__import__('numpy').minimum(__import__('numpy').asarray(mask), 255)))
bbox = mask.getbbox()
for name, im in (('dark', dark), ('lit', lit)):
    im.crop(bbox).save(f'sprites/hub_override_{name}.png', optimize=True)
print('sprites/hub_override_{dark,lit}.png', bbox[2] - bbox[0], 'x', bbox[3] - bbox[1])
