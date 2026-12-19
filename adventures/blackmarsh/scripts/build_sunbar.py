"""The sun through the cell's slit window, as a stripe on the floor that tells the time of day.

Writes sprites/sunbar.png: two frames, one row, one sprite pixel per game pixel (the cell is 480x270 game px):
  frame 0  morning: a pale stripe on the right of the floor, by the toilet
  frame 1  evening: a low orange stripe that has crawled over to the bunk side
build_adventure.py shows it in the day cell and picks the frame by the `time` flag (sprite.frame_when).
At night the cell is its own view with the floodlight's stripe painted into its lighting.

Hard pixel edges: a solid core and a checkerboard-dithered rim, so it sits on the room's pixel grid.
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sprites" / "sunbar.png"

# the sheet covers this part of the floor, in game pixels
X0, Y0, W, H = 150, 200, 210, 68

# each stripe: (top-centre x, top y), (bottom-centre x, bottom y), width at the top and at the bottom, colour, alpha
STRIPES = [
    ((262, 207), (324, 265), 14, 28, (255, 246, 205), 0.36),   # morning
    ((222, 207), (184, 265), 14, 30, (255, 158, 78), 0.40),    # evening
]


def stripe(top, bottom, w_top, w_bot, colour, alpha):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    (tx, ty), (bx, by) = top, bottom
    for y in range(ty, by + 1):
        t = (y - ty) / max(1, by - ty)
        cx = tx + (bx - tx) * t
        half = (w_top + (w_bot - w_top) * t) / 2
        for x in range(int(cx - half - 1), int(cx + half + 2)):
            d = abs(x + 0.5 - cx) - half          # < 0 inside, 0..1 the rim
            if d < -1:
                a = alpha
            elif d < 1:
                if (x + y) % 2:                   # dithered rim
                    continue
                a = alpha * 0.6
            else:
                continue
            # the far end (near the wall) is fainter: the light spreads as it lands
            a *= 0.55 + 0.45 * t
            lx, ly = x - X0, y - Y0
            if 0 <= lx < W and 0 <= ly < H:
                px[lx, ly] = (*colour, round(255 * a))
    return img


def main():
    sheet = Image.new("RGBA", (W * len(STRIPES), H), (0, 0, 0, 0))
    for i, s in enumerate(STRIPES):
        sheet.paste(stripe(*s), (i * W, 0))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT, optimize=True)
    print(f"wrote {OUT.relative_to(ROOT)} ({sheet.width}x{sheet.height})")


if __name__ == "__main__":
    main()
