#!/usr/bin/env python3
"""Gus getting into and out of his bunk: the in-between poses (the owner's Gemini edits) and their references.

The bunk moves are a declared sequence in build_adventure.py (BED_UP, BED_DOWN): lying, sitting on the edge, standing,
and between them the poses below. Each is ONE Gemini edit of the empty bunk crop of the raw day painting with Gus
painted in (the method gus_lie_back and gus_sit_edge were made with: an edit of the painting itself lines up with the
room by construction). The set is closed (Dec 7 2026): no pose is waiting on a picture.

    python3 scripts/build_bed_poses.py         # every pose whose edit is in sprites/raw/: lined up on the painting
                                               # (SIFT, a scale per axis + shift only: no rotation, no resampling), read on the
                                               # room's own pixel grid at the cell centres, and only the cells that
                                               # changed (Gus) kept → sprites/<name>.png (one frame, scale 2.0), and
                                               # sprites/bed_poses.json (each pose's frame size and anchor), which the
                                               # generator reads: a pose that isn't there yet is skipped.
                                               # It fails if any cell of his head's hair or outline is left off a cut.
    python3 scripts/build_bed_poses.py test    # the extractor against the lying edit (gus_lie_back's frame 0)
At night the view's sprite_filter tints them, as it does gus_lie_back and gus_sit_edge. Run from adventures/blackmarsh.
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.pixgrid import grid_of, sample
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gus_v2 import coarser  # noqa: E402

RAW = 'backgrounds/raw/cell_day_original.webp'   # the painting the pose edits were made on (the room was redrawn on Dec 19 2026, aligned to a fifth of a cell)
CROP = (0, 280, 720, 768)        # the bunk crop of the raw painting (build_bunk_refs.py's), room enough to stand beside it
INDEX = 'sprites/bed_poses.json'
# how far (cells: up, sideways) past the strong core (his jumpsuit and face) the cut looks for the rest of him. The
# top of his head is more than 16 cells above his face's strong cells when he stands nearly up, and the back of his
# hair more than 4 to the side when he leans: (16, 4) cut gus_bunk_rise's head flat and the other poses' hair off.
NEAR = (30, 12)
HEAD_PAD = 10         # cells round his face where head_back looks for the rest of his hair and outline
STRICT_HEAD = True    # build() fails on a head with hair or outline left off (`test` only reports it)
HOLE_MIN = 4          # cells: a gap in him this big that the edit left as the room is the room, opened again (room_through)
FACE_MAX = 20         # his face is at most this many cells tall (the skin it starts from can run on down his neck and arm)

# gus_lie_back's eyes, on the cut (game px; his head tilted back on the pillow): per eye the box of its white and
# pupil (x0, y0, x1, y1, inclusive), the skin cell beside it its lid takes, and the lash's cells along the tilt.
# build() draws the second frame: each box the lid's skin a shade darker, the lash dark across it.
LIE_EYES = [((109, 7, 111, 9), (107, 7), [(109, 8), (110, 8), (111, 9)]),
            ((105, 2, 107, 3), (104, 3), [(105, 3), (106, 3), (107, 3)])]   # the far eye, up by his crown
LASH = (52, 34, 30, 255)

# The poses, Gus's second drawing (Dec 22 2026, the owner: 20% bigger). Each is ONE Gemini edit of the bunk crop of the
# raw day painting (CROP), the first two with the new Gus standing beside the bunk at his true size
# (sprites/raw/ref_gus_v2_bunk.png), the rest edits of those (same place, same size), so getting up reads from lying to
# his full height (146 game px as drawn; each cut is read again SHRINK cells a game pixel, gus_v2.coarser, so he is
# his standing HEIGHT, 126, on the bunk too, Dec 23 2026): lie (along the bunk) → elbow → swing (sat up, legs over the edge) → sit (on the edge) → push
# (leaning forward, hips lifting) → rise (nearly up), then he stands at BED_SPOT. `raw`: the edit; `keep`: where in
# raw-painting px Gus can be (x0, y0, x1, y1). gus_lie_back gets a second frame with his eyes shut, drawn by code
# (`eyes`: the eye cells on the cut, game px). The owner's first set (Dec 5-7 2026) is kept in sprites/raw/source/v1/.
POSES = [
    {"name": "gus_lie_back", "raw": "sprites/raw/gus_v2_bunk_lie_raw.png", "keep": (40, 330, 640, 700),
     "pose": "on his back along the bunk, head on the pillow, hands on his stomach", "eyes": LIE_EYES, "fix": "head"},
    {"name": "gus_bunk_elbow", "raw": "sprites/raw/gus_v2_bunk_elbow_raw.png", "keep": (40, 300, 640, 700),
     "pose": "up on one elbow, head and shoulders off the pillow, legs still along the bunk", "fix": "head"},
    {"name": "gus_bunk_swing", "raw": "sprites/raw/gus_v2_bunk_swing_raw.png", "keep": (40, 300, 640, 768),
     "pose": "sat up, legs swinging over the edge, feet not yet on the floor", "fix": "seat"},
    {"name": "gus_sit_edge", "raw": "sprites/raw/gus_v2_bunk_sit_raw.png", "keep": (60, 290, 640, 768),
     "pose": "sitting on the bunk's edge, facing us, feet on the floor"},
    {"name": "gus_bunk_push", "raw": "sprites/raw/gus_v2_bunk_push_raw.png", "keep": (60, 290, 640, 768),
     "pose": "leaning forward over his knees, pushing up off the mattress"},
    {"name": "gus_bunk_rise", "raw": "sprites/raw/gus_v2_bunk_rise_raw.png", "keep": (80, 280, 640, 768),
     "pose": "nearly standing, knees still bent"},
    # polish round 6 (the knock on the wall he shares with D-13 landed on the back wall under the window, an open palm
    # going up): lying, his far arm raised and his fist on the left wall just above the mattress (an edit of the lying
    # picture, first try); parts/cell.py WALL_KNOCK plays it from the bunk
    {"name": "gus_bunk_knock", "raw": "sprites/raw/gus_v2_bunk_knock_raw.png", "keep": (40, 120, 640, 700),
     "pose": "on his back along the bunk, his far fist knocking on the left wall above the mattress", "fix": "head",
     "wall": (0, 0, 0.55, 0.55)},
]

LIE = ('sprites/gus_lie_back.png', 113, 70)      # the lying pose's frame 0 (eyes open), for `test`


def fit(ref, pic):
    """Scale per axis + shift that puts `pic` onto `ref` (SIFT matches, RANSAC, then least squares on the inliers).
    Each axis gets its own scale: Gemini sometimes hands an edit back stretched a few percent wider than tall (three
    of the four bunk poses, Dec 5 2026), and one scale for both left a 5-6 px error. No rotation, no shear."""
    g1, g2 = (cv2.cvtColor(np.ascontiguousarray(x), cv2.COLOR_RGB2GRAY) for x in (ref, pic))
    sift = cv2.SIFT_create(6000)
    k1, d1 = sift.detectAndCompute(g1, None)
    k2, d2 = sift.detectAndCompute(g2, None)
    good = [a for a, b in cv2.BFMatcher().knnMatch(d2, d1, k=2) if a.distance < 0.75 * b.distance]
    src = np.float32([k2[m.queryIdx].pt for m in good])
    dst = np.float32([k1[m.trainIdx].pt for m in good])
    _, inl = cv2.estimateAffine2D(src, dst, ransacReprojThreshold=2)
    s_, d_ = src[inl.ravel() == 1], dst[inl.ravel() == 1]
    sx, tx = np.polyfit(s_[:, 0], d_[:, 0], 1)
    sy, ty = np.polyfit(s_[:, 1], d_[:, 1], 1)
    err = float(np.median(np.hypot(sx * s_[:, 0] + tx - d_[:, 0], sy * s_[:, 1] + ty - d_[:, 1])))
    return sx, sy, tx, ty, err, len(s_)


def near_diff(room, new):
    """The smallest difference between each new cell and the room cells around it (3x3). A scenery edge the edit moved
    by one cell is not a change; Gus is (nothing next to him in the room is orange, skin or his outline)."""
    H, W = room.shape[:2]
    pad = np.pad(room, ((1, 1), (1, 1), (0, 0)), mode='edge')
    return np.min([np.abs(new - pad[dy:dy + H, dx:dx + W]).sum(2) for dy in (0, 1, 2) for dx in (0, 1, 2)], axis=0)


def line_up(raw, edit):
    """The edit lined up on the raw painting (nearest neighbour, outside the edit stays the painting)."""
    s, s_y, tx, ty, err, n = fit(raw, edit)
    print(f'  edit → painting: scale {s:.4f} x {s_y:.4f}, shift ({tx:.1f}, {ty:.1f}), median error {err:.2f} px over {n} matches')
    if err >= 3:
        raise SystemExit('  the edit does not line up with the painting')
    H, W = raw.shape[:2]
    warped = cv2.warpAffine(np.ascontiguousarray(edit), np.float32([[s, 0, tx], [0, s_y, ty]]), (W, H),
                            flags=cv2.INTER_NEAREST, borderValue=(255, 0, 255))
    covered = (warped != [255, 0, 255]).any(2)
    full = raw.copy()
    full[covered] = warped[covered]
    return full


def cut(raw, full, keep):
    """Gus from the painting with him painted in (`full`, lined up on `raw`): (sprite RGBA, anchor in 960x720). Both are
    read on the room's grid, and the cells that changed inside `keep` (raw px x0, y0, x1, y1) are his:
      1. a strong core (jumpsuit and skin against grey steel and green wall), the biggest piece;
      2. grown out to the end over cells that changed clearly (geodesic: his grey hair and the top of his head are
         far from the core; a fixed number of growth steps stopped there and cut a V out of his head, Dec 2026);
      3. his dark outline added, holes filled, one-cell whiskers along re-toned edges opened off, but the outline cells
         the opening shaved off his own edge put back (the top of his head is only two cells of hair and outline);
      4. never green (Gus has none: it is the wall, or the floor's light between his legs or under his feet), and mid
         grey only in his top third (hair and stubble; lower down it is the bunk, the mattress or a painted shadow); then the biggest piece and any piece over 3%
         of it (a foot those tests cut off at the ankle)."""
    sx, sy, ox, oy = grid_of(raw)
    room = sample(raw, sx, sy, ox, oy).astype(int)
    new = sample(full, sx, sy, ox, oy).astype(int)
    diff = np.abs(room - new).sum(2)
    nd = near_diff(room, new)
    box = np.zeros(diff.shape, bool)
    kx0, ky0, kx1, ky1 = keep
    box[max(int((ky0 - oy) / sy), 0):int((ky1 - oy) / sy), max(int((kx0 - ox) / sx), 0):int((kx1 - ox) / sx)] = True
    core = box & (diff > 160)
    core = ndimage.binary_opening(ndimage.binary_closing(core, iterations=1), iterations=1)
    lab, k = ndimage.label(core)
    if not k:
        raise SystemExit('  no figure found in the edit')
    big = 1 + int(np.argmax(ndimage.sum(core, lab, range(1, k + 1))))
    m = ndimage.binary_fill_holes(ndimage.binary_closing(lab == big, iterations=2))
    ys, xs = np.nonzero(m)
    near = np.zeros(diff.shape, bool)
    near[max(ys.min() - NEAR[0], 0):ys.max() + 2, max(xs.min() - NEAR[1], 0):xs.max() + NEAR[1] + 1] = True
    changed = box & near & (diff > 55) & (nd > 45)
    m = ndimage.binary_fill_holes(ndimage.binary_propagation(m, mask=m | changed))
    lum = new.mean(2)
    outline = box & near & (lum < 75) & (diff > 40) & (nd > 30)
    for _ in range(4):                      # his dark outline
        m = m | (ndimage.binary_dilation(m) & outline)
    m = ndimage.binary_fill_holes(ndimage.binary_closing(m, iterations=2))
    before = m
    m = ndimage.binary_opening(m, iterations=1)   # no one-cell lines along re-toned edges...
    m = m | (ndimage.binary_dilation(m) & before & (changed | outline))   # ...but his own edge back
    r, g, b = new[..., 0], new[..., 1], new[..., 2]
    # green: the wall, or the floor's light. Not his near-black outline, which Gemini tints a little toward the wall
    # (21,29,22): counting that as green shaved the outline off the top and back of his head (Dec 7 2026)
    green = ((g - np.maximum(r, b) > 6) | ((g - b > 25) & (g > r - 12))) & (lum > 60)
    ys, xs = np.nonzero(m)
    low = np.zeros(m.shape, bool)
    low[int(ys.min() + 0.3 * (ys.max() - ys.min())):] = True
    grey = (np.abs(r - g) < 16) & (np.abs(g - b) < 16) & (lum > 70) & (lum < 215)
    m = m & ~green & ~(grey & low)
    m, head = head_back(m, new, room, diff, box, green, low)
    # the biggest piece, and any piece over 3% of it: a foot the colour tests cut off at the ankle (gus_bunk_lift's
    # near foot, Dec 7 2026: sock and sandal on grey floor shadow) stays; specks and a re-toned bunk leg don't
    lab, k = ndimage.label(m)
    sizes = ndimage.sum(m, lab, range(1, k + 1))
    m = np.isin(lab, 1 + np.flatnonzero(sizes >= max(100, 0.03 * sizes.max())))
    m = m | (ndimage.binary_fill_holes(m) & ~green)
    # specks along his edge away from his head: cells of re-toned mattress, bunk or wall that hardly changed (the
    # painting is the same there, so they add nothing by day, and at night the sprite filter tints them into grey
    # flecks beside him). Peeled off the edge a few times; his outline, skin and jumpsuit stay.
    for _ in range(3):
        edge = m & ~ndimage.binary_erosion(m) & ~head & (diff < 45) & ~(lum < 60)
        if not edge.any():
            break
        m = m & ~edge
    lab, k = ndimage.label(m)     # what the peeling cut loose: specks go, a foot (over 3% of him) stays
    sizes = ndimage.sum(m, lab, range(1, k + 1))
    m = np.isin(lab, 1 + np.flatnonzero(sizes >= max(100, 0.03 * sizes.max())))
    # the room seen through him: a filled hole (between an arm and his side, under a bent elbow) whose cells the edit
    # left as they were is the bunk, the blanket or its shadow, not Gus. In the redrawn room those cells are other
    # paint, so they showed as a dark or grey slab between his arms (the owner, Dec 24 2026): opened again, round his
    # head excepted (an eye's white can match the wall's light).
    m = m & ~room_through(m, (diff < 30) & ~head)
    # and the bunk's rails and slats left sticking out of him as one-cell spurs (gus_bunk_rise's, gus_bunk_swing's):
    # what an opening takes off the cut, where the edit left the room as it was, away from his head
    m = m & ~(m & ~ndimage.binary_opening(m) & (diff < 30) & ~head)
    lab, k = ndimage.label(m)     # specks the spurs leave: gone, as above
    sizes = ndimage.sum(m, lab, range(1, k + 1))
    m = np.isin(lab, 1 + np.flatnonzero(sizes >= max(100, 0.03 * sizes.max())))
    # the check that catches a shaved head: one more step of head_back must find nothing of his hair or outline left
    more, head = head_back(m, new, room, diff, box, green, low, steps=1)
    left = int((more & head & ~m).sum())
    if left:
        msg = f'  {left} cells of his head (hair or outline) are left off the cut'
        if STRICT_HEAD:
            raise SystemExit(msg)
        print(msg)
    ys, xs = np.nonzero(m)
    t, b_, l, r_ = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    spr = np.zeros((b_ - t, r_ - l, 4), np.uint8)
    spr[..., :3] = new[t:b_, l:r_]
    spr[..., 3] = m[t:b_, l:r_] * 255
    return spr, (round((l + r_) / 2 * 2, 1), round(b_ * 720 / 270, 1))


def room_through(m, unchanged, min_px=None):
    """The cells of the cut `m` that are the room seen through a gap in him: pieces of `unchanged` cells (8-connected)
    that the rest of him closes round, `min_px` (HOLE_MIN) cells or more. Unchanged cells on his outer edge are left
    to the peeling above (his outline over a dark shadow is unchanged too)."""
    min_px = HOLE_MIN if min_px is None else min_px
    cand = m & unchanged
    fig = m & ~cand
    inside = ndimage.binary_fill_holes(fig) & cand
    lab, k = ndimage.label(inside, structure=np.ones((3, 3), bool))
    if not k:
        return np.zeros(m.shape, bool)
    sizes = ndimage.sum(inside, lab, range(1, k + 1))
    return np.isin(lab, 1 + np.flatnonzero(sizes >= min_px))


def head_back(m, new, room, diff, box, green, low, steps=6):
    """His whole head: the cells of hair and outline the cut left off it, put back. Grey hair against a grey-green
    wall changes the painting less than his jumpsuit does, and his one-cell outline is thin enough for an opening to
    take, so the top and back of his head came out shaved or flat (Dec 7 2026, the owner: "his head missing").
    Outward from the figure, round his face only (lower down and beside him it is the bunk, the mattress and their
    shadows), up to `steps`
    cells, take any cell that changed and is his: near-black outline, neutral grey hair, or skin; never green. A cell
    changed when it differs from the room (diff > 25) or went from the wall's green to neutral grey: his dark grey hair
    is as bright as the wall behind it, (71,74,68) on (63,83,62), and only its hue tells them apart (gus_bunk_elbow's
    crown). Then holes are filled and the outline closed round what was added."""
    r, g, b = new[..., 0], new[..., 1], new[..., 2]
    lum = new.mean(2)
    outline = (lum < 70) & (g - np.maximum(r, b) < 12)    # his near-black line; the wall's shadow is a darker green
    hair = (np.abs(r - g) < 20) & (np.abs(g - b) < 20) & (g - np.maximum(r, b) < 8) & (lum < 200)   # neutral grey
    skin = (r > g + 15) & (g > b) & (r > 110)
    was_green = room[..., 1] - np.maximum(room[..., 0], room[..., 2]) > 10
    went_grey = was_green & (g - np.maximum(r, b) < 6)
    # only round his head: his face (the highest piece of skin, at least 15 cells: his forehead) and HEAD_PAD cells about it;
    # the shoulders' edge is the mattress's grey, which this must not take
    face = m & skin & ~low
    lab, k = ndimage.label(face)
    if not k:
        return m, np.zeros(m.shape, bool)
    sizes = ndimage.sum(face, lab, range(1, k + 1))
    tops = [np.nonzero(lab == i)[0].min() if sizes[i - 1] >= 15 else 10 ** 6 for i in range(1, k + 1)]
    ys, xs = np.nonzero(lab == 1 + int(np.argmin(tops)))
    head = np.zeros(m.shape, bool)
    head[max(ys.min() - HEAD_PAD, 0):min(ys.max() + 1, ys.min() + FACE_MAX), max(xs.min() - HEAD_PAD, 0):xs.max() + HEAD_PAD + 1] = True
    head &= ~low
    his = box & head & ~green & ((diff > 25) | went_grey) & (outline | hair | skin)
    for _ in range(steps):
        add = ndimage.binary_dilation(m) & his & ~m
        if not add.any():
            break
        m = m | add
    m = m | (ndimage.binary_dilation(m) & box & head & outline & (diff > 25))   # the outline round the hair added
    return m | (ndimage.binary_fill_holes(m) & ~green), head


def extract(raw, edit, keep):
    """Gus from an edit of the painting: (sprite RGBA, anchor in 960x720)."""
    return cut(raw, line_up(raw, edit), keep)


def drop_wall(f, box):
    """The cells in `box` (fractions of the cut: x0, y0, x1, y1) that are the wall, not him: grey or green (no red
    lead, not dark, not white), then the dark cells left touching none of him (the wall's own crack lines)."""
    f = f.copy()
    h, w = f.shape[:2]
    x0, y0, x1, y1 = int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)
    rgb = f[..., :3].astype(int)
    al = f[..., 3] > 0
    inside = np.zeros(al.shape, bool)
    inside[y0:y1, x0:x1] = True
    s = rgb.sum(-1)
    wall = inside & al & (rgb[..., 0] <= rgb[..., 1] + 6) & (s > 150) & (s < 560)
    f[wall, 3] = 0
    for _ in range(3):
        al = f[..., 3] > 0
        body = al & (f[..., :3].astype(int).sum(-1) > 150)
        near = np.zeros_like(body)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            near |= np.roll(np.roll(body, dy, 0), dx, 1)
        f[inside & al & ~body & ~near, 3] = 0
    return f


def build(poses=POSES, out_dir='sprites', index=INDEX):
    raw = np.asarray(Image.open(RAW).convert('RGB'))
    found = {}
    for p in poses:
        if not os.path.exists(p['raw']):
            print(f'{p["name"]}: no edit at {p["raw"]}, skipped')
            continue
        print(f'{p["name"]}: {p["raw"]}')
        spr, anchor = extract(raw, np.asarray(Image.open(p['raw']).convert('RGB')), p['keep'])
        out = os.path.join(out_dir, p['name'] + '.png')
        h, w = spr.shape[:2]
        sheet = spr
        if p.get('eyes'):            # a second frame, his eyes shut
            shut = spr.copy()
            for (x0, y0, x1, y1), (sx, sy), lash in p['eyes']:
                lid = spr[sy, sx].copy()
                lid[:3] = (lid[:3].astype(int) * 0.9).astype(np.uint8)
                shut[y0:y1 + 1, x0:x1 + 1] = lid
                for x, y in lash:
                    shut[y, x] = LASH
            frames = [spr, shut]
        else:
            frames = [spr]
        # his size (gus_v2.HEIGHT): the cut read again SHRINK cells a game pixel, one cell kept in place: his head on
        # the pillow lying, his seat on the mattress as he swings his legs over, his feet on the floor sitting and up
        h, w = spr.shape[:2]
        fix = {"head": (w - 8, h - 1), "seat": (w // 2, int(h * 0.6))}.get(p.get('fix'), (w // 2, h - 1))
        l, t = anchor[0] / 2 - w / 2, anchor[1] * 270 / 720 - h
        frames, (fx, fy) = coarser(frames, fix)
        spr = frames[0]
        h, w = spr.shape[:2]
        L, T = l + fix[0] - fx, t + fix[1] - fy
        anchor = (round((L + w / 2) * 2, 1), round((T + h) * 720 / 270, 1))
        if p.get('wall'):           # the old painting's wall the raised arm uncovered, cut as if it were him
            frames = [drop_wall(f, p['wall']) for f in frames]
        sheet = np.concatenate(frames, axis=1)
        Image.fromarray(sheet).save(out)
        found[p['name']] = {"file": out, "frame_width": w, "frame_height": h, "anchor": list(anchor),
                            "columns": 2 if p.get('eyes') else 1}
        print(f'  wrote {out} {w}x{h}; anchor (bottom centre, 960x720): {anchor[0]}, {anchor[1]}')
    with open(index, 'w') as f:
        json.dump(found, f, indent=2)
        f.write('\n')
    print(f'wrote {index}: {len(found)} of {len(poses)} in-between poses')


if __name__ == '__main__':
    if sys.argv[1:] == ['test']:
        STRICT_HEAD = False
        # the extractor against a pose already in the game: the lying edit must give back gus_lie_back's frame 0
        import tempfile
        tmp = tempfile.mkdtemp(prefix='bed_poses_')
        build([{"name": "lie_check", "raw": "sprites/raw/gus_v2_bunk_lie_raw.png", "keep": (40, 330, 640, 700)}],
              tmp, os.path.join(tmp, 'index.json'))
        a = np.asarray(Image.open(os.path.join(tmp, 'lie_check.png')))
        ref = np.asarray(Image.open(LIE[0]))[:, :LIE[1]]
        print('lie check: got', a.shape[1::-1], 'game has', ref.shape[1::-1], 'in', tmp)
    else:
        build()
