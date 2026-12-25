"""The opening cinematic's two sprites, drawn by code on the game's pixel grid (one sprite pixel per game pixel, shown
at scale 2.0 like every Blackmarsh sprite; no Gemini picture).

Writes:
  sprites/intro_bus.png          the prison bus on the causeway at night, side-on, heading right: barred windows lit
                                 dim amber, a red tail light, a headlight and its beam on the road ahead; two frames
                                 (the wheel hubs turn)
  sprites/intro_searchlight.png  the guard tower's searchlight: a see-through cone of stepped light with a dithered
                                 rim, fading out over its far third, drawn from the sheet's centre to the right, so the intro's `spin` turns it about
                                 the lamp (the sheet's centre is the pivot; its left half is empty)

parts/intro.py places them on the marsh painting (backgrounds/ending_marsh.webp, the ending's own picture, darkened to
night by a `shade`). Run this after any change, then rebuild the adventure.
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent

BUS_W, BUS_H = 38, 10          # body 24 wide (x 0-23), the beam ahead of it (x 24-37)
ROOF, BODY, LOW = (70, 80, 94), (50, 58, 70), (34, 38, 46)
STRIPE = (118, 122, 126)
WINDOW, BAR = (206, 172, 92), (36, 40, 48)
GLASS = (92, 112, 132)
TYRE, HUB = (14, 14, 18), (78, 78, 82)
HEAD, TAIL = (255, 246, 196), (196, 44, 36)
BEAM = (255, 240, 170)


def bus_frame(f):
    img = Image.new("RGBA", (BUS_W, BUS_H), (0, 0, 0, 0))
    px = img.load()
    def put(x, y, c, a=255):
        px[x, y] = (*c, a)
    for x in range(1, 22):                     # roof, the cab's corner cut
        put(x, 0, ROOF)
    for y in range(1, 7):
        for x in range(0, 24):
            put(x, y, BODY if y < 6 else LOW)
    for x in range(3, 19):                     # barred windows, rows 2-3: two lit cells, a bar
        for y in (2, 3):
            put(x, y, BAR if (x - 3) % 3 == 2 else WINDOW)
    for y in (1, 2, 3):                        # the windshield, sloped at the top
        for x in range(21 if y == 1 else 20, 23):
            put(x, y, GLASS)
    for x in range(1, 23):                     # the side stripe
        put(x, 5, STRIPE)
    put(23, 5, HEAD); put(23, 6, HEAD)          # headlight
    put(0, 5, TAIL)                             # tail light
    for x in range(1, 23):                      # the underside
        put(x, 7, LOW)
    for cx in (5, 18):                          # wheels: 3 wide, rows 7-9, the hub turning
        for x in range(cx - 1, cx + 2):
            for y in (7, 8, 9):
                put(x, y, TYRE)
        put(cx - 1 + f, 8, HUB)
    # the headlight's beam on the road: stepped light widening ahead, dithered at its edge
    for x in range(24, BUS_W):
        d = x - 24
        a = int(150 * (1 - d / (BUS_W - 24)) + 30)
        rows = [5, 6] + ([7] if d >= 3 else []) + ([8] if d >= 8 else [])
        for y in rows:
            edge = y == rows[-1] and d >= 3
            if edge and (x + y) % 2:
                continue
            put(x, y, BEAM, a // 2 if edge else a)
    return img


def bus():
    sheet = Image.new("RGBA", (BUS_W * 2, BUS_H), (0, 0, 0, 0))
    for f in (0, 1):
        sheet.paste(bus_frame(f), (BUS_W * f, 0))
    sheet.save(ROOT / "sprites" / "intro_bus.png")
    print(f"sprites/intro_bus.png  {BUS_W}x{BUS_H}, 2 frames")


L, HALF = 120, 13              # the beam's length and its half-width at the far end, in game pixels


def searchlight():
    w, h = 2 * L, 2 * HALF + 1
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for d in range(L):
        half = 1 + (HALF - 1) * d / L
        # the far third fades out to nothing, its last fifth dithered (polish round 3: the cone ended in a hard edge
        # of light on the water)
        fade = min(1.0, (L - d) / (0.35 * L))
        core = int((110 * (1 - d / L) + 18) * fade)
        thin = d > 0.8 * L
        for y in range(h):
            off = abs(y - HALF)
            if core <= 0 or (thin and (L + d + y) % 2):
                continue
            if off <= half - 1:
                px[L + d, y] = (*BEAM, core)
            elif off <= half and (L + d + y) % 2:
                px[L + d, y] = (*BEAM, core // 2)
    img.save(ROOT / "sprites" / "intro_searchlight.png")
    print(f"sprites/intro_searchlight.png  {w}x{h} (pivot at its centre)")


if __name__ == "__main__":
    bus()
    searchlight()
