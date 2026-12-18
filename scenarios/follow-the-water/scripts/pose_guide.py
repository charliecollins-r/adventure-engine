"""Nell's side-walk pose guide for Gemini: 4 mannequins, near limbs orange and drawn on top, far limbs purple and
drawn behind. Gemini draws only the near-leg half of a side walk well, so the guide asks for that half twice:
1 contact with the near leg forward (far arm forward), 2 pass on the near leg, 3 the same contact with the NEAR arm
forward, 4 the same pass. build_sprites.py makes frames 3 and 4 the far-leg frames by swapping the legs' tones
(the method from Halfmoon Ledge's keeper walk fix, copied here, not imported).
Usage: python3 scripts/pose_guide.py sprites/raw/ref_pose_guide.png"""
import math, sys
from PIL import Image, ImageDraw
W, H = 1584, 672
NEAR, FAR = (255, 140, 0), (110, 30, 150)
BODY, HEAD = (70, 70, 70), (110, 110, 110)
BASE = 640
THIGH, SHIN, FOOT = 112, 108, 46
ARM_U, ARM_L = 95, 90

def leg(hip, th, sh):
    k = (hip[0] + THIGH * math.sin(math.radians(th)), hip[1] + THIGH * math.cos(math.radians(th)))
    a = (k[0] + SHIN * math.sin(math.radians(sh)), k[1] + SHIN * math.cos(math.radians(sh)))
    return k, a

# (near thigh, near shin, near foot pitch, far thigh, far shin, far foot pitch, near arm, far arm)  degrees, + = forward
POSES = [
    (26, 18, 22, -22, -38, -28, -28, 24),   # 1 contact: NEAR leg in front (heel down, toe up), far leg behind (toe down)
    (2, 0, 0, 26, -38, -10, 0, 0),           # 2 pass: standing on the near leg, far knee forward, far boot lifted behind
    (26, 18, 22, -22, -38, -28, 24, -28),   # 3 contact as 1, but the NEAR arm forward (the code swaps the legs)
    (2, 0, 0, 26, -38, -10, 0, 0),           # 4 pass as 2 (the code swaps the shins and boots)
]

def draw(out, labels=False):
    im = Image.new('RGB', (W, H), (235, 235, 235))
    d = ImageDraw.Draw(im)
    d.line([(0, BASE + 3), (W, BASE + 3)], fill=(180, 180, 180), width=2)
    for i, (nt, ns, nf, ft, fs, ff, na, fa) in enumerate(POSES):
        cx = 396 * i + 190
        # hip height: lowest ankle + foot drop sits on the baseline
        legs = {}
        y0 = 0
        hip = (cx, 0)
        ankles = [leg(hip, nt, ns)[1], leg(hip, ft, fs)[1]]
        low = max(a[1] + max(0, FOOT * math.sin(math.radians(p))) for a, p in zip(ankles, (nf, ff)))
        hy = BASE - low - 14
        hip = (cx, hy)
        sh = (cx + 6, hy - 235)
        def limb_leg(th, s, pitch, col):
            k, a = leg(hip, th, s)
            d.line([hip, k], fill=col, width=34); d.line([k, a], fill=col, width=28)
            d.ellipse([k[0] - 16, k[1] - 16, k[0] + 16, k[1] + 16], fill=col)
            toe = (a[0] + FOOT * math.cos(math.radians(pitch)), a[1] + FOOT * math.sin(math.radians(pitch)) * -1 + 0)
            toe = (a[0] + FOOT * math.cos(math.radians(pitch)), a[1] - FOOT * math.sin(math.radians(pitch)))
            d.line([(a[0] - 10, a[1] + 8), (toe[0], toe[1] + 8)], fill=col, width=26)
        def limb_arm(sw, col):
            e = (sh[0] + ARM_U * math.sin(math.radians(sw)), sh[1] + ARM_U * math.cos(math.radians(sw)))
            sw2 = sw * 1.4 + (8 if sw > 0 else 0)
            hnd = (e[0] + ARM_L * math.sin(math.radians(sw2)), e[1] + ARM_L * math.cos(math.radians(sw2)))
            d.line([sh, e], fill=col, width=26); d.line([e, hnd], fill=col, width=22)
            d.ellipse([hnd[0] - 15, hnd[1] - 15, hnd[0] + 15, hnd[1] + 15], fill=col)
        limb_arm(fa, FAR); limb_leg(ft, fs, ff, FAR)
        d.rectangle([cx - 52, hy - 255, cx + 58, hy + 10], fill=BODY)          # coat
        d.ellipse([cx - 40, hy - 345, cx + 44, hy - 255], fill=HEAD)            # head
        d.polygon([(cx + 42, hy - 305), (cx + 62, hy - 290), (cx + 42, hy - 282)], fill=HEAD)  # nose: faces right
        limb_leg(nt, ns, nf, NEAR); limb_arm(na, NEAR)
        if labels:
            d.text((cx - 20, 10), str(i + 1), fill=(0, 0, 0))
    im.save(out)

if __name__ == '__main__':
    draw(sys.argv[1], labels=len(sys.argv) > 2)
