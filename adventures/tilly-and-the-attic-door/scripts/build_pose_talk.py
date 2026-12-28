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
reach sheet it cuts the hold and the tiptoes from):  python3 scripts/build_pose_talk.py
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
# frames (6-8 of sprites/tilly_reach_shelf.png) become their own sheet, sprites/tilly_reach_hold.png, and her mouth
# opens under the grin's teeth on her words (three openings, the same painting as the tug's).
RW, RH = 297, 607
reach = np.asarray(Image.open("sprites/tilly_reach_shelf.png").convert("RGBA")).astype(float)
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
