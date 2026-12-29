#!/usr/bin/env python3
"""Tilly's mouth on the tug pose (Ground Rule 27: the hero always talks on screen; the whole-game polish review, Dec 27
2026: "I tug the lid. Locked!" and "Star key, star lock. Click!" were said over tilly_tug with her mouth shut).

No new pictures: the open mouths are painted by code onto each frame of sprites/tilly_tug.png at the mouth the sheet
already has (found near a guess per column: the dark red-brown pixels of her lips), in the sheet's own colours, soft
edged (drawn 4x and averaged), three openings growing from a narrow slit to an "ah". The full talking sheet goes to
sprites/source/tilly_tug_talk.png and is cut down to mouth patches (advkit.sprites.talk_overlay) as
sprites/tilly_tug_mouth.png; its spec is merged into scripts/talk_overlays.json beside the ride's and the chair's
(build_sprites.py writes those), which build_adventure.py reads for tilly_tug and tilly_unhook (the same sheet).

Run from the adventure folder (make.py art runs it after build_sprites.py and build_walkout_poses.py, which writes the
reach sheet it cuts the grab, the hold and the tiptoes from):  python3 scripts/build_pose_talk.py
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
from advkit import sprites as S  # noqa: E402

os.chdir(os.path.dirname(HERE))
FW, FH, COLS = 340, 561, 18
# her mouth in each tug frame, by eye on a 2x crop (refined below): profile frames face left, the strained frames
# (3-4, 6-7, 9-10) are three-quarter with a pressed mouth
GUESS = [(96, 128), (97, 128), (143, 128), (109, 107), (108, 107), (140, 128), (110, 104), (110, 104), (141, 128),
         (117, 104), (116, 104), (84, 130), (84, 130), (84, 130), (84, 130), (84, 130), (84, 130), (84, 130)]
# the openings (half width, half height) in sheet pixels: a slit, an "oh", an "ah"; she is drawn at 0.231
OPEN = [(4.0, 1.6), (4.6, 2.8), (5.0, 4.0)]


def mouth_at(a, guess, r=10):
    x0, y0 = guess
    sub = a[y0 - r:y0 + r + 1, x0 - r:x0 + r + 1].astype(int)
    R, G, B, A = (sub[..., i] for i in range(4))
    m = (A > 200) & (R > B + 15) & (0.3 * R + 0.59 * G + 0.11 * B < 120)
    ys, xs = np.nonzero(m)
    if len(xs) < 4:
        return guess
    return (round(x0 - r + xs.mean()), round(y0 - r + ys.mean()))


def colours(a, x, y, r=8):
    """The darkest opaque colour near the mouth (her lip line) and a warm lip tone from the same sheet."""
    sub = a[y - r:y + r + 1, x - r:x + r + 1].reshape(-1, 4).astype(int)
    sub = sub[sub[:, 3] > 220][:, :3]
    lum = sub @ np.array([0.3, 0.59, 0.11])
    dark = sub[np.argsort(lum)[:max(1, len(sub) // 40)]].mean(0)
    inner = dark * 0.7                                   # the inside of the mouth, a step darker than the lip line
    lip = np.array([186, 92, 92]) * 0.6 + dark * 0.4    # a warm lower lip, pulled toward her own line colour
    return inner, lip


def paint(frame, x, y, hw, hh, inner, lip, ss=4):
    """An open mouth: a soft dark ellipse at (x, y) with a lip tone along its lower edge, drawn ss-times and averaged."""
    w, h = int(hw * 2 + 6), int(hh * 2 + 6)
    big = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(big).ellipse([3 * ss, 3 * ss, (w - 3) * ss, (h - 3) * ss], fill=255)
    m = np.asarray(big.resize((w, h), Image.LANCZOS)).astype(float) / 255
    lo = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(lo).ellipse([4 * ss, (h / 2 + hh * 0.35) * ss, (w - 4) * ss, (h - 3) * ss], fill=255)
    lm = np.asarray(lo.resize((w, h), Image.LANCZOS)).astype(float) / 255 * m
    x0, y0 = int(round(x - w / 2)), int(round(y - h / 2 + hh * 0.5))   # it opens downward from the lip line
    reg = frame[y0:y0 + h, x0:x0 + w]
    alpha = (reg[..., 3:4] / 255.0)
    col = inner * (1 - lm[..., None]) + lip * lm[..., None]
    k = (m[..., None] * alpha)
    reg[..., :3] = reg[..., :3] * (1 - k) + col * k


sheet = np.asarray(Image.open("sprites/tilly_tug.png").convert("RGBA")).astype(float)
rows = [sheet.copy()]
pts = []
for c in range(COLS):
    pts.append(mouth_at(sheet[:, c * FW:(c + 1) * FW], GUESS[c]))
for hw, hh in OPEN:
    row = sheet.copy()
    for c, (x, y) in enumerate(pts):
        f = row[:, c * FW:(c + 1) * FW]
        inner, lip = colours(sheet[:, c * FW:(c + 1) * FW], x, y)
        paint(f, x, y, hw, hh, inner, lip)
    rows.append(row)
talk = np.concatenate(rows, 0).clip(0, 255).astype(np.uint8)
os.makedirs("sprites/source", exist_ok=True)
Image.fromarray(talk, "RGBA").save("sprites/source/tilly_tug_talk.png")
_, spec = S.talk_overlay("sprites/tilly_tug.png", talk, FW, FH, COLS, 4, out="sprites/tilly_tug_mouth.png")
specs = json.load(open("scripts/talk_overlays.json"))
specs["tilly_tug"] = spec
json.dump(specs, open("scripts/talk_overlays.json", "w"), indent=1)
print("mouths", pts)
print("sprites/tilly_tug_mouth.png", spec["frame_width"], "x", spec["frame_height"], spec["columns"], "columns")

# ── The shelf reach's last frames (Dec 28 2026, the independent panel's round 4): "I take the magnet…" is said up on
# the chest while she holds the magnet to her chest, so the line has her face and the magnet in her hands. The grin
# frames (6-8 of sprites/source/tilly_reach_shelf_full.png) become their own sheet, sprites/tilly_reach_hold.png, and her mouth
# opens under the grin's teeth on her words (three openings, the same painting as the tug's).
RW, RH = 297, 607
reach = np.asarray(Image.open("sprites/source/tilly_reach_shelf_full.png").convert("RGBA")).astype(float)
HOLD = [6, 7, 8]
hold = np.concatenate([reach[:, c * RW:(c + 1) * RW] for c in HOLD], 1)
Image.fromarray(hold.clip(0, 255).astype(np.uint8), "RGBA").save("sprites/tilly_reach_hold.png")
# the grin's lower edge, under the teeth, at its middle (sheet pixels, by eye on a 4x crop)
GRIN = [(161, 227), (161, 227), (161, 227)]
GRIN_OPEN = [(7.0, 1.8), (8.5, 3.0), (9.5, 4.4)]
rows = [hold.copy()]
for hw, hh in GRIN_OPEN:
    row = hold.copy()
    for c, (x, y) in enumerate(GRIN):
        f = row[:, c * RW:(c + 1) * RW]
        inner, lip = colours(hold[:, c * RW:(c + 1) * RW], x, y - 4)
        paint(f, x, y, hw, hh, inner, lip)
    rows.append(row)
talk = np.concatenate(rows, 0).clip(0, 255).astype(np.uint8)
Image.fromarray(talk, "RGBA").save("sprites/source/tilly_reach_hold_talk.png")
_, spec = S.talk_overlay("sprites/tilly_reach_hold.png", talk, RW, RH, len(HOLD), 4, out="sprites/tilly_reach_hold_mouth.png")
specs = json.load(open("scripts/talk_overlays.json"))
specs["tilly_reach_hold"] = spec
json.dump(specs, open("scripts/talk_overlays.json", "w"), indent=1)
print("sprites/tilly_reach_hold_mouth.png", spec["frame_width"], "x", spec["frame_height"], spec["columns"], "columns")

# ── Up on her tiptoes under the lantern (Dec 28 2026, round 4: "Even on my tiptoes…" said standing flat): the reach's
# first four frames (arms up, hands empty, before the magnet) as a sprite set she plays where she stands, then says it
TIPTOE = [0, 1, 2, 3]
tip = np.concatenate([reach[:, c * RW:(c + 1) * RW] for c in TIPTOE], 1)
Image.fromarray(tip.clip(0, 255).astype(np.uint8), "RGBA").save("sprites/tilly_tiptoe.png")
print("sprites/tilly_tiptoe.png", len(TIPTOE), "frames")

# ── The grab (Dec 28 2026, the independent panel's round 6: "her raised hands open beside the magnet, then the magnet
# vanishes"): the reach up to the hold is its own sheet, sprites/tilly_reach_shelf.png, six frames at 2 fps: arms up
# reaching (0-1), then her right hand closed round the magnet as it leaves the shelf (2-3: the "oh!" frame with the
# open hand taken off at the cuff and the fist-and-magnet of the next frame set on her wrist, 12 px higher and 7 px
# right, where her own wrist is), then the magnet held up (4-5). The fist sits about 3 screen px from where it is on
# frames 4-5, and the magnet in it about 15 screen px up and left of where it lay on the shelf, so it reads as taken
# and lifted. Every frame gets PAD rows of headroom (the fist rises above the sheet's top); the frames stay bottom-
# anchored at her feet, so the prop's position is unchanged. The key's navy left between the open fingers goes.
PAD = 14
def col(c):
    f = reach[:, c * RW:(c + 1) * RW].copy()
    return np.concatenate([np.zeros((PAD, RW, 4)), f], 0)
def unkey(f):
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    navy = (b > r + 40) & (b > g + 40) & (r < 120) & (f[..., 3] > 0)
    f[navy, 3] = 0
    return int(navy.sum())
reach_up, grab, fist = col(0), col(2), col(4)
WRIST_Y = 84 + PAD                               # her right cuff's top on the "oh!" frame (sheet rows, plus the pad)
grab[:WRIST_Y, 220:] = 0                          # the open hand, above the cuff (the bow and hair are left of x 220)
DX, DY = 7, -12                                   # the fist frame's wrist (241, 92) onto the "oh!" frame's (248, 80)
part = fist[:98 + PAD].copy()
part[:, :208] = 0
part[82 + PAD:, :220] = 0                         # leave the fist frame's own hair and bow behind
moved = np.zeros_like(grab)
ys, xs = np.nonzero(part[..., 3] > 0)
ty, tx = ys + DY, xs + DX
ok = (ty >= 0) & (tx < RW)
moved[ty[ok], tx[ok]] = part[ys[ok], xs[ok]]
a = moved[..., 3:4] / 255.0
grab = np.concatenate([moved[..., :3] * a + grab[..., :3] * (1 - a), np.maximum(moved[..., 3:4], grab[..., 3:4])], -1)
cleared = sum(unkey(f) for f in (reach_up, grab, fist))
up = np.concatenate([reach_up, reach_up, grab, grab, fist, fist], 1)
Image.fromarray(up.clip(0, 255).astype(np.uint8), "RGBA").save("sprites/tilly_reach_shelf.png")
print("sprites/tilly_reach_shelf.png 6 frames", RW, "x", RH + PAD, "(grab on frames 2-3;", cleared, "navy pixels cleared)")

# ── Her standing talk (Dec 28 2026, the independent panel's round 6: "her talk frames tilt the head and change its
# size, so each line starts with a visible pop"): the idle loop has four drawings (straight, up on her toes, a lean,
# a head tilt) and the old `talk` set was the straight one with four mouths, so a line begun on any other frame
# swapped her whole head. Now the idle set carries a talk_overlay: mouth patches drawn over whichever idle frame shows,
# so only her mouth moves. The straight frame keeps the drawn mouths (sprites/source/tilly_talk.png, build_sprites.py);
# on her toes the same face is 28 px higher and 1 px right, so those mouths are moved there; the lean and the tilt turn
# and shift the face, so the straight face's eyes and nose are searched for there over a range of turns and sizes
# (cv2.matchTemplate) and the drawn mouths are carried across with that turn, blended in a soft ellipse.
IW, IH, IC = 307, 545, 16
IDLE_ORDER = [0, 0, 0, 0, 1, 0, 0, 0, 2, 2, 0, 0, 0, 3, 3, 0]    # build_sprites.py's idle loop
idle_sheet = np.asarray(Image.open("sprites/tilly_idle.png").convert("RGBA")).astype(float)
said = np.asarray(Image.open("sprites/source/tilly_talk.png").convert("RGBA")).astype(float)
base0 = idle_sheet[:, :IW]
TOES = (1, -28)                                                  # the toes frame's face against the straight one's
MOUTH0, MRAD = (150, 150), (42, 24)                              # build_sprites.py's MOUTH and blend radius
import cv2  # noqa: E402
def face_turn(frame):
    """The similarity (angle, scale, dx, dy) that carries the straight face onto `frame`, by its eyes and nose."""
    x0, y0, x1, y1 = S.face_box(MOUTH0, MRAD)
    g = lambda a: cv2.cvtColor(a[..., :3].clip(0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    G0, G1 = g(base0), g(frame)[:300]
    best = None
    for ang in np.arange(-36, 36.1, 1.0):
        for sc in np.arange(0.9, 1.101, 0.02):
            M = cv2.getRotationMatrix2D(MOUTH0, float(ang), float(sc))
            W0 = cv2.warpAffine(G0, M, (IW, IH))
            tpl = W0[y0 - 12:y1 + 4, x0 - 6:x1 + 6]
            r = cv2.matchTemplate(G1, tpl, cv2.TM_CCOEFF_NORMED)
            _, mx, _, loc = cv2.minMaxLoc(r)
            if best is None or mx > best[0]:
                best = (mx, ang, sc, loc[0] - (x0 - 6), loc[1] - (y0 - 12))
    return best
def turned_mouth(frame, k, turn):
    _, ang, sc, dx, dy = turn
    M = cv2.getRotationMatrix2D(MOUTH0, float(ang), float(sc)); M[0, 2] += dx; M[1, 2] += dy
    d = cv2.warpAffine(said[:, k * IW:(k + 1) * IW].astype(np.float32), M, (IW, IH), flags=cv2.INTER_LINEAR)
    w = cv2.warpAffine(S.mouth_mask(base0.shape, (MOUTH0[0] + 2, MOUTH0[1] + 3), MRAD)[..., 0].astype(np.float32), M,
                       (IW, IH))[..., None] * (frame[..., 3:4] > 200)
    frame[..., :3] = frame[..., :3] * (1 - w) + d[..., :3] * w
def toes_mouth(frame, k):
    """The straight frame's drawn mouth k (1-3) moved onto the toes frame: only the pixels that change."""
    d = said[:, k * IW:(k + 1) * IW]
    diff = np.abs(d - base0).max(-1) > 6
    ys, xs = np.nonzero(diff)
    ty, tx = ys + TOES[1], xs + TOES[0]
    ok = (ty >= 0) & (tx < IW)
    frame[ty[ok], tx[ok]] = d[ys[ok], xs[ok]]
turns = {kind: face_turn(idle_sheet[:, IDLE_ORDER.index(kind) * IW:(IDLE_ORDER.index(kind) + 1) * IW]) for kind in (2, 3)}
print("idle face turns (score, degrees, scale, dx, dy):", {k: tuple(round(float(v), 2) for v in t) for k, t in turns.items()})
rows = [idle_sheet.copy()]
for k in range(1, 4):
    row = idle_sheet.copy()
    for c, kind in enumerate(IDLE_ORDER):
        f = row[:, c * IW:(c + 1) * IW]
        if kind == 0:
            f[:] = said[:, k * IW:(k + 1) * IW]
        elif kind == 1:
            toes_mouth(f, k)
        else:
            turned_mouth(f, k, turns[kind])
    rows.append(row)
italk = np.concatenate(rows, 0).clip(0, 255).astype(np.uint8)
Image.fromarray(italk, "RGBA").save("sprites/source/tilly_idle_talk.png")
_, spec = S.talk_overlay("sprites/tilly_idle.png", italk, IW, IH, IC, 4, out="sprites/tilly_idle_mouth.png",
                        keep_nose=10)   # the talk drawings' slimmer nose never jumps in (the mouth audit, Dec 29 2026)
specs = json.load(open("scripts/talk_overlays.json"))
specs["tilly_idle"] = spec
json.dump(specs, open("scripts/talk_overlays.json", "w"), indent=1)
print("sprites/tilly_idle_mouth.png", spec["frame_width"], "x", spec["frame_height"], spec["columns"], "columns")
