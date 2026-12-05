"""Walk numbers for a walking hero: pace first, then the legs (the agent guide, "Walking: the standard method").

    from advkit import walk
    walk.numbers(19.8)                 # The Harvest's pilot: {'walk_speed': 107, 'frame_rate': 6.7, 'slide_pct': 61, ...}
    walk.measure(frames)               # per frame: the planted sole's x, the swinging foot's lift (a keyed side row)
    walk.footfall(walk.measure(frames), plants=(0, 2), scale=0.35)   # the drawn footfall in game units

The owner's verdicts (Dec 2026) behind the defaults:
  * Pace is chosen from the screen. A painted hero about 100 units tall crosses the 960-wide screen in about 9 s:
    The Harvest's pilot at walk_speed 107 and 6.7 fps. 19 s (50) was "wayyy too slow", 8 s (120) "little too
    slow", 6 s (160 at 12 fps) and 145 at 10 "a little too fast". Change pace 10% at a time.
  * Pace wins over planted feet, but legs that run look wrong too: at most about 3.35 steps a second (the pilot's
    6.7 fps on a four-column row; Gus walks 2.2 a second, Tilly 2.5). When the drawn stride is short, the planted
    foot slides; a slide you can see is a reason to ask for longer strides, not to slow the hero down.
"""
from __future__ import annotations

import numpy as np

__all__ = ["numbers", "measure", "footfall", "MAX_STEPS_PER_SECOND"]

MAX_STEPS_PER_SECOND = 3.35


def numbers(drawn_footfall_units, columns=4, seconds_across=9.0, width=960, max_steps_per_second=MAX_STEPS_PER_SECOND):
    """The walk set's numbers from the pace you want and the stride the art draws.

    drawn_footfall_units: how far the planted foot travels back in one half cycle (stride to stride) on the sheet, in
    game units (sheet px x the set's `scale`; `footfall()` measures it). columns: frames in one cycle (even; footsteps
    play on 0 and columns/2). seconds_across: how long he takes to cross `width` units.

    Returns {walk_speed, frame_rate, slide_pct, footfall, steps_per_second, seconds_across}:
      walk_speed     units a second, rounded
      frame_rate     the rate that keeps the planted foot still (footfall = walk_speed x (columns/2) / frame_rate),
                     capped at max_steps_per_second steps a second, to 0.1 fps
      footfall       units covered per footstep at those numbers
      slide_pct      how far the planted foot slides per step, as a percentage of the drawn footfall (positive: it skids
                     forwards because the legs are slower than the ground; 0: planted)
    """
    if drawn_footfall_units <= 0:
        raise ValueError("numbers: drawn_footfall_units must be > 0")
    if columns < 2 or columns % 2:
        raise ValueError(f"numbers: columns must be even (footsteps play on 0 and columns/2), got {columns}")
    if seconds_across <= 0 or width <= 0:
        raise ValueError("numbers: seconds_across and width must be > 0")
    half = columns / 2
    walk_speed = int(round(width / seconds_across))
    planted = walk_speed * half / drawn_footfall_units
    frame_rate = round(min(planted, max_steps_per_second * half), 1)
    step = walk_speed * half / frame_rate
    return {
        "walk_speed": walk_speed,
        "frame_rate": frame_rate,
        "slide_pct": int(round(100 * (step - drawn_footfall_units) / drawn_footfall_units)),
        "footfall": round(step, 1),
        "steps_per_second": round(frame_rate / half, 2),
        "seconds_across": round(width / walk_speed, 1),
    }


def _alpha(frame):
    a = np.asarray(frame)
    if a.ndim == 3 and a.shape[2] == 4:
        return a[:, :, 3] > 127
    if a.ndim == 2:
        return a > 0
    raise ValueError("measure: frames must be RGBA (keyed) pictures or 2-D masks")


def _feet(mask, foot_band):
    """Foot blobs in the bottom band of one frame's mask: [(x0, x1, sole_row)] left to right."""
    rows = np.where(mask.any(axis=1))[0]
    if not len(rows):
        return []
    top, bottom = rows[0], rows[-1]
    band_top = int(bottom - max(2, round((bottom - top + 1) * foot_band)) + 1)
    band = mask[band_top:bottom + 1]
    cols = band.any(axis=0)
    feet, x = [], 0
    w = len(cols)
    while x < w:
        if cols[x]:
            x0 = x
            while x < w and cols[x]:
                x += 1
            sole = band_top + int(np.where(band[:, x0:x].any(axis=1))[0][-1])
            feet.append((x0, x - 1, sole))
        else:
            x += 1
    return feet


def measure(frames, foot_band=0.2, ground=None):
    """Per frame of one direction's row (keyed RGBA PIL images or arrays, all in cells of one size, feet on a common
    floor): which foot is planted and how high the other swings.

    The feet are the figure's pixels in its bottom `foot_band` (a fifth), split into blobs by empty columns. The ground
    row is the lowest sole over all frames (or `ground=`). The planted foot is the blob whose sole is lowest; its sole
    centre x is `planted_x`. `swing_lift` is how far the highest other foot's sole is off the ground (0 when the
    feet overlap into one blob: a pass). `planted_dx` is how far planted_x moved since the frame before (negative:
    back, as it should when he walks right); compare it frame to frame (Gus: an even 21-24 units).

    Returns [{planted_x, planted_lift, swing_lift, feet, planted_dx}] in sheet px.
    """
    masks = [_alpha(f) for f in frames]
    feet = [_feet(m, foot_band) for m in masks]
    soles = [s for fs in feet for (_, _, s) in fs]
    if not soles:
        raise ValueError("measure: no figure pixels in any frame (is the sheet keyed?)")
    floor = max(soles) if ground is None else ground
    out = []
    prev = None
    for fs in feet:
        if not fs:
            out.append({"planted_x": None, "planted_lift": None, "swing_lift": None, "feet": [], "planted_dx": None})
            prev = None
            continue
        planted = max(fs, key=lambda f: (f[2], f[1] - f[0]))
        others = [f for f in fs if f is not planted]
        px = (planted[0] + planted[1]) / 2
        out.append({
            "planted_x": px,
            "planted_lift": int(floor - planted[2]),
            "swing_lift": int(max((floor - f[2] for f in others), default=0)),
            "feet": [{"x0": int(a), "x1": int(b), "lift": int(floor - s)} for a, b, s in fs],
            "planted_dx": None if prev is None else px - prev,
        })
        prev = px
    return out


def footfall(measures, plants=(0, 2), scale=1.0):
    """The drawn footfall in game units: how far the front foot of the first plant frame has moved back by the next
    plant frame, where it is the back foot (the agent guide's sheet check), times the set's `scale`.

    measures: from measure(). plants: the two stride columns (0 and columns/2)."""
    a, b = (measures[i] for i in plants)
    fa = [f for f in a["feet"]]
    fb = [f for f in b["feet"]]
    if not fa or not fb:
        raise ValueError("footfall: a plant frame has no feet")
    front_a = max(fa, key=lambda f: f["x1"])     # walking right: the front foot is the rightmost
    back_b = min(fb, key=lambda f: f["x0"])
    ca = (front_a["x0"] + front_a["x1"]) / 2
    cb = (back_b["x0"] + back_b["x1"]) / 2
    return round(abs(ca - cb) * scale, 1)
