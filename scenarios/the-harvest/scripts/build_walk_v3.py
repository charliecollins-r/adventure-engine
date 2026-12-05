"""The pilot's walk (four frames of the owner's six, until a new side sheet) on the standard method (the agent guide, "Walking: the standard method (Gus, Isolation)").

    cd scenarios/the-harvest && python3 scripts/build_walk_v3.py
    python3 scripts/clean_player_sprites.py && python3 scripts/build_talk_sheet.py && python3 scripts/build_helmet_anchors.py

Reads the owner's Gemini sheets in sprites/raw/walk_v3/ (runbook https://claude.ai/artifact/NPyztc3jJ9auecQ44Q2ufp;
references from build_walk_refs_v3.py): each two rows of three figures on pure blue, read left to right, top row first.
  side_try2.png    walking right, as drawn: stride with the near (lighter, knee-patched) leg in front, pass on the near leg,
                   a second stride, stride with the far leg in front, pass on the near leg again, a second stride. Only the
                   strides alternate: every in-between frame stands on the near leg (the stick guide asked for the far leg
                   under frames 4 and 5). Frames 0, 1, 3, 4 are used (see SHEETS), so sheet column 0 (near-leg stride) and
                   column 2 (far-leg stride) are the foot plants; column 3 is a near-leg pass where a far-leg one belongs.
  side_try5.png    the owner's edit of side_try2 redrawing frames 2 and 5 as reaches (Dec 2026), not used yet: frame 2 is right
                   (on the near leg, the far boot swinging forward low), frame 5 is not (on the near leg again, the far leg
                   lifting behind), so the half cycle after the far-leg stride still has no frame standing on the far leg.
  side_try6.png    the owner's one-figure edits asking for far-leg (darker) stances (Dec 2026), aligned to side_try5 with
  side_try7.png    advkit.edits.align on cells 0, 1, 3; not used. side_try6 changed cells 4 and 5 (and redrew 2 a little) but
                   both still stand on the lighter near leg with the darker far boot forward off the floor (17 and 20 cell
                   px): two more far-leg reaches, the first half's pose. side_try7 changed nothing (cells 4 and 5 within 2-4
                   levels of side_try5). Five asks have now drawn the near leg as the standing one; the next ask copies the
                   good top-right reach and only swaps which trouser leg is which (the report's prompt).
  side_try8.png    that copy-and-swap edit of the whole sheet: it came back as a back view; not used.
  ref_frame5_guide.png  the one missing frame, 5' (on the darker far leg, the lighter knee-patched near leg swinging
  ref_frame5_pair.png   forward low and drawn in front), asked for as ONE figure, not a sheet edit (Dec 2026). The guide
                   is a rough code-made reference, never installed: side_try5's top-right figure (frame 2) in its own
                   cell with the legs split by position, the standing leg darkened into the far band (trouser luminance
                   about 56) and the swinging leg lightened into the near band (about 83), the old knee patch inpainted
                   off the standing leg and a light patch drawn on the swinging knee, the swinging thigh carried over
                   the standing one where they meet; on pure blue, boots on frame 2's floor line. The pair is frame 2
                   beside the guide: "same pose, the other leg". Attach guide, pair, ref_model.png; the result is
                   side_try9.png: key it, check the standing leg is the dark one, scale it to the idle's 276 px, then
                   the side row becomes [0, 2, 3, 5'] and the front row [0, 1, 2, 5].
  front_try2.png   walking toward the camera ("down"); frames 2 and 5 came back with darker trousers: tone_like().
                   By the lower (planted or nearer) boot: 0 and 1 on screen-left, 2, 3 and 5 on screen-right, 4 on
                   screen-left again, so the stopgap's [0, 1, 3, 4] stands left, left, right, left; [0, 1, 2, 5] would
                   alternate (to take with the side sheet's next change).
  back_try1.png    walking away ("up"). Frames 0, 1, 4 and 5 stand on screen-right (the left sole tipping up), only 3 on
                   screen-left (2 crosses, unclear), so no four of them alternate cleanly.
Writes sprites/source/character_walk.png: 4 columns x 3 rows (right, down, up; left is the mirrored right) of 300x410
cells, which clean_player_sprites.py turns into sprites/character_walk.png.

Per sheet (like Gus's build_gus.py): key the blue (advkit.keying), cut the six figures, scale every frame to ONE
height, the idle figure he stops on (276 px side, 281 px front and back), so idle, talk, standup and the helmet line
up, and place each with its head and shoulders where the idle's are (he doesn't jump sideways when he sets off or
stops) and its lowest pixel, the planted foot, on the ground row: feet on the floor, head still. Each frame is scaled
on its own (by 0.80 to 0.84) because Gemini drew each sheet's bottom row with legs about 4% longer than the top row's
(the head and torso are the same size in all six): one factor per sheet made his head sink over frames 0-2 and rise
over 3-5, a once-a-cycle limp of 14 px. The difference in head size this leaves is under 1 px on screen.
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import keying  # noqa: E402
from advkit.sprites import steps  # noqa: E402

RAW = 'sprites/raw/walk_v3/'
FW, FH, GROUND = 300, 410, 405
UPPER_X = 159          # the idle frames' head-and-shoulders centre, in cell px
COLUMNS = 4
# Four of the six frames: stride, pass, stride, pass. Gemini drew frames 2 and 5 as a second contact stride (both feet
# down) instead of the stick guide's reach (swing foot in the air), so in six-frame order the planted boot moved back
# 15, 11, 0, 16, -3 and 6 units a frame against a steady 8.5: it skated about 9 units every frame (Gus's moves 21-24
# against his 20). The four frames 0, 1, 3, 4 make a clean contact-pass cycle.
SHEETS = [             # (raw sheet, the idle figure height it matches in cell px, frame order, frames to tone-match)
    ('side_try2', 276, [0, 1, 3, 4], []),
    ('front_try2', 281, [0, 1, 3, 4], [2, 5]),
    ('back_try1', 281, [0, 1, 3, 4], []),
]
# The side frames, shifted in their cells (cell px, + is forward) so the planted boot holds still at an even pace:
# the stance boot moves back 15.4, 8.6, 15.9 and 3.0 units over the four frames (10.7 on average); these shifts take
# up the difference (o[k+1] - o[k] = travel - 10.7, in units / 0.35), leaving the head within 4 units of still.
SIDE_SHIFT = [-11, 3, -3, 11]


def key(path):
    """Alpha from how far blue rises above the other channels, then pull the blue out of the edge pixels."""
    rgb = np.asarray(Image.open(path).convert('RGB'))
    return keying.drop_specks(keying.rgba(*keying.screen_key(rgb, soft=(150, 70), despill_lead=0.15)), min_px=60)


def figures(rgba):
    """The six figures in reading order: the sheet is a 3 x 2 grid, so each cell holds one figure (its biggest piece
    plus any sizeable piece of it the key split off, such as a hand), cut out on its own."""
    H, W = rgba.shape[:2]
    out = []
    for i in range(6):
        r, c = divmod(i, 3)
        sub = rgba[r * H // 2:(r + 1) * H // 2, c * W // 3:(c + 1) * W // 3]
        a = sub[..., 3] > 128
        lab, n = ndimage.label(ndimage.binary_closing(a, np.ones((5, 5), bool)), np.ones((3, 3), bool))
        sizes = ndimage.sum(a, lab, range(1, n + 1))
        keep = np.zeros(n + 1, bool)
        keep[1:] = sizes >= max(400, 0.02 * sizes.max())
        own = keep[lab]
        ys, xs = np.nonzero(own)
        part = sub[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
        part[..., 3] = np.where(own[ys.min():ys.max() + 1, xs.min():xs.max() + 1], part[..., 3], 0)
        out.append(part)
    return out


def trousers(f):
    """The trouser pixels: below the tunic's hem and above the boots, not skin (a hand that hangs past the hem)."""
    al = f[..., 3] > 200
    ys = np.nonzero(al.any(1))[0]
    top, h = ys.min(), ys.max() - ys.min() + 1
    band = np.zeros(al.shape, bool)
    band[top + int(0.66 * h):top + int(0.90 * h)] = True
    r, g, b = (f[..., i].astype(int) for i in range(3))
    return al & band & ~(r > g + 25)


def tone_like(f, refs):
    """Bring a stray frame's trousers to the other frames' colour: each channel scaled by the ratio of the reference
    frames' trouser mean to this frame's, across the whole lower body (boots too), keeping the shading."""
    src = f[trousers(f)][:, :3].astype(float).mean(0)
    tgt = np.mean([g[trousers(g)][:, :3].astype(float).mean(0) for g in refs], axis=0)
    out = f.copy()
    al = f[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    lower = np.zeros(al.shape, bool)
    lower[ys.min() + int(0.64 * (ys.max() - ys.min())):] = True
    r, g, b = (f[..., i].astype(int) for i in range(3))
    m = al & lower & ~(r > g + 25)
    out[m, :3] = np.clip(f[m, :3].astype(float) * (tgt / np.maximum(src, 1)), 0, 255).astype(np.uint8)
    return out


def place(fig, scale, shift=0):
    """Scale, then into a 300x410 cell: head and shoulders at the idle's centre, the lowest pixel on the ground row."""
    im = Image.fromarray(fig, 'RGBA')
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    a = np.asarray(im)[..., 3] > 128
    ys, xs = np.nonzero(a)
    top, bot = ys.min(), ys.max()
    ux = np.nonzero(a[top:top + int((bot - top) * 0.45)])[1].mean()
    cell = Image.new('RGBA', (FW, FH), (0, 0, 0, 0))
    cell.paste(im, (round(UPPER_X - ux) + shift, GROUND - bot), im)
    return cell


def main():
    sheet = Image.new('RGBA', (FW * COLUMNS, FH * len(SHEETS)), (0, 0, 0, 0))
    for row, (name, height, order, stray) in enumerate(SHEETS):
        figs = figures(key(RAW + name + '.png'))
        good = [f for i, f in enumerate(figs) if i not in stray]
        figs = [tone_like(f, good) if i in stray else f for i, f in enumerate(figs)]
        scales = [height / f.shape[0] for f in figs]
        for col, i in enumerate(steps(order, COLUMNS)):
            sheet.alpha_composite(place(figs[i], scales[i], SIDE_SHIFT[col] if row == 0 else 0), (col * FW, row * FH))
        print(f'{name}: frames {order}, scale {min(scales):.3f} to {max(scales):.3f}' + (f', toned {stray}' if stray else ''))
    os.makedirs('sprites/source', exist_ok=True)
    sheet.save('sprites/source/character_walk.png', optimize=True)
    print('sprites/source/character_walk.png', sheet.size)


if __name__ == '__main__':
    main()
