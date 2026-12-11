#!/usr/bin/env python3
"""The Play door's painting, cut from the splash gallery so the two match (round 7: the old door still hung the
generic fantasy paintings the owner's repaint took off the splash walls).

    python3 tools/make-menu-door.py            # writes client/public/menu/community.webp from menu/splash.webp

It takes the gallery's left wall (the lighthouse, Tilly's attic, the ice cave, the drowned city, the pagoda) as a
portrait 895x1200, the door's size: a Lanczos resize and a light unsharp mask, never a repaint. The right wall holds
The Harvest's and Blackmarsh's canvases; once the Harvest canvas is repainted, `--wall right` cuts that side instead.
The old door painting is kept in client/public/menu/source/community_before_gallery_crop.webp. Needs Pillow.
"""
import argparse
import os

from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MENU = os.path.join(ROOT, 'client', 'public', 'menu')
W, H = 895, 1200


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--wall', choices=('left', 'right'), default='left')
    args = ap.parse_args()
    im = Image.open(os.path.join(MENU, 'splash.webp')).convert('RGB')
    cw = round(im.height * W / H)                       # the door's aspect at the painting's full height
    x0 = 0 if args.wall == 'left' else im.width - cw
    door = im.crop((x0, 0, x0 + cw, im.height)).resize((W, H), Image.LANCZOS)
    door = door.filter(ImageFilter.UnsharpMask(radius=1.6, percent=60, threshold=2))
    out = os.path.join(MENU, 'community.webp')
    door.save(out, 'WEBP', quality=88, method=6)
    print(f'{out}: {W}x{H} from splash x {x0}-{x0 + cw} ({os.path.getsize(out) // 1024} KB)')


if __name__ == '__main__':
    main()
