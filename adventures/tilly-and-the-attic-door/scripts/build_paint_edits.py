"""Merge the owner's Gemini edits (backgrounds/edit_raw/) into the original attic painting, taking ONLY the edited areas:
  backgrounds/attic.webp     the original with Pepper's yo-yo, the magnet and the key's glint painted out, and the
                             lock panel's second yellow and blue recoloured pink and teal (the room)
  sprites/yoyo_on_horse.png  the yo-yo and its string, cut from the original: shown until Tilly takes it
  sprites/door_swing.png     the round door half open, then open (its leaf hung from the ring's left edge), from the
                             door edit: played once when the code is in (the open frame alone: sprites/raw/door_open.png)
  sprites/magnet_on_shelf.png, key_glint.png   cut from the original: shown until she takes them
  sprites/chest_open.png, pepper_gone.png      from the chest and Pepper edits: the open chest; Pepper gone (the ride)
Gemini re-renders the whole picture, so each edit is first lined up with the original on its unchanged parts and only
the edited box is used, with a feathered edge: tools/advkit/sprites.py merge_edit(align=True, feather=...), and
state_sprite() cuts what changed as a trimmed sprite. The original stays in backgrounds/source/attic_original.webp.
Run from the adventure folder: python3 scripts/build_paint_edits.py (needs OpenCV)."""
import os, sys
import cv2, numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.sprites import load_rgb, align_edit, merge_edit, state_sprite
from advkit.edits import recolour_dot, match_sharpness

orig = load_rgb('backgrounds/source/attic_original.webp').astype(np.uint8); H, W = orig.shape[:2]
def box(r): x0, y0, x1, y1 = r; return int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H)
def sprite(src, base, r, out, thresh=18):
    """What src shows inside r that base doesn't, saved as a trimmed RGBA sprite (its box is printed)."""
    rgba, b = state_sprite(src, base, box(r), threshold=thresh)
    Image.fromarray(rgba, 'RGBA').save(out)
    print(out, 'box', b, 'size', rgba.shape[1], 'x', rgba.shape[0])
    return rgba, b

# every edit is lined up with the ORIGINAL painting (its unchanged parts), then merged box by box into the room so far
def edit(name, r): return align_edit(orig, f'backgrounds/edit_raw/{name}.webp', keep_out=box(r))

YOYO = (0.565, 0.455, 0.605, 0.625)       # x0 y0 x1 y1 as fractions: the yo-yo and its string
DOOR = (0.322, 0.365, 0.552, 0.665)       # the doorway and the open leaf (which covers the keypad)
bg = merge_edit(orig, edit('attic_no_yoyo', YOYO), box(YOYO), feather=6)
sprite(orig, bg, YOYO, 'sprites/yoyo_on_horse.png')
# round 13: the open door and the open chest came back softer than the painting (Gemini's own softness: the edits are
# the painting's size, so lining them up barely resamples them); each is sharpened to the painting around it first
# (advkit.edits.match_sharpness), so the state sprite doesn't read as a pasted patch
def crisp(name, r):
    e, amount = match_sharpness(edit(name, r), orig, box(r))
    print(name, 'sharpened to the painting around it: unsharp', amount)
    return e
door = merge_edit(bg, crisp('attic_door_open', DOOR), box(DOOR), feather=8)
door_rgba, door_box = sprite(door, bg, DOOR, 'sprites/raw/door_open.png', thresh=14)

# ── Pass 2 (Dec 2026): the magnet and the key's sparkle painted out of the room, the chest open, Pepper gone ──
MAGNET = (0.200, 0.300, 0.250, 0.385)     # the magnet on the shelf
GLINT = (0.385, 0.862, 0.420, 0.930)      # the key glinting in the floor crack
CHEST = (0.045, 0.405, 0.270, 0.665)      # the chest's lid and the wall above it
PEPPER = (0.530, 0.370, 0.785, 0.760)     # Pepper and her rockers
mg = edit('attic_no_magnet_glint', MAGNET)   # one edit paints out both (lined up away from the magnet)
bg2 = merge_edit(merge_edit(bg, mg, box(MAGNET), feather=4), mg, box(GLINT), feather=4)
# the lock panel beside the door (round 12 re-review): it was painted with two yellows and two blues, so the keypad
# had twins. One button per colour now: the right-hand yellow is pink and the bottom-left blue teal, the same on the
# wall and on the keypad (build_adventure.py color_lock). Only the two dots change (advkit.edits.recolour_dot).
PANEL_DOTS = [((712, 382), (20, 34), 234, 0.8, 1.0),     # second row, right: yellow -> pink
              ((689, 426), (125, 180), 124, 1.0, 0.95)]  # fourth row, left: blue -> teal
for at, hues, hue, sat, val in PANEL_DOTS:
    bg2, found = recolour_dot(bg2, at, hues, hue, sat=sat, val=val)
    print('panel dot', at, '-> hue', hue, 'found at', found)
cv2.imwrite('backgrounds/attic.webp', cv2.cvtColor(bg2, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_WEBP_QUALITY, 96])
sprite(bg, bg2, MAGNET, 'sprites/magnet_on_shelf.png')           # shown until Tilly takes the magnet
sprite(bg, bg2, GLINT, 'sprites/key_glint.png', thresh=12)       # shown until the key is fished out
ch = merge_edit(bg2, crisp('attic_chest_open', CHEST), box(CHEST), feather=6)
sprite(ch, bg2, CHEST, 'sprites/chest_open.png', thresh=14)      # shown once the chest is unlocked
pp = merge_edit(bg2, edit('attic_no_pepper', PEPPER), box(PEPPER), feather=6)
sprite(pp, bg2, PEPPER, 'sprites/pepper_gone.png', thresh=14)    # covers the painted Pepper while Tilly rides her

# ── Round 21 (Dec 17 2026): the door swings on the side away from its knob, through a half-open frame ──
# The painted door's knob is on the right edge of the disc, but the edit hung the open leaf from the ring's right
# edge, so it opened on its own knob side (and the leaf covered the lock panel). The open door is mirrored about the
# doorway's centre (the ring and the staircase are round, so they mirror cleanly): the leaf now hangs from the ring's
# LEFT edge over the plain wall, and the panel of buttons stays in sight. The half-open frame between shut and open is
# made from the room's own closed disc, squeezed toward the hinge (seen at about 60 degrees) and shaded, laid over
# the open doorway: sprites/door_swing.png is [half open, open], played once when the code goes in.
OPEN_CX, OPEN_CY, OPEN_RX, OPEN_RY = 106, 103, 86, 77     # the doorway in the unmirrored door_open.png (build_door_rim.py, retired Dec 22 2026)
x0, y0 = door_box[0], door_box[1]
Hh, Ww = door_rgba.shape[:2]
mir = door_rgba[:, ::-1].copy()
mx0 = 2 * (x0 + OPEN_CX) - (x0 + Ww - 1)                  # the mirrored sprite's left edge in the painting
Image.fromarray(mir, 'RGBA').save('sprites/raw/door_open.png')
print('sprites/raw/door_open.png mirrored: left edge', mx0, 'top', y0, '(bottom centre x in 960 units:',
      round((mx0 + Ww / 2) * 960 / W, 1), ')')
cx, cy = Ww - 1 - OPEN_CX, OPEN_CY                        # the doorway's centre in mirrored pixels
room = bg2[y0:y0 + Hh, mx0:mx0 + Ww].astype(np.float32)
# the open doorway (the stairs) inside the room's own brass ring: only the opening is taken from the open door
yy, xx = np.mgrid[0:Hh, 0:Ww]
opening = (((xx - cx) / (OPEN_RX + 3)) ** 2 + ((yy - cy) / (OPEN_RY + 3)) ** 2) < 1
a = (mir[..., 3:4].astype(np.float32) / 255) * opening[..., None]
half = room * (1 - a) + mir[..., :3].astype(np.float32) * a
# the closed disc from the room, squeezed toward the hinge (its left edge) and shaded as it turns from the light
SQ = 0.5
hinge = cx - OPEN_RX
src_x = hinge + (xx - hinge) / SQ                          # where each squeezed pixel comes from on the flat disc
grow = 1 + 0.06 * np.clip((xx - hinge) / (2 * OPEN_RX * SQ), 0, 1)   # the free edge, nearer us, a little taller
src_y = cy + (yy - cy) / grow
RX, RY = OPEN_RX - 4, OPEN_RY - 4                          # inside the ink line between the disc and the ring
inleaf = (((src_x - cx) / RX) ** 2 + ((src_y - cy) / RY) ** 2) < 1
leaf = cv2.remap(room, src_x.astype(np.float32), src_y.astype(np.float32), cv2.INTER_LINEAR) * 0.86
# the plank edge toward us: a band right of the face, the wood's own colour in shade
face_right = np.zeros((Hh, Ww), bool)
for k in range(1, 6):
    face_right |= np.roll(inleaf, k, axis=1)
band = face_right & ~inleaf & (xx > hinge + OPEN_RX * SQ * 0.5)
wood = leaf[inleaf].mean(axis=0) * 0.62
m = cv2.GaussianBlur(inleaf.astype(np.float32), (3, 3), 0)[..., None]
half = half * (1 - m) + leaf * m
half[band] = wood
# the ink outline the painting gives every object, thin
ink = (cv2.dilate((inleaf | band).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~(inleaf | band)
half[ink] = half[ink] * 0.45
diff = np.abs(half - room).max(axis=2) > 6
alpha = np.maximum(cv2.GaussianBlur(diff.astype(np.float32), (3, 3), 0), diff.astype(np.float32))
fr0 = np.dstack([np.clip(half, 0, 255), alpha[..., None] * 255]).astype(np.uint8)
# Dec 28 2026 (the independent panel's round 4: open, the leaf "is a flat oval standing a gap away from the brass ring
# with no hinge or edge thickness, reading as a board leaned on the wall"): the leaf is given its thickness, a band of
# its own wood in shade along its right outline (the edge toward the ring, seen as it stands open), closing the wedges
# above and below the hinge, and two brass hinge knuckles join it to the ring. In whole pixels, in code.
def leaf_edge(fr):
    fr = fr.copy()
    lum = fr[..., :3].astype(np.float32) @ np.array([0.3, 0.59, 0.11], np.float32)
    leafmask = np.zeros(fr.shape[:2], bool)
    right = {}
    for y in range(fr.shape[0]):
        xs = [x for x in range(0, 113) if lum[y, x] < 95 and fr[y, x, 3] > 200]
        if len(xs) >= 2 and xs[-1] - xs[0] > 30:
            right[y] = xs[-1] if xs[-1] < 112 else max(x for x in xs if x < 112)
            leafmask[y, xs[0]:right[y]] = True
    wood = fr[leafmask][:, :3].astype(np.float32).mean(axis=0)
    ink = np.array([62, 38, 26], np.float32)
    # the outline as an ellipse fitted to its ink away from the hinge (the hinge strip and its shadow mislead the
    # ink search there): x = cx + rx * sqrt(1 - ((y - cy) / ry)^2), a small grid search
    fit = [y for y in right if not 80 <= y <= 165]
    best = None
    for cx in np.arange(55, 66, 0.5):
        for rx in np.arange(44, 58, 0.5):
            for cy in np.arange(104, 118, 1.0):
                for ry in np.arange(96, 110, 1.0):
                    e = 0.0
                    for y in fit:
                        q = 1 - ((y - cy) / ry) ** 2
                        e += (right[y] - (cx + rx * np.sqrt(max(q, 0)))) ** 2
                    if best is None or e < best[0]:
                        best = (e, cx, rx, cy, ry)
    _, cx, rx, cy, ry = best
    ys = [y for y in range(fr.shape[0]) if abs(y - cy) < ry - 3]
    r = np.array([cx + rx * np.sqrt(1 - ((y - cy) / ry) ** 2) for y in ys])
    T = 4                                                                           # the leaf's thickness, in pixels
    for i, y in enumerate(range(ys[0], ys[-1] + 1)):
        if 86 <= y <= 138 or r[i] > 110.5:
            continue                                                                # the hinge strip is drawn there
        x0 = int(round(r[i])) + 1
        t = T if 20 < y < 205 else 2                                                # thinner at the very top and foot
        frac = r[i] + 1 - x0                                                        # the outline's sub-pixel place
        for k in range(t):
            fr[y, x0 + k, :3] = wood * (0.72 - 0.05 * k)
            fr[y, x0 + k, 3] = 255
        # the ink line, and a half-strength pixel past it where the outline falls between two (no stair-steps)
        fr[y, x0 + t, :3] = ink
        fr[y, x0 + t, 3] = 255
        nxt = fr[y, x0 + t + 1, :3].astype(np.float32)
        fr[y, x0 + t + 1, :3] = nxt * (1 - 0.5 * (1 - frac)) + ink * 0.5 * (1 - frac)
    # the ring's own brass: its lit, saturated pixels right of the hinge
    rgb = fr[..., :3].astype(np.float32)
    ring = (fr[..., 3] > 200) & (np.arange(fr.shape[1])[None, :] > 118) & (rgb[..., 0] > 150) \
        & (rgb[..., 0] - rgb[..., 2] > 60) & (lum > 120) & (lum < 200)
    brass = rgb[ring].mean(axis=0)
    for ky in (70, 154):                                                            # two knuckles on the hinge line
        x0 = int(round(r[ys.index(ky)])) + 1
        fr[ky - 4:ky + 4, x0 - 1:x0 + 7, :3] = ink
        fr[ky - 3:ky + 3, x0:x0 + 6, :3] = brass * 0.8                              # the barrel in shade
        fr[ky - 3:ky - 1, x0:x0 + 6, :3] = np.minimum(brass * 1.08, 255)            # lit along its top
        fr[ky - 4:ky + 4, x0 - 1:x0 + 7, 3] = 255
    return fr


mir = leaf_edge(mir)
sheet = np.concatenate([fr0, mir], axis=1)
Image.fromarray(sheet, 'RGBA').save('sprites/door_swing.png')
print('sprites/door_swing.png', sheet.shape[1], 'x', sheet.shape[0], '(two frames: half open, open)')
