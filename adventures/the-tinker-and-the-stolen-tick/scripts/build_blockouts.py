#!/usr/bin/env python3
"""Layout block-outs for the room prompts: flat boxes at the sizes the game needs, with a grey mannequin as tall as Jory
(88 of 270 game pixels), so Gemini draws doors he fits through. Written to backgrounds/raw/ref_<room>_layout.png;
attached to the room's call beside its pixel-size or anchor reference (scripts/make_pictures.py). Boxes are per cent
of the frame: (x0, y0, x1, y1, colour)."""

import os, sys
from PIL import Image, ImageDraw

SCN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1376, 768
SKY, GRASS, STONE, WOOD, DARK, STRIPE, CART, ROAD, THATCH, LEAF, PALE, WATER = (
    '#e8a07c',
    '#a8b04a',
    '#d0a860',
    '#8a5a34',
    '#2a2030',
    '#d06060',
    '#6a9a88',
    '#d8bc88',
    '#c89c50',
    '#3c6a44',
    '#f4f0e8',
    '#3a9a80',
)
ROOMS = {
    'tower': (
        WOOD,
        [
            (0, 0, 100, 72, STONE),
            ('p', [(0, 30), (5, 26), (11, 34), (11, 74), (0, 78)], ROAD),
            (27, 0, 68, 68, THATCH),
            (31, 4, 64, 64, DARK),
            ('o', 32, 6, 46, 30, CART),
            ('o', 48, 14, 63, 42, CART),
            ('o', 33, 34, 43, 52, CART),
            (42, 40, 49, 47, PALE),
            ('o', 55, 44, 61, 54, PALE),
            ('p', [(18, 6), (23, 6), (52, 72), (38, 72)], SKY),
            (77, 0, 86, 73, WOOD),
            (79, 0, 84, 73, STONE),
            (74, 0, 89, 5, DARK),
            (90, 46, 100, 72, CART),
        ],
        [],
    ),
    'loft': (
        WOOD,
        [
            (0, 0, 100, 66, STONE),
            ('o', 23, 3, 55, 60, PALE),
            (3, 18, 19, 56, SKY),
            (64, 0, 100, 100, DARK),
            (68, 5, 90, 12, WOOD),
            ('p', [(74, 12), (84, 12), (88, 48), (91, 54), (67, 54), (70, 48)], ROAD),
            (63, 68, 100, 73, CART),
            ('o', 87, 56, 98, 70, THATCH),
            (7, 74, 19, 86, DARK),
            (10, 54, 16, 80, THATCH),
        ],
        [],
    ),
    'church': (
        GRASS,
        [
            (0, 0, 100, 52, SKY),
            (28, 14, 74, 60, STONE),
            (26, 6, 76, 20, CART),
            ('o', 45, 26, 53, 46, STRIPE),
            (0, 50, 100, 62, STONE),
            (0, 0, 24, 40, LEAF),
            (6, 20, 16, 72, WOOD),
            ('o', 43, 44, 56, 62, LEAF),
            (43, 53, 56, 73, LEAF),
            (29, 52, 34, 64, STONE),
            (66, 52, 71, 64, STONE),
            (90, 26, 100, 34, WOOD),
            (91, 34, 93, 74, WOOD),
            (98, 34, 100, 74, WOOD),
            (12, 74, 90, 84, ROAD),
        ],
        [],
    ),
    'cross': (
        ROAD,
        [
            (0, 0, 100, 68, LEAF),
            (0, 38, 9, 74, SKY),
            (90, 38, 100, 76, SKY),
            ('o', 21, 26, 37, 78, DARK),
            (10, 0, 18, 70, WOOD),
            (39, 0, 43, 66, WOOD),
            (56, 0, 62, 62, WOOD),
            (80, 0, 88, 70, WOOD),
            (47.5, 24, 49.5, 69, THATCH),
            (43, 27, 54, 32, THATCH),
            (44, 35, 53, 40, THATCH),
            (61, 56, 78, 71, STONE),
        ],
        [],
    ),
    'bridge': (
        GRASS,
        [
            (0, 0, 100, 44, SKY),
            (0, 28, 100, 56, LEAF),
            ('p', [(40, 100), (44, 74), (88, 68), (100, 68), (100, 100)], WATER),
            ('p', [(20, 70), (34, 46), (90, 46), (100, 56), (100, 70), (84, 70), (84, 82), (42, 82), (40, 74)], STONE),
            ('p', [(46, 88), (46, 68), (50, 57), (57, 51), (64, 50), (71, 51), (78, 57), (82, 68), (82, 88)], DARK),
            ('p', [(20, 70), (34, 44), (90, 44), (100, 54), (100, 58), (90, 48), (34, 48), (24, 71)], ROAD),
            (0, 34, 6, 78, ROAD),
            ('p', [(20, 96), (24, 88), (40, 86), (44, 96), (38, 100), (22, 100)], '#e8d49a'),
        ],
        [],
    ),
    'garden': (
        ROAD,
        [
            (0, 0, 100, 60, SKY),
            (0, 46, 62, 62, WATER),
            (10, 54, 62, 70, PALE),
            (0, 44, 8, 80, LEAF),
            (12, 36, 13, 76, WOOD),
            (20, 36, 21, 76, WOOD),
            (22, 28, 23, 76, WOOD),
            ('o', 23, 31, 26, 38, THATCH),
            (28, 55, 39, 74, WOOD),
            (41, 67, 49, 75, LEAF),
            (51, 64, 59, 75, CART),
            (62, 14, 98, 72, STONE),
            ('p', [(58, 26), (80, 0), (100, 24)], THATCH),
            (68, 36, 78, 72, STRIPE),
            ('o', 83, 40, 92, 56, SKY),
            (90, 76, 100, 92, DARK),
        ],
        [],
    ),
    'parlour': (
        WOOD,
        [
            (0, 0, 100, 75, STRIPE),
            (0, 26, 11, 78, CART),
            (24, 0, 48, 74, STONE),
            (29, 50, 43, 73, SKY),
            (21, 40, 51, 43.5, WOOD),
            ('o', 45, 32, 49.5, 40, THATCH),
            (17, 64, 22, 76, PALE),
            *[(x, 16, x + 5.5, 34, THATCH) for x in (54, 61, 68)],
            ('o', 55, 54, 67, 76, DARK),
            ('p', [(74, 44), (88, 44), (90, 78), (72, 78)], CART),
            (92, 20, 100, 74, WOOD),
        ],
        [],
    ),
    'green': (
        GRASS,
        [
            (0, 0, 100, 66, SKY),
            (31, 22, 78, 60, THATCH),
            (0, 52, 12, 72, STONE),
            (0, 24, 10, 32, WOOD),
            (1, 32, 2.5, 74, WOOD),
            (8, 32, 9.5, 74, WOOD),
            (12, 0, 31, 69, STONE),
            ('o', 15, 3, 28, 25, PALE),
            (16.5, 34, 25.5, 69, DARK),
            (16.5, 34, 20, 69, WOOD),
            *[
                b
                for x0, x1 in ((33, 47), (49, 62), (64, 77))
                for b in ((x0, 27, x1, 36, STRIPE), (x0 + 1, 36, x1 - 1, 57, DARK), (x0, 57, x1, 70, WOOD))
            ],
            (79, 36, 94, 68, CART),
            ('o', 84, 58, 93, 80, WOOD),
            (93, 48, 100, 74, ROAD),
            (84, 0, 100, 22, LEAF),
        ],
        [(55, 86)],
    ),
}


def draw(name):
    base, boxes, men = ROOMS[name]
    im = Image.new('RGB', (W, H), base)
    d = ImageDraw.Draw(im)
    P = lambda x, y: (x * W / 100, y * H / 100)
    for b in boxes:
        if b[0] == 'o':
            d.ellipse([P(b[1], b[2]), P(b[3], b[4])], fill=b[5], outline='#000')
        elif b[0] == 'p':
            d.polygon([P(*p) for p in b[1]], fill=b[2], outline='#000')
        else:
            d.rectangle([P(b[0], b[1]), P(b[2], b[3])], fill=b[4], outline='#000')
    for x, y in men:  # the mannequin: feet at (x, y), 88/270 of the frame tall
        h = 88 / 270 * H
        cx, cy = P(x, y)
        g = '#808080'
        d.ellipse([cx - h * 0.07, cy - h, cx + h * 0.07, cy - h * 0.85], fill=g)
        d.rectangle([cx - h * 0.12, cy - h * 0.84, cx + h * 0.12, cy - h * 0.45], fill=g)
        d.rectangle([cx - h * 0.1, cy - h * 0.45, cx - h * 0.02, cy], fill=g)
        d.rectangle([cx + h * 0.02, cy - h * 0.45, cx + h * 0.1, cy], fill=g)
    im.save(os.path.join(SCN, 'backgrounds', 'raw', f'ref_{name}_layout.png'))


for n in sys.argv[1:] or ROOMS:
    draw(n)
