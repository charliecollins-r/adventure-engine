#!/usr/bin/env python3
"""The marsh ending's figures: Gus wading out and raising the white king, and the drone over him.

The marsh painting is empty (backgrounds/raw/ending_marsh_raw.webp, redrawn on Dec 19 2026 at the rooms' pixel size from
scripts/prompts/ending_marsh.txt; the owner's earlier ones are in git history), so the people in it are sprites the
ending can move:

  sprites/gus_king.png      Gus from behind, wading out, raising the bread king (a four-frame Gemini sheet of his second drawing, Dec 22 2026,
                            sprites/raw/gus_v2_king_raw.png): arms down, hand to his chest pocket, the king half up, the king
                            held high. Keyed off its blue, read on the sheet's own grid (about 3.56 raw px a cell) at
                            KING_STEP raw px a game pixel (one sprite pixel per game pixel, scale 2.0), cut at the water
                            (CUT, his knees) so he stands in the marsh; the frames share his hanging left arm's column.
                            A broken waterline crosses his shins (WATERLINE: the painting's own water highlight, a ripple
                            a little wider than his legs) with a short darker reflection under it, so the cut never
                            reads as a dead-straight edge.
  sprites/gus_wade.png      Gus turned to us in the marsh for his closing lines (the independent panel's round 25, Ground
                            Rule 27: he said all four with his back turned), drawn in code from his own frames, no new
                            picture: his front idle frame (sprites/gus_idle.png, row 0) and the same frame with his right
                            arm raised from his caught sheet's hands-up frame (sprites/gus_caught.png) and the bread king
                            in that hand (cut from gus_king's half-up frame); his head always the idle one (no startled
                            face). Cut at the same height as gus_king (WADE_ROWS) with the same waterline, at one sprite
                            pixel per game pixel. sprites/gus_wade_mouth.png is his idle mouth (gus_idle_mouth.png's
                            first column), so his lips move on his voice (talk_overlay, no speaker: the hero's lines).
  sprites/marsh_drone.png   the drone over the marsh: its two rotor frames (sprites/source/drone.png, made by
                            build_props.py) without the sock it carried into the yard.
  sprites/marsh_drone_cone.png   the drone's light down onto him (round 29, the independent panel's round 28: the
                            painted tower's searchlight ran to the drone, so its "light" pointed at the tower, not at Gus):
                            drawn in code on the game grid, a dithered pale cone from under the drone at DRONE_DIP (the end
                            of its loop, below the tower's beam) down over his raised hand and head; shown as the loop ends.
  backgrounds/ending_marsh_card.webp   the win card's picture: the marsh with Gus (arms down), the drone at its dip and its
                            light pasted at their places in the game (each sprite pixel drawn 4x4, as in the game).
  backgrounds/ending_marsh_card_king.webp   the same with the king held high (the card when he carried the king out).
Run from the adventure folder, after build_backgrounds.py and build_props.py. Prints the sprite fields for the generator.
"""
import numpy as np
from PIL import Image
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import build_props as B   # noqa: E402  (the sheets' keyer and grid reader: keyed, components, rgba, shrink, paste)

UX, UY = 2.0, 720 / 270                   # 960x720 units per game pixel
KING_RAW = 'sprites/raw/gus_v2_king_raw.png'   # Gus's second drawing (Dec 22 2026): six figures, four used (KING_FRAMES)
KING_FRAMES = [0, 2, 3, 4]                # arms down, the king out of his pocket, half up, held high (the sixth swaps arms)
CUT = 468                                 # raw row of the cut above the drawn ripple (499), as far above it as on the first sheet
KING_STEP = 4.09                          # raw px a game pixel: his height in the marsh as it was (top to ripple 79 game px)
GUS_AT = (790, 610)                       # bottom centre (the waterline), 960x720: in the open water off the mud spit's
                                          # point, the tower beyond him (the marsh redrawn Dec 19 2026)
DRONE_AT = (690, 160)                     # the drone hovering over him (bottom centre), 960x720
DRONE_DIP = (770, 312)                    # where its loop ends, low over him and under the tower's painted beam (parts/chase.py DRONE_LOOP)
CONE_BASE = (388, 180, 32)                # the light's foot, game px: its middle, its row (his chest), its half-width
CONE_INK = (255, 238, 196)                # the dawn's pale warm white

def king_frames():
    a, mask = B.keyed(KING_RAW)
    mask &= ~((a[..., 2] > 140) & (a[..., 2] - a[..., 0] > 90) & (a[..., 2] - a[..., 1] > 60))   # its blue is a touch lighter
    fs = []
    figs = [c for c in B.components(mask, 3000) if c[0][0].stop - c[0][0].start > 200]
    for sl, m in [figs[i] for i in KING_FRAMES]:          # left to right
        sl2 = (slice(sl[0].start, CUT), sl[1])
        fs.append(B.shrink(B.rgba(a, sl2, m[:CUT - sl[0].start]), a, 1 / KING_STEP, B.off(sl2)))
    H = max(f.shape[0] for f in fs)
    # line the frames up on his hanging left arm: the leftmost opaque column in the bottom third
    lefts = [int(np.nonzero(f[-f.shape[0] // 3:, :, 3].any(0))[0].min()) for f in fs]
    L = max(lefts)
    W = max(L - l + f.shape[1] for f, l in zip(fs, lefts))
    cells = []
    for f, l in zip(fs, lefts):
        c = np.zeros((H, W, 4), np.uint8)
        B.paste(c, f, L - l, H - f.shape[0])
        cells.append(c)
    body = [int(np.nonzero(c[-1, :, 3])[0].mean()) for c in cells[:1]][0]   # his body's centre on the bottom row
    return cells, W, H, body

def water_colours():
    """The painting's water highlight and its darker reflection tone: the commonest colours of the brightest and the
    darker part of the open grey water under him (reeds and the orange sky left out)."""
    m = np.asarray(Image.open('backgrounds/ending_marsh.webp').convert('RGB'))[805:1080, 200:1900].reshape(-1, 3)
    m = m[(np.abs(m[:, 0].astype(int) - m[:, 2]) < 30) & (m.sum(1) > 200)]        # grey water, not reeds or sky
    lum = m.astype(int).sum(1)
    def commonest(px):
        v, n = np.unique(px, axis=0, return_counts=True)
        return v[n.argmax()]
    return commonest(m[lum >= np.percentile(lum, 99.5)]), commonest(m[lum <= np.percentile(lum, 15)])

# The waterline across his shins, in game px. Along it, column by column (each pattern repeats, the same on every frame
# so he doesn't shimmer as the king goes up): LEVEL lifts the surface a row ('+') or drops it ('-') around the line
# LINE rows above the sheet's bottom, so the cut wobbles over 3 rows; GAPS ('x') leaves his leg showing through the
# highlight; REFLECT draws the darker reflection one ('1') or two ('2') rows under the surface. Below the surface his
# leg is cleared (the water behind shows). Beside his legs the highlight runs on RIPPLE px as a broken ring.
LINE, RIPPLE = 3, 3
LEVEL   = '00+0-00+-00+00-0+00-'
GAPS    = '.....x......x.....x.'
REFLECT = '2112.1221.12112.1212'
RING    = 'hh.h.hh.h.'            # beside the legs: highlight dashes
def waterline(cells):
    hi, dark = water_colours()
    out = []
    for c in cells:
        c = c.copy()
        H, W = c.shape[:2]
        legs = np.nonzero(c[H - 1, :, 3])[0]
        lx0, lx1 = legs.min(), legs.max()
        for x in range(max(0, lx0 - RIPPLE), min(W - 1, lx1 + RIPPLE) + 1):
            i = x % len(LEVEL)
            y = H - 1 - LINE - {'+': 1, '0': 0, '-': -1}[LEVEL[i]]
            if lx0 <= x <= lx1:
                if GAPS[i] != 'x' or c[y, x, 3] == 0:
                    c[y, x] = (*hi, 255)
                c[y + 1:, x] = 0
                for k in range(0 if REFLECT[i] == '.' else int(REFLECT[i])):
                    if y + 1 + k < H:
                        c[y + 1 + k, x] = (*dark, 255)
            elif RING[(x - lx0) % len(RING)] == 'h':
                c[y, x] = (*hi, 255)
        out.append(c)
    return out

WADE_TOP = 3                              # his crown's row on the idle and caught frames (both 68x129, lined up)
ARM_COLS = 34                             # columns left of it come from the hands-up frame (his right arm, raised)
HEAD_ROWS = 26                            # rows above it come from the idle frame (his own calm face)
KING_BOX = (13, 22, 52, 57)               # gus_king frame 2 (half up): the king piece above his fingers (rows, cols)
KING_IN_HAND = (24, 6)                    # where the piece's bottom-centre goes on the raised palm (row, col)

def wade_frames(height):
    """Gus facing us, cut to `height` rows from his crown (the back figure's own height, so both stand in the water
    alike): arms down, then his right arm up with the king in his hand."""
    idle = np.asarray(Image.open('sprites/gus_idle.png').convert('RGBA'))[:129, :68].copy()
    up = np.asarray(Image.open('sprites/gus_caught.png').convert('RGBA'))[:, :68].copy()
    king = np.asarray(Image.open('sprites/gus_king.png').convert('RGBA'))
    fw = king.shape[1] // 4
    r0, r1, c0, c1 = KING_BOX
    piece = king[r0:r1, 2 * fw + c0:2 * fw + c1]
    raised = idle.copy()
    raised[HEAD_ROWS:, :ARM_COLS] = up[HEAD_ROWS:, :ARM_COLS]
    raised[:HEAD_ROWS, :ARM_COLS] = np.where(idle[:HEAD_ROWS, :ARM_COLS, 3:] > 0, idle[:HEAD_ROWS, :ARM_COLS], up[:HEAD_ROWS, :ARM_COLS])
    by, bx = KING_IN_HAND
    ph, pw = piece.shape[:2]
    B.paste(raised, piece, bx - pw // 2, by - ph)
    return [f[WADE_TOP:WADE_TOP + height].copy() for f in (idle, raised)]

def drone_frames():
    sheet = np.asarray(Image.open('sprites/source/drone.png').convert('RGBA'))
    fw = sheet.shape[1] // 2
    body = next(y for y in range(sheet.shape[0] - 1, -1, -1) if (sheet[y, :, 3] > 0).sum() > 0.5 * fw) + 1
    return [sheet[:body, i * fw:(i + 1) * fw] for i in range(2)], fw, body

def drone_cone():
    """The drone's light, game px: a cone from under the drone at DRONE_DIP to CONE_BASE, flat translucent pixels in a
    two-level checker (pixel art: no soft gradient), a little stronger toward the drone. Returns (rgba, bottom centre in
    960x720 units)."""
    ax, ay = DRONE_DIP[0] / UX, DRONE_DIP[1] / UY
    bx, by, half = CONE_BASE
    top, H = int(round(ay)), int(round(by - ay))
    left = int(round(min(ax, bx) - half - 1))
    W = int(round(max(ax, bx) + half + 1)) - left + 1
    f = np.zeros((H, W, 4), np.uint8)
    for y in range(H):
        t = (y + 0.5) / H
        cx, hw = ax + (bx - ax) * t - left, 1.5 + (half - 1.5) * t
        for x in range(W):
            if abs(x + 0.5 - cx) <= hw:
                strong = (x + y) % 2 == 0
                f[y, x] = (*CONE_INK, int(round((96 if strong else 56) * (1.25 - 0.5 * t))))
    return f, ((left + W / 2) * UX, (top + H) * UY)


def blend(card, f, x0, y0):
    """Paste f's translucent pixels over card (alpha-blended), top-left at (x0, y0); the card's own size."""
    h, w = f.shape[:2]
    sub = card[y0:y0 + h, x0:x0 + w].astype(float)
    a = f[..., 3:4].astype(float) / 255
    sub[..., :3] = sub[..., :3] * (1 - a) + f[..., :3] * a
    card[y0:y0 + h, x0:x0 + w] = sub.astype(np.uint8)


if __name__ == '__main__':
    cells, W, H, body = king_frames()
    cells = waterline(cells)
    sheet = np.concatenate(cells, axis=1)
    Image.fromarray(sheet, 'RGBA').save('sprites/gus_king.png')
    # the anchor is the sheet's bottom centre: shift so his body (not the cell) stands at GUS_AT
    gx = GUS_AT[0] + (W / 2 - body - 0.5) * UX
    print(f'gus_king: frame {W}x{H}, 4 columns, position ({gx:.1f}, {GUS_AT[1]}), scale 2.0')
    wade = waterline(wade_frames(H))
    WW, WH = wade[0].shape[1], wade[0].shape[0]
    Image.fromarray(np.concatenate(wade, axis=1), 'RGBA').save('sprites/gus_wade.png')
    mouth = np.asarray(Image.open('sprites/gus_idle_mouth.png').convert('RGBA'))[:, :3]
    Image.fromarray(np.concatenate([mouth, mouth], axis=1), 'RGBA').save('sprites/gus_wade_mouth.png')
    wx = GUS_AT[0] + (WW / 2 - WW // 2 - 0.5) * UX
    print(f'gus_wade: frame {WW}x{WH}, 2 columns, position ({wx:.1f}, {GUS_AT[1]}), scale 2.0, mouth at [32, {22 - WADE_TOP}]')
    drones, dw, dh = drone_frames()
    Image.fromarray(np.concatenate(drones, axis=1), 'RGBA').save('sprites/marsh_drone.png')
    print(f'marsh_drone: frame {dw}x{dh}, 2 columns, position {DRONE_AT}, scale 2.0')
    cone, cone_at = drone_cone()
    Image.fromarray(cone, 'RGBA').save('sprites/marsh_drone_cone.png')
    print(f'marsh_drone_cone: frame {cone.shape[1]}x{cone.shape[0]}, position ({cone_at[0]:.1f}, {cone_at[1]:.1f}), scale 2.0')
    # the win card: the marsh (1920x1080, 4 screen px a game pixel at the game's 480x270) with both pasted in
    card = np.asarray(Image.open('backgrounds/ending_marsh.webp').convert('RGBA')).copy()
    def put(f, bx, by):   # bottom centre in 960x720 units -> 1920x1080 px, each sprite pixel 4x4
        big = np.repeat(np.repeat(f, 4, 0), 4, 1)
        x0 = int(round(bx * 2 - big.shape[1] / 2)); y0 = int(round(by * 1.5)) - big.shape[0]
        B.paste(card, big, x0, y0)
    marsh = card.copy()
    # two cards (the panel's round 12: the card showed him arms down after he held the king up): arms down for a
    # player who left the king behind, the king held high (the sheet's last frame, as the ending holds it) for one
    # who carried it out
    # since round 25 the cards show him as the ending leaves him: turned to us (gus_wade), arms down or the king up
    for frame, name in ((wade[0], 'ending_marsh_card'), (wade[-1], 'ending_marsh_card_king')):
        card = marsh.copy()
        put(frame, wx, GUS_AT[1])
        big = np.repeat(np.repeat(cone, 4, 0), 4, 1)
        blend(card, big, int(round(cone_at[0] * 2 - big.shape[1] / 2)), int(round(cone_at[1] * 1.5)) - big.shape[0])
        put(drones[0], *DRONE_DIP)
        Image.fromarray(card[..., :3]).save(f'backgrounds/{name}.webp', lossless=True)
        print(f'wrote backgrounds/{name}.webp')
