"""Reference pictures for the pilot's walk, round 3 (the Gus method, ART_GUIDE / agent guide "Walking: the standard method").

Reads  sprites/character_idle.png (side and front idle frames), sprites/character_walk.png (a back frame)
Writes sprites/raw/walk_v3/ref_model.png       the pilot from the side, front and back on blue (the look to keep)
       sprites/raw/walk_v3/ref_true_size.png   the pilot standing between head, chin and sole lines, two rows of three slots
       sprites/raw/walk_v3/ref_legs_side.png   six stick-leg poses on those lines (light = near leg, dark = far leg)
       sprites/raw/walk_v3/ref_legs_front.png  six front-view stick-leg poses (walking toward the camera)
       sprites/raw/walk_v3/ref_legs_back.png   the same six, seen from behind (walking away)
       sprites/raw/walk_v3/ref_swap_side.png   Step 1b, from the owner's first side sheet (side_try1.png): its good frames kept in
                                               slots 1, 2 and 6, stick legs for the far-leg-forward frames in slots 3, 4 and 5
       sprites/raw/walk_v3/ref_pass_pose.png   (--pass only) the pass to copy for the far-leg pass ask (Dec 5 2026):
                                               side_try2's frame 1 (the swinging boot tucked beside the standing one,
                                               knee a little bent), keyed and put on pure blue on a canvas the size of
                                               side_try9.png, the figure as tall as try9's and its standing boot where
                                               try9's is
"""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sprites/raw/walk_v3"
W, H = 1376, 768
BLUE = (0, 0, 255, 255)
RED = (230, 30, 30, 255)
NEAR = (255, 196, 120, 255)   # light: the near leg
FAR = (110, 50, 20, 255)      # dark: the far leg
FW, FH = 300, 410             # the sheet's frame
TOP, CHIN, SOLE = 129, 190, 405   # measured on the idle side frame: head top, chin (beard), soles
FIG = 300                      # figure height in the guides, px
K = FIG / (SOLE - TOP)
ROWS, COLS = 2, 3
ROW_H = H // ROWS
SLOT_W = W // COLS


def frame(path, row, col=0):
    return Image.open(ROOT / path).convert("RGBA").crop((col * FW, row * FH, col * FW + FW, row * FH + FH))


def lines(d):
    """Return [(top, chin, sole)] per row, and draw them across the page."""
    out = []
    for r in range(ROWS):
        sole = r * ROW_H + ROW_H - 30
        top = sole - FIG
        chin = top + round((CHIN - TOP) * K)
        for y in (top, chin, sole):
            d.line([(12, y), (W - 12, y)], fill=RED, width=3)
        out.append((top, chin, sole))
    return out


def paste_fig(page, fr, cx, sole):
    f = fr.resize((round(FW * K), round(FH * K)), Image.NEAREST)
    page.alpha_composite(f, (round(cx - f.width / 2), round(sole - (SOLE + 1) * K)))


def page():
    p = Image.new("RGBA", (W, H), BLUE)
    return p, ImageDraw.Draw(p)


def leg(d, hip, knee, foot, col, toe=1):
    d.line([hip, knee, foot], fill=col, width=16, joint="curve")
    d.line([foot, (foot[0] + 26 * toe, foot[1])], fill=col, width=14)


# Side poses, facing right, as (knee, foot) offsets from the hip in figure heights: x forward, y down from the hip.
# One full cycle, a foot lands on frames 0 and 3 (the engine plays a step on frame 0 and on frame columns/2).
L = 0.47  # hip to sole
SIDE = [  # (near knee, near foot, far knee, far foot)
    ((0.10, 0.23), (0.20, L), (-0.06, 0.24), (-0.17, L - 0.03)),   # 0 contact: near heel strikes in front, far toe pushes off
    ((0.02, 0.23), (0.00, L), (0.11, 0.19), (0.00, L - 0.13)),    # 1 pass: near leg under him, far leg swings through, knee up
    ((-0.02, 0.24), (-0.06, L), (0.14, 0.19), (0.15, L - 0.08)),   # 2 reach: far leg reaches forward, near heel lifting
    ((-0.06, 0.24), (-0.17, L - 0.03), (0.10, 0.23), (0.20, L)),   # 3 contact: far heel strikes in front, near toe pushes off
    ((0.11, 0.19), (0.00, L - 0.13), (0.02, 0.23), (0.00, L)),    # 4 pass: near leg swings through, knee up
    ((0.14, 0.19), (0.15, L - 0.08), (-0.02, 0.24), (-0.06, L)),   # 5 reach: near leg reaches forward
]
# Front poses (toward the camera): x sideways from the hip centre, y down; the stepping foot lands a little lower
# on the page (nearer the camera). Left of the page = his right leg (light), right of the page = his left leg (dark).
FRONT = [  # (light knee, light foot, dark knee, dark foot)
    ((-0.06, 0.25), (-0.06, L + 0.05), (0.06, 0.22), (0.06, L - 0.04)),   # 0 light foot lands forward, dark heel up
    ((-0.06, 0.24), (-0.06, L + 0.02), (0.07, 0.18), (0.05, L - 0.13)),   # 1 dark leg passes, knee up
    ((-0.06, 0.23), (-0.06, L - 0.01), (0.06, 0.22), (0.06, L + 0.02)),   # 2 dark leg reaches forward
    ((-0.06, 0.22), (-0.06, L - 0.04), (0.06, 0.25), (0.06, L + 0.05)),   # 3 dark foot lands forward, light heel up
    ((-0.07, 0.18), (-0.05, L - 0.13), (0.06, 0.24), (0.06, L + 0.02)),   # 4 light leg passes, knee up
    ((-0.06, 0.22), (-0.06, L + 0.02), (0.06, 0.23), (0.06, L - 0.01)),   # 5 light leg reaches forward
]


def legs_page(poses, side, path):
    p, d = page()
    rows = lines(d)
    for i, (k1, f1, k2, f2) in enumerate(poses):
        r, c = divmod(i, COLS)
        top, chin, sole = rows[r]
        cx = c * SLOT_W + SLOT_W // 2
        hip_y = sole - L * FIG
        pt = lambda o, dx=0: (cx + dx + o[0] * FIG, hip_y + o[1] * FIG)
        if side:
            hip = (cx, hip_y)
            d.line([(cx, hip_y), (cx + 0.03 * FIG, top + 12)], fill=(255, 255, 255, 255), width=6)  # the body line
            leg(d, hip, pt(k2), pt(f2), FAR)   # far leg first, behind
            leg(d, hip, pt(k1), pt(f1), NEAR)
        else:
            d.line([(cx, hip_y), (cx, top + 12)], fill=(255, 255, 255, 255), width=6)
            for k, f, col in ((k2, f2, FAR), (k1, f1, NEAR)):
                hip = (cx + (0.06 if col == FAR else -0.06) * FIG, hip_y)
                d.line([hip, pt(k), pt(f)], fill=col, width=16, joint="curve")
                d.ellipse([pt(f)[0] - 13, pt(f)[1] - 9, pt(f)[0] + 13, pt(f)[1] + 9], fill=col)
    p.convert("RGB").save(path)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    side, front = frame("sprites/character_idle.png", 0), frame("sprites/character_idle.png", 1)
    back = frame("sprites/character_walk.png", 2, 2)

    p, d = page()  # the model: side, front, back, on one sole line
    sole = H - 60
    for cx, f in zip((W * 0.2, W * 0.5, W * 0.8), (side, front, back)):
        f2 = f.resize((round(FW * 1.9), round(FH * 1.9)), Image.NEAREST)
        p.alpha_composite(f2, (round(cx - f2.width / 2), round(sole - (SOLE + 1) * 1.9)))
    p.convert("RGB").save(OUT / "ref_model.png")

    p, d = page()
    rows = lines(d)
    paste_fig(p, side, SLOT_W // 2, rows[0][2])
    p.convert("RGB").save(OUT / "ref_true_size.png")
    p, d = page()
    rows = lines(d)
    paste_fig(p, front, SLOT_W // 2, rows[0][2])
    p.convert("RGB").save(OUT / "ref_true_size_front.png")

    legs_page(SIDE, True, OUT / "ref_legs_side.png")
    if (OUT / "side_try1.png").exists():
        swap_side(OUT / "side_try1.png")
    legs_page(FRONT, False, OUT / "ref_legs_front.png")
    # from behind: light = his left leg (on the page's left), and the foot stepping forward is now farther from the camera,
    # so higher on the page, while the trailing foot (heel up) is nearer and lower; a lifted foot stays lifted
    def away(f):
        return f if f[1] < L - 0.06 else (f[0], L - (f[1] - L))
    legs_page([(k2, away(f2), k1, away(f1)) for k1, f1, k2, f2 in FRONT], False, OUT / "ref_legs_back.png")


def swap_side(src, keep=(0, 1, 5), sticks=(2, 3, 4)):
    """Gemini only ever leads with the near leg on a whole sheet (Gus took four tries): keep its good frames and ask for
    the missing ones as an edit, with the stick legs in the empty slots."""
    got = Image.open(src).convert("RGBA").resize((W, H))
    p, d = page()
    for i in keep:
        r, c = divmod(i, COLS)
        box = (c * SLOT_W, r * ROW_H, c * SLOT_W + SLOT_W, r * ROW_H + ROW_H)
        p.paste(got.crop(box), box[:2])
    for i in sticks:
        r, c = divmod(i, COLS)
        sole = r * ROW_H + ROW_H - 30
        top = sole - FIG
        x0, x1 = c * SLOT_W + 12, c * SLOT_W + SLOT_W - 12
        for y in (top, top + round((CHIN - TOP) * K), sole):
            d.line([(x0, y), (x1, y)], fill=RED, width=3)
        k1, f1, k2, f2 = SIDE[i]
        cx = c * SLOT_W + SLOT_W // 2
        hip_y = sole - L * FIG
        pt = lambda o: (cx + o[0] * FIG, hip_y + o[1] * FIG)
        d.line([(cx, hip_y), (cx + 0.03 * FIG, top + 12)], fill=(255, 255, 255, 255), width=6)
        leg(d, (cx, hip_y), pt(k2), pt(f2), FAR)
        leg(d, (cx, hip_y), pt(k1), pt(f1), NEAR)
    p.convert("RGB").save(OUT / "ref_swap_side.png")


def pass_ref():
    """The pose to copy for the far-leg pass: side_try2's pass (figure 1) on blue, matched to side_try9's figure (its
    height, its standing boot's heel, its floor line), so the two can be compared at a glance."""
    import sys
    import numpy as np
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import build_walk_v3 as B
    try9 = np.asarray(Image.open(OUT / "side_try9.png").convert("RGB"))
    t9 = B.figure(B.key(try9))
    a9 = B.key(try9)[..., 3] > 128
    ys, xs = np.nonzero(a9)
    top9, bot9 = ys.min(), ys.max()
    heel9 = xs[ys >= bot9 - 5].min()                    # the standing boot's heel on the floor line
    fig = B.figures(B.key(str(OUT / "side_try2.png")))[1]
    im = Image.fromarray(fig, "RGBA")
    k = t9.shape[0] / im.height
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    a = np.asarray(im)[..., 3] > 128
    ys, xs = np.nonzero(a)
    heel = xs[ys >= ys.max() - 5].min()
    out = Image.new("RGBA", (try9.shape[1], try9.shape[0]), BLUE)
    out.alpha_composite(im, (int(heel9 - heel), int(bot9 - ys.max())))
    out.convert("RGB").save(OUT / "ref_pass_pose.png")
    print(OUT / "ref_pass_pose.png", out.size, f"figure {top9}-{bot9}")


if __name__ == "__main__":
    import sys
    pass_ref() if "--pass" in sys.argv else main()
