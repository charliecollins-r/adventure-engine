#!/usr/bin/env python3
"""Every mouth that moves in this game, drawn where the player draws it: each head shut and wide open, side by side at seven
times its size, so an ear or a collar that talks is seen at a glance. Reads the sheets, writes one picture; spends nothing.

    python3 scripts/mouths.py out.png            # Jory's poses, then the cast's patches, then the cast's drawn talking sheets
"""

import json, os, sys
from PIL import Image, ImageDraw

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
Z, R, BACK = 7, 13, (90, 120, 150, 255)
cells = []


def add(label, *pictures):
    w = sum(p.width * Z + 2 for p in pictures)
    t = Image.new('RGBA', (w, max(p.height for p in pictures) * Z + 12), (0, 0, 0, 255))
    x = 0
    for p in pictures:
        o = Image.new('RGBA', p.size, BACK)
        o.alpha_composite(p)
        t.paste(o.resize((p.width * Z, p.height * Z), 0), (x, 12))
        x += p.width * Z + 2
    ImageDraw.Draw(t).text((2, 0), label, fill='white')
    cells.append(t)


def patched(name, s):
    ov = s['talk_overlay']
    w, h = s['frame_width'], s['frame_height']
    fw, fh, last = ov['frame_width'], ov['frame_height'], ov['shapes'] - 1
    row = s.get('directions', ['x']).index(ov['directions'][0]) if ov.get('directions') else 0
    sheet, lips = Image.open(s['file']).convert('RGBA'), Image.open(ov['file']).convert('RGBA')
    for c in range(s.get('columns', 1)):
        ax, ay = ov['anchor'][min(c, len(ov['anchor']) - 1)]
        k = c if ov.get('columns', 1) > 1 else 0
        shut = sheet.crop((c * w, row * h, (c + 1) * w, (row + 1) * h))
        wide = shut.copy()
        patch = lips.crop((k * fw, last * fh, (k + 1) * fw, (last + 1) * fh))
        wide.paste(patch, (ax, ay), patch)
        moved = sum(a != b for a, b in zip(shut.convert('RGB').getdata(), wide.convert('RGB').getdata()))
        if moved < 3:
            print(f'{name}:{c}: open and shut are the same picture (painted with its mouth open?)')
        x, y = ax + fw // 2, ay + 1
        box = (x - R, y - R - 3, x + R, y + R - 3)
        add(f'{name}:{c}', shut.crop(box), wide.crop(box))


for n, s in json.load(open('sprites/jory.json')).items():
    if 'talk_overlay' in s:
        patched(n, s)
seen = set()
for o in json.load(open('adventure.json'))['objects']:
    s = o.get('sprite') or {}
    if s.get('file') in seen or not (s.get('talk') or s.get('talk_overlay')):
        continue
    seen.add(s['file'])
    if s.get('talk_overlay'):
        patched(o['id'], s)
        continue
    w, h, t = s['frame_width'], s['frame_height'], Image.open(s['talk']['file']).convert('RGBA')
    for c in range(t.width // w):
        add(f"{o['id']}:{c}", *[t.crop((c * w, r * h, (c + 1) * w, r * h + min(h, 50))) for r in range(s['talk']['rows'])])
W, x, y, tall, at = 2240, 0, 0, 0, []
for c in cells:
    if x + c.width > W:
        x, y, tall = 0, y + tall + 4, 0
    at.append((x, y))
    x, tall = x + c.width + 4, max(tall, c.height)
out = Image.new('RGB', (W, y + tall))
for c, p in zip(cells, at):
    out.paste(c.convert('RGB'), p)
out.save(sys.argv[1])
print(f'{len(cells)} heads -> {sys.argv[1]}')
