"""The pilot's walk (four frames a direction: stride, pass, stride, pass on the side) on the standard method (the agent guide, "Walking: the standard method (Gus, Blackmarsh)").

The side row is [side_stride_a, side_try2 1, side_try2 3, side_try2 1 with the legs' colours traded] (Dec 5 2026, later: side_try2 0's lunge, the
front heel two boot-lengths ahead and the hips behind, replaced by the owner's short-step redraw): stride with the near leg in front,
pass on the near leg, stride with the far leg in front, pass on the far leg (Dec 18 2026: far_leg_pass(), so each leg
swings through in turn; until then the same pass twice, the far leg swinging forward after both strides). The reach frames (side_try5 2 and 5') are out: in both the
swinging boot is kicked high and far in front (its sole 22 cell px off the floor, its toe 73 px ahead of the head line,
shin nearly level), and the owner saw it at once ("that leg sweeps out way too in front of him to look natural"). The
pass (try2 frame 1: the swinging boot tucked under him beside the standing one, knee bent) is the natural mid-swing
pose; both halves share its shape. It stands on the lighter near leg, so in the far-leg half its legs' colours are
traded (far_leg_pass()): the darker leg stands and the lighter one swings through. The
planted boot moves back 28.6, 28.1, 28.5 and 27.8 cell px over the four frames with SIDE_SHIFT [-1, 1, 0, 1] (10.0
units a frame, 19.8 a footfall at scale 0.35), the head within 2 px of still. The front and back rows are unchanged (the owner: "looks great").

Pace (first_floor/game.py): walk_speed 118 at 7.4 fps (Dec 11 2026: 10% faster than 107 at 6.7, the owner; Dec 5 2026: 160 at 12, then 145 at 10, were "a little too fast"; the owner asked for 2/3, then the movement 10% faster), 9 s across the 960-wide screen at depth 1 (where he walks on
every first-floor floor), against 19 s at 50 and 5 fps ("wayyy too slow") and 8 s at 120 and 9 fps ("little too slow").
The drawn stride is short (a footfall of 19.8 units, a fifth of his 97-unit height; Gus's is a quarter, Tilly's a third),
so a Sierra pace means quick feet: at 12 fps, 6 steps a second, the footfall is 160 x 2 / 12 = 26.7 units, 6.9 more than
the boot travels as drawn (a 35% slide, about 5 screen px a step at 960x540; the owner put pace first). Keeping the boot
still at 160 needs 16 fps. The front and back rows play at the same rate and look right at it (their feet move up and
down the screen, where a slide hardly shows).

    cd adventures/the-harvest && python3 scripts/build_walk_v3.py
    python3 scripts/clean_player_sprites.py && python3 scripts/build_talk_sheet.py && python3 scripts/build_helmet_anchors.py

Reads the owner's Gemini sheets in sprites/raw/walk_v3/ (runbook https://claude.ai/artifact/NPyztc3jJ9auecQ44Q2ufp;
references from build_walk_refs_v3.py): each two rows of three figures on pure blue, read left to right, top row first.
  side_stride_a.png the owner's one-figure redraw of side_try2 frame 0 with a short step (front heel one boot-length
                   ahead, hips centred over the feet); its front boot lands where frame 0's did, so SIDE_SHIFT holds.
  side_stride_b.png (deleted Dec 7 2026; in git history) the same ask for frame 3; not used: the feet came back almost together (a pass, not a stride)
                   and the trailing leg washed out. try2 frame 3 already has the short, centred step.
  side_try2.png    walking right, as drawn: stride with the near (lighter, knee-patched) leg in front, pass on the near leg,
                   a second stride, stride with the far leg in front, pass on the near leg again, a second stride. Only the
                   strides alternate: every in-between frame stands on the near leg (the stick guide asked for the far leg
                   under frames 4 and 5). Its two strides, frames 0 and 3, and its pass, frame 1, are used (see ROWS): the
                   strides are the foot plants, columns 0 and 2. (Its frame 4, the other pass, stands its planted boot
                   11 cell px further back than frame 1's, so frame 1 serves both halves and no shift is needed.)
  side_try5.png    the owner's edit of side_try2 redrawing frames 2 and 5 as reaches (Dec 2026); frame 2 was used: it is right
                   (on the near leg, the far boot swinging forward low), frame 5 is not (on the near leg again, the far leg
                   lifting behind), so the half cycle after the far-leg stride still has no frame standing on the far leg.
  side_try6.png    (deleted Dec 7 2026 with side_try7, side_try8, side_try3, side_try4 and front_try1; in git history) the owner's one-figure edits asking for far-leg (darker) stances (Dec 2026), aligned to side_try5 with
  side_try7.png    advkit.edits.align on cells 0, 1, 3; not used. side_try6 changed cells 4 and 5 (and redrew 2 a little) but
                   both still stand on the lighter near leg with the darker far boot forward off the floor (17 and 20 cell
                   px): two more far-leg reaches, the first half's pose. side_try7 changed nothing (cells 4 and 5 within 2-4
                   levels of side_try5). Five asks have now drawn the near leg as the standing one; the next ask copies the
                   good top-right reach and only swaps which trouser leg is which (the report's prompt).
  side_try8.png    that copy-and-swap edit of the whole sheet: it came back as a back view; not used.
  ref_frame5_guide.png  (deleted Dec 7 2026 with the pair; in git history) the one missing frame, 5' (on the darker far leg, the lighter knee-patched near leg swinging
  ref_frame5_pair.png   forward low and drawn in front), asked for as ONE figure, not a sheet edit (Dec 2026). The guide
                   is a rough code-made reference, never installed: side_try5's top-right figure (frame 2) in its own
                   cell with the legs split by position, the standing leg darkened into the far band (trouser luminance
                   about 56) and the swinging leg lightened into the near band (about 83), the old knee patch inpainted
                   off the standing leg and a light patch drawn on the swinging knee, the swinging thigh carried over
                   the standing one where they meet; on pure blue, boots on frame 2's floor line. The pair is frame 2
                   beside the guide: "same pose, the other leg". Attach guide, pair, ref_model.png; the result is
                   side_try9.png.
  side_try9.png    the guide's answer: the right pose (standing on the back leg, the other swinging forward low,
                   frame 2's pose), but the colours as frame 2's: the light, patched leg stands again.
  side_try10.png   Nano Banana's colour-only edit of side_try9 (Dec 2026): the standing leg dark with no patch, the
                   swinging leg light with a round knee patch, so the legs finally read as 5'; softer everywhere, and
                   its legs off the sheet's colours (standing about luma 75, swinging 98 and grey-green). frame5()
                   merges only its legs (below the hem: not tunic, not skin) into side_try9 with advkit.edits (774 of
                   800 matches, residual 1.7 levels), so head, tunic and arms keep try9's pixels, then grades each leg
                   by channel gains to side_try5's top-right reach (the same pose, legs the other way round): standing
                   leg to the far leg's (70, 63, 57), swinging leg to the near leg's (82, 74, 67), the knee patch kept
                   (already the near leg's patch colour). Its whole trousers then average luma 61, the other three
                   side frames 60-61. Its upper body is about 3% longer than the sheet's at the idle's height (head to
                   belt 133 px against 128-130): under 1.5 units on screen.
                   From b771301 to Dec 5 2026 the side row was [side_try2 0, side_try5 2, side_try2 3, 5'] (stride,
                   reach, stride, reach, the standing leg alternating); the owner found the reaches a kick, so 5' and
                   frame5() stay only for reference.
  front_try2.png   walking toward the camera ("down"); frames 2 and 5 came back with darker trousers: tone_like().
                   By the lower (planted or nearer) boot: 0 and 1 on screen-left, 2, 3 and 5 on screen-right, 4 on
                   screen-left again, so the old [0, 1, 3, 4] stood left, left, right, left; the row is now [0, 1, 2, 5]
                   (left, left, right, right). Its frames 2 and 5 have no knee patch, and 5 has the shoulder patch on
                   the other arm: Gemini's drawing, left as drawn.
  back_try1.png    walking away ("up"). Frames 0, 1, 4 and 5 stand on screen-right (the left sole tipping up), only 3 on
                   screen-left (2 crosses, unclear), so no four of them alternate cleanly.
Writes sprites/source/character_walk.png: 4 columns x 3 rows (right, down, up; left is the mirrored right) of 300x410
cells, which clean_player_sprites.py turns into sprites/character_walk.png.

Per sheet (like Gus's build_gus.py): key the blue (advkit.keying), cut the six figures, scale every frame to ONE
height, the idle figure he stops on (276 px side, 281 px front and back), so idle, talk, standup and the helmet line
up, and place each with its head and shoulders where the idle's are (he doesn't jump sideways when he sets off or
stops) and its lowest pixel, the planted foot, on the ground row: feet on the floor, head still. Each frame is scaled
on its own (by 0.80 to 0.84; frame 5', a single bigger figure, by 0.34) because Gemini drew each sheet's bottom row with legs about 4% longer than the top row's
(the head and torso are the same size in all six): one factor per sheet made his head sink over frames 0-2 and rise
over 3-5, a once-a-cycle limp of 14 px. The difference in head size this leaves is under 1 px on screen.
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import edits, keying  # noqa: E402
from advkit.sprites import steps  # noqa: E402

RAW = 'sprites/raw/walk_v3/'
FW, FH, GROUND = 300, 410, 405
UPPER_X = 159          # the idle frames' head-and-shoulders centre, in cell px
COLUMNS = 4
FRAME5 = 'frame5'      # side_try9 with side_try10's legs merged in and graded (frame5() below); not in ROWS since Dec 5 2026
# Each row: (the idle figure height it matches in cell px, its four frames as (raw sheet, figure index)). Column 0 and
# column 2 are the foot plants (a footstep on each). The side row is stride on the near leg, pass, stride on the far
# leg, the same pass (try2's originals; try5 re-rendered them softer). The reach frames (side_try5 2, frame 5') kick the
# swinging boot high and far forward and are left out (see the docstring). The front row stands left, left, right,
# right by the lower boot.
ROWS = [
    (276, [('side_stride_a', 0), ('side_try2', 1), ('side_try2', 3), ('side_try2', 1)]),
    (281, [('front_try2', i) for i in (0, 1, 2, 5)]),
    (281, [('back_try1', i) for i in (0, 1, 3, 4)]),
]
SINGLE = {'side_stride_a'}   # one figure per picture: the owner's short-step stride on the near leg (Dec 5 2026)
STRAY = {'front_try2': [2, 5]}     # frames drawn with darker trousers than the rest of their sheet: tone_like()
# The side frames, shifted in their cells (cell px, + is forward) so the planted boot moves back evenly. Measured at
# the sole (each boot's lowest 6 rows: the heel as it strikes, the toe as it pushes off), the stance boot moves back
# 28.6, 28.1, 28.5 and 27.8 cell px over the four frames with these shifts (28.25 on average, 10.0 units at the walk's
# 0.35 units a cell px), the head within 2 px of still.
SIDE_SHIFT = [-1, 1, 0, 1]
# Frame 5' (Dec 2026): side_try9 is the right pose (on the darker far leg, the near leg swinging forward low) with the
# legs' colours wrong; side_try10 is Nano Banana's colour-only edit of it, softer everywhere. Only try10's legs (below
# the hem: not tunic, not skin, from row 572) are merged into try9 (advkit.edits), then each leg is graded to the
# side sheet's own trousers (side_try5's top-right reach, the same pose: near leg standing, far leg swinging) by
# scaling each channel to that leg's interior mean, the knee patch left as drawn (it is already the near leg's patch
# colour).
LEGS_FROM_ROW = 572
def key(src):
    """Alpha from how far blue rises above the other channels, then pull the blue out of the edge pixels."""
    rgb = np.asarray(Image.open(src).convert('RGB')) if isinstance(src, str) else src
    return keying.drop_specks(keying.rgba(*keying.screen_key(rgb, soft=(150, 70), despill_lead=0.15)), min_px=60)


def figure(sub):
    """One figure cut out of its cell: its biggest piece plus any sizeable piece of it the key split off (a hand)."""
    a = sub[..., 3] > 128
    lab, n = ndimage.label(ndimage.binary_closing(a, np.ones((5, 5), bool)), np.ones((3, 3), bool))
    sizes = ndimage.sum(a, lab, range(1, n + 1))
    keep = np.zeros(n + 1, bool)
    keep[1:] = sizes >= max(400, 0.02 * sizes.max())
    own = keep[lab]
    ys, xs = np.nonzero(own)
    part = sub[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
    part[..., 3] = np.where(own[ys.min():ys.max() + 1, xs.min():xs.max() + 1], part[..., 3], 0)
    return part


def figures(rgba):
    """The six figures in reading order: the sheet is a 3 x 2 grid, so each cell holds one figure."""
    H, W = rgba.shape[:2]
    return [figure(rgba[r * H // 2:(r + 1) * H // 2, c * W // 3:(c + 1) * W // 3]) for r, c in
            (divmod(i, 3) for i in range(6))]


def _rgb(f):
    return [f[..., i].astype(int) for i in range(3)]


def _luma(f):
    r, g, b = _rgb(f)
    return 0.299 * r + 0.587 * g + 0.114 * b


def _cloth(f):
    """Not tunic (olive: green well above blue) and not skin (red well above green)."""
    r, g, b = _rgb(f)
    return ~((g - b > 22) & (g >= r - 5)) & ~(r > g + 25)


def leg_colours():
    """side_try5's top-right reach, the same pose as 5' with the legs the other way round: the interior mean RGB
    (outline and patch left out) of its near leg (standing, left of x 72) and its far leg (swinging, right of x 76),
    below the hem (figure row 200) and above the boots."""
    f = figures(key(RAW + 'side_try5.png'))[2]
    Y, X = np.mgrid[:f.shape[0], :f.shape[1]]
    base = (f[..., 3] > 200) & (Y > 200) & _cloth(f) & (_luma(f) > 35)
    return {'near': f[base & (X < 72) & (Y < 288)][:, :3].astype(float).mean(0),
            'far': f[base & (X >= 76) & (Y < 268)][:, :3].astype(float).mean(0)}


def frame5(verbose=True):
    """Frame 5' on blue, side_try9's pixels with side_try10's legs: aligned and merged with advkit.edits over the legs
    of either picture (from LEGS_FROM_ROW, not tunic or skin, holes filled), then each leg graded to leg_colours().
    The legs are split by a line from (592, 600) leaning 0.1 px right a row: the standing leg left of it down to the
    boot cuff (row 828), the swinging leg right of it down to its cuff (row 768, column 722)."""
    orig = np.asarray(Image.open(RAW + 'side_try9.png').convert('RGB'))
    edit = np.asarray(Image.open(RAW + 'side_try10.png').convert('RGB'))

    def legs(img):
        r, g, b = _rgb(img)
        on = ~((b > r + 60) & (b > g + 60))
        return on & _cloth(img) & (np.mgrid[:img.shape[0], :img.shape[1]][0] >= LEGS_FROM_ROW)

    Hm, _, _ = edits.align(orig, edit, edits.keep_outside(legs(orig).astype(np.uint8)))
    region = legs(orig) | legs(edits.warp(edit, Hm, orig))
    region = ndimage.binary_opening(ndimage.binary_fill_holes(ndimage.binary_closing(region, np.ones((5, 5)))),
                                    np.ones((3, 3)))
    out, info = edits.merge(orig, edit, region.astype(np.uint8), grow=4, feather=2.0)
    if info['resid'] > 4:
        raise SystemExit(f'side_try10 did not line up with side_try9 (residual {info["resid"]:.1f})')
    r, g, b = _rgb(out)
    Y, X = np.mgrid[:out.shape[0], :out.shape[1]]
    on = ~((b > r + 60) & (b > g + 60)) & ~((g - b > 22) & (g >= r - 5)) & (Y >= 575)
    split = 592 + (Y - 600) * 0.1
    stand = on & (X < split) & (X > 470) & (Y < 828) & ~(r > g + 25)
    swing = on & (X >= split) & (Y < 768) & (X < 722)
    want = leg_colours()
    patch = np.clip((r - g - 5) / 20.0, 0, 1)              # the knee patch keeps its colour, its edge eases in
    gain = np.ones(out.shape, float)
    for m, tgt in ((stand, want['far']), (swing, want['near'])):
        inner = m & (_luma(out) > 35) & ~(r > g + 25)
        have = out[inner].astype(float).mean(0)
        w = ndimage.gaussian_filter(m.astype(float), 1.2)[..., None] * (1 - patch[..., None])
        gain = gain * (1 - w) + w * (tgt / have)
        if verbose:
            print(f'  frame 5\': leg {have.round()} -> {tgt.round()} (luma {(have @ [.299, .587, .114]):.0f} -> '
                  f'{(tgt @ [.299, .587, .114]):.0f})')
    return np.clip(out * gain, 0, 255).astype(np.uint8)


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


def far_leg_pass(f):
    """The second pass, on the far leg (Dec 18 2026): try2 frame 1 stands on the lighter near leg with the darker far
    leg swinging through, which is right after the near-leg stride and wrong after the far-leg one (the far leg swung
    forward twice, the near leg never: a limp). Side-on, the pass on the far leg has the same silhouette with the legs'
    colours traded, so the standing leg takes the swinging leg's darker trousers and boot, and the swinging leg the
    standing leg's lighter ones, by brightness rank (walk_legs.swap_legs, Halfmoon Ledge's method). The legs are told
    apart by the gap between them, below the tunic's hem; skin (a hand past the hem) is left alone."""
    from walk_legs import swap_legs
    work = f.copy()
    work[..., 3] = np.where(f[..., 3] > 40, f[..., 3], 0)            # the soft key edge is not figure
    out = swap_legs(work, 'contact', cloth=lambda rgb, a: ~(rgb[..., 0] > rgb[..., 1] + 25), legs_from=0.66,
                    boots_from=0.88, levels=32, seam=False)
    out[..., 3] = f[..., 3]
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


def sheet_figures(name):
    """A source's keyed figures: a 3 x 2 sheet's six (stray frames tone-matched), or frame 5' alone."""
    if name == FRAME5:
        return [figure(key(frame5()))]
    if name in SINGLE:
        return [figure(key(RAW + name + '.png'))]
    figs = figures(key(RAW + name + '.png'))
    stray = STRAY.get(name, [])
    good = [f for i, f in enumerate(figs) if i not in stray]
    return [tone_like(f, good) if i in stray else f for i, f in enumerate(figs)]


def row_figures(frames):
    cache = {}
    return [cache.setdefault(name, sheet_figures(name))[i] for name, i in frames]


def main():
    sheet = Image.new('RGBA', (FW * COLUMNS, FH * len(ROWS)), (0, 0, 0, 0))
    for row, (height, frames) in enumerate(ROWS):
        figs = row_figures(frames)
        if row == 0:
            figs[3] = far_leg_pass(figs[3])
        scales = [height / f.shape[0] for f in figs]
        for col, i in enumerate(steps(list(range(len(figs))), COLUMNS)):
            sheet.alpha_composite(place(figs[i], scales[i], SIDE_SHIFT[col] if row == 0 else 0), (col * FW, row * FH))
        print(f'row {row}: {frames}, scale {min(scales):.3f} to {max(scales):.3f}')
    os.makedirs('sprites/source', exist_ok=True)
    sheet.save('sprites/source/character_walk.png', optimize=True)
    print('sprites/source/character_walk.png', sheet.size)


if __name__ == '__main__':
    main()
