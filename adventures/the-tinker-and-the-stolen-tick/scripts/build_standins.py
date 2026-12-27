#!/usr/bin/env python3
"""The Tinker and the Stolen Tick: the stand-ins that let the game walk, talk and be judged before its art exists, all drawn by code on the
480x270 game grid (every pixel a hard 4x4 block in a room, one sheet pixel per game pixel in a sprite), so
tools/check-pixel-art.py passes from the first build. Run from anywhere (make.py art runs it first):

    python3 adventures/<id>/scripts/build_standins.py

Writes (never over the real art, which lives under other names):
  sprites/standin/hero_{idle,walk,talk}.png + hero.json   advkit.sprites.standin_hero at HERO_H game pixels, its edges
                                                          made hard (no half-transparent pixel): idle (4), walk on the
                                                          standard cycle (6, strides on 0 and 3), talk (4 mouths)
  sprites/standin/door_open.png, gate_open.png, crow.png  the open door and gate, a two-frame crow
  backgrounds/standin/{room,hall,garden,gate}.png         flat stand-in rooms in the layouts runbook.json's prompts ask for
  backgrounds/raw/pixel_size_ref.png                      the pixel-size reference the anchor room's prompt attaches
                                                          (480x270 blocks drawn back at 1920x1080, nothing to copy)
  backgrounds/raw/anchor.png                                  what the other rooms' prompts attach: the anchor room's raw
                                                          picture (backgrounds/raw/room.png) once it exists, else the stand-in
  sprites/raw/walk_guide.png                              advkit.refs.walk_guide: the stick-leg guide the walk step attaches
  sprites/raw/hero_model.png                              the model the later hero steps attach: the model sheet
                                                          (sprites/raw/hero_idle_raw.png) once it exists, else the stand-in
"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this adventure was scaffolded."""
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
import numpy as np
from PIL import Image, ImageDraw
from advkit import sprites, refs

def P(*parts):
    p = os.path.join(SCN, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p

# ── the hero: HERO_H game pixels tall (a third of the 270-pixel picture, like Follow the Water's 87 and Halfmoon's
# 118), drawn one sheet pixel per game pixel; the box filter's soft rim made hard, so no pixel is half see-through
HERO_H = 96
hero = sprites.standin_hero(HERO_H, out_dir=os.path.join(SCN, 'sprites', 'standin'), columns=6)
for k, f in hero['files'].items():
    p = os.path.join(SCN, 'sprites', 'standin', f)
    a = np.asarray(Image.open(p).convert('RGBA')).copy()
    a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
    Image.fromarray(a).save(p)

# ── the rooms: drawn at 480x270 game pixels, saved 4x with nearest-neighbour (1920x1080 in hard 4x4 blocks).
# g(x, y) turns 960x720 units into game pixels (x / 2, y * 0.375). Layouts match runbook.json's prompts and the
# hotspots in build_adventure.py.
OUTLINE = (36, 30, 40)
def g(x, y):
    return (round(x / 2), round(y * 0.375))
def room(wall, floor_c, skirting=(70, 56, 64)):
    im = Image.new('RGB', (480, 270), wall)
    d = ImageDraw.Draw(im)
    d.rectangle([*g(0, 540), *g(960, 720)], fill=floor_c)
    d.rectangle([*g(0, 522), *g(960, 540)], fill=skirting)
    return im, d
def rect(d, a, b, fill, outline=OUTLINE):
    d.rectangle([*g(*a), *g(*b)], fill=fill, outline=outline)
def save_room(im, name):
    im.resize((1920, 1080), Image.NEAREST).save(P('backgrounds', 'standin', f'{name}.png'))
def door_way(d, x0, x1):           # a way out at a side edge: a darker opening, clearly a door
    rect(d, (x0, 260), (x1, 540), (40, 34, 44))

# the study: a door on the right (locked), a desk with a drawer on the left, a window high on the left
im, d = room((112, 98, 128), (122, 88, 60))
for y in range(560, 720, 40):
    d.line([g(0, y), g(960, y)], fill=(108, 78, 54))
rect(d, (630, 160), (830, 540), (72, 50, 36)); rect(d, (640, 170), (820, 540), (150, 104, 64))
rect(d, (660, 190), (800, 340), (138, 95, 58)); rect(d, (660, 370), (800, 520), (138, 95, 58))
d.rectangle([*g(785, 366), *g(805, 386)], fill=(222, 182, 70), outline=(60, 40, 20))
rect(d, (150, 450), (430, 470), (96, 66, 44)); rect(d, (160, 470), (420, 545), (84, 58, 40))
rect(d, (175, 476), (405, 528), (118, 84, 56))
rect(d, (160, 545), (180, 592), (70, 48, 32)); rect(d, (400, 545), (420, 592), (70, 48, 32))
rect(d, (60, 90), (250, 300), (150, 170, 196)); d.line([g(155, 90), g(155, 300)], fill=OUTLINE)
save_room(im, 'room')

# the hall: ways out left (the study) and right (the garden), a portrait, an open cellar hatch in the floor
im, d = room((98, 92, 120), (110, 82, 58))
door_way(d, 0, 90); door_way(d, 870, 960)
rect(d, (380, 150), (580, 370), (120, 96, 60)); rect(d, (396, 166), (564, 354), (96, 128, 96))
d.ellipse([*g(450, 200), *g(510, 290)], fill=(200, 170, 140), outline=OUTLINE)
rect(d, (560, 300), (590, 350), (70, 110, 200))
d.rectangle([*g(390, 500), *g(570, 550)], fill=(16, 12, 20), outline=(60, 44, 30))
save_room(im, 'hall')

# the garden: a lawn, a stone wall at the back (the crow's perch), flowerpots, ways out left and right
im, d = room((150, 184, 210), (84, 128, 70), skirting=(100, 96, 90))
rect(d, (0, 330), (960, 522), (128, 120, 112))
door_way(d, 0, 90); door_way(d, 870, 960)
for x, c in ((420, (190, 90, 60)), (600, (70, 110, 200)), (760, (190, 90, 60))):
    rect(d, (x, 480), (x + 90, 550), c)
    d.ellipse([*g(x + 5, 440), *g(x + 85, 490)], fill=(60, 140, 60), outline=OUTLINE)
save_room(im, 'garden')

# the gate: a way back left, the iron gate in the middle of a high wall, the lane beyond it
im, d = room((150, 184, 210), (128, 118, 100), skirting=(100, 96, 90))
rect(d, (0, 250), (960, 522), (118, 108, 100))
door_way(d, 0, 90)
rect(d, (380, 170), (580, 540), (170, 200, 220))
for x in range(390, 580, 24):
    d.line([g(x, 170), g(x, 540)], fill=(40, 40, 50), width=2)
d.rectangle([*g(560, 340), *g(578, 370)], fill=(60, 60, 70), outline=OUTLINE)
save_room(im, 'gate')

# the open door and gate: game-pixel sprites at scale 2.0 (90 x 139 and 100 x 139 game pixels: the hotspots' size)
def opening(w, h, leaf):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.rectangle([0, 0, w - 1, h - 1], fill=(24, 20, 30, 255), outline=OUTLINE + (255,))
    dd.polygon([(w - 1, 0), (w - 18, 10), (w - 18, h - 8), (w - 1, h - 1)], fill=leaf + (255,), outline=OUTLINE + (255,))
    return im
opening(90, 139, (150, 104, 64)).save(P('sprites', 'standin', 'door_open.png'))
opening(100, 139, (60, 60, 70)).save(P('sprites', 'standin', 'gate_open.png'))

# the crow: two frames 14 x 12 game pixels (wings up, wings down)
crow = Image.new('RGBA', (28, 12), (0, 0, 0, 0))
cd = ImageDraw.Draw(crow)
for i, up in enumerate((True, False)):
    ox = i * 14
    cd.ellipse([ox + 3, 5, ox + 11, 10], fill=(28, 26, 34, 255))
    cd.rectangle([ox + 10, 4, ox + 12, 6], fill=(28, 26, 34, 255))
    cd.point((ox + 13, 5), fill=(220, 170, 60, 255))
    cd.polygon([(ox + 4, 7), (ox + 8, 7), (ox + 2, 1 if up else 11)], fill=(44, 40, 52, 255))
crow.save(P('sprites', 'standin', 'crow.png'))

# the pixel-size reference for the anchor room: 480x270 blocks of a dithered nothing, drawn back at 1920x1080, so
# the model copies the block size and nothing else (ART_GUIDE → The House Style, step 1)
# Blackmarsh's cell (a true 480x270 room drawn back at 1920x1080) is the proven one: Follow the Water's anchor was drawn
# with it and landed on a true 480 grid; outside the engine's checkout, a dithered field on the same grid stands in
proven = os.path.join(_engine_root(), 'adventures', 'blackmarsh', 'backgrounds', 'cell_day.webp')
rng = np.random.default_rng(7)
low = (rng.integers(0, 2, (270, 480, 1)) * 40 + np.linspace(60, 160, 480)[None, :, None]).astype(np.uint8)
low = np.concatenate([low, low * 0 + 90, 200 - low // 2], 2).astype(np.uint8)
if os.path.exists(proven):
    Image.open(proven).convert('RGB').save(P('backgrounds', 'raw', 'pixel_size_ref.png'))
else:
    Image.fromarray(low).resize((1920, 1080), Image.NEAREST).save(P('backgrounds', 'raw', 'pixel_size_ref.png'))

# what the other rooms' and the sheets' prompts attach: the anchor room's own picture as soon as it exists
anchor_raw = os.path.join(SCN, 'backgrounds', 'raw', 'room.png')
shutil.copyfile(anchor_raw if os.path.exists(anchor_raw) else os.path.join(SCN, 'backgrounds', 'standin', 'room.png'),
                P('backgrounds', 'raw', 'anchor.png'))

# the walk guide the walk step attaches: a 480 px tall figure, the head line at the stand-in's head size
refs.walk_guide(480, head_frac=hero['head_frac'], columns=6, out=P('sprites', 'raw', 'walk_guide.png'))

# the hero model the later hero steps attach: the model sheet once it exists, else the stand-in on blue
raw = os.path.join(SCN, 'sprites', 'raw', 'hero_idle_raw.png')
if os.path.exists(raw):
    Image.open(raw).convert('RGB').save(P('sprites', 'raw', 'hero_model.png'))
else:
    fw = hero['frame_width']
    fig = Image.fromarray(hero['sheets']['idle'][:, :fw]).resize((fw * 4, hero['frame_height'] * 4), Image.NEAREST)
    model = Image.new('RGBA', (fw * 4 + 80, hero['frame_height'] * 4 + 80), (0, 0, 255, 255))
    model.alpha_composite(fig, (40, 40))
    model.convert('RGB').save(P('sprites', 'raw', 'hero_model.png'))
print('wrote the stand-ins: sprites/standin/, backgrounds/standin/ (4 rooms), backgrounds/raw/pixel_size_ref.png, '
      'backgrounds/raw/anchor.png, sprites/raw/walk_guide.png, sprites/raw/hero_model.png')
