#!/usr/bin/env python3
"""Gus getting into and out of his bunk: the in-between poses (the owner's Gemini edits) and their references.

The bunk moves are a declared sequence in build_scenario.py (BED_UP, BED_DOWN): lying, sitting on the edge, standing,
and between them the poses below. Each is ONE Gemini edit of the empty bunk crop of the raw day painting with Gus
painted in (the method gus_lie_back and gus_sit_edge were made with: an edit of the painting itself lines up with the
room by construction). The runbook that asks for them is scripts/runbooks/bed_poses.md (its declaration
bed_poses.json, rendered by tools/advkit/runbook.py).

    python3 scripts/build_bed_poses.py refs    # the runbook's pictures: the empty bunk crop and Gus at true size
                                               # lying, sitting and standing on it (scripts/runbooks/bed_poses/)
    python3 scripts/build_bed_poses.py         # every pose whose edit is in sprites/raw/: lined up on the painting
                                               # (SIFT, a scale per axis + shift only: no rotation, no resampling), read on the
                                               # room's own pixel grid at the cell centres, and only the cells that
                                               # changed (Gus) kept → sprites/<name>.png (one frame, scale 2.0), and
                                               # sprites/bed_poses.json (each pose's frame size and anchor), which the
                                               # generator reads: a pose that isn't there yet is skipped.
At night the view's sprite_filter tints them, as it does gus_lie_back and gus_sit_edge. Run from scenarios/isolation.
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

RAW = 'backgrounds/raw/cell_day_raw.webp'
CROP = (0, 280, 720, 768)        # the bunk crop of the raw painting (build_bunk_refs.py's), room enough to stand beside it
REFS = 'scripts/runbooks/bed_poses'
INDEX = 'sprites/bed_poses.json'

# The poses (BED_UP in build_scenario.py sets the order he gets up in; lying down plays them backwards). `raw`: the owner's edit; `keep`: where in
# raw-painting px Gus can be (x0, y0, x1, y1), so a re-toned wall or a second figure Gemini adds can't be taken for him.
POSES = [
    {"name": "gus_bunk_elbow", "raw": "sprites/raw/gus_bunk_elbow_raw.webp", "keep": (40, 330, 600, 700),
     "pose": "up on one elbow, head and shoulders off the pillow, legs still along the bunk"},
    {"name": "gus_bunk_swing", "raw": "sprites/raw/gus_bunk_swing_raw.webp", "keep": (40, 300, 600, 768),
     "pose": "sitting up, legs swinging off the edge, feet not yet on the floor"},
    {"name": "gus_bunk_push", "raw": "sprites/raw/gus_bunk_push_raw.webp", "keep": (60, 290, 620, 768),
     "pose": "leaning forward over his knees, pushing up off the mattress"},
    {"name": "gus_bunk_rise", "raw": "sprites/raw/gus_bunk_rise_raw.webp", "keep": (80, 280, 640, 768),
     "pose": "nearly standing, knees still bent, one hand leaving his knee"},
    # two more in-betweens for the two biggest jumps left (Dec 2026 review): elbow → legs over the edge, and pushing up
    # → nearly standing. Skipped until their edits land (runbook steps bunk_situp, bunk_lift).
    {"name": "gus_bunk_situp", "raw": "sprites/raw/gus_bunk_situp_raw.webp", "keep": (40, 300, 600, 700),
     "pose": "sitting up on the mattress, body upright and turning toward us, legs still along the bunk"},
    {"name": "gus_bunk_lift", "raw": "sprites/raw/gus_bunk_lift_raw.webp", "keep": (60, 280, 640, 768),
     "pose": "weight forward onto his feet, hips just lifting off the mattress, hands on his knees"},
]

# true-size references: where each existing pose stands, in 960x720 (bottom-centre anchors, as the game places them)
LIE = ('sprites/gus_lie_back.png', 113, 70, 0, (197, 570.7))     # frame 0, eyes open
SIT = ('sprites/gus_sit_edge.png', 68, 120, 0, (318, 661.3))
STAND = ('sprites/gus_idle.png', 80, 124, 0, (350, 660))          # row 0: facing us, where his feet were sitting (BED_SPOT)


def paste(panel, spr, anchor, grid):
    """Put a sprite (sprite px = game px) on a raw-crop panel, bottom-centre at a 960x720 anchor, at true size."""
    sx, sy, ox, oy = grid
    gx, gy = anchor[0] / 2, anchor[1] * 270 / 720
    w, h = spr.size
    big = spr.resize((round(w * sx), round(h * sy)), Image.NEAREST)
    panel.alpha_composite(big, (round(ox + (gx - w / 2) * sx) - CROP[0], round(oy + (gy - h) * sy) - CROP[1]))


def frame(spec):
    f, fw, fh, row, at = spec
    im = Image.open(f).convert('RGBA').crop((0, row * fh, fw, (row + 1) * fh))
    return im, at


def refs():
    os.makedirs(REFS, exist_ok=True)
    raw = Image.open(RAW).convert('RGBA')
    grid = grid_of(np.asarray(raw.convert('RGB')))
    crop = raw.crop(CROP)
    crop.convert('RGB').save(f'{REFS}/bunk_empty.png')
    have = json.load(open(INDEX)) if os.path.exists(INDEX) else {}
    specs = [('lying', LIE), ('sitting', SIT), ('standing', STAND)]
    specs += [(n.replace('gus_bunk_', ''), (v['file'], v['frame_width'], v['frame_height'], 0, tuple(v['anchor'])))
              for n, v in have.items()]
    panels = {}
    for name, spec in specs:
        p = crop.copy()
        im, at = frame(spec)
        paste(p, im, at, grid)
        panels[name] = p
        p.convert('RGB').save(f'{REFS}/gus_{name}.png')
    # how getting up plays now: every pose that exists, in BED_UP order, on the bunk (the right half of the crop)
    order = ['lying', 'elbow', 'situp', 'swing', 'sitting', 'push', 'lift', 'rise', 'standing']
    shown = [panels[n].crop((20, 110, 700, 488)) for n in order if n in panels]
    w, h = shown[0].size
    strip = Image.new('RGB', (w * len(shown), h))
    for i, p in enumerate(shown):
        strip.paste(p.convert('RGB'), (i * w, 0))
    strip.resize((strip.width // 2, strip.height // 2), Image.NEAREST).save(f'{REFS}/now_getting_up.png')
    # the model sheet: his idle front and side frames on pure blue, 4x, for his face, build and outfit
    idle = Image.open('sprites/gus_idle.png').convert('RGBA')
    sheet = Image.new('RGBA', (2 * 80 + 24, 124 + 16), (0, 0, 255, 255))
    for k, row in enumerate((0, 1)):
        sheet.alpha_composite(idle.crop((0, row * 124, 80, (row + 1) * 124)), (8 + k * 88, 8))
    sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).convert('RGB').save(f'{REFS}/gus_model_sheet.png')
    print('wrote', ', '.join(sorted(os.listdir(REFS))), 'in', REFS)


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
        raise SystemExit('  the edit does not line up with the painting: ask for the edit again (runbook step)')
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
    near[max(ys.min() - 16, 0):ys.max() + 2, max(xs.min() - 4, 0):xs.max() + 5] = True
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
    green = (g - np.maximum(r, b) > 6) | ((g - b > 25) & (g > r - 12))
    ys, xs = np.nonzero(m)
    low = np.zeros(m.shape, bool)
    low[int(ys.min() + 0.3 * (ys.max() - ys.min())):] = True
    grey = (np.abs(r - g) < 16) & (np.abs(g - b) < 16) & (lum > 70) & (lum < 215)
    m = m & ~green & ~(grey & low)
    # the biggest piece, and any piece over 3% of it: a foot the colour tests cut off at the ankle (gus_bunk_lift's
    # near foot, Dec 7 2026: sock and sandal on grey floor shadow) stays; specks and a re-toned bunk leg don't
    lab, k = ndimage.label(m)
    sizes = ndimage.sum(m, lab, range(1, k + 1))
    m = np.isin(lab, 1 + np.flatnonzero(sizes >= max(100, 0.03 * sizes.max())))
    m = m | (ndimage.binary_fill_holes(m) & ~green)
    ys, xs = np.nonzero(m)
    t, b_, l, r_ = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    spr = np.zeros((b_ - t, r_ - l, 4), np.uint8)
    spr[..., :3] = new[t:b_, l:r_]
    spr[..., 3] = m[t:b_, l:r_] * 255
    return spr, (round((l + r_) / 2 * 2, 1), round(b_ * 720 / 270, 1))


def extract(raw, edit, keep):
    """Gus from an edit of the painting: (sprite RGBA, anchor in 960x720)."""
    return cut(raw, line_up(raw, edit), keep)


def build(poses=POSES, out_dir='sprites', index=INDEX):
    raw = np.asarray(Image.open(RAW).convert('RGB'))
    found = {}
    for p in poses:
        if not os.path.exists(p['raw']):
            print(f'{p["name"]}: waiting for {p["raw"]} (runbook scripts/runbooks/bed_poses.md)')
            continue
        print(f'{p["name"]}: {p["raw"]}')
        spr, anchor = extract(raw, np.asarray(Image.open(p['raw']).convert('RGB')), p['keep'])
        out = os.path.join(out_dir, p['name'] + '.png')
        Image.fromarray(spr).save(out)
        h, w = spr.shape[:2]
        found[p['name']] = {"file": out, "frame_width": w, "frame_height": h, "anchor": list(anchor)}
        print(f'  wrote {out} {w}x{h}; anchor (bottom centre, 960x720): {anchor[0]}, {anchor[1]}')
    with open(index, 'w') as f:
        json.dump(found, f, indent=2)
        f.write('\n')
    print(f'wrote {index}: {len(found)} of {len(poses)} in-between poses')


if __name__ == '__main__':
    if sys.argv[1:] == ['refs']:
        refs()
    elif sys.argv[1:] == ['test']:
        # the extractor against a pose already in the game: the lying edit must give back gus_lie_back's frame 0
        import tempfile
        tmp = tempfile.mkdtemp(prefix='bed_poses_')
        build([{"name": "lie_check", "raw": "sprites/raw/gus_lie_bunk_raw.webp", "keep": (0, 380, 560, 768)}],
              tmp, os.path.join(tmp, 'index.json'))
        a = np.asarray(Image.open(os.path.join(tmp, 'lie_check.png')))
        ref = np.asarray(Image.open(LIE[0]))[:, :LIE[1]]
        print('lie check: got', a.shape[1::-1], 'game has', ref.shape[1::-1], 'in', tmp)
    else:
        build()
