#!/usr/bin/env python3
"""The marsh ending's figures: Gus wading out and raising the white king, and the drone over him.

The marsh painting is empty (backgrounds/raw/ending_marsh_raw.webp, redrawn on Dec 19 2026 at the rooms' pixel size from
scripts/prompts/ending_marsh.txt; the owner's earlier ones are in git history), so the people in it are sprites the
ending can move:

  The ending, on the owner's word (Dec 24 2026: "have him crawling out of the pipe in an animation and then face away
  with the dialog and hold up the king stuff"): he crawls out of the outfall, walks down the bank, wades in and says his
  lines with his back to us, the king raised in a closed fist against the sky. Every frame is drawn in code from his
  own sheets (sprites/raw/gus_v2_raw.png, read by build_gus.gus_v2), no new picture:

  sprites/gus_emerge.png    the crawl out (8 frames, played by sprite.sequence at EMERGE_FPS with EMERGE_HOLDS): his
                            bent kneel stepped right through the pipe's mouth (BENT_RIGHT), cut and darkened inside its
                            black (pipe_mouth, in_shadow) and hidden where the iron is in front of him, then the kneel
                            upright on the bank, the slot crouch rising, and his first walk frame at WALK_FROM.
  sprites/gus_marsh_walk.png   his side walk (sprites/gus_walk.png row 0) for the walk down the bank (WALK_VIA, SHORE).
  sprites/gus_wade_in.png   the wade from the shore to WADE_TO: the walk frames with the water climbing to his knees
                            (waterline(): the painting's own highlight broken a little wider than his legs).
  sprites/gus_king.png      Gus from behind, knee-deep at WADE_TO, for his closing lines (3 frames, chosen by
                            frame_when on king_up / king_high): arms down; his right fist at his head with the king in
                            it; the arm straight up, a closed fist drawn in code (FIST, his skin inks) and the white king
                            (KING) standing in it against the peach sky. No mouth: his back is turned.
  sprites/marsh_drone.png   the drone over the marsh: its two rotor frames (sprites/source/drone.png, made by
                            build_props.py) without the sock it carried into the yard.
  sprites/marsh_drone_cone.png   the drone's light down onto him (round 29, the independent panel's round 28: the
                            painted tower's searchlight ran to the drone, so its "light" pointed at the tower, not at Gus):
                            drawn in code on the game grid, a dithered warm cone from under the drone at DRONE_DIP (the end
                            of its loop, below the tower's beam) down round him to the water, thinning out as it falls,
                            drawn behind him (round 30); shown as the loop ends.
  backgrounds/ending_marsh_card.webp   the win card's picture: the marsh with Gus from behind at WADE_TO (arms down), the drone at its dip and its
                            light pasted at their places in the game (each sprite pixel drawn 4x4, as in the game), the light behind him and
                            the sprites graded with the marsh's sprite_filter, as the game draws them (round 30).
  backgrounds/ending_marsh_card_king.webp   the same with the king held high (the card when he carried the king out).
Run from the adventure folder, after build_backgrounds.py and build_props.py. Prints the sprite fields for the generator.
"""
import numpy as np
from PIL import Image
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import build_props as B   # noqa: E402  (the sheets' keyer and grid reader: keyed, components, rgba, shrink, paste)

UX, UY = 2.0, 720 / 270                   # 960x720 units per game pixel
V2 = 'sprites/raw/gus_v2_{}_raw.png'       # Gus's second drawing (Dec 22 2026), read by gus_v2.py at his height
KNEEL_SCALE = 1.27                        # the kneel sheet came back drawn large (kneeling 121 rows, standing 126): read
                                          # coarser so he kneels about three quarters of his height and fits the pipe
SLOT_SCALE = 175 / 146                    # the food-slot sheet's own read (build_gus.py): its crouch
ABOVE = 84                                # rows of him above the water, wading knee-deep (126 standing)
# Owner, Dec 24 2026: "have him crawling out of the pipe in an animation and then face away with the dialog and hold up
# the king stuff". Where he goes, game px (480x270) on the marsh painting:
EMERGE_BOX = (118, 58, 232, 196)          # the crawl's cell: from the pipe's mouth (its black runs x 123-173, y 110-183) to the bank
BENT_RIGHT = [160, 170, 181, 193, 205]    # the bent kneel's right edge on each step out of the pipe (its head first)
BENT_FOOT = 186                           # its knees on the pipe's lip, then on the bank beside it
WALK_FROM = (196, 191)                    # on the bank right of the mouth: where he stands up and the walk starts (feet)
WALK_VIA = (268, 199)                     # along the mud flat
SHORE = (276, 205)                        # the flat's edge: the water starts
WADE_TO = (302, 226)                      # in the open water left of the wall, the sky behind his raised king
WADE_FRAMES = 8                           # the wade in: his walk, the water climbing his legs to the knee
GUS_AT = (WADE_TO[0] * 2, WADE_TO[1] * 720 / 270)   # bottom centre (the waterline), 960x720
DRONE_AT = (520, 150)                     # the drone hovering, its loop's start (bottom centre), 960x720
DRONE_DIP = (596, 232)                    # where its loop ends: dipped low in front of him, clear of his raised king (parts/chase.py DRONE_LOOP)
CONE_BASE = (302, 232, 40)                # the light's foot, game px: its middle, its row (the water past his waterline), its half-width
CONE_INK = (255, 222, 168)                # warm, toward the dawn's gold (round 30: the pale white read as a grey veil)
SPRITE_FILTER = (0.72, 0.8, 0.25)         # the marsh view's sprite_filter (parts/chow_hall.py): brightness, saturate, sepia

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

# ── The crawl out of the pipe, the walk to the water, the wade in (owner, Dec 24 2026) ───────────────────────────────
from gus_v2 import sheet as v2   # noqa: E402  (his drawings read on their own grid, one cell a game pixel)

def painting_cells():
    """The marsh painting on the game grid: each 4x4 block's centre pixel (the painting is drawn on the 480x270 grid)."""
    return np.asarray(Image.open('backgrounds/ending_marsh.webp').convert('RGB'))[2::4, 2::4].astype(int)

def pipe_mouth():
    """The pipe's black mouth on the game grid (True inside), and for each row the column where a body leaves it: the
    mouth's right edge (a row above or below the mouth takes the nearest mouth row's)."""
    from scipy import ndimage
    p = painting_cells()
    lab, _ = ndimage.label(p.sum(2) < 60)
    mouth = lab == lab[146, 148]
    rows = np.nonzero(mouth.any(1))[0]
    right = {}
    for y in range(p.shape[0]):
        r = min(max(y, rows.min()), rows.max())
        right[y] = int(np.nonzero(mouth[r])[0].max())
    return mouth, right

def in_shadow(f):
    """A figure as it shows inside the pipe: nearly lost in the dark, the outline gone into the black."""
    out = f.copy()
    out[..., :3] = (f[..., :3].astype(float) * 0.16 + 4).astype(np.uint8)
    return out

def emerge_frames(walk0):
    """The crawl out, drawn in code from his own frames (no new picture), each cell EMERGE_BOX on the game grid: the
    bent kneel (his kneel sheet's third figure, head down, hands on his knees) edging out of the mouth a step at a time,
    head first, with a one-row bob; what is still inside shows in the pipe's black in shadow, and nothing of him shows
    on the pipe's iron behind the mouth's edge; then up on his knees on the bank, a crouch (the food-slot sheet's), and
    standing on his walk's first frame exactly where gus_marsh_walk starts. Returns the cells."""
    x0, y0, x1, y1 = EMERGE_BOX
    W, H = x1 - x0, y1 - y0
    mouth, right = pipe_mouth()
    kneel = v2(V2.format('kneel'), scale=KNEEL_SCALE)
    bent, upright = kneel[2], kneel[3]
    crouch = v2(V2.format('slot'), scale=SLOT_SCALE)[1]
    def cell_with(f, left, foot, clip=False):
        c = np.zeros((H, W, 4), np.uint8)
        top = foot - f.shape[0] + 1
        for yy in range(f.shape[0]):
            for xx in range(f.shape[1]):
                if not f[yy, xx, 3]:
                    continue
                gx, gy = left + xx, top + yy
                if not (x0 <= gx < x1 and y0 <= gy < y1):
                    continue
                px = f[yy, xx]
                if clip and gx <= right[gy]:
                    if not mouth[gy, gx]:
                        continue                      # behind the pipe's iron
                    px = in_shadow(f[yy:yy + 1, xx:xx + 1])[0, 0]
                c[gy - y0, gx - x0] = px
        return c
    cells = []
    for i, r in enumerate(BENT_RIGHT):
        cells.append(cell_with(bent, r - bent.shape[1] + 1, BENT_FOOT - (i % 2), clip=True))
    cx = WALK_FROM[0]
    cells.append(cell_with(upright, cx - upright.shape[1] // 2 + 4, WALK_FROM[1] - 1))
    cells.append(cell_with(crouch, cx - crouch.shape[1] // 2 + 2, WALK_FROM[1]))
    wl = cx - walk0.shape[1] // 2                     # the walk cell itself, its bottom centre on WALK_FROM
    cells.append(cell_with(walk0, wl, WALK_FROM[1]))
    return cells

# how long each frame of the crawl holds, in steps of EMERGE_FPS: a beat in the dark, five shuffles out, on his
# knees, the crouch, standing; parts/chow_hall.py plays it as the sprite's sequence (loop false: it holds the last)
EMERGE_FPS = 4
EMERGE_HOLDS = [4, 2, 2, 2, 3, 3, 2, 1]

def walk_right():
    """His walk to the right (sprites/gus_walk.png's first row, six frames, build_gus.py) as its own sheet."""
    s = np.asarray(Image.open('sprites/gus_walk.png').convert('RGBA'))
    fw, fh = s.shape[1] // 6, s.shape[0] // 3
    return [s[:fh, i * fw:(i + 1) * fw].copy() for i in range(6)], fw, fh

def wade_in(walk):
    """The wade in: his walk frames in turn, the water climbing from his ankles to his knees (each cut at the surface
    with the waterline's ripple and reflection), all on cells of the walk's height, so the sheet's anchor (its bottom
    centre) is the surface as it runs down to WADE_TO."""
    fh = walk[0].shape[0]
    deepest = fh - (fh - 126) - ABOVE - LINE - 1      # rows cut off at the knee: ABOVE rows of him over the surface
    out = []
    for k in range(WADE_FRAMES):
        keep = fh - int(round(deepest * k / (WADE_FRAMES - 1)))
        c = waterline([walk[k % 6][:keep].copy()])[0]
        pad = np.zeros((fh, c.shape[1], 4), np.uint8)
        pad[fh - keep:] = c
        out.append(pad)
    return out

# The king held up from behind (owner, Dec 24 2026: "his arm reaching up with the white king thing looks super weird";
# "have him facing away ... and hold up the king"). Three frames, all his own back-view drawings read at his height:
# arms down (the model sheet's back figure), his right fist at his head (the take sheet's raised fist) with the king in
# it, then the arm straight up (the take sheet's raised arm) with the open hand redrawn as a closed fist round the
# king's foot, the king standing in it against the sky. Cut at the knee like the wade.
KING = ["....kk....",
        "...kwwk...",
        "..kkwwkk..",
        "..kwwwsk..",
        "..kkwskk..",
        "...kwsk...",
        ".kkkkkkkk.",
        ".kwwwwwsk.",
        "..kwwwsk..",
        "..kkkkkk..",
        "..kwwwsk..",
        "..kwwwsk..",
        ".kwwwwwsk.",
        ".kwwwwwsk.",
        "kwwwwwwwsk",
        "kkkkkkkkkk"]                          # the white bread king: cross, crown, collar, body, base (10 x 16)
KING_FOOT = 4        # its bottom rows, hidden in his fist
KING_INK = {"k": (40, 34, 40), "w": (236, 228, 204), "s": (190, 176, 146)}
FIST = ["..kkkkkkk..",
        ".kHsHsHsHk.",
        "kssssssssdk",
        "kHssssssddk",
        "kssssssssdk",
        ".kssssssdk.",
        "..kssssdk.."]                            # the back of his closed right fist, knuckles up (11 x 7)
FIST_INK = {"k": (40, 34, 40), "H": (222, 166, 132), "s": (201, 140, 107), "d": (160, 108, 82)}   # the arm's own skin
# polish round 10 (the independent panel: on the front and three-quarter frames the white king stood straight on the
# forearm's end, no fist under it at 200%): the fist from the palm side, round the king's foot: the thumb across the
# top in the lit skin, a crease under it, and the four curled fingers split by dark creases, bulging a pixel or two
# past the forearm each side and narrowing to the wrist (12 x 7)
FIST_FRONT = ["..kkkkkkkk..",
              ".kHHHHHHHHk.",
              "kdddddddddsk",
              "kHHdHHdHHdHk",
              "kssdssdssdsk",
              "ksssssssssdk",
              ".kkssssssdk."]
FRONT = 3            # gus_king's frame facing us (his spoken lines; the mouth: build_gus_talk.py POSES)
HAND_ROWS = 17       # the open hand on the take sheet's raised arm: its top rows, cleared for the fist
WRIST_X = 58         # the wrist's middle column there

def draw(cell, pattern, ink, x0, y0):
    for y, row in enumerate(pattern):
        for x, ch in enumerate(row):
            if ch != "." and 0 <= y0 + y < cell.shape[0] and 0 <= x0 + x < cell.shape[1]:
                cell[y0 + y, x0 + x] = (*ink[ch], 255)

FRONT_EDGE = 15      # the front figure's torso edge on his near side (sprites/gus_idle.png's first frame)
THREE_Q_EDGE = 14    # the same on the model sheet's three-quarter figure
TAKE_EDGE = 14       # the mirrored raised-fist figure (take[1]): its shoulder's edge, the arm left of it
ARM_TOP = 40         # rows of the figure kept above the cut: the shoulder; the hanging arm below it is cleared
OUTLINE = (40, 30, 38, 255)
TURN_FRAMES = {"front": 3, "front_king": 4, "turn": 5, "turn_king": 6}   # parts/chow_hall.py frame_when


DELTOID = (2, 5, 8)  # polish round 8: the raised sleeve ended in a flat, squared edge standing off the body line;
                     # below it, rows stepping in this far from its left end round it into the shoulder


def deltoid(f, edge):
    """Round the raised arm's sleeve into the torso (in place): under the sleeve's flat bottom edge, a few rows of the
    torso's own shadow orange stepping in towards the body (DELTOID), outlined on the left; the sleeve's underside row
    a step darker too."""
    left = f[:, :edge - 1, 3] > 0
    yb = int(np.nonzero(left.any(1))[0].max())            # the sleeve's bottom row
    xl = int(np.nonzero(left[yb])[0].min())
    def body_x(y):
        xs = np.nonzero(f[y, xl:, 3])[0]
        return xl + int(xs[0]) if len(xs) else None
    bx = body_x(yb + len(DELTOID) + 3)
    if bx is None:
        return
    shade = f[yb + len(DELTOID) + 3, bx + 1].copy()       # the torso's shadow down its near edge
    for x in range(xl + 1, edge - 1):                     # the underside a step darker
        if f[yb, x, 3] and tuple(f[yb, x, :3]) != tuple(OUTLINE[:3]):
            f[yb, x, :3] = (f[yb, x, :3].astype(int) * 3 // 4).astype(np.uint8)
    for k, step in enumerate(DELTOID, 1):
        y = yb + k
        b = body_x(y)
        if b is None:
            break
        x_from = xl + step
        if x_from >= b:
            break
        f[y, x_from + 1:b] = shade
        f[y, x_from] = OUTLINE


SLEEVE = 8           # polish round 9: the raised arm came out of the shirt bare (a stub of sleeve under it, while his
                     # other shoulder wears a short sleeve to mid upper arm, about 8 rows): the sleeve carried this many
                     # rows up the arm, then a hem row; and an elbow crease where the arm bends


def sleeve(f, edge):
    """The raised arm's short sleeve (in place): over the arm's pixels left of `edge`, the sleeve's own orange carried
    SLEEVE rows up from its top row (each column's colour from that row, the outline kept), a darker hem row over it;
    then a one-pixel elbow crease, a step darker skin two pixels in from the arm's outer edge where it bends most."""
    reg = f[:, :edge - 1]
    rgb = reg[..., :3].astype(int)
    orange = (reg[..., 3] > 0) & (rgb[..., 0] - rgb[..., 1] > 70) & (rgb[..., 2] < 60)   # the jumpsuit, not skin in shadow
    rows = np.nonzero(orange.sum(1) >= 3)[0]
    if not len(rows):
        return
    top = int(rows.min())
    src = reg[top].copy()
    fill = src[orange[top]][len(src[orange[top]]) // 2]             # a middle sleeve pixel, for columns with none
    def outline(px):
        return int(px[:3].astype(int).sum()) < 200
    for y in range(top - SLEEVE - 1, top):
        xs = np.nonzero(reg[y, :, 3])[0]
        if not len(xs):
            continue
        for x in xs[1:-1] if len(xs) > 2 else []:
            if outline(reg[y, x]):
                continue
            c = src[x] if orange[top, x] else fill
            if y == top - SLEEVE - 1:                                  # the hem
                c = c.copy(); c[:3] = (c[:3].astype(int) * 3 // 5).astype(np.uint8)
            reg[y, x] = c
    # the elbow: the arm's outer edge furthest left above the sleeve
    above = range(max(0, top - SLEEVE - 16), top - SLEEVE - 1)
    lefts = [(int(np.nonzero(reg[y, :, 3])[0].min()), y) for y in above if reg[y, :, 3].any()]
    if lefts:
        xl, ye = min(lefts)
        for dy, dx in ((-1, 2), (0, 2), (1, 3)):
            px = reg[ye + dy, xl + dx]
            if px[3] and not outline(px):
                px[:3] = (px[:3].astype(int) * 3 // 4).astype(np.uint8)


def raise_near_arm(fig, edge, take):
    """A figure facing us (or three-quarter) with its near arm (his right, the viewer's left) raised, the fist at his
    head: everything left of `edge` below ARM_TOP cleared (the hanging forearm and hand) and outlined where it met the
    body, then the raised-fist arm of `take` (his back figure's right arm, mirrored to the near side) pasted on with its
    shoulder edge on `edge`. Returns (figure, the fist's top row, the fist's middle column)."""
    t = take[:, ::-1]
    arm = t[:ARM_TOP, :TAKE_EDGE]
    f = fig.copy()
    cut = f[ARM_TOP:, :edge, 3] > 0
    f[ARM_TOP:, :edge] = 0
    for y in range(ARM_TOP, f.shape[0]):
        if cut[y - ARM_TOP].any():
            xs = np.nonzero(f[y, :, 3])[0]
            if len(xs):
                f[y, xs[0]] = OUTLINE
    x0 = edge - TAKE_EDGE
    B.paste(f, arm, x0, 0)
    deltoid(f, edge)
    sleeve(f, edge)
    fy = int(np.nonzero(arm[..., 3].any(1))[0].min())
    fx = x0 + int(round(np.nonzero(arm[fy + 2, :, 3])[0].mean()))
    return f, fy, fx


# Polish round 12 (the panel: on the turn the king dropped a head lower, sitting on "a forearm stub" with no knuckles
# round its foot at 200%): the raised forearm is KING_RAISE rows longer on the front and three-quarter twins (its row
# under the fist repeated, as gus_reach_up stretches his), so the king stands at the top of his head, and the fist is
# FIST_GRIP: wider than the wrist, its outline dark round the king's base, the thumb across the top in the lit skin and
# four knuckles split by outline-dark creases, the back fist's inks (FIST_INK)
KING_RAISE = 8
FOREARM_BELOW_FIST = 12   # rows from the raised fist's top to the forearm row that is repeated
FIST_GRIP = ["..kkkkkkkkk..",
             ".kHHHHHHHHsk.",
             "kkdddddddddkk",
             "kHHkHHkHHkHsk",
             "kssksskssksdk",
             "ksssssssssddk",
             ".kssssssssdk.",
             "..kkssssddk.."]


def with_king(fig, edge, take):
    """raise_near_arm with the white king standing in the raised fist (drawn first, the fist closing over its foot),
    the forearm KING_RAISE rows longer, headroom added on top for the king; bottom rows unchanged, so it lines up with
    `fig`."""
    f, fy, fx = raise_near_arm(fig, edge, take)
    # the forearm stretched: the arm's columns (left of `edge`) above the cut move up KING_RAISE rows, the cut row repeated
    g = np.zeros((f.shape[0] + KING_RAISE, f.shape[1], 4), np.uint8)
    g[KING_RAISE:] = f
    cut = KING_RAISE + fy + FOREARM_BELOW_FIST
    arm = g[:cut + 1, :edge].copy()
    g[:cut + 1, :edge] = 0
    g[:cut + 1 - KING_RAISE, :edge] = arm[KING_RAISE:]
    g[cut + 1 - KING_RAISE:cut + 1, :edge] = arm[cut]
    f = g                                              # fy is now the fist's top row again in g's rows
    kh, kw = len(KING), len(KING[0])
    lifted = kh - KING_FOOT
    c = np.zeros((f.shape[0] + lifted, f.shape[1], 4), np.uint8)
    draw(c, KING, KING_INK, fx - kw // 2, fy + lifted - kh + KING_FOOT + 1)
    B.paste(c, f, 0, lifted)
    draw(c, FIST_GRIP, FIST_INK, fx - len(FIST_GRIP[0]) // 2, fy + lifted)
    return c


def king_frames():
    """Gus from behind in the water: arms down, the king at his head in his fist, the king held high; then facing us,
    arms down (FRONT, for his spoken lines). Returns the cells
    (all one size, his body's middle on the cell's middle column, the surface LINE + 1 rows above the bottom)."""
    model = v2(V2.format('model'))[4]
    take = v2(V2.format('take'))
    at_head, high = take[1], take[0].copy()
    kh, kw = len(KING), len(KING[0])
    # the open hand on the raised arm becomes a closed fist round the king's foot, the king drawn first so the fist
    # closes over its foot
    high[:HAND_ROWS] = 0
    lifted = kh - KING_FOOT                           # the king's rows over the fist: headroom on top of the sheet
    high = np.concatenate([np.zeros((lifted + 2, high.shape[1], 4), np.uint8), high])
    fist_top = HAND_ROWS + lifted + 2 - len(FIST) + 1
    draw(high, KING, KING_INK, WRIST_X - kw // 2, fist_top - kh + KING_FOOT)
    draw(high, FIST, FIST_INK, WRIST_X - len(FIST[0]) // 2, fist_top)
    # the king in his fist at his head (the take sheet's raised-fist frame): drawn first, the frame over it
    fy = int(np.nonzero(at_head[:, 50:, 3].any(1))[0].min())        # the fist's top row
    fx = 50 + int(round(np.nonzero(at_head[fy + 2, 50:, 3])[0].mean()))
    c = np.zeros((at_head.shape[0] + lifted, at_head.shape[1], 4), np.uint8)
    draw(c, KING, KING_INK, fx - kw // 2, fy + lifted - kh + KING_FOOT + 1)
    B.paste(c, at_head, 0, lifted)
    at_head = c
    # facing us for his spoken lines after the drone's (polish round 6: Ground Rule 27, the hero talks on screen; the
    # owner's back-turned close stays: the card and the drone line keep his back): his own standing frame facing us
    # (sprites/gus_idle.png, the first frame of the row facing down), cut at the knee like the rest
    idle = np.asarray(Image.open('sprites/gus_idle.png').convert('RGBA'))
    ifh = idle.shape[0] // 3
    front = idle[:ifh, :68]                           # frames 68 wide (build_gus.py)
    ys, xs = np.nonzero(front[..., 3])
    front = front[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
    # polish round 7: the king stays in his hand as he turns to us (the front frame had his arms down, so the king he
    # had just held up vanished, and he popped from back to front with no turn). The three-quarter figure of his model
    # sheet turns him each way (TURN_FRAMES), and the front and three-quarter frames each have a twin with his near arm
    # raised, the king in its fist at his head: take[1]'s raised arm, mirrored to his near side (raise_near_arm)
    three_q = v2(V2.format('model'))[2]
    figs = [model, at_head, high, front, *(with_king(f, e, take[1]) for f, e in ((front, FRONT_EDGE), (three_q, THREE_Q_EDGE))), three_q]
    figs = [figs[i] for i in (0, 1, 2, 3, 4, 6, 5)]   # frames: back, at head, high, front, front+king, 3/4, 3/4+king
    # line them up on his head (its left edge, the rows of his crown: a raised arm is beside it, so a raised twin is
    # lined up by the figure it was drawn from)
    def head_left(f):
        top = f.shape[0] - 126
        return int(np.nonzero((f[top:top + 10, :, 3] > 0).any(0))[0].min())
    lefts = [head_left(f) for f in (model, at_head, high, front)]
    lefts += [head_left(front) + figs[4].shape[1] - front.shape[1], head_left(three_q),
              head_left(three_q) + figs[6].shape[1] - three_q.shape[1]]
    L = max(lefts)
    Hh = max(f.shape[0] for f in figs)
    W = max(L - l + f.shape[1] for f, l in zip(figs, lefts))
    body = L + 10
    half = max(body, W - body) + 1
    cells = []
    for f, l in zip(figs, lefts):
        c = np.zeros((Hh, 2 * half, 4), np.uint8)
        B.paste(c, f, half - body + (L - l), Hh - f.shape[0])
        cells.append(c)
    keep = Hh - 126 + ABOVE + LINE + 1                # cut at the knee: ABOVE rows of him over the surface
    return waterline([c[:keep].copy() for c in cells])

def drone_frames():
    sheet = np.asarray(Image.open('sprites/source/drone.png').convert('RGBA'))
    fw = sheet.shape[1] // 2
    body = next(y for y in range(sheet.shape[0] - 1, -1, -1) if (sheet[y, :, 3] > 0).sum() > 0.5 * fw) + 1
    return [sheet[:body, i * fw:(i + 1) * fw] for i in range(2)], fw, body

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16


def drone_cone():
    """The drone's light, game px: a cone from under the drone at DRONE_DIP down to the water at CONE_BASE, flat
    translucent pixels in a two-level checker (pixel art: no soft gradient), thinned out by an ordered dither as it
    falls, so it fades into the water with no edge. It is drawn behind him (layer floor, parts/chow_hall.py): the light
    stands round his figure, never over his face (round 30, the independent panel's round 29: drawn in front, it was a
    grey checker veil over his face with a straight cut across his chest). Returns (rgba, bottom centre in 960x720 units)."""
    ax, ay = DRONE_DIP[0] / UX, DRONE_DIP[1] / UY
    bx, by, half = CONE_BASE
    top, H = int(round(ay)), int(round(by - ay))
    left = int(round(min(ax, bx) - half - 1))
    W = int(round(max(ax, bx) + half + 1)) - left + 1
    f = np.zeros((H, W, 4), np.uint8)
    for y in range(H):
        t = (y + 0.5) / H
        cx, hw = ax + (bx - ax) * t - left, 1.5 + (half - 1.5) * t
        density = 1.1 - t                                  # every pixel near the drone, none at the water
        for x in range(W):
            d = abs(x + 0.5 - cx)
            edge = 1.0 if d <= hw - 3 else max(0.0, (hw - d) / 3)   # its sides thin out too, over three pixels
            if d <= hw and BAYER[y % 4, x % 4] < density * edge:
                strong = (x + y) % 2 == 0
                f[y, x] = (*CONE_INK, int(round((92 if strong else 58) * (1.2 - 0.4 * t))))
    return f, ((left + W / 2) * UX, (top + H) * UY)


def graded(f):
    """A sprite as the game draws it in the marsh (its view's sprite_filter, CSS brightness, saturate, sepia, in order),
    for the win card: the card's drone and Gus match the game's (round 30: the card's drone was light grey, the game's
    near black)."""
    b, s, a = SPRITE_FILTER
    rgb = f[..., :3].astype(float) * b
    rgb = np.clip(rgb, 0, 255)
    sat = np.array([[0.213 + 0.787 * s, 0.715 - 0.715 * s, 0.072 - 0.072 * s],
                    [0.213 - 0.213 * s, 0.715 + 0.285 * s, 0.072 - 0.072 * s],
                    [0.213 - 0.213 * s, 0.715 - 0.715 * s, 0.072 + 0.928 * s]])
    rgb = np.clip(rgb @ sat.T, 0, 255)
    sep = (1 - a) * np.eye(3) + a * np.array([[0.393, 0.769, 0.189], [0.349, 0.686, 0.168], [0.272, 0.534, 0.131]])
    rgb = np.clip(rgb @ sep.T, 0, 255)
    out = f.copy()
    out[..., :3] = np.round(rgb).astype(np.uint8)
    return out


def blend(card, f, x0, y0):
    """Paste f's translucent pixels over card (alpha-blended), top-left at (x0, y0); the card's own size."""
    h, w = f.shape[:2]
    sub = card[y0:y0 + h, x0:x0 + w].astype(float)
    a = f[..., 3:4].astype(float) / 255
    sub[..., :3] = sub[..., :3] * (1 - a) + f[..., :3] * a
    card[y0:y0 + h, x0:x0 + w] = sub.astype(np.uint8)


def bottom_centre(cell_w, cell_h, at):
    """The 960x720 position (a sheet's anchor, its bottom centre) that puts a cell's bottom-centre pixel on game px `at`."""
    return (at[0] * UX + (cell_w % 2) * 0.5 * UX, at[1] * UY)


if __name__ == '__main__':
    # imported here: build_back_patch changes folder on import, and the generator imports this file's numbers
    from build_back_patch import stencil   # the stencilled number patch on his back
    walk, fw, fh = walk_right()
    Image.fromarray(np.concatenate(walk, axis=1), 'RGBA').save('sprites/gus_marsh_walk.png')
    emerge = emerge_frames(walk[0])
    EW, EH = emerge[0].shape[1], emerge[0].shape[0]
    Image.fromarray(np.concatenate(emerge, axis=1), 'RGBA').save('sprites/gus_emerge.png')
    seq = [i for i, n in enumerate(EMERGE_HOLDS) for _ in range(n)]
    ex = ((EMERGE_BOX[0] + EMERGE_BOX[2]) / 2 * UX, EMERGE_BOX[3] * UY)
    print(f'gus_emerge: frame {EW}x{EH}, {len(emerge)} columns, position ({ex[0]:.1f}, {ex[1]:.2f}), {EMERGE_FPS} fps,'
          f' sequence {seq} ({len(seq) / EMERGE_FPS:.2f} s)')
    wpos = lambda at: (at[0] * UX, at[1] * UY)
    print(f'gus_marsh_walk: frame {fw}x{fh}, 6 columns, from {wpos(WALK_FROM)} via {wpos(WALK_VIA)} to {wpos(SHORE)}')
    wade = wade_in(walk)
    # the number patch on his back stencilled as on every back-facing sheet (build_back_patch.py; polish round 2: the
    # wade and the raised king, and so the win card, still showed the flat brown box)
    for f in wade:
        stencil(f, 60)
    Image.fromarray(np.concatenate(wade, axis=1), 'RGBA').save('sprites/gus_wade_in.png')
    print(f'gus_wade_in: frame {fw}x{fh}, {len(wade)} columns, from {wpos(SHORE)} to {wpos(WADE_TO)}')
    king = king_frames()
    for f in king[:FRONT]:      # the number patch is on his back: not on the frame facing us
        stencil(f, 60)
    KW, KH = king[0].shape[1], king[0].shape[0]
    Image.fromarray(np.concatenate(king, axis=1), 'RGBA').save('sprites/gus_king.png')
    print(f'gus_king: frame {KW}x{KH}, {len(king)} columns, position {wpos(WADE_TO)}, scale 2.0')
    drones, dw, dh = drone_frames()
    Image.fromarray(np.concatenate(drones, axis=1), 'RGBA').save('sprites/marsh_drone.png')
    print(f'marsh_drone: frame {dw}x{dh}, 2 columns, position {DRONE_AT}, scale 2.0')
    cone, cone_at = drone_cone()
    Image.fromarray(cone, 'RGBA').save('sprites/marsh_drone_cone.png')
    print(f'marsh_drone_cone: frame {cone.shape[1]}x{cone.shape[0]}, position ({cone_at[0]:.1f}, {cone_at[1]:.1f}), scale 2.0')
    # the win card: the marsh (1920x1080, 4 screen px a game pixel at the game's 480x270) with both pasted in
    marsh = np.asarray(Image.open('backgrounds/ending_marsh.webp').convert('RGBA')).copy()
    def put(card, f, bx, by):   # bottom centre in 960x720 units -> 1920x1080 px, each sprite pixel 4x4
        big = np.repeat(np.repeat(f, 4, 0), 4, 1)
        x0 = int(round(bx * 2 - big.shape[1] / 2)); y0 = int(round(by * 1.5)) - big.shape[0]
        B.paste(card, big, x0, y0)
    # two cards (the panel's round 12): arms down for a player who left the king behind, the king held high (as the
    # ending leaves him) for one who carried it out; since Dec 24 2026 his back to us, as the ending stages him;
    # layered as the game draws them (round 30): the light behind him, then Gus and the drone graded as the marsh grades them
    for frame, name in ((king[0], 'ending_marsh_card'), (king[2], 'ending_marsh_card_king')):
        card = marsh.copy()
        big = np.repeat(np.repeat(cone, 4, 0), 4, 1)
        blend(card, big, int(round(cone_at[0] * 2 - big.shape[1] / 2)), int(round(cone_at[1] * 1.5)) - big.shape[0])
        put(card, graded(frame), *wpos(WADE_TO))
        put(card, graded(drones[0]), *DRONE_DIP)
        Image.fromarray(card[..., :3]).save(f'backgrounds/{name}.webp', lossless=True)
        print(f'wrote backgrounds/{name}.webp')
