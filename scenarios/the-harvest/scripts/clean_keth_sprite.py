"""Clean the Keth-Vari's keying specks: stray pixel islands left around its feet by the chroma key.

Reads sprites/source/caged_prisoner.png (the keyed sheets as they came, copied there once, never
written) and writes sprites/caged_prisoner.png with every island of opaque pixels smaller than MIN_PX
removed (8-connected). The body, its cuffs and its chain are far larger, so only specks go.
Run from scenarios/the-harvest: python3 scripts/clean_keth_sprite.py
"""
import os, shutil
import numpy as np
import cv2
from PIL import Image

MIN_PX = 40
SHEETS = ["caged_prisoner"]


def clean(src, dst):
    im = np.array(Image.open(src).convert("RGBA"))
    n, lab, st, _ = cv2.connectedComponentsWithStats((im[..., 3] > 0).astype(np.uint8), connectivity=8)
    small = [i for i in range(1, n) if st[i, 4] < MIN_PX]
    im[np.isin(lab, small), 3] = 0
    im[im[..., 3] == 0] = 0
    Image.fromarray(im).save(dst, optimize=True)
    return len(small)


if __name__ == "__main__":
    os.makedirs("sprites/source", exist_ok=True)
    for s in SHEETS:
        src = f"sprites/source/{s}.png"
        if not os.path.exists(src):
            shutil.copy2(f"sprites/{s}.png", src)
        print(f"{s}: removed {clean(src, f'sprites/{s}.png')} specks")
