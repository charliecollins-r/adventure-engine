"""The Emergency Override's lit button, glowing: a pulsing red halo around it, in the close-up and in the room view.

    cd scenarios/the-harvest && python3 scripts/build_override_glow.py

Reads sprites/source/override_button_lit.png (the close-up's lit button) and sprites/source/hub_override_lit.png
(the room view's housing with the lit button, from build_hub_override_button.py), never written, and writes
4-frame sheets sprites/override_button_glow.png and sprites/hub_override_glow.png: each frame padded by PAD px on
every side, the button's red pixels blurred into a halo whose strength pulses, and the button itself brightened on
the peak. scenario.json draws them at 4 fps; padding moves the bottom-centre anchor down by PAD x scale, which the
objects' positions already account for (printed below).
"""
import numpy as np
from PIL import Image, ImageFilter

PULSE = [0.55, 0.85, 1.0, 0.8]


def sheet(src, out, pad, blur):
    im = Image.open(src).convert('RGBA')
    a = np.asarray(im).astype(np.float32)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3] / 255
    red = ((r > 140) & (r > g * 1.5) & (r > b * 1.5)) * al          # the button's red face
    W, H = im.width + 2 * pad, im.height + 2 * pad
    m = Image.fromarray((red * 255).astype(np.uint8)).convert('L')
    big = Image.new('L', (W, H), 0); big.paste(m, (pad, pad))
    halo = np.asarray(big.filter(ImageFilter.GaussianBlur(blur))).astype(np.float32) / 255
    halo = np.clip(halo / max(halo.max(), 1e-6) * 2.6, 0, 1)
    core = np.asarray(big.filter(ImageFilter.GaussianBlur(blur / 4))).astype(np.float32) / 255
    frames = []
    for k in PULSE:
        f = np.zeros((H, W, 4), np.float32)
        f[..., 0], f[..., 1], f[..., 2] = 255, 50, 30
        f[..., 3] = np.clip(halo * 1.0 * k, 0, 1) * 255
        frame = Image.fromarray(f.astype(np.uint8), 'RGBA')
        body = Image.new('RGBA', (W, H), (0, 0, 0, 0)); body.paste(im, (pad, pad))
        bb = np.asarray(body).astype(np.float32)
        lift = (core * 0.45 * k)[..., None]                          # the button face burns brighter on the peak
        bb[..., :3] = bb[..., :3] + (np.array([255, 170, 140]) - bb[..., :3]) * lift * (bb[..., 3:4] / 255)
        frame.alpha_composite(Image.fromarray(np.clip(bb, 0, 255).astype(np.uint8), 'RGBA'))
        # the light falls on the housing too: screen-blend the halo over everything already drawn
        fa = np.asarray(frame).astype(np.float32)
        light = (halo * 0.75 * k)[..., None] * np.array([255, 70, 40]) / 255
        drawn = fa[..., 3:4] / 255
        fa[..., :3] = 255 - (255 - fa[..., :3]) * (1 - light * drawn)
        frame = Image.fromarray(np.clip(fa, 0, 255).astype(np.uint8), 'RGBA')
        frames.append(frame)
    out_im = Image.new('RGBA', (W * len(frames), H), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        out_im.alpha_composite(f, (i * W, 0))
    out_im.save(out, optimize=True)
    print(out, f'{W}x{H} per frame, {len(frames)} frames, pad {pad}')


sheet('sprites/source/override_button_lit.png', 'sprites/override_button_glow.png', pad=90, blur=30)
sheet('sprites/source/hub_override_lit.png', 'sprites/hub_override_glow.png', pad=150, blur=55)
