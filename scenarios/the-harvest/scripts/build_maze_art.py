"""The revamped maze's new pictures (REVAMP.md section 3, "Pictures and their cost"): masks, Gemini calls, installs.

Every painting change is a mask-merged edit (advkit.edits): the area to change is painted #FF00FF on a copy of the
painting, Gemini repaints only that, and only that area is merged back, so the rest keeps its own brushwork. The two
blue-screen sheets are keyed with advkit.keying and cut by their own layout. Prompts are scripts/prompts/maze_*.txt;
every call is logged in scripts/prompts/pictures.json (and imagegen-log.jsonl beside the raw picture).

  cd scenarios/the-harvest
  python3 scripts/build_maze_art.py masks            # backgrounds/edit_masks/*_masked.png (free)
  python3 scripts/build_maze_art.py make <name>      # one Gemini call (billed): root, doors, earth, sheet, icons
  python3 scripts/build_maze_art.py install          # merge, cut, key and write every file below (free, repeatable)

Writes:
  backgrounds/maze/maze_siphon_root.webp      the Siphon Root (maze_seam.webp with the nerve trunk through the crack)
  sprites/airlock_doors_open.png              the Airlock Bay's blast doors open, the drop pod behind (+ scripts/airlock_doors_open.json)
  closeups/earth_siphon_dark.webp             Earth with the siphon beams dead
  sprites/earth_dark_overlay.png              only the changed region, to fade in over the lit picture (+ scripts/earth_dark_overlay.json)
  sprites/drop_pod.png                        the pod: frame 0 shut, frame 1 hatch open (one sheet, 2 frames)
  sprites/drop_pod_small.png                  the pod small, for the launch over Earth
  sprites/brood_swarm.png                     the brood swarming, a 4-frame loop
  sprites/multitool_jammed.png                the multitool wedged in the Purge Heart's drive
  items/choir_access_chip.png, items/choir_multitool.png
"""
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(HERE, '..', '..', '..', 'tools'))
from advkit import edits, keying  # noqa: E402

BUDGET = 3.00            # this package's Gemini cap (US$)
MODEL = 'gemini-3.1-flash-image'
MASKS = 'backgrounds/edit_masks'
RAW = 'backgrounds/edit_raw'


def P(*a):
    return os.path.join(ROOT, *a)


def poly(shape, pts, scale=1.0):
    m = np.zeros(shape[:2], np.uint8)
    cv2.fillPoly(m, [np.int32(np.array(pts, np.float64) * scale)], 1)
    return m


def write_mask(src, region, out):
    img = cv2.imread(P(src))
    img[region > 0] = (255, 0, 255)
    cv2.imwrite(P(MASKS, out), img)
    print(f'{MASKS}/{out}: {int(region.sum())} px')


# --- the regions (the painting's own pixels) ---------------------------------------------------------------------

def root_region():
    """maze_seam.webp (1376x768): the crack to space and the floor just behind it, where the trunk rises out through
    the hull. Drawn in 1000-wide units and scaled; the foreground floor (where he walks) stays clear."""
    img = cv2.imread(P('backgrounds/maze/maze_seam.webp'))
    pts = [(425, 118), (575, 118), (615, 250), (615, 385), (680, 400), (700, 440), (560, 452),
           (440, 452), (350, 440), (380, 395), (405, 300), (408, 200)]
    return poly(img.shape, pts, img.shape[1] / 1000)


def doors_region():
    """act1_airlock_bay.webp (1000x558): the octagonal double door inside its orange light strip."""
    img = cv2.imread(P('backgrounds/act1_airlock_bay.webp'))
    pts = [(568, 154), (700, 154), (734, 188), (734, 352), (708, 388), (570, 388), (542, 352), (542, 188)]
    return poly(img.shape, pts)


def beams_region():
    """earth_siphon.webp (1376x768): the fan of siphon beams, from the tendril tips under the ring down to where they
    strike the clouds (the beams are hair-thin, so a colour mask misses most of them: a trapezoid instead)."""
    img = cv2.imread(P('closeups/earth_siphon.webp'))
    pts = [(318, 22), (684, 22), (668, 300), (338, 300)]
    return poly(img.shape, pts, img.shape[1] / 1000)


def masks():
    os.makedirs(P(MASKS), exist_ok=True)
    write_mask('backgrounds/maze/maze_seam.webp', root_region(), 'maze_siphon_root_masked.png')
    write_mask('backgrounds/act1_airlock_bay.webp', doors_region(), 'act1_airlock_bay_doors_masked.png')
    write_mask('closeups/earth_siphon.webp', beams_region(), 'earth_siphon_dark_masked.png')


# --- the Gemini calls ------------------------------------------------------------------------------------------------

CALLS = {
    'root': dict(prompt='maze_siphon_root.txt', out=f'{RAW}/maze_siphon_root_edit.webp', aspect='16:9',
                 refs=['backgrounds/maze/maze_seam.webp', f'{MASKS}/maze_siphon_root_masked.png'],
                 use='the Siphon Root: maze_seam.webp with a glowing nerve trunk out through the crack (mask-merged)'),
    'doors': dict(prompt='maze_airlock_doors.txt', out=f'{RAW}/airlock_bay_doors_open_pod.webp', aspect='16:9',
                  refs=['backgrounds/act1_airlock_bay.webp', f'{MASKS}/act1_airlock_bay_doors_masked.png'],
                  use='the Airlock Bay with its blast doors open and the drop pod in the chamber (cut as a sprite)'),
    'earth': dict(prompt='maze_earth_dark.txt', out=f'{RAW}/earth_siphon_dark_edit.webp', aspect='16:9',
                  refs=['closeups/earth_siphon.webp', f'{MASKS}/earth_siphon_dark_masked.png'],
                  use='Earth with the siphon beams dead (mask-merged; the changed region also as a fade-in overlay)'),
    'sheet': dict(prompt='maze_sprite_sheet.txt', out='sprites/raw/maze_sheet.png', aspect='16:9',
                  refs=[f'{RAW}/airlock_pod_crop.png', 'sprites/raw/vesk_larvae.png', 'items/raw/item_queen_egg.png'],
                  use='blue-key sheet: the drop pod shut and open, the brood swarm (4 frames), the multitool jammed'),
    'icons': dict(prompt='maze_item_icons.txt', out='items/raw/maze_icons.png', aspect='16:9',
                  refs=['items/raw/item_call_stone.png', 'items/raw/item_lung_sac.png', 'sprites/raw/maze_sheet.png'],
                  use='blue-key icon sheet: choir_access_chip and choir_multitool'),
}


def make(name):
    from advkit import imagegen
    c = CALLS[name]
    prompt = open(P('scripts/prompts', c['prompt'])).read().strip()
    out = P(c['out'])
    imagegen.generate(prompt, out, refs=[P(r) for r in c['refs']], aspect=c['aspect'], model=MODEL, budget=BUDGET)
    log_path = P('scripts/prompts/pictures.json')
    log = json.load(open(log_path)) if os.path.exists(log_path) else {
        "about": "Every picture the agent made for The Harvest through the Gemini API, in order: the prompt, the "
                 "reference pictures attached (in order), the model and aspect, the estimated cost and what it is for. "
                 "Re-make one with: python3 scripts/build_maze_art.py make <name> (cap $3.00 for the maze revamp).",
        "total_usd_est": 0, "pictures": []}
    usd = imagegen.price(MODEL)
    log['pictures'].append({"name": name, "out": c['out'], "prompt": f"scripts/prompts/{c['prompt']}",
                            "refs": c['refs'], "model": MODEL, "aspect": c['aspect'], "usd_est": usd, "use": c['use']})
    log['total_usd_est'] = round(sum(p['usd_est'] for p in log['pictures']), 3)
    with open(log_path, 'w') as f:
        json.dump(log, f, indent=1)
        f.write('\n')
    print(f'{c["out"]}: made, ${usd:.3f}; logged total ${log["total_usd_est"]:.3f}')


# --- installs (free) -------------------------------------------------------------------------------------------------

def aligned(orig_p, edit_p, region, box):
    """The edit warped onto the original's grid and sharpened to the painting's own detail around `box`."""
    orig = cv2.imread(P(orig_p))
    edit = cv2.imread(P(edit_p))
    Hm, inliers, n = edits.align(orig, edit, edits.keep_outside(region))
    warped = edits.warp(edit, Hm, orig)
    warped, amount = edits.match_sharpness(warped, orig, box)
    print(f'  {edit_p}: aligned on {inliers}/{n}, sharpened {amount}')
    return orig, warped


def bbox(region):
    ys, xs = np.where(region > 0)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def sidecar(name, x0, y0, x1, y1, W, H):
    s = 960 / W
    pos = {"x": round((x0 + x1) / 2 * s, 1), "y": round(y1 * 720 / H, 1), "scale": round(s, 4)}
    with open(P('scripts', f'{name}.json'), 'w') as f:
        json.dump(pos, f, indent=2)
        f.write('\n')
    print(f'  sprites/{name}.png {x1 - x0}x{y1 - y0}: bottom-centre x {pos["x"]} y {pos["y"]}, scale {pos["scale"]}')


def install_root():
    region = root_region()
    orig, ed = aligned('backgrounds/maze/maze_seam.webp', CALLS['root']['out'], region, bbox(region))
    H, W = orig.shape[:2]
    # the trunk's roots spread past the mask over the back and middle of the floor: take what clearly changed there
    x0, y0, x1, y1 = bbox(region)
    changed = edits.changed_near(orig, ed, (x0 - 120, y0, x1 + 120, min(H, y1 + 150)), threshold=80, open_px=3)
    take = edits.weight(region, also=changed, feather=2.5)
    out = edits.blend(orig, ed, take)
    cv2.imwrite(P('backgrounds/maze/maze_siphon_root.webp'), out, [cv2.IMWRITE_WEBP_QUALITY, 96])
    print('  backgrounds/maze/maze_siphon_root.webp', W, 'x', H)


def install_doors():
    region = doors_region()
    orig, ed = aligned('backgrounds/act1_airlock_bay.webp', CALLS['doors']['out'], region, bbox(region))
    H, W = orig.shape[:2]
    take = edits.weight(region, grow_px=7, feather=2.0)
    merged = edits.blend(orig, ed, take)
    x0, y0, x1, y1 = bbox(take > 0.02)
    alpha = (take[y0:y1, x0:x1] * 255).clip(0, 255).astype(np.uint8)
    cv2.imwrite(P('sprites/airlock_doors_open.png'), np.dstack([merged[y0:y1, x0:x1], alpha]))
    sidecar('airlock_doors_open', x0, y0, x1, y1, W, H)
    # the pod as painted, at the raw edit's own resolution: the reference that keeps the sprite sheet's pod the same
    raw = cv2.imread(P(CALLS['doors']['out']))
    rx = raw.shape[1] / W
    cv2.imwrite(P(RAW, 'airlock_pod_crop.png'), raw[int(y0 * rx):int(y1 * rx), int(x0 * rx):int(x1 * rx)])


def install_earth():
    region = beams_region()
    orig, ed = aligned('closeups/earth_siphon.webp', CALLS['earth']['out'], region, bbox(region))
    H, W = orig.shape[:2]
    take = edits.weight(region, grow_px=9, feather=4.0)
    out = edits.blend(orig, ed, take)
    cv2.imwrite(P('closeups/earth_siphon_dark.webp'), out, [cv2.IMWRITE_WEBP_QUALITY, 96])
    x0, y0, x1, y1 = bbox(take > 0.02)
    alpha = (take[y0:y1, x0:x1] * 255).clip(0, 255).astype(np.uint8)
    cv2.imwrite(P('sprites/earth_dark_overlay.png'), np.dstack([out[y0:y1, x0:x1], alpha]))
    sidecar('earth_dark_overlay', x0, y0, x1, y1, W, H)


def keyed_pieces(path, group=14, min_px=4000):
    """A blue-screen sheet keyed soft (advkit.keying), cut into its pieces (RGBA, trimmed) with their boxes, in
    reading order: rows by the top edge (half the sheet), then left to right. `group` keeps a loose bit (a hatch, a
    stray grub) with its piece."""
    from scipy import ndimage
    from PIL import Image
    raw = np.asarray(Image.open(P(path)).convert('RGB'))
    img = keying.drop_specks(keying.key_file(P(path)), min_px=80)
    solid = img[..., 3] > 40
    lab, _ = ndimage.label(ndimage.binary_dilation(solid, iterations=group))
    pieces = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        own = (lab[sl] == i)
        if (own & solid[sl]).sum() < min_px:
            continue
        cut = img[sl].copy()
        cut[..., 3] = np.where(own, cut[..., 3], 0)
        ys, xs = np.where(cut[..., 3] > 0)
        cut = cut[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        y0, x0 = sl[0].start + ys.min(), sl[1].start + xs.min()
        pieces.append(((x0, y0), cut))
    H = raw.shape[0]
    return sorted(pieces, key=lambda t: (t[0][1] // (H // 2), t[0][0]))


def cell_of(cut, w, h, align='bottom-centre'):
    cell = np.zeros((h, w, 4), np.uint8)
    ch, cw = cut.shape[:2]
    x = 0 if align == 'bottom-left' else (w - cw) // 2
    cell[h - ch:, x:x + cw] = cut
    return cell


def resized(img, f):
    from PIL import Image
    im = Image.fromarray(img, 'RGBA')
    return np.asarray(im.resize((max(1, round(im.width * f)), max(1, round(im.height * f))), Image.LANCZOS))


def install_sheet():
    from advkit import sprites
    pieces = keyed_pieces(CALLS['sheet']['out'])
    names = [f'{x},{y} {c.shape[1]}x{c.shape[0]}' for (x, y), c in pieces]
    if len(pieces) != 7:
        raise SystemExit(f'the sheet should hold 7 pieces (2 pods, the tool, 4 brood frames), found {len(pieces)}: {names}')
    pod_shut, pod_open, tool = (c for _, c in pieces[:3])
    brood = [c for _, c in pieces[3:]]
    # the pod: both frames left- and bottom-aligned, so the body stays put while the hatch swings out to the right.
    # Scale: as tall as the pod painted in the Airlock Bay (~151 of the painting's 558 px, 960/1000 on the stage).
    w, h = max(pod_shut.shape[1], pod_open.shape[1]), max(pod_shut.shape[0], pod_open.shape[0])
    pod_scale = round(151 * 0.96 / h, 4)
    sprites.save_sheet([cell_of(pod_shut, w, h, 'bottom-left'), cell_of(pod_open, w, h, 'bottom-left')],
                       P('sprites/drop_pod.png'), frame_rate=0, scale=pod_scale,
                       note='frame 0 shut, frame 1 hatch open (the body in the same place; the hatch swings right)')
    small = resized(pod_shut, 72 / pod_shut.shape[0])
    sprites.save_sheet([small], P('sprites/drop_pod_small.png'), frame_rate=0, scale=1.0,
                       note='the pod 72 px tall at scale 1, for the launch across Earth (move_object)')
    bw, bh = max(c.shape[1] for c in brood), max(c.shape[0] for c in brood)
    sprites.save_sheet([cell_of(c, bw, bh) for c in brood], P('sprites/brood_swarm.png'), frame_rate=6,
                       scale=round(90 / bw, 4), note='a 4-frame loop; at this scale each heap is about 90 stage units wide')
    sprites.save_sheet([tool], P('sprites/multitool_jammed.png'), frame_rate=0, scale=round(150 / tool.shape[1], 4),
                       note='the tool wedged in the Purge Heart drive, head at the lower left (bent prongs); '
                            'place its head over the drive spindle on the right wall (about 150 stage units wide)')
    for n in ('drop_pod', 'drop_pod_small', 'brood_swarm', 'multitool_jammed'):
        print('  sprites/' + n + '.png', json.load(open(P('sprites', n + '.json'))))


def install_icons():
    from PIL import Image
    pieces = keyed_pieces(CALLS['icons']['out'], group=10)
    if len(pieces) != 2:
        raise SystemExit(f'the icon sheet should hold 2 pieces, found {len(pieces)}')
    for ((_, cut), name) in zip(sorted(pieces, key=lambda t: t[0][0]), ('choir_access_chip', 'choir_multitool')):
        f = 256 / max(cut.shape[:2])
        Image.fromarray(resized(cut, f), 'RGBA').save(P('items', name + '.png'))
        print(f'  items/{name}.png', Image.open(P('items', name + '.png')).size)


STEP_CALLS = {'install_root': ['root'], 'install_doors': ['doors'], 'install_earth': ['earth'],
              'install_sheet': ['sheet'], 'install_icons': ['icons']}


def install():
    for step in (install_root, install_doors, install_earth, install_sheet, install_icons):
        if all(os.path.exists(P(CALLS[k]['out'])) for k in STEP_CALLS[step.__name__]):
            print(step.__name__)
            step()
        else:
            print(step.__name__, 'skipped: its picture is not made yet')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'install'
    if cmd == 'masks':
        masks()
    elif cmd == 'make':
        make(sys.argv[2])
    elif cmd == 'install':
        install()
    else:
        sys.exit(__doc__)
