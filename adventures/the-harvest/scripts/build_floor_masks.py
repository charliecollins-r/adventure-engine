#!/usr/bin/env python3
"""The Harvest's walking floors (the first floor and the maze rooms traced here), made from each room's painting with no human in the loop.

For each room: advkit.floors.floor_mask_from_painting() flood-fills the open floor from seed points on every
differently lit patch of it, furniture and the floor BEHIND furniture are cut out with `exclude` (CLAUDE.md rule 16:
he is always drawn over the painting, so a floor behind a table makes him stand on it), and floor-level things he may
stand on are let in with `include`. The mask is written as the painting with its floor pure magenta
(backgrounds/floor_masks/<view>.png: the same file an owner would paint), and advkit.floors.walk_area_from_mask()
traces the walk_area INSET units inside it. A room with a second floor that a flag switches to (walk_area_variants)
traces it from the same mask, from the painted area round its own seed.

Writes scripts/floors.json ({"<view>": {"floor": [...], "blocked": [...]}, "<view>@<variant>": {...}}); the
generators read it: scripts/first_floor/ (`FLOOR(view)` in _kit.py) for the first floor's rooms, scripts/maze/ (`FLOOR(view)` too)
for the Junction, the Collapsed Duct, the Gas Chamber, the Exit Passage and the Airlock Bay. Then `make.py adventure` writes them into adventure.json.

    python3 scripts/build_floor_masks.py             # masks + floors.json, then checks every stand point
    python3 scripts/build_floor_masks.py --check     # rebuild in a temp folder; exit 1 if floors.json or a mask would
                                                     # change, or a spot the game puts him on is off its floor
    python3 scripts/build_floor_masks.py --compare   # also: each new floor against the one in adventure.json
    python3 scripts/build_floor_masks.py --only act1_morgue   # one room (no floors.json written)

Proof per room (make.py check runs it for every room):
    node tools/preview-hotspots.mjs adventures/the-harvest/adventure.json <view> \\
         --check --mask adventures/the-harvest/backgrounds/floor_masks/<view>.png --clean --ghosts --out /tmp/<view>.png
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(ROOT))
sys.path.insert(0, os.environ.get('ADVKIT_TOOLS', os.path.join(REPO, 'tools')))
from advkit import floors  # noqa: E402

BG = os.path.join(ROOT, 'backgrounds')
MASKS = os.path.join(BG, 'floor_masks')
OUT = os.path.join(HERE, 'floors.json')
# rule 16: 14 units inside the painted floor front and back; sideways a little more, for his boots (the idle figure's
# feet span about 30 screen px at full size)
INSET = (18, 16)

# Each room: the painting, seeds (960x720 units) on every differently lit patch of open floor, and what to cut or add.
# A box is [x, y, w, h] and a polygon [[x, y], ...], both in 960x720 units; a furniture cut runs from the thing's top
# down to its base, so the floor behind it goes too.
ROOMS = {
 'act1_stasis_hold': dict(painting='backgrounds/act1_stasis_hold.webp',
    bounds=[[(118,720),(98,680),(118,640),(213,600),(205,551),(213,480),(222,452),(255,445),(268,500),(292,552),(306,592),(328,628),(366,652),(446,680),(532,686),(538,720)],
            [(698,462),(805,452),(815,510),(700,510)]],
    seeds=[(200, 690), (300, 640), (330, 700), (235, 560), (240, 480), (420, 690), (500, 712), (755, 485)], tolerance=80,
    main=(200, 690), variants={'on_far_ledge': (755, 485)}, variant_inset=12),
 'act1_processing_lab': dict(painting='backgrounds/act1_processing_lab.webp',
    # the open floor in front of the tables only (owner, Dec 17 2026: never between the tables, where he stood on
    # their ends); the aisle to the far door is left off, and the door is reached from the floor's back edge
    bounds=[[(100,720),(73,622),(87,578),(390,585),(440,585),(478,592),(490,720)]],
    seeds=[(200, 650), (300, 690), (450, 650), (120, 620)]),
 'act1_containment_corridor': dict(painting='backgrounds/act1_containment_corridor.webp',
    bounds=[[(147,720),(200,600),(205,555),(225,525),(320,500),(373,447),(467,410),(640,398),(636,505),(735,533),(790,560),(830,720),(700,720),(640,604),(293,604),(223,720)]],
    seeds=[(250, 570), (480, 560), (700, 570), (500, 450), (600, 420), (190, 690), (760, 690)]),
 'act1_morgue': dict(painting='backgrounds/act1_morgue.webp',
    bounds=[[(460,720),(427,525),(380,470),(360,430),(470,404),(780,400),(790,540),(830,575),(835,720)]],
    exclude=[[[470, 380], [665, 380], [665, 592], [472, 592]]],      # the autopsy slab, from its top to its pedestal's foot
    seeds=[(600, 650), (720, 620), (520, 620), (720, 460), (460, 480), (790, 650)]),
 'act1_feeding_station': dict(painting='backgrounds/act1_feeding_station.webp',
    bounds=[[(135,720),(118,640),(125,560),(140,518),(215,514),(228,490),(320,488),(318,600),(495,602),(500,648),(700,652),(735,640),(730,720)]],
    seeds=[(200, 600), (250, 690), (400, 650), (600, 690), (690, 680), (180, 520)]),
 'act1_ventilation_shaft': dict(painting='backgrounds/act1_ventilation_shaft.webp',
    bounds=[[(300,720),(400,520),(440,470),(565,470),(640,520),(725,720)]],
    exclude=[[612, 530, 120, 110]],      # the old remains on the floor: never behind them
    seeds=[(500, 650), (500, 520), (400, 690), (600, 690)]),
 'act1_vent_junction': dict(painting='backgrounds/act1_vent_junction.webp',
    bounds=[[(140,548),(260,506),(680,506),(780,548),(700,575),(630,600),(630,700),(336,700),(336,600),(250,575)]],
    seeds=[(480, 540), (480, 650), (250, 540), (700, 540)]),
 'act1_vent_gas_chamber': dict(painting='backgrounds/maze/maze_gas_chamber.webp',
    # the open floor in front of the curled Vesk only (Dec 17 2026: the lane between them and the skeleton was
    # narrower than he is, so he stood on their bodies); the seal is reached from here, "past the curled bodies"
    bounds=[[(405,664),(540,664),(552,720),(405,720)]],
    seeds=[(480, 690), (440, 700), (520, 700)], tolerance=140),
 'act1_vent_collapsed': dict(painting='backgrounds/act1_vent_collapsed.webp',
    # in front of the rubble and clear of the skeleton's feet (Dec 17 2026: he stood on its toes)
    bounds=[[(398,618),(492,618),(497,660),(585,664),(592,720),(398,720)]],
    seeds=[(450, 650), (480, 700)]),
 'act1_vent_exit': dict(painting='backgrounds/act1_vent_exit.webp',
    bounds=[[(268,720),(288,636),(740,636),(758,720)]],
    seeds=[(480, 680), (330, 690), (700, 690)]),
 'act1_security_hub': dict(painting='backgrounds/act1_security_hub.webp',
    # the right-hand floor starts past the console's cable-wrapped leg (owner, Dec 17 2026: he stood on the desk)
    bounds=[[(130,720),(75,650),(65,560),(150,530),(215,565),(222,590),(405,590),(420,578),(690,578),(708,614),(790,614),(804,548),(845,548),(862,575),(865,720),(722,720),(700,652),(665,640),(320,638),(295,720)]],
    seeds=[(200, 680), (150, 600), (400, 610), (550, 605), (760, 600), (790, 690)]),
 'act1_specimen_archive': dict(painting='backgrounds/act1_specimen_archive.webp',
    bounds=[[(55,650),(80,560),(200,522),(345,505),(452,500),(455,600),(445,612),(220,614),(150,650)]],
    exclude=[[340, 470, 115, 85]],       # the left bench, down to its feet
    seeds=[(150, 600), (300, 570), (420, 590)]),
 'act1_airlock_bay': dict(painting='backgrounds/act1_airlock_bay.webp',
    bounds=[[(60,600),(380,582),(740,578),(910,615),(912,640),(750,652),(240,654),(60,640)]],
    seeds=[(200, 620), (500, 620), (800, 620)], tolerance=140),
}


WALL = (0, 255, 0)   # what a painting reads as outside `bounds`: a colour no floor here has, so the fill stops at the outline


def m_bounds(cfg):
    """The inside of a room's `bounds` (everything, without them) as a (720, 960) bool array."""
    import cv2
    if not cfg.get('bounds'):
        return np.ones((720, 960), bool)
    a = np.zeros((720, 960), np.uint8)
    cv2.fillPoly(a, [np.array(b, np.int32) for b in cfg['bounds']], 1)
    return a > 0


def room_mask(view, cfg, mask_dir=MASKS):
    """The room's floor mask (960x720 bool); writes <mask_dir>/<view>.png.

    These are painterly rooms in dark, close colours: a grated floor and the pipes beside it differ more within
    themselves than from each other, so colour alone floods up the walls. `bounds` ([[x, y], ...] outlines in 960x720
    units, read off the painting where the floor meets wall, pit, railing or furniture base) are where the floor can
    be at all, like Blackmarsh's wall-foot excludes; the fill from the seeds then decides inside them, and `exclude`
    cuts the furniture standing on the floor from its top down to its base."""
    import cv2
    painting = os.path.join(ROOT, cfg['painting'])
    path = os.path.join(mask_dir, f'{view}.png')
    rgb = np.asarray(Image.open(painting).convert('RGB')).copy()
    H, W = rgb.shape[:2]
    if cfg.get('bounds'):
        inside = np.zeros((H, W), np.uint8)
        cv2.fillPoly(inside, [np.array([[round(x * W / 960), round(y * H / 720)] for x, y in b], np.int32)
                              for b in cfg['bounds']], 1)
        rgb[inside == 0] = WALL
    m = floors.floor_mask_from_painting(rgb, cfg['seeds'], tolerance=cfg.get('tolerance', 60),
                                        exclude=cfg.get('exclude', []), include=cfg.get('include', []),
                                        palette=cfg.get('palette', []), smooth=cfg.get('smooth', 5),
                                        raw_tolerance=cfg.get('raw_tolerance', 0),
                                        max_hole=cfg.get('max_hole', 2500), open_cells=cfg.get('open_cells', 1))
    # seal hairline seams (a dark line in the grating is still floor), never past the outline
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8),
                         borderType=cv2.BORDER_REPLICATE).astype(bool) & m_bounds(cfg)
    floors.save_floor_mask(m, painting, path)
    return floors.floor_mask(path)


def region(mask, x, y):
    """The painted area of `mask` that holds the point (x, y): a second floor (a ledge) traced on its own."""
    from scipy import ndimage
    lab, _ = ndimage.label(mask)
    k = lab[int(y), int(x)]
    if not k:
        raise ValueError(f'({x}, {y}) is not on the painted floor')
    return lab == k


def trace(mask, cfg):
    inset = cfg.get('inset', INSET)
    inset = tuple(inset) if not np.isscalar(inset) else inset
    return floors.walk_area_from_mask(mask, inset=inset, min_area=cfg.get('min_area', 2000))


def build(mask_dir=MASKS, only=None):
    os.makedirs(mask_dir, exist_ok=True)
    result = {}
    for view, cfg in ROOMS.items():
        if only and view != only:
            continue
        m = room_mask(view, cfg, mask_dir)
        main = region(m, *cfg['main']) if cfg.get('main') else m
        result[view] = trace(main, cfg)
        for name, (x, y) in cfg.get('variants', {}).items():
            result[f'{view}@{name}'] = trace(region(m, x, y), {**cfg, 'inset': cfg.get('variant_inset', 8), 'min_area': 300})
    return result


def dump(result):
    return '{\n' + ',\n'.join(f'  "{v}": ' + json.dumps(wa, separators=(', ', ': ')) for v, wa in result.items()) + '\n}\n'


# ── where the game puts him: every spot must be on the floor it lands on ──────────────────────────────────────────
def stand_points(adventure, view_id):
    """[(what, x, y)]: the start spot, every walk_to of the view's objects, every set_view "at" into the view, and the
    end of every traverse that leaves him in it."""
    objs = {o['id']: o for o in adventure['objects']}
    view = next(v for v in adventure['views'] if v['id'] == view_id)
    pts = []
    if isinstance(view.get('character'), dict) and 'x' in view['character']:
        pts.append(('start spot', view['character']['x'], view['character']['y']))
    pts += [(f'{i} walk_to', objs[i]['walk_to']['x'], objs[i]['walk_to']['y']) for i in view['objects']
            if isinstance(objs.get(i, {}).get('walk_to'), dict) and 'x' in objs[i]['walk_to']]
    mine = set(view['objects'])

    def walk(node, where, here):
        if isinstance(node, dict):
            t = node.get('type')
            if t == 'set_view' and node.get('view') == view_id and isinstance(node.get('at'), dict):
                pts.append((f'set_view at ({where})', node['at']['x'], node['at']['y']))
            if t == 'traverse' and here and isinstance(node.get('at'), dict) and not node.get('hide_at_end'):
                pts.append((f'traverse end ({where})', node['at']['x'], node['at']['y']))
            for v in node.values():
                walk(v, where, here)
        elif isinstance(node, list):
            for v in node:
                walk(v, where, here)
    for o in adventure['objects']:
        walk(o.get('interactions', []), o['id'], o['id'] in mine)
    for v in adventure['views']:
        walk(v.get('on_enter', []), v['id'], v['id'] == view_id)
    walk(adventure.get('events', []), 'events', False)
    return pts


def _seg(x, y, a, b):
    (x0, y0), (x1, y1) = a, b
    dx, dy = x1 - x0, y1 - y0
    t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / ((dx * dx + dy * dy) or 1)))
    return ((x - x0 - t * dx) ** 2 + (y - y0 - t * dy) ** 2) ** 0.5


def on_floor(wa, x, y):
    """As the engine's isOnFloor: inside the floor or on its outline (where arrival-spots.mjs puts a door's arrival),
    and not inside a blocked island."""
    fl = wa['floor']
    edge = any(_seg(x, y, fl[i], fl[(i + 1) % len(fl)]) <= 1 for i in range(len(fl)))
    return (edge or floors.point_in(x, y, fl)) and not any(floors.point_in(x, y, b) for b in wa.get('blocked', []))


def raster(wa):
    import cv2
    m = np.zeros((720, 960), np.uint8)
    cv2.fillPoly(m, [np.array(wa['floor'], np.int32)], 1)
    for b in wa.get('blocked', []):
        cv2.fillPoly(m, [np.array(b, np.int32)], 0)
    return m.astype(bool)


def compare(result, adventure):
    """Old (adventure.json) against new (mask) floors: areas, and where each reaches that the other doesn't."""
    from scipy import ndimage
    views = {v['id']: v for v in adventure['views']}
    for key, wa in result.items():
        view, _, variant = key.partition('@')
        v = views.get(view) or {}
        old = v.get('walk_area')
        if variant:
            old = next((x['walk_area'] for x in v.get('walk_area_variants', [])), None)
        if not old or not old.get('floor'):
            print(f'{key}: no floor in adventure.json yet')
            continue
        a, b = raster(old), raster(wa)
        print(f'{key}: old {a.sum():,} sq units, new {b.sum():,} ({b.sum() / max(1, a.sum()):.2f}x); '
              f'new covers {100 * (a & b).sum() / max(1, a.sum()):.0f}% of the old')
        for name, d in (('only old', a & ~b), ('only new', b & ~a)):
            lab, n = ndimage.label(d)
            parts = []
            for i, sl in enumerate(ndimage.find_objects(lab), 1):
                size = int((lab[sl] == i).sum())
                if size >= 300:
                    parts.append(f'x {sl[1].start}-{sl[1].stop} y {sl[0].start}-{sl[0].stop} ({size:,})')
            if parts:
                print(f'    {name}: ' + '; '.join(parts))


def check_points(result, adventure, mask_dir=MASKS):
    bad = []
    for key, wa in result.items():
        view, _, variant = key.partition('@')
        off = floors.check_floor(wa['floor'], os.path.join(mask_dir, f'{view}.png'), inset=6 if variant else 10)
        if off:
            bad.append(f'{key}: {len(off)} floor spot(s) not inside the painted floor, e.g. {off[:4]}')
    for key, wa in result.items():
        view, _, variant = key.partition('@')
        if variant or not any(v['id'] == view for v in adventure['views']):
            continue
        for what, x, y in stand_points(adventure, view):
            if not on_floor(wa, x, y) and not any(on_floor(w, x, y) for k, w in result.items() if k.startswith(view + '@')):
                bad.append(f'{view}: {what} ({x}, {y}) is off the floor')
    return bad


def main(argv):
    import tempfile
    adventure = json.load(open(os.path.join(ROOT, 'adventure.json')))
    only = argv[argv.index('--only') + 1] if '--only' in argv else None
    bad = []
    if '--check' in argv:
        with tempfile.TemporaryDirectory() as tmp:
            result = build(tmp)
            if not os.path.exists(OUT) or open(OUT).read() != dump(result):
                bad.append('scripts/floors.json is stale: run scripts/build_floor_masks.py')
            for view in ROOMS:
                kept = os.path.join(MASKS, f'{view}.png')
                if not os.path.exists(kept) or not np.array_equal(floors.floor_mask(kept),
                                                                  floors.floor_mask(os.path.join(tmp, f'{view}.png'))):
                    bad.append(f'backgrounds/floor_masks/{view}.png is stale: run scripts/build_floor_masks.py')
    else:
        result = build(only=only)
        if not only:
            with open(OUT, 'w') as f:
                f.write(dump(result))
            print(f'wrote scripts/floors.json and backgrounds/floor_masks/ ({len(ROOMS)} rooms)')
    if '--compare' in argv or only:
        compare(result, adventure)
    bad += check_points(result, adventure)
    for b in bad:
        print('FLOOR', b)
    print(f'{len(bad)} problem(s)' if bad else 'every floor ok')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
