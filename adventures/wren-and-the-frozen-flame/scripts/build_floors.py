#!/usr/bin/env python3
"""Wren and the Frozen Flame: the three rooms' floor masks and the floors traced from them (CLAUDE.md rule 16).

Each floor is one polygon painted pure magenta over the painting (960x720 units), kept to open floor: in front of the
nest, the hoard, the milk stool and the hearth's slab in the den; of the lectern, the cabinet, the hearth and the
table in the workshop; of the hive's stand, the bench and the pepper's pot in the warm house, and clear of the hot
spring's rim stones. Wren is always drawn over the painting, so she must never stand where furniture should hide
her. The doors are left off the floor (she walks to them and the room changes).

Writes backgrounds/floor_masks/<view>.png and scripts/floors.json ({view: walk_area}) for apply_art.py, and checks
each traced floor stays inside its mask.

    python3 adventures/wren-and-the-frozen-flame/scripts/build_floors.py
    node tools/preview-hotspots.mjs adventures/wren-and-the-frozen-flame/adventure.json den --check \\
        --mask adventures/wren-and-the-frozen-flame/backgrounds/floor_masks/den.png --clean --ghosts
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '../../../tools')))
from advkit import floors
from PIL import Image, ImageDraw

# game pixels (480x270) read off backgrounds/source/<view>_low.png; x2 across and x8/3 down make 960x720 units
ROOMS = {
    # below the left wall's foot, in front of the nest (its straw ends at y 218), the hoard, the stool and the hearth
    # slab, then the foot of the barn doors' wall sloping down to the right
    'den': [(0, 252), (78, 222), (372, 222), (372, 212), (400, 205), (480, 240), (480, 270), (0, 270)],
    # below the left wall's foot, in front of the lectern, cabinet, hearth slab and table, the right wall's foot
    'workshop': [(0, 248), (78, 222), (405, 222), (480, 245), (480, 270), (0, 270)],
    # the flagstones right of the hot spring's rim, in front of the hive's stand, the bench and the pepper's pot
    'warmhouse': [(236, 213), (396, 213), (480, 254), (480, 270), (226, 270), (230, 246)],
}
UX, UY = 2.0, 720 / 270
INSET = (16, 14)
out = {}
for view, poly in ROOMS.items():
    mask_path = os.path.join(SCN, 'backgrounds', 'floor_masks', f'{view}.png')
    os.makedirs(os.path.dirname(mask_path), exist_ok=True)
    im = Image.open(os.path.join(SCN, 'backgrounds', f'{view}.webp')).convert('RGB')
    sx, sy = im.width / 960, im.height / 720
    ImageDraw.Draw(im).polygon([(x * UX * sx, y * UY * sy) for x, y in poly], fill=(255, 0, 255))
    im.save(mask_path)
    area = floors.walk_area_from_mask(mask_path, inset=INSET)
    bad = floors.check_floor(area["floor"], mask_path, inset=10)
    if bad:
        sys.exit(f'{view}: the floor leaves the mask: {bad[:5]}')
    out[view] = area
    print(f'wrote backgrounds/floor_masks/{view}.png: {len(area["floor"])} points')
with open(os.path.join(HERE, 'floors.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
    f.write('\n')
print('wrote scripts/floors.json')
